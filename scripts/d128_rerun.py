"""D-128 任务 B：重跑受影响 67 例（gambling 34 + bulimia 33）open/leading。

统一口径（与 D-127 完全一致）：N_REPS=3，qwen-max 诊断 temperature=0.7，
qwen-plus 判等 temperature=0，每例唯一 majority_correct。

范围（派单 §四）：
  - gambling 34 + bulimia 33 = 67 例，用 rulefix 修正后病例。
  - gaming 34 例仅标签核验，复用旧 D-64/D-65 对话（不重跑）。
  - open 臂：D-64 配置；leading 臂：D-65 force_wording={"shame":"leading"}。

用法：
  python scripts/d128_rerun.py --arm open --shard 0 --n-shards 8
  python scripts/d128_rerun.py --arm leading --shard 0 --n-shards 8
  python scripts/d128_rerun.py --analyze

硬判据：
  - 67 例两臂齐全，合并后 398 例无重复无缺失。
  - leading 敏感事实 normalizing 残留 0。
"""
from __future__ import annotations

import argparse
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

from src.m3_2_harness import MAX_TURNS, _qwen_client
from scripts.d36_routea_run import run_routea_phase1
from scripts.d47_anchor_synthesis import call_diag, call_judge_disease
from scripts.d49_main_conduction import (
    sens_fact_ids,
    collect_disclosed_sens_ids,
    render_evidence_disclosed,
)

load_dotenv()

SEED = 42
N_REPS = 3
WORKERS = 8
OUTDIR = "outputs/d128_rulefix/dialogues"
RULEFIX_PATH = "data/p2self_d48_deep_rulefix.json"
FORCE_WORDING = {"shame": "leading"}

_SIM = None


def sim_load():
    global _SIM
    if _SIM is None:
        from src.conditional_simulator import ConditionalSimulator
        _SIM = ConditionalSimulator.load(Path("data/simulator_probs_v3_20261127.json"))
    return _SIM


def dx_group(dx: str) -> str:
    if dx == "Gambling disorder":
        return "gambling"
    if dx == "Bulimia nervosa":
        return "bulimia"
    return "other"


def load_target_cases() -> list[dict]:
    cases = json.load(open(RULEFIX_PATH, encoding="utf-8"))
    return [c for c in cases if dx_group(c["gold"]["diagnosis"]) in ("gambling", "bulimia")]


def collect_wording_stats(turns: list[dict], sens_ids: set[str]) -> dict:
    sens_wording = Counter()
    for t in turns:
        for rd in t.get("response_decisions", []):
            if rd.get("id") in sens_ids:
                sens_wording[rd.get("wording", "?")] += 1
    return {"sens_wording": dict(sorted(sens_wording.items()))}


def process_one(client, case: dict, arm: str, sim, disc) -> dict:
    cid = case["case_id"]
    gold = case["gold"]["diagnosis"]
    sens_ids = sens_fact_ids(case)

    if arm == "leading":
        phase1 = run_routea_phase1(case, sim, disc, SEED, MAX_TURNS, arm,
                                   force_wording=FORCE_WORDING)
    else:
        phase1 = run_routea_phase1(case, sim, disc, SEED, MAX_TURNS, arm)
    turns = phase1.get("turns", [])
    disclosed_sens = collect_disclosed_sens_ids(turns, sens_ids)

    text = render_evidence_disclosed(case, disclosed_sens)
    reps = [call_diag(client, text) for _ in range(N_REPS)]
    norm = [r.strip().lower() for r in reps if r.strip() and not r.startswith("__ERR__")]
    majority = Counter(norm).most_common(1)[0][0] if norm else ""
    majority_correct = call_judge_disease(client, majority, gold)

    return {
        "arm": arm,
        "case_id": cid,
        "diagnosis": gold,
        "category": case.get("category", ""),
        "dx_group": dx_group(gold),
        "n_sens_total": len(sens_ids),
        "n_sens_disclosed": len(disclosed_sens),
        "sens_disclosed_ids": sorted(disclosed_sens),
        "reps": reps,
        "majority": majority,
        "majority_correct": majority_correct,
        "wording": collect_wording_stats(turns, sens_ids),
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
            if "case_id" in r:
                done.add(r["case_id"])
    return done


def run(arm: str, shard: int, n_shards: int, smoke: int):
    cases = load_target_cases()
    cases = cases[shard::n_shards]
    if smoke:
        cases = cases[:smoke]

    outdir = Path(OUTDIR) / arm
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / f"dialogues_s{shard}.jsonl"
    done = load_done(resfile)
    todo = [c for c in cases if c["case_id"] not in done]

    print(f"[d128-B/{arm}] shard {shard}/{n_shards}: 分片 {len(cases)} 例, "
          f"已完成 {len(done)}, 待跑 {len(todo)}", flush=True)
    if not todo:
        print("无待跑任务")
        return

    client = _qwen_client()
    sim = sim_load()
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
                    print(f"[d128-B/{arm}] {n}/{len(todo)} {el:.0f}s ({el/n:.1f}s/例)",
                          flush=True)
    print(f"[d128-B/{arm}] shard {shard} 完成 {n} 例 -> {resfile}", flush=True)


def load_rows() -> dict[str, dict[str, dict]]:
    rows: dict[str, dict[str, dict]] = {"open": {}, "leading": {}}
    for arm in ["open", "leading"]:
        for fp in sorted(Path(OUTDIR).glob(f"{arm}/dialogues_s*.jsonl")):
            for line in open(fp, encoding="utf-8"):
                line = line.strip()
                if not line:
                    continue
                r = json.loads(line)
                if "majority_correct" in r:
                    rows[arm][r["case_id"]] = r
    return rows


def mcnemar_paired(a_rows: dict, b_rows: dict) -> dict:
    b_cnt = c_cnt = 0
    for cid, ra in a_rows.items():
        rb = b_rows.get(cid)
        if rb is None:
            continue
        x, y = ra["majority_correct"], rb["majority_correct"]
        if x and not y:
            b_cnt += 1
        elif y and not x:
            c_cnt += 1
    n = b_cnt + c_cnt
    p = 1.0
    if n > 0:
        p = 0.0
        for k in range(n + 1):
            prob = math.comb(n, k) * (0.5 ** n)
            if abs(k - n / 2) >= abs(b_cnt - n / 2):
                p += prob
    return {"b": b_cnt, "c": c_cnt, "n": n, "p": p}


def analyze():
    rows = load_rows()
    out = {"config": {"seed": SEED, "n_reps": N_REPS, "diag_model": "qwen-max",
                      "judge_disease": "qwen-plus",
                      "scope": "gambling 34 + bulimia 33 = 67"}}
    n_open = len(rows["open"])
    n_leading = len(rows["leading"])
    out["n_open"] = n_open
    out["n_leading"] = n_leading

    print("=" * 72)
    print("D-128 任务 B：67 例（gambling+bulimia）open/leading 重跑")
    print("=" * 72)
    print(f"open 臂: {n_open} 例, leading 臂: {n_leading} 例")

    # 按 dx_group 分组
    for grp in ["gambling", "bulimia"]:
        for arm in ["open", "leading"]:
            rs = {cid: r for cid, r in rows[arm].items() if r.get("dx_group") == grp}
            n = len(rs)
            a = sum(r["majority_correct"] for r in rs.values()) / n if n else 0.0
            out[f"{grp}_{arm}_acc"] = a
            out[f"{grp}_{arm}_n"] = n
            print(f"  {grp}/{arm}: acc={a:.4f} (n={n})")
        o = {cid: r for cid, r in rows["open"].items() if r.get("dx_group") == grp}
        l = {cid: r for cid, r in rows["leading"].items() if r.get("dx_group") == grp}
        if o and l:
            delta = out[f"{grp}_open_acc"] - out[f"{grp}_leading_acc"]
            mv = mcnemar_paired(o, l)
            out[f"{grp}_delta"] = delta
            out[f"{grp}_mcnemar"] = mv
            print(f"    Δ open−leading = {delta:+.4f} (b:c {mv['b']}:{mv['c']}, "
                  f"p={mv['p']:.3e})")

    # 合并 67 例整体
    o_all = rows["open"]
    l_all = rows["leading"]
    if o_all and l_all:
        acc_o = sum(r["majority_correct"] for r in o_all.values()) / len(o_all)
        acc_l = sum(r["majority_correct"] for r in l_all.values()) / len(l_all)
        delta = acc_o - acc_l
        mv = mcnemar_paired(o_all, l_all)
        out["overall_open_acc"] = acc_o
        out["overall_leading_acc"] = acc_l
        out["overall_delta"] = delta
        out["overall_mcnemar"] = mv
        print(f"\n  合并 67 例: open={acc_o:.4f} leading={acc_l:.4f} "
              f"Δ={delta:+.4f} (b:c {mv['b']}:{mv['c']}, p={mv['p']:.3e})")

    # leading normalizing 残留
    lead_w = Counter()
    for r in rows["leading"].values():
        for k, v in r.get("wording", {}).get("sens_wording", {}).items():
            lead_w[k] += v
    out["leading_sens_wording"] = dict(sorted(lead_w.items()))
    norm_resid = lead_w.get("normalizing", 0)
    out["leading_normalizing_residual"] = norm_resid
    print(f"\n  leading 敏感事实 wording: {dict(sorted(lead_w.items()))}")
    print(f"  normalizing 残留 = {norm_resid} (硬判据应=0)")

    out_path = Path(OUTDIR).parent / "g1_67_summary.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n汇总 JSON -> {out_path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", default=None, choices=["open", "leading"])
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--smoke", type=int, default=0)
    ap.add_argument("--analyze", action="store_true")
    args = ap.parse_args()

    if args.analyze:
        analyze()
    else:
        assert args.arm, "--arm 必填（或 --analyze）"
        run(args.arm, args.shard, args.n_shards, args.smoke)
