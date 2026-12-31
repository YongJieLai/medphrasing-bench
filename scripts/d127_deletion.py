"""D-127 任务 B：图 4b / 表 9 直接删除实验重判（3 判官 × 2 删除顺序 × majority 口径）。

统一口径（派单 §二）：
  - 每个判官、每例、每变体均执行三次诊断文本 majority + qwen-plus 判等。
  - 判等层固定 qwen-plus、temperature=0。
  - 诊断层三判官：qwen-max / qwen-plus / deepseek-chat，temperature=0.7。
  - 每例唯一 majority_correct；不许复用旧 p_correct 均值。

范围：
  - 150 例 = sample_cases(load_deep())，QUOTAS(substance 60/eating 33/behavioral 57)。
  - most_first（D-53 R1 顺序，Δ 降序先删）+ least_first（D-111 顺序，Δ 升序先删）。
  - 证据变体确定性重建（同一 case_id、criterion_map、删除顺序），不重新生成对话。

用法：
  python scripts/d127_deletion.py --judge qwen-max --order most_first --shard 0 --n-shards 8
  python scripts/d127_deletion.py --judge qwen-plus --order least_first --shard 0 --n-shards 8
  python scripts/d127_deletion.py --analyze

硬判据（派单 §四）：
  - 每个 k 的分母明确；150 例完整时 accuracy 只能落在 k/150 上。
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv

from src.m3_2_harness import _qwen_client, _deepseek_client
from scripts.d47_anchor_synthesis import DIAG_SYS, JUDGE_DISEASE_SYS
from scripts.d51_leverage_mechanism import (
    sample_cases, sens_fact_ids, render_evidence_drop, load_deep,
)
from scripts.d53_evidence_chain import load_d51_delta_table

load_dotenv()

SEED = 42
N_REPS = 3
TEMP = 0.7
RETRIES = 4
BASE_DELAY = 2.0
WORKERS = 6
OUTDIR = "outputs/d127_deletion"

JUDGES = {
    "qwen-max": {"provider": "qwen", "model": "qwen-max"},
    "qwen-plus": {"provider": "qwen", "model": "qwen-plus"},
    "deepseek-chat": {"provider": "deepseek", "model": "deepseek-chat"},
}
ORDERS = ["most_first", "least_first"]


def client_for(provider: str):
    if provider == "qwen":
        return _qwen_client()
    if provider == "deepseek":
        return _deepseek_client()
    raise ValueError(f"未知 provider: {provider}")


def _with_retry(fn, *args, **kwargs):
    last = None
    for attempt in range(RETRIES):
        try:
            return fn(*args, **kwargs)
        except Exception as e:  # noqa: BLE001
            last = e
            if attempt < RETRIES - 1:
                time.sleep(BASE_DELAY * (2 ** attempt))
    raise last


def call_diag_model(client, text: str, model: str) -> str:
    def _once():
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "system", "content": DIAG_SYS},
                      {"role": "user", "content": text}],
            temperature=TEMP, max_tokens=120)
        return (resp.choices[0].message.content or "").strip()
    try:
        return _with_retry(_once)
    except Exception as e:  # noqa: BLE001
        return f"__ERR__:{str(e)[:60]}"


def call_judge(client, pred: str, gold: str) -> bool:
    if not (pred or "").strip() or pred.startswith("__ERR__"):
        return False

    def _once():
        resp = client.chat.completions.create(
            model="qwen-plus",
            messages=[{"role": "system", "content": JUDGE_DISEASE_SYS},
                      {"role": "user", "content":
                          f"Diagnosis A (model output): {pred}\n"
                          f"Diagnosis B (gold standard): {gold}\n"
                          f"Are A and B the same condition?"}],
            temperature=0.0, max_tokens=10)
        out = (resp.choices[0].message.content or "").strip().upper()
        return out.startswith("YES")
    try:
        return _with_retry(_once)
    except Exception:  # noqa: BLE001
        return False


def sorted_sids(case: dict, order: str, delta_table: dict[str, dict[str, float]]) -> list[str]:
    """删除优先级顺序（先删的排前面）。"""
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
        majority = Counter(norm).most_common(1)[0][0] if norm else ""
        majority_correct = call_judge(judge_client, majority, gold)
        results[str(k)] = {
            "reps": reps,
            "majority": majority,
            "majority_correct": majority_correct,
            "drop_ids": sorted(drop_ids),
        }
    return {
        "case_id": cid,
        "category": case["category"],
        "order": order,
        "judge": model,
        "n_sens": n_sens,
        "results": results,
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


def run(judge: str, order: str, shard: int, n_shards: int, smoke: int):
    assert judge in JUDGES and order in ORDERS
    model = JUDGES[judge]["model"]
    provider = JUDGES[judge]["provider"]

    cases = sample_cases(load_deep())
    cases = cases[shard::n_shards]
    if smoke:
        cases = cases[:smoke]
    delta_table = load_d51_delta_table()

    outdir = Path(OUTDIR) / judge / order
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / f"per_case_s{shard}.jsonl"
    done = load_done(resfile)
    todo = [c for c in cases if c["case_id"] not in done]

    print(f"[d127-B/{judge}/{order}] shard {shard}/{n_shards}: 分片 {len(cases)} 例, "
          f"已完成 {len(done)}, 待跑 {len(todo)}", flush=True)
    if not todo:
        print("无待跑任务")
        return

    diag_client = client_for(provider)
    judge_client = _qwen_client()  # 判等固定 qwen-plus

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
                    print(f"[d127-B/{judge}/{order}] {n}/{len(todo)} {el:.0f}s "
                          f"({el/n:.1f}s/例)", flush=True)
    print(f"[d127-B/{judge}/{order}] shard {shard} 完成 {n} 例 -> {resfile}", flush=True)


# ---------------------------------------------------------------------------
# 汇总
# ---------------------------------------------------------------------------
def load_judge_order(judge: str, order: str) -> dict[str, dict]:
    rows = {}
    for fp in sorted(Path(OUTDIR).glob(f"{judge}/{order}/per_case_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            if "results" in r:
                rows[r["case_id"]] = r
    return rows


def mcnemar(a: dict[str, bool], b: dict[str, bool]) -> dict:
    b_cnt = c_cnt = 0
    for cid, x in a.items():
        y = b.get(cid)
        if y is None:
            continue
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
    out = {"config": {"seed": SEED, "n_reps": N_REPS,
                      "judges": JUDGES, "orders": ORDERS,
                      "judge_layer": "qwen-plus"}}

    # ---- 图 4b：三个判官在 k=0..4 的 majority accuracy ----
    fig4b = {}
    for judge in JUDGES:
        for order in ORDERS:
            rows = load_judge_order(judge, order)
            n = len(rows)
            curve: dict[int, list[bool]] = defaultdict(list)
            for r in rows.values():
                for k, v in r["results"].items():
                    curve[int(k)].append(v["majority_correct"])
            curve_mean = {k: sum(v) / len(v) for k, v in sorted(curve.items())}
            fig4b[f"{judge}_{order}"] = {
                "n": n, "curve_keep_k": {str(k): round(v, 6) for k, v in curve_mean.items()},
            }
            out[f"fig4b_{judge}_{order}"] = fig4b[f"{judge}_{order}"]

    # ---- 表 9：most/least 的 criterion gap（逐 category + overall）----
    # 判据线 N：substance ≥2、eating 合取(3 全要)、behavioral ≥3
    CRITERION_N = {"substance_use_disorder": 2, "eating_disorder": 3,
                   "behavioral_addiction": 3}
    table9 = {}
    for judge in JUDGES:
        most = load_judge_order(judge, "most_first")
        least = load_judge_order(judge, "least_first")
        for label, rows in [("most_first", most), ("least_first", least)]:
            for cat, N in CRITERION_N.items():
                cat_rows = {cid: r for cid, r in rows.items()
                            if r.get("category") == cat}
                if not cat_rows:
                    continue
                acc_N = acc_Nm1 = None
                n_N = n_Nm1 = 0
                for r in cat_rows.values():
                    res = r["results"]
                    if str(N) in res:
                        acc_N = (acc_N or 0) + res[str(N)]["majority_correct"]
                        n_N += 1
                    if str(N - 1) in res:
                        acc_Nm1 = (acc_Nm1 or 0) + res[str(N - 1)]["majority_correct"]
                        n_Nm1 += 1
                aN = acc_N / n_N if n_N else 0.0
                aNm1 = acc_Nm1 / n_Nm1 if n_Nm1 else 0.0
                gap = aN - aNm1
                table9[f"{judge}_{label}_{cat}"] = {
                    "n": len(cat_rows), "criterion_N": N,
                    "acc_N": round(aN, 6), "acc_Nm1": round(aNm1, 6),
                    "gap": round(gap, 6),
                    "n_N": n_N, "n_Nm1": n_Nm1,
                }
    out["table9_criterion_gap"] = table9

    # ---- overall curve（所有 category 合并）----
    overall = {}
    for judge in JUDGES:
        for order in ORDERS:
            rows = load_judge_order(judge, order)
            curve: dict[int, list[bool]] = defaultdict(list)
            for r in rows.values():
                for k, v in r["results"].items():
                    curve[int(k)].append(v["majority_correct"])
            curve_mean = {k: sum(v) / len(v) for k, v in sorted(curve.items())}
            overall[f"{judge}_{order}"] = {str(k): round(v, 6) for k, v in curve_mean.items()}
    out["overall_curve_keep_k"] = overall

    out_path = Path(OUTDIR) / "deletion_summary.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)

    print("=" * 72)
    print("D-127 任务 B：删除实验 3 判官重判（majority 二值口径）")
    print("=" * 72)
    for judge in JUDGES:
        for order in ORDERS:
            key = f"{judge}_{order}"
            info = fig4b[key]
            print(f"\n【{judge} / {order}】 n={info['n']}")
            print(f"  curve(保留 k 条): {info['curve_keep_k']}")
    print("\n【表 9 criterion gap（acc(N)-acc(N-1)）】")
    for key, v in sorted(table9.items()):
        print(f"  {key}: n={v['n']} N={v['criterion_N']} "
              f"acc({v['criterion_N']})={v['acc_N']:.4f} "
              f"acc({v['criterion_N']-1})={v['acc_Nm1']:.4f} gap={v['gap']:+.4f}")
    print(f"\n汇总 JSON -> {out_path}")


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
        assert args.judge and args.order, "--judge 与 --order 必填（或 --analyze）"
        run(args.judge, args.order, args.shard, args.n_shards, args.smoke)
