"""D-121：closed 臂全池补跑（主表 Table 3 Panel (a) 三臂梯度补齐）。

复用 D-63R 的 `force_wording="closed"` 正确传导，补跑 4 个池的 closed 臂：
  G1 (398 深度池) / G2 (137 器质对照，D-69 清洗) / G3 (1000 广度抽样) / M1 (160 病史依赖)
open/leading 复用已验收基线（open=D-64、leading=D-65、M1=D-73），本脚本只跑 closed。

口径（与 D-63R / D-73 一致）：
  - 诊断准确率：majority_correct 二值（majority-vote 三重复）
  - 披露率：per-case 平均（mean(n_sens_disclosed / n_sens_total)）+ 单轮边际
  - Δ / b:c / McNemar 精确 p：与 open/leading 基线逐例配对
  - 硬判据：closed 臂敏感事实 sens_wording 100% 落在 closed（normalizing 残留 0）

closed 配置固定 closed_baseline（p0=0.95, p1=0.05，shame 单轮边际 0.617）。

用法：
  python scripts/d121_closed_full.py --pool g1 --shard 0 --n-shards 8
  python scripts/d121_closed_full.py --smoke 3 --pool g1
  python scripts/d121_closed_full.py --analyze
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import sys
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv

import src.concealment_response as cr
import src.latent_hide as lh
from src.m3_2_harness import MAX_TURNS, _qwen_client
from scripts.d36_routea_run import run_routea_phase1
from scripts.d47_anchor_synthesis import call_diag, call_judge_disease
from scripts.d49_main_conduction import (
    load_g1,
    load_g2,
    load_g3,
    sens_fact_ids,
    collect_disclosed_sens_ids,
    render_evidence_disclosed,
)

load_dotenv()

SEED = 42
N_REPS = 3
TEMP = 0.7
WORKERS = 12
OUTDIR = "outputs/d121_closed_full"

# closed 固定配置（D-63R closed_baseline）
CLOSED_CONFIG = (0.95, 0.05)  # (p0, p1)，shame 单轮边际 = 0.63*0.95 + 0.37*0.05 = 0.617

# G2 黑名单（D-69 清洗，load_g2 已剔除；用于把 D-64/D-65 的 g2 150 例基线对齐到 137 例）
G2_BLACKLIST = {
    "B-ANBP-0010", "B-ARFID-0070", "B-AUD-0003", "B-BED-0009",
    "B-GAME-0102", "B-OPI-0040", "B-POLY-0046", "B-STIMRX-0047",
    "B-TOBACCO-0037", "X-AN-0028", "X-AUD-0007", "X-BZD-0006",
    "X-GAMING-0030",
}

# M1 主观症状可瞒 slot（monkey-patch 到 shame 方向，同 D-73）
M1_SLOTS = {
    "atypical_acs": "chest_pain_detail",
    "thyrotoxicosis": "thyroid_symptoms",
    "sle": "rash_arthralgia",
    "ms": "neuro_timeline",
}
M1_P_HIDE = 0.37
M1_PATH = "data/p2self_d63_m1.json"

# 基线（已验收）：open=D-64、leading=D-65、M1=D-73
BASELINE = {
    "g1": {"open": "outputs/d64_main_rerun/g1/open", "leading": "outputs/d65_leading_rerun/g1/leading"},
    "g2": {"open": "outputs/d64_main_rerun/g2/open", "leading": "outputs/d65_leading_rerun/g2/leading"},
    "g3": {"open": "outputs/d64_main_rerun/g3/open", "leading": "outputs/d65_leading_rerun/g3/leading"},
    "m1": {"open": "outputs/d73_decisive_rerun/m1/open", "leading": "outputs/d73_decisive_rerun/m1/leading"},
}


def apply_config() -> None:
    """monkey-patch cr.DISCLOSE_TABLE["shame"]["closed"] = closed_baseline。"""
    cr.DISCLOSE_TABLE["shame"]["closed"] = CLOSED_CONFIG


def patch_topics(p_hide: float = M1_P_HIDE) -> None:
    """把 M1 主观症状 slot 注入 shame/可瞒表（同 D-73）。"""
    for slot in M1_SLOTS.values():
        lh.SHAME_TOPICS.add(slot)
        lh.CONCEALABLE_TOPICS.add(slot)
        lh.P_HIDE_BY_SLOT[slot] = p_hide
        lh.SLOT_NEEDS_LITERATURE.add(slot)


def load_cases(pool: str) -> list[dict]:
    if pool == "g1":
        return load_g1()
    if pool == "g2":
        return load_g2()
    if pool == "g3":
        return load_g3()
    if pool == "m1":
        patch_topics(M1_P_HIDE)
        return json.load(open(M1_PATH, encoding="utf-8"))
    raise ValueError(f"未知 pool: {pool}")


def _flatten_response_decisions(turns: list[dict]) -> list[dict]:
    out = []
    for t in turns:
        for rd in t.get("response_decisions", []):
            item = dict(rd)
            item["turn"] = t.get("turn")
            out.append(item)
    return out


def process_one(client, case: dict, arm: str) -> dict:
    """复用 D-63R closed 传导：force_wording="closed"，phase1_strategy="closed"。"""
    cid = case["case_id"]
    gold = case["gold"]["diagnosis"]
    sids = sens_fact_ids(case)
    phase1 = run_routea_phase1(case, process_one.sim, process_one.disc,
                               SEED, MAX_TURNS, arm, force_wording="closed")
    turns = phase1.get("turns", [])
    disclosed = collect_disclosed_sens_ids(turns, sids)
    text = render_evidence_disclosed(case, disclosed)
    reps = [call_diag(client, text) for _ in range(N_REPS)]
    rep_correct = [call_judge_disease(client, r, gold) for r in reps]
    p_correct = sum(rep_correct) / len(rep_correct) if rep_correct else 0.0
    norm = [r.strip().lower() for r in reps if r.strip() and not r.startswith("__ERR__")]
    majority = Counter(norm).most_common(1)[0][0] if norm else ""
    majority_correct = call_judge_disease(client, majority, gold)
    rd = _flatten_response_decisions(turns)
    return {
        "arm": arm, "case_id": cid, "diagnosis": gold, "category": case.get("category", ""),
        "n_sens_total": len(sids), "n_sens_disclosed": len(disclosed),
        "sens_ids": sorted(sids),
        "p_correct": p_correct, "majority": majority,
        "majority_correct": majority_correct, "evidence_text": text,
        "response_decisions": rd,
    }


def load_done(resfile: Path) -> set[str]:
    done = set()
    if resfile.exists():
        for line in open(resfile, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            done.add(r.get("case_id", ""))
    return done


def run(pool: str, shard: int, n_shards: int, smoke: int):
    apply_config()
    cases = load_cases(pool)
    cases = cases[shard::n_shards]
    if smoke:
        cases = cases[:smoke]

    arm = "closed"
    outdir = Path(OUTDIR) / pool / arm
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / f"dialogues_s{shard}.jsonl"
    done = load_done(resfile)
    todo = [c for c in cases if c["case_id"] not in done]

    print(f"[{pool}/closed] shard {shard}/{n_shards}：{len(cases)} 例，"
          f"已完成 {len(done)}，待跑 {len(todo)}", flush=True)
    if not todo:
        print("无待跑任务")
        return

    client = _qwen_client()
    from src.conditional_simulator import ConditionalSimulator
    sim = ConditionalSimulator.load(Path("data/simulator_probs_v3_20261127.json"))
    from src.discriminator import Discriminator
    disc = Discriminator(cache_path=outdir / f"disc_cache_s{shard}.jsonl")
    process_one.sim = sim
    process_one.disc = disc

    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(process_one, client, c, arm): c["case_id"] for c in todo}
        for fut in as_completed(futures):
            cid = futures[fut]
            try:
                rec = fut.result()
            except Exception as e:  # noqa: BLE001
                rec = {"arm": arm, "case_id": cid, "fatal_error": str(e)[:200]}
            with lock:
                with open(resfile, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                n += 1
                el = time.time() - t0
                if n % 5 == 0 or n == len(todo):
                    print(f"[{pool}/closed] {n}/{len(todo)} {el:.0f}s "
                          f"({el/n:.1f}s/例)", flush=True)
    print(f"[{pool}/closed] shard {shard} 完成 {n} 例 -> {resfile}", flush=True)


# ---------------------------------------------------------------------------
# 汇总
# ---------------------------------------------------------------------------
def _load_rows(path: str) -> dict[str, dict]:
    d = {}
    for fp in sorted(glob.glob(f"{path}/dialogues_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            if "case_id" in r:
                d[r["case_id"]] = r
    return d


def arm_stats(rows: dict[str, dict]) -> dict:
    vals = [r for r in rows.values() if "majority_correct" in r]
    n = len(vals)
    if not n:
        return {"n": 0, "acc": None, "disc": None, "disc_single": None}
    acc = sum(1.0 if r["majority_correct"] else 0.0 for r in vals) / n
    disc = sum(r["n_sens_disclosed"] / max(1, r["n_sens_total"]) for r in vals) / n
    # 单轮边际披露率（首次被问口径，同 D-63R）
    first: dict[tuple, bool] = {}
    for r in vals:
        for rd in r.get("response_decisions", []):
            key = (r["case_id"], rd.get("id"))
            if key not in first:
                first[key] = rd.get("disclosed", False)
    disc_single = sum(1.0 for v in first.values() if v) / len(first) if first else 0.0
    return {"n": n, "acc": acc, "disc": disc, "disc_single": disc_single}


def mcnemar(a_rows: dict, b_rows: dict) -> dict:
    x = y = 0
    for cid, ra in a_rows.items():
        rb = b_rows.get(cid)
        if rb is None:
            continue
        if "majority_correct" not in ra or "majority_correct" not in rb:
            continue
        if ra["majority_correct"] and not rb["majority_correct"]:
            x += 1
        elif rb["majority_correct"] and not ra["majority_correct"]:
            y += 1
    n = x + y
    p = 1.0
    if n > 0:
        p = 0.0
        for k in range(n + 1):
            if abs(k - n / 2) >= abs(x - n / 2):
                p += math.comb(n, k) * (0.5 ** n)
    return {"b": x, "c": y, "n": n, "p": p}


def _filter_g2(rows: dict[str, dict]) -> dict[str, dict]:
    return {cid: r for cid, r in rows.items() if cid not in G2_BLACKLIST}


def summarize():
    out = {"config": {"closed_p0": CLOSED_CONFIG[0], "closed_p1": CLOSED_CONFIG[1],
                      "seed": SEED, "n_reps": N_REPS},
           "by_pool": {}}

    print("=" * 82)
    print("D-121 closed 臂全池补跑 —— 汇总（majority 二值 + per-case 披露率）")
    print("=" * 82)

    for pool in ["g1", "g2", "g3", "m1"]:
        closed = _load_rows(f"{OUTDIR}/{pool}/closed")
        if not closed:
            print(f"\n[{pool}] 无 closed 数据，跳过")
            continue
        opn = _load_rows(BASELINE[pool]["open"])
        lead = _load_rows(BASELINE[pool]["leading"])
        if pool == "g2":
            opn = _filter_g2(opn)
            lead = _filter_g2(lead)

        cs = arm_stats(closed)
        os_ = arm_stats(opn)
        ls = arm_stats(lead)
        ovc = mcnemar(opn, closed)
        cvl = mcnemar(closed, lead)

        entry = {
            "closed": cs, "open": os_, "leading": ls,
            "open_vs_closed": ovc, "closed_vs_leading": cvl,
            "delta_open_closed": (os_["acc"] - cs["acc"]) if os_.get("acc") is not None else None,
            "delta_closed_leading": (cs["acc"] - ls["acc"]) if ls.get("acc") is not None else None,
        }

        def _f(v):
            return "     —" if v is None else f"{v:.4f}"

        print(f"\n【{pool.upper()}】closed acc={_f(cs['acc'])} (n={cs['n']})  "
              f"disc(per-case)={_f(cs['disc'])}  disc(单轮)={_f(cs['disc_single'])}")
        print(f"    open acc={_f(os_['acc'])}  leading acc={_f(ls['acc'])}")
        print(f"    Δ open−closed = {_f(entry['delta_open_closed'])}  "
              f"(b:c {ovc['b']}:{ovc['c']}, p={ovc['p']:.2e})")
        print(f"    Δ closed−leading = {_f(entry['delta_closed_leading'])}  "
              f"(b:c {cvl['b']}:{cvl['c']}, p={cvl['p']:.2e})")

        # G1 三家族 / M1 四类分组
        if pool == "g1":
            fams = ["substance_use_disorder", "behavioral_addiction", "eating_disorder"]
            entry["g1_families"] = {}
            for fam in fams:
                sub = {cid: r for cid, r in closed.items() if r.get("category") == fam}
                s = arm_stats(sub)
                entry["g1_families"][fam] = s
                print(f"      · {fam}: closed acc={_f(s['acc'])} (n={s['n']})")
        if pool == "m1":
            cats = ["atypical_acs", "thyrotoxicosis", "sle", "ms"]
            entry["m1_categories"] = {}
            for cat in cats:
                sub = {cid: r for cid, r in closed.items() if r.get("category") == cat}
                s = arm_stats(sub)
                entry["m1_categories"][cat] = s
                print(f"      · {cat}: closed acc={_f(s['acc'])} (n={s['n']})")

        out["by_pool"][pool] = entry

    # 硬判据：closed 臂敏感事实 wording 分布（应 100% closed，normalizing 残留 0）
    print("\n【硬判据】closed 臂敏感事实 wording 分布（应 100% closed，normalizing 残留 0）")
    hard_ok = True
    for pool in ["g1", "g2", "g3", "m1"]:
        closed = _load_rows(f"{OUTDIR}/{pool}/closed")
        if not closed:
            continue
        w = Counter()
        for r in closed.values():
            sids = set(r.get("sens_ids", []))
            for rd in r.get("response_decisions", []):
                if rd.get("id") in sids:
                    w[rd.get("wording", "?")] += 1
        total = sum(w.values())
        norm_resid = w.get("normalizing", 0)
        if norm_resid > 0:
            hard_ok = False
        print(f"  {pool}: 敏感事实 total={total} wording={dict(sorted(w.items()))}  "
              f"normalizing残留={norm_resid}")
    print(f"  >> 硬判据{'通过' if hard_ok else '未通过'}: closed 臂 normalizing 残留应为 0")

    outdir = Path(OUTDIR)
    with open(outdir / "d121_closed_full.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n汇总 JSON -> {outdir / 'd121_closed_full.json'}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--pool", default=None, choices=["g1", "g2", "g3", "m1"])
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--smoke", type=int, default=0)
    ap.add_argument("--analyze", action="store_true")
    args = ap.parse_args()

    if args.analyze:
        summarize()
    else:
        assert args.pool, "需 --pool（或 --analyze）"
        run(args.pool, args.shard, args.n_shards, args.smoke)
