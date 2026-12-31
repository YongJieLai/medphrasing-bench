"""D-128 任务 C（部分）：gambling/bulimia 病例的 3 判官直接删除重判。

对 D-53/D-111 直接删除实验中属于 gambling/bulimia 的病例（63 例），
使用修正后 criterion_map（gambling ≥4/9、bulimia A-D 合取）重跑三个判官。
其余病例复用 D-127 的统一口径结果（不重跑）。

删除顺序沿用 D-53/D-111（基于原 D-51 fact Δ 表；bulimia 新增 F11/F12 无 Δ，
按 Δ=0 处理：most_first 最后删、least_first 最先删，如实报告）。

用法：
  python scripts/d128_deletion.py --judge qwen-max --order most_first --shard 0 --n-shards 8
  python scripts/d128_deletion.py --analyze
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import threading
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv

from scripts.d49_main_conduction import sens_fact_ids
from scripts.d51_leverage_mechanism import sample_cases, load_deep, render_evidence_drop
from scripts.d53_evidence_chain import load_d51_delta_table
from scripts.d127_deletion import (
    JUDGES, ORDERS, client_for, call_diag_model, call_judge, load_done,
)

load_dotenv()

SEED = 42
N_REPS = 3
WORKERS = 6
OUTDIR = "outputs/d128_rulefix/deletion"
RULEFIX_PATH = "data/p2self_d48_deep_rulefix.json"

TARGET_DX = {"Gambling disorder", "Bulimia nervosa"}


def load_target() -> list[dict]:
    """D-53 抽样 150 例里的 gambling/bulimia，映射到 rulefix 病例。"""
    rulefix = {c["case_id"]: c for c in json.load(open(RULEFIX_PATH, encoding="utf-8"))}
    sampled = sample_cases(load_deep())
    ids = [c["case_id"] for c in sampled
           if c["gold"]["diagnosis"] in TARGET_DX]
    return [rulefix[cid] for cid in ids if cid in rulefix]


def sorted_sids(case: dict, order: str, delta_table: dict[str, dict[str, float]]) -> list[str]:
    sids = sens_fact_ids(case)
    deltas = delta_table.get(case["case_id"], {})
    if order == "most_first":
        return sorted(sids, key=lambda fid: -deltas.get(fid, 0.0))
    return sorted(sids, key=lambda fid: deltas.get(fid, 0.0))


def process_one(diag_client, judge_client, case: dict, order: str, model: str,
                delta_table: dict[str, dict[str, float]]) -> dict:
    cid = case["case_id"]
    gold = case["gold"]["diagnosis"]
    sids_sorted = sorted_sids(case, order, delta_table)
    n_sens = len(sids_sorted)

    results: dict[str, dict] = {}
    for k in range(0, n_sens + 1):
        n_drop = n_sens - k
        drop_ids = set(sids_sorted[:n_drop])
        text = render_evidence_drop(case, drop_ids)
        reps = [call_diag_model(diag_client, text, model) for _ in range(N_REPS)]
        norm = [r.strip().lower() for r in reps
                if r.strip() and not r.startswith("__ERR__")]
        majority = max(set(norm), key=norm.count) if norm else ""
        majority_correct = call_judge(judge_client, majority, gold)
        results[str(k)] = {
            "reps": reps, "majority": majority,
            "majority_correct": majority_correct, "drop_ids": sorted(drop_ids),
        }
    return {
        "case_id": cid, "category": case["category"],
        "diagnosis": gold, "order": order, "judge": model,
        "n_sens": n_sens, "results": results,
    }


def run(judge: str, order: str, shard: int, n_shards: int, smoke: int):
    assert judge in JUDGES and order in ORDERS
    model = JUDGES[judge]["model"]
    provider = JUDGES[judge]["provider"]

    cases = load_target()
    cases = cases[shard::n_shards]
    if smoke:
        cases = cases[:smoke]
    delta_table = load_d51_delta_table()

    outdir = Path(OUTDIR) / judge / order
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / f"per_case_s{shard}.jsonl"
    done = load_done(resfile)
    todo = [c for c in cases if c["case_id"] not in done]

    print(f"[d128-C/{judge}/{order}] shard {shard}/{n_shards}: 分片 {len(cases)} 例, "
          f"已完成 {len(done)}, 待跑 {len(todo)}", flush=True)
    if not todo:
        print("无待跑任务")
        return

    diag_client = client_for(provider)
    judge_client = client_for("qwen")

    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(process_one, diag_client, judge_client, c, order, model,
                             delta_table): c["case_id"] for c in todo}
        for fut in as_completed(futures):
            cid = futures[fut]
            try:
                rec = fut.result()
            except Exception as e:  # noqa: BLE001
                rec = {"case_id": cid, "order": order, "judge": model,
                       "fatal_error": str(e)[:200]}
            with lock:
                with open(resfile, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                n += 1
                el = time.time() - t0
                if n % 5 == 0 or n == len(todo):
                    print(f"[d128-C/{judge}/{order}] {n}/{len(todo)} {el:.0f}s "
                          f"({el/n:.1f}s/例)", flush=True)
    print(f"[d128-C/{judge}/{order}] shard {shard} 完成 {n} 例 -> {resfile}", flush=True)


def analyze():
    out = {"config": {"seed": SEED, "n_reps": N_REPS, "judges": JUDGES,
                      "orders": ORDERS, "scope": "gambling 30 + bulimia 33 = 63"}}
    # 判据线（修正后）：gambling N=4、bulimia A-D 合取（等价 N=4）
    CRITERION_N = {"Gambling disorder": 4, "Bulimia nervosa": 4}

    for judge in JUDGES:
        for order in ORDERS:
            rows = {}
            for fp in sorted(Path(OUTDIR).glob(f"{judge}/{order}/per_case_s*.jsonl")):
                for line in open(fp, encoding="utf-8"):
                    line = line.strip()
                    if not line:
                        continue
                    r = json.loads(line)
                    if "results" in r:
                        rows[r["case_id"]] = r
            n = len(rows)
            curve: dict[int, list[bool]] = defaultdict(list)
            for r in rows.values():
                for k, v in r["results"].items():
                    curve[int(k)].append(v["majority_correct"])
            curve_mean = {k: sum(v) / len(v) for k, v in sorted(curve.items())}
            out[f"{judge}_{order}_curve"] = {str(k): round(v, 6) for k, v in curve_mean.items()}
            out[f"{judge}_{order}_n"] = n

            # 按 diagnosis 分组的 criterion gap
            for dx, N in CRITERION_N.items():
                dx_rows = {cid: r for cid, r in rows.items()
                           if r.get("diagnosis") == dx}
                if not dx_rows:
                    continue
                aN = aNm1 = 0.0
                nN = nNm1 = 0
                for r in dx_rows.values():
                    res = r["results"]
                    if str(N) in res:
                        aN += res[str(N)]["majority_correct"]; nN += 1
                    if str(N - 1) in res:
                        aNm1 += res[str(N - 1)]["majority_correct"]; nNm1 += 1
                gap = (aN / nN if nN else 0.0) - (aNm1 / nNm1 if nNm1 else 0.0)
                out[f"{judge}_{order}_{dx}_gap"] = {
                    "n": len(dx_rows), "N": N,
                    "acc_N": round(aN / nN, 6) if nN else 0.0,
                    "acc_Nm1": round(aNm1 / nNm1, 6) if nNm1 else 0.0,
                    "gap": round(gap, 6),
                }

    out_path = Path(OUTDIR) / "threshold_curve_summary.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)

    print("=" * 72)
    print("D-128 任务 C（部分）：gambling/bulimia 3 判官删除实验")
    print("=" * 72)
    for judge in JUDGES:
        for order in ORDERS:
            print(f"\n【{judge}/{order}】 n={out[f'{judge}_{order}_n']}")
            print(f"  curve: {out[f'{judge}_{order}_curve']}")
    print("\n【criterion gap（N=4）】")
    for k in sorted(out):
        if k.endswith("_gap"):
            v = out[k]
            print(f"  {k}: n={v['n']} acc(4)={v['acc_N']:.4f} "
                  f"acc(3)={v['acc_Nm1']:.4f} gap={v['gap']:+.4f}")
    print(f"\n汇总 -> {out_path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--judge", default=None, choices=list(JUDGES))
    ap.add_argument("--order", default=None, choices=ORDERS)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--smoke", type=int, default=0)
    ap.add_argument("--analyze", action="store_true")
    args = ap.parse_args()

    if args.analyze:
        analyze()
    else:
        assert args.judge and args.order
        run(args.judge, args.order, args.shard, args.n_shards, args.smoke)
