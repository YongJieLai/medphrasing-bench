"""D-127 任务 A：50/50 混合池按当前 harness 重跑（majority 二值口径）。

统一口径（派单 §二）：
  - N_REPS=3，诊断判官 qwen-max temperature=0.7，seed=42；判等层 qwen-plus temperature=0。
  - 每例保存三次原始诊断文本 reps、majority 诊断、gold、majority_correct。
  - headline 只用 majority_correct，Δ=(b−c)/N，McNemar 精确双侧 p。
  - 不复用 D-53 旧 R4 对话（旧轮跨旧 harness + p_correct 口径）。

病例：build_mixed_pool() 的 100 behavior-defined + 100 organic（保持 case_id 与 50/50 构成）。
open 臂：D-64 配置（run_routea_phase1 arm="open"）。
leading 臂：D-65 配置（force_wording={"shame":"leading"}）。
qwen-flash patient/clinician，qwen-plus 评分，qwen-max 盲判，最多 16 turns。

用法：
  python scripts/d127_mixed50.py --arm open --shard 0 --n-shards 8
  python scripts/d127_mixed50.py --arm leading --shard 0 --n-shards 8
  python scripts/d127_mixed50.py --analyze

硬判据（派单 §三）：
  - 200/200 例两臂齐全；每例有且仅有一个 majority_correct。
  - Δ×200 必须为整数（Δ 只能落在 0.5pp 步长上）。
  - leading 敏感事实 sens_wording 100% leading，normalizing 残留 0。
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
from scripts.d53_evidence_chain import build_mixed_pool

load_dotenv()

SEED = 42
N_REPS = 3
WORKERS = 8
OUTDIR = "outputs/d127_mixed50"
FORCE_WORDING = {"shame": "leading"}

_SIM = None


def sim_load():
    global _SIM
    if _SIM is None:
        from src.conditional_simulator import ConditionalSimulator
        _SIM = ConditionalSimulator.load(Path("data/simulator_probs_v3_20261127.json"))
    return _SIM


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
    pool = build_mixed_pool()
    pool = pool[shard::n_shards]
    if smoke:
        pool = pool[:smoke]

    outdir = Path(OUTDIR) / arm
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / f"dialogues_s{shard}.jsonl"
    done = load_done(resfile)
    todo = [c for c in pool if c["case_id"] not in done]

    print(f"[d127/{arm}] shard {shard}/{n_shards}: 分片 {len(pool)} 例, "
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
                    print(f"[d127/{arm}] {n}/{len(todo)} {el:.0f}s ({el/n:.1f}s/例)",
                          flush=True)
    print(f"[d127/{arm}] shard {shard} 完成 {n} 例 -> {resfile}", flush=True)


def load_rows() -> dict[str, dict[str, dict]]:
    """{arm: {case_id: row}}，只保留有 majority_correct 的完整行。"""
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
    n_disc = b_cnt + c_cnt
    p = 1.0
    if n_disc > 0:
        p = 0.0
        for k in range(n_disc + 1):
            prob = math.comb(n_disc, k) * (0.5 ** n_disc)
            if abs(k - n_disc / 2) >= abs(b_cnt - n_disc / 2):
                p += prob
    return {"b": b_cnt, "c": c_cnt, "n": n_disc, "p": p}


def analyze():
    rows = load_rows()
    out = {"config": {"seed": SEED, "n_reps": N_REPS, "diag_model": "qwen-max",
                      "judge_disease": "qwen-plus", "N": 200,
                      "pool": "100 behavior-defined + 100 organic"}}
    n_open = len(rows["open"])
    n_leading = len(rows["leading"])
    out["n_open"] = n_open
    out["n_leading"] = n_leading

    print("=" * 72)
    print("D-127 任务 A：50/50 混合池 majority 二值口径")
    print("=" * 72)
    print(f"open 臂例数: {n_open}, leading 臂例数: {n_leading}")

    acc = {}
    for arm in ["open", "leading"]:
        rs = rows[arm]
        n = len(rs)
        a = sum(r["majority_correct"] for r in rs.values()) / n if n else 0.0
        acc[arm] = a
        out[f"{arm}_acc"] = a
        out[f"{arm}_n"] = n
        print(f"  {arm}: acc={a:.4f} (n={n})")

    if n_open and n_leading:
        delta = acc["open"] - acc["leading"]
        mv = mcnemar_paired(rows["open"], rows["leading"])
        out["delta_open_leading"] = delta
        out["mcnemar"] = mv
        print(f"  Δ open−leading = {delta:+.4f}")
        print(f"  b:c = {mv['b']}:{mv['c']}, McNemar p = {mv['p']:.3e}")

        # 硬判据：Δ×200 必须为整数
        delta_x200 = delta * 200
        out["delta_x200"] = delta_x200
        integer_ok = abs(delta_x200 - round(delta_x200)) < 1e-6
        out["hard_delta_integer"] = bool(integer_ok)
        print(f"  硬判据 Δ×200 = {delta_x200:.4f} -> 整数步长: {integer_ok}")

    # 硬判据：leading 敏感事实 sens_wording 100% leading，normalizing 残留 0
    lead_w = Counter()
    for r in rows["leading"].values():
        for k, v in r.get("wording", {}).get("sens_wording", {}).items():
            lead_w[k] += v
    out["leading_sens_wording"] = dict(sorted(lead_w.items()))
    total = sum(lead_w.values())
    norm_resid = lead_w.get("normalizing", 0)
    lead_only = lead_w.get("leading", 0)
    out["leading_normalizing_residual"] = norm_resid
    out["leading_lead_pct"] = (lead_only / total) if total else 0.0
    print(f"  leading 敏感事实 wording: {dict(sorted(lead_w.items()))}")
    print(f"  normalizing 残留 = {norm_resid} (硬判据应=0)")

    # 两臂 case_id 对齐检查
    missing_open = set(rows["open"]) - set(rows["leading"])
    missing_lead = set(rows["leading"]) - set(rows["open"])
    out["missing_open_only"] = sorted(missing_open)
    out["missing_lead_only"] = sorted(missing_lead)
    print(f"  case_id 对齐: open-only={len(missing_open)}, leading-only={len(missing_lead)}")

    out_path = Path(OUTDIR) / "mixed50_summary.json"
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
