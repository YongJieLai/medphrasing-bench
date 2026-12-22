"""D-111 C5 反向删除顺序对照（前瞻阈值破断的顺序无关性）。

内部 review v2 Minor 意见 C5：§4.5 前瞻阈值实验的删除优先级继承自观察性剂量分解
（Appendix K #6 "prioritizing the most discriminative facts first"），优先删最有判别力
的 fact 正是让曲线最陡的顺序，故 "prospectively reproduce" 高估了独立性。

本脚本复制 D-53 R1 逻辑，仅把删除优先级翻转（least-discriminative-first，即最后删
最有判别力的 fact），验证阈值破断位置是否与删除顺序无关。

铁律（派单 §5）：
  - 复用 D-51 fact_discrim 逐 fact Δ 表 + D-53 R1 的 150 例抽样（seed=42），不重跑不改动；
  - 只跑反向顺序这一新臂，blind 判官口径与 R1 完全一致（qwen-max 3 reps 多数投票 +
    qwen-plus 判等，只喂干净证据清单、绝不喂问法措辞）；
  - 只对比破断位置（DSM-5 判据线对齐），不要求各档精确值一致；
  - 破断位置若漂移，如实上报负结果，不得凑结论。

用法：
  python scripts/d111_reverse_deletion.py --shard 0 --n-shards 1
  python scripts/d111_reverse_deletion.py --analyze
"""
from __future__ import annotations

import argparse
import glob
import json
import sys
import threading
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv

from src.m3_2_harness import _qwen_client  # noqa: E402
from scripts.d47_anchor_synthesis import call_diag, call_judge_disease  # noqa: E402
from scripts.d51_leverage_mechanism import (  # noqa: E402
    sample_cases, sens_fact_ids, render_evidence_drop, load_deep,
)
from scripts.d53_evidence_chain import load_d51_delta_table  # noqa: E402

load_dotenv()

SEED = 42
N_REPS = 3
WORKERS = 12
OUTDIR = "outputs/d111_reverse_deletion"
DEEP_PATH = "data/p2self_d48_deep.json"

# 现有顺序（most-discriminative-first）的破断位置与分类别曲线（锁定，来自 D-53 结果
# 文档 §1）。破断位置 = DSM-5 判据线：破断 = 保留 fact 数低于判据线时诊断崩。
FORWARD_BREAKS = {
    "substance_use_disorder": (1, 2),  # 计数式 ≥2/11 条
    "eating_disorder": (2, 3),         # AND 合取（缺 compensatory 即崩）
    "behavioral_addiction": (2, 3),    # 计数式 ≥3 条
}
# 判据线 N = 诊断所需最少敏感史 fact 数（DSM-5 结构）。
CRITERION_N = {
    "substance_use_disorder": 2,  # ≥2/11
    "eating_disorder": 3,         # AND 合取（3 条全要）
    "behavioral_addiction": 3,    # ≥3
}
# 现有顺序的分类别 dose curve（锁定，D-53 结果文档 §1）。
FORWARD_CURVE = {
    "substance_use_disorder": {0: 0.000, 1: 0.506, 2: 0.817, 3: 0.872, 4: 0.950},
    "eating_disorder": {0: 0.000, 1: 0.000, 2: 0.020, 3: 0.960},
    "behavioral_addiction": {0: 0.000, 1: 0.520, 2: 0.789, 3: 0.994, 4: 1.000},
}


# ---------------------------------------------------------------------------
# 传导（复制 D-53 R1 逻辑，仅排序键翻转）
# ---------------------------------------------------------------------------
def rev_one(client, case: dict, delta_table: dict[str, dict[str, float]]) -> dict:
    cid = case["case_id"]
    gold = case["gold"]["diagnosis"]
    sids = sens_fact_ids(case)
    n_sens = len(sids)
    deltas = delta_table.get(cid, {})
    # 原（most-discriminative-first）：sorted(sids, key=lambda fid: -deltas.get(fid, 0.0))
    # 新（least-discriminative-first）：Δ 小的排前面（先删），Δ 大的排最后（最后删）。
    sids_sorted = sorted(sids, key=lambda fid: deltas.get(fid, 0.0))

    results: dict[str, dict] = {}
    for k in range(0, n_sens + 1):
        n_drop = n_sens - k  # 删掉 n_sens-k 条（Δ 最小的那些）
        drop_ids = set(sids_sorted[:n_drop])
        text = render_evidence_drop(case, drop_ids)
        reps = [call_diag(client, text) for _ in range(N_REPS)]
        correct = [call_judge_disease(client, r, gold) for r in reps]
        p = sum(correct) / len(correct) if correct else 0.0
        results[str(k)] = {"p": p, "drop_ids": sorted(drop_ids)}
    return {
        "case_id": cid,
        "category": case["category"],
        "n_sens": n_sens,
        "results": results,
    }


def run(shard: int, n_shards: int, smoke: int):
    cases = sample_cases(load_deep())
    cases = cases[shard::n_shards]
    if smoke:
        cases = cases[:smoke]
    delta_table = load_d51_delta_table()

    outdir = Path(OUTDIR)
    outdir.mkdir(parents=True, exist_ok=True)
    outfile = outdir / f"rev_s{shard}.jsonl"
    done: dict = {}
    if outfile.exists():
        for line in open(outfile, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            done[r.get("case_id", "")] = r
    todo = [c for c in cases if c["case_id"] not in done]

    print(f"[rev] shard {shard}/{n_shards}：{len(cases)} 例，已完成 {len(done)}，"
          f"待跑 {len(todo)}", flush=True)
    if not todo:
        print("无待跑任务")
        return

    client = _qwen_client()
    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(rev_one, client, c, delta_table): c["case_id"] for c in todo}
        for fut in as_completed(futures):
            cid = futures[fut]
            try:
                rec = fut.result()
            except Exception as e:  # noqa: BLE001
                rec = {"case_id": cid, "fatal_error": str(e)[:200]}
            with lock:
                with open(outfile, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                n += 1
                el = time.time() - t0
                if n % 5 == 0 or n == len(todo):
                    print(f"[rev] {n}/{len(todo)} {el:.0f}s ({el/n:.1f}s/例)", flush=True)
    print(f"[rev] shard {shard} 完成 {n} 例 -> {outfile}", flush=True)


# ---------------------------------------------------------------------------
# 汇总
# ---------------------------------------------------------------------------
def _max_jump(curve: dict[int, float]) -> tuple[int, int] | None:
    """相邻档最大跳变位置（客观指标），返回 (k, k+1)。"""
    ks = sorted(curve)
    if len(ks) < 2:
        return None
    best = None
    best_jump = -1e9
    for i in range(len(ks) - 1):
        a, b = ks[i], ks[i + 1]
        jump = curve[b] - curve[a]
        if jump > best_jump:
            best_jump = jump
            best = (a, b)
    return best


def _criterion_break(cat: str) -> tuple[int, int] | None:
    return FORWARD_BREAKS.get(cat)


def analyze():
    out = {"config": {"seed": SEED, "n_reps": N_REPS, "diag_model": "qwen-max",
                      "judge_disease": "qwen-plus",
                      "order": "least-discriminative-first (reverse)"}}
    rows = []
    for fp in sorted(glob.glob(f"{OUTDIR}/rev_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    ok = [r for r in rows if "results" in r]
    err = [r for r in rows if "fatal_error" in r]
    out["n_total"] = len(rows)
    out["n_ok"] = len(ok)
    out["n_fatal_error"] = len(err)
    print(f"[analyze] 反向顺序：{len(ok)} 例，fatal_error {len(err)} 例")

    # overall dose curve
    curve: dict[int, list[float]] = defaultdict(list)
    for r in ok:
        for k, v in r["results"].items():
            curve[int(k)].append(v["p"])
    curve_mean = {k: sum(v) / len(v) for k, v in sorted(curve.items())}
    out["reverse_dose_curve_keep_k"] = curve_mean

    # per-disorder
    by_cat: dict[str, dict[int, list[float]]] = defaultdict(lambda: defaultdict(list))
    for r in ok:
        for k, v in r["results"].items():
            by_cat[r["category"]][int(k)].append(v["p"])
    per_cat: dict[str, dict[int, float]] = {}
    for cat in sorted(by_cat):
        m = {k: sum(v) / len(v) for k, v in sorted(by_cat[cat].items())}
        per_cat[cat] = m
        n = CRITERION_N.get(cat)
        fwd_curve = FORWARD_CURVE.get(cat, {})
        # 判据线 gap = acc(N) - acc(N-1)：破断是否「仍在判据线处」的客观指标。
        gap_rev = None
        gap_fwd = None
        if n is not None and (n - 1) in m and n in m:
            gap_rev = round(m[n] - m[n - 1], 4)
        if n is not None and (n - 1) in fwd_curve and n in fwd_curve:
            gap_fwd = round(fwd_curve[n] - fwd_curve[n - 1], 4)
        # 破断「保持」判据：反向顺序在判据线处仍存在明显正 gap（>=0.15）。
        held = (gap_rev is not None and gap_fwd is not None and gap_rev >= 0.15)
        out[f"break_{cat}"] = {
            "criterion_N": n,
            "criterion_break": _criterion_break(cat),
            "forward_curve": fwd_curve,
            "reverse_curve": m,
            "gap_at_criterion": {"forward": gap_fwd, "reverse": gap_rev},
            "break_held": held,
        }
    out["reverse_by_category"] = per_cat

    outfile = Path(OUTDIR) / "d111_reverse_deletion.json"
    with open(outfile, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print(f"\n=== 反向顺序 dose curve（保留 k 条 → 平均准确率）===")
    for k in sorted(curve_mean):
        print(f"  k={k}: {curve_mean[k]:.4f} (n={len(curve[k])})")
    print(f"\n=== 分类别曲线 + 判据线 gap（破断位置是否保持）===")
    for cat in sorted(per_cat):
        info = out[f"break_{cat}"]
        n = info["criterion_N"]
        gf, gr = info["gap_at_criterion"]["forward"], info["gap_at_criterion"]["reverse"]
        held = info["break_held"]
        print(f"  {cat} (判据线 N={n}, 破断 {info['criterion_break']}):")
        print(f"     现有顺序: {info['forward_curve']}")
        print(f"     反向顺序: {info['reverse_curve']}")
        print(f"     判据线 gap (acc(N)-acc(N-1)): 现有 {gf} | 反向 {gr} | "
              f"破断保持: {held}")
    print(f"\n汇总 -> {outfile}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--smoke", type=int, default=0)
    ap.add_argument("--analyze", action="store_true")
    args = ap.parse_args()
    if args.analyze:
        analyze()
    else:
        run(args.shard, args.n_shards, args.smoke)


if __name__ == "__main__":
    main()
