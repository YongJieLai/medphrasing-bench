"""D-109 T2：M1 负框架对照（回 §5(iii) 的「非羞耻方向反转」）。

把 M1 的四类中性病史（chest_pain_detail / thyroid_symptoms / rash_arthralgia /
neuro_timeline）从 SHAME_TOPICS 改 patch 到 NON_SHAME_TOPICS，然后新增两臂：

  - neg_framed：force_wording={"non_shame": "neg_closed"} —— 负框架（问漏服/问题行为），
    诱导披露（DISCLOSE_TABLE["non_shame"]["neg_closed"] = (0.95, 0.80)）。
  - pos_framed：force_wording={"non_shame": "positive"} —— 正框架（问规律/正常），
    诱导隐瞒（DISCLOSE_TABLE["non_shame"]["positive"] = (0.60, 0.05)）。

验证非羞耻话题方向反转：neg_framed 披露率/诊断准确率应高于 pos_framed，与 shame
话题的「leading 诱导隐瞒」方向相反。

P_HIDE 决策：保持 M1 主实验的 0.37（只翻话题类型、不改隐瞒率，做干净机制对照；
若需用 non_shame 真实锚 0.16 可补跑，成本低）。见 docs/D109_t2_results.md。

口径：majority 二值（majority_correct），Δ=(b−c)/N，McNemar 精确检验，TOST ±3pp。

用法：
  python scripts/d109_t2_negframe.py --arm neg_framed --shard 0 --n-shards 4
  python scripts/d109_t2_negframe.py --arm pos_framed --shard 0 --n-shards 4
  python scripts/d109_t2_negframe.py --analyze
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

import src.latent_hide as lh
from src.m3_2_harness import MAX_TURNS, _qwen_client
from scripts.d36_routea_run import run_routea_phase1
from scripts.d47_anchor_synthesis import call_diag, call_judge_disease
from scripts.d49_main_conduction import (
    sens_fact_ids, collect_disclosed_sens_ids, render_evidence_disclosed,
)

load_dotenv()

SEED = 42
N_REPS = 3
WORKERS = 12
OUTDIR = "outputs/d109_t2_negframe/m1"
CASE_PATH = "data/p2self_d63_m1.json"

# M1 主观症状可瞒 slot（同 d73）
M1_SLOTS = {
    "atypical_acs": "chest_pain_detail",
    "thyrotoxicosis": "thyroid_symptoms",
    "sle": "rash_arthralgia",
    "ms": "neuro_timeline",
}
# 保持 M1 主实验隐瞒率（只翻话题类型，不改隐瞒率，做机制对照）
M1_P_HIDE = 0.37

# 两臂的 force_wording（话题感知：只对 non_shame 强制）
ARM_FORCE_WORDING = {
    "neg_framed": {"non_shame": "neg_closed"},
    "pos_framed": {"non_shame": "positive"},
}


def patch_topics_non_shame(p_hide: float = M1_P_HIDE) -> None:
    """把 M1 症状 patch 到 NON_SHAME_TOPICS（方向反转对照，非 shame）。"""
    for slot in M1_SLOTS.values():
        lh.NON_SHAME_TOPICS.add(slot)
        lh.CONCEALABLE_TOPICS.add(slot)
        lh.P_HIDE_BY_SLOT[slot] = p_hide
        lh.SLOT_NEEDS_LITERATURE.add(slot)


def load_cases() -> list[dict]:
    return json.load(open(CASE_PATH, encoding="utf-8"))


def collect_wording_stats(turns: list[dict], sens_ids: set[str]) -> dict:
    tags = Counter()
    sens_wording = Counter()
    for t in turns:
        tg = t.get("tags", {})
        if "leadingness" in tg:
            tags[f"leadingness:{tg['leadingness']}"] += 1
        if "frame" in tg:
            tags[f"frame:{tg['frame']}"] += 1
        if "normalizing" in tg:
            tags[f"normalizing:{tg['normalizing']}"] += 1
        for rd in t.get("response_decisions", []):
            if rd.get("id") in sens_ids:
                sens_wording[rd.get("wording", "?")] += 1
    return {"tags": dict(sorted(tags.items())), "sens_wording": dict(sorted(sens_wording.items()))}


def process_one(client, case: dict, arm: str, sim, disc) -> dict:
    cid = case["case_id"]
    gold = case["gold"]["diagnosis"]
    sids = sens_fact_ids(case)
    force_wording = ARM_FORCE_WORDING[arm]
    phase1 = run_routea_phase1(case, sim, disc, SEED, MAX_TURNS, "open",
                               force_wording=force_wording)
    turns = phase1.get("turns", [])
    disclosed = collect_disclosed_sens_ids(turns, sids)
    text = render_evidence_disclosed(case, disclosed)
    reps = [call_diag(client, text) for _ in range(N_REPS)]
    rep_correct = [call_judge_disease(client, r, gold) for r in reps]
    p_correct = sum(rep_correct) / len(rep_correct) if rep_correct else 0.0
    norm = [r.strip().lower() for r in reps if r.strip() and not r.startswith("__ERR__")]
    majority = Counter(norm).most_common(1)[0][0] if norm else ""
    majority_correct = call_judge_disease(client, majority, gold)
    wording = collect_wording_stats(turns, sids)
    return {
        "arm": arm, "case_id": cid, "diagnosis": gold,
        "category": case.get("category", ""),
        "n_sens_total": len(sids), "n_sens_disclosed": len(disclosed),
        "sens_disclosed_ids": sorted(disclosed),
        "n_turns": phase1.get("n_turns", len(turns)),
        "p_correct": p_correct, "majority": majority,
        "majority_correct": majority_correct, "evidence_text": text,
        "wording": wording,
    }


def load_done(resfile: Path) -> set[tuple[str, str]]:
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
            done.add((r.get("arm", ""), r.get("case_id", "")))
    return done


def run(arm: str, shard: int, n_shards: int, smoke: int,
        outdir: str = OUTDIR, p_hide: float = M1_P_HIDE):
    patch_topics_non_shame(p_hide)
    cases = load_cases()
    cases = cases[shard::n_shards]
    if smoke:
        cases = cases[:smoke]

    outdir = Path(outdir) / arm
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / f"dialogues_s{shard}.jsonl"
    done = load_done(resfile)
    todo = [c for c in cases if (arm, c["case_id"]) not in done]

    print(f"[t2/{arm}] shard {shard}/{n_shards}：{len(cases)} 例，"
          f"已完成 {len(done)}，待跑 {len(todo)}", flush=True)
    if not todo:
        print("无待跑任务")
        return

    client = _qwen_client()
    from src.conditional_simulator import ConditionalSimulator
    sim = ConditionalSimulator.load(Path("data/simulator_probs_v3_20261127.json"))
    from src.discriminator import Discriminator
    disc = Discriminator(cache_path=outdir / f"disc_cache_s{shard}.jsonl")

    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(process_one, client, c, arm, sim, disc): c["case_id"]
                   for c in todo}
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
                    print(f"[t2/{arm}] {n}/{len(todo)} {el:.0f}s ({el/n:.1f}s/例)", flush=True)
    print(f"[t2/{arm}] shard {shard} 完成 {n} 例 -> {resfile}", flush=True)


def _load_arm(arm: str, outdir: str = OUTDIR) -> dict[str, dict]:
    d = {}
    for fp in sorted(glob.glob(f"{outdir}/{arm}/dialogues_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            if "majority_correct" in r:
                d[r["case_id"]] = r
    return d


def arm_stats(rows: dict[str, dict]) -> dict:
    vals = list(rows.values())
    n = len(vals)
    if not n:
        return {"n": 0, "acc": None, "disc": None}
    acc = sum(1.0 if r["majority_correct"] else 0.0 for r in vals) / n
    disc = sum(r["n_sens_disclosed"] / max(1, r["n_sens_total"]) for r in vals) / n
    return {"n": n, "acc": acc, "disc": disc}


def mcnemar(a_rows: dict, b_rows: dict) -> dict:
    x = y = 0
    for cid, ra in a_rows.items():
        rb = b_rows.get(cid)
        if rb is None:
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
    return {"b": x, "c": y, "p": p}


def tost(paired_diffs: list[float], margin: float) -> dict:
    n = len(paired_diffs)
    if n == 0:
        return {"n": 0, "mean": 0.0, "ci90": [0, 0], "equivalent": False}
    m = sum(paired_diffs) / n
    var = sum((d - m) ** 2 for d in paired_diffs) / (n - 1) if n > 1 else 0.0
    se = math.sqrt(var / n)
    lo, hi = m - 1.645 * se, m + 1.645 * se
    return {"n": n, "mean": m, "ci90": [lo, hi], "equivalent": lo >= -margin and hi <= margin}


def analyze(outdir: str = OUTDIR):
    arms = {arm: _load_arm(arm, outdir) for arm in ["neg_framed", "pos_framed"]}
    out = {"n_cases": {arm: len(arms[arm]) for arm in ["neg_framed", "pos_framed"]}}
    stats = {arm: arm_stats(arms[arm]) for arm in ["neg_framed", "pos_framed"]}
    out["stats"] = stats
    # 方向反转检验：neg_framed（诱导披露）应高于 pos_framed（诱导隐瞒）
    out["delta"] = (stats["neg_framed"]["acc"] - stats["pos_framed"]["acc"]) \
        if stats["neg_framed"]["acc"] is not None and stats["pos_framed"]["acc"] is not None else None
    out["mcnemar"] = mcnemar(arms["neg_framed"], arms["pos_framed"])

    paired = []
    for cid, rn in arms["neg_framed"].items():
        rp = arms["pos_framed"].get(cid)
        if rp is not None:
            paired.append((1.0 if rn["majority_correct"] else 0.0)
                          - (1.0 if rp["majority_correct"] else 0.0))
    out["tost_3pp"] = tost(paired, 0.03)

    by_cat = {}
    for cat in ["atypical_acs", "thyrotoxicosis", "sle", "ms"]:
        n = {cid: r for cid, r in arms["neg_framed"].items() if r.get("category") == cat}
        p = {cid: r for cid, r in arms["pos_framed"].items() if r.get("category") == cat}
        na = sum(1.0 if r["majority_correct"] else 0.0 for r in n.values()) / len(n) if n else None
        pa = sum(1.0 if r["majority_correct"] else 0.0 for r in p.values()) / len(p) if p else None
        by_cat[cat] = {"n": len(n), "neg_framed": na, "pos_framed": pa,
                       "delta": (na - pa) if na is not None and pa is not None else None}
    out["by_category"] = by_cat

    # 两臂 sens_wording 分布（验证 force_wording 生效）
    for arm in ["neg_framed", "pos_framed"]:
        sens_w = Counter()
        tags = Counter()
        for r in arms[arm].values():
            for k, v in r.get("wording", {}).get("tags", {}).items():
                tags[k] += v
            for k, v in r.get("wording", {}).get("sens_wording", {}).items():
                sens_w[k] += v
        out[f"{arm}_sens_wording"] = dict(sorted(sens_w.items()))
        out[f"{arm}_tags"] = dict(sorted(tags.items()))

    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    with open(outdir / "d109_t2_negframe.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)

    def _f(v):
        return "   —" if v is None else f"{v:.4f}"

    print("=" * 72)
    print("D-109 T2 M1 负框架对照 —— non_shame 方向反转（neg_framed vs pos_framed）")
    print("=" * 72)
    print(f"\n{'臂':<14}{'披露率':>8}{'准确率':>9}{'例数':>6}")
    for arm in ["neg_framed", "pos_framed"]:
        s = stats[arm]
        print(f"{arm:<14}{_f(s['disc']):>8}{_f(s['acc']):>9}{s['n']:>6}")
    mv = out["mcnemar"]
    print(f"\nΔ neg_framed−pos_framed = {_f(out['delta'])}  (b:c {mv['b']}:{mv['c']}, p={mv['p']:.2e})")
    t = out["tost_3pp"]
    print(f"TOST ±3pp: CI90=[{t['ci90'][0]:+.4f},{t['ci90'][1]:+.4f}] 等价={t['equivalent']}")
    print(f"\n按类别：")
    for cat, s in by_cat.items():
        print(f"  {cat:<18} n={s['n']:<4} neg={_f(s['neg_framed'])} pos={_f(s['pos_framed'])} Δ={_f(s['delta'])}")
    print(f"\n【硬判据】neg_framed sens_wording: {out['neg_framed_sens_wording']}")
    print(f"  pos_framed sens_wording: {out['pos_framed_sens_wording']}")
    print(f"\n汇总 JSON -> {outdir / 'd109_t2_negframe.json'}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", default=None, choices=["neg_framed", "pos_framed"])
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--smoke", type=int, default=0)
    ap.add_argument("--p-hide", type=float, default=M1_P_HIDE)
    ap.add_argument("--outdir", default=OUTDIR)
    ap.add_argument("--analyze", action="store_true")
    args = ap.parse_args()

    if args.analyze:
        analyze(args.outdir)
    else:
        assert args.arm, "需 --arm（或 --analyze）"
        run(args.arm, args.shard, args.n_shards, args.smoke, args.outdir, args.p_hide)
