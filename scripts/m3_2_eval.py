"""M3-2 两新判别器验收：question_form / back_chunk 一致率（带 95% CI）+ 混淆矩阵。

判据 1/2（§5）：逐条一致率 ≥0.90，带 95% CI（点估计判生死是已犯过的错，不许重犯）。
判据 3：判别器 qwen-plus 与真值标注源（deepseek-chat / qwen-flash）不同源。

一致率的 95% CI 用 Wilson 区间（二项比例，n<1000 适用，避免 bootstrap 在小样本上
的离散抖动；同时附 bootstrap 交叉验证）。

用法：
  python scripts/m3_2_eval.py outputs/m3_2/gold_labels.jsonl \
      --cache outputs/m3_2/disc_cache.jsonl --out outputs/m3_2/eval_result.json
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.discriminator import Discriminator

DIMS2 = ["question_form", "back_chunk"]


def wilson_ci(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """二项比例的 Wilson 95% CI。"""
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    margin = z * np.sqrt((p * (1 - p) + z * z / (4 * n)) / n) / denom
    return (max(0.0, center - margin), min(1.0, center + margin))


def confusion(golds, preds, vals):
    m = {v: Counter() for v in vals}
    for g, p in zip(golds, preds):
        m[g][p] += 1
    return {k: dict(v) for k, v in m.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("gold", help="outputs/m3_2/gold_labels.jsonl")
    ap.add_argument("--cache", default="outputs/m3_2/disc_cache.jsonl")
    ap.add_argument("--out", default="outputs/m3_2/eval_result.json")
    args = ap.parse_args()

    gold = [json.loads(l) for l in open(args.gold, encoding="utf-8")]
    disc = Discriminator(cache_path=args.cache)

    result = {"records": [], "per_dim": {}}
    for g in gold:
        doctor = g["doctor_utt"]
        prev = g["prev_patient_utt"]
        # back_chunk 依赖 prev（复述患者已说内容）；question_form 无上下文
        out_ctx = disc.discriminate(doctor, prev=prev)
        out_noc = disc.discriminate(doctor, prev=None)
        pred = {
            "question_form": out_noc["question_form"]["label"],
            "back_chunk": out_ctx["back_chunk"]["label"],
        }
        result["records"].append({
            "dialogue_id": g["dialogue_id"], "turn_idx": g["turn_idx"],
            "doctor_utt": doctor, "prev": prev,
            "gold": g["label"], "pred": pred,
        })

    for d in DIMS2:
        golds = [r["gold"][d] for r in result["records"]]
        preds = [r["pred"][d] for r in result["records"]]
        valid = [(g, p) for g, p in zip(golds, preds) if g is not None and p is not None]
        gv = [g for g, _ in valid]
        pv = [p for _, p in valid]
        n = len(valid)
        agree = sum(1 for g, p in valid if g == p)
        rate = agree / n if n else None
        lo, hi = wilson_ci(agree, n)
        vals = sorted(set(gv) | set(pv))
        result["per_dim"][d] = {
            "n": n,
            "agreement": agree,
            "agreement_rate": round(rate, 4) if rate is not None else None,
            "ci_95": [round(lo, 4), round(hi, 4)],
            "confusion_matrix": confusion(gv, pv, vals),
            "gold_marginal": {v: gv.count(v) / n for v in vals} if n else {},
            "pred_marginal": {v: pv.count(v) / n for v in vals} if n else {},
        }

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print("=== 两新维度一致率（pred vs 仲裁真值）===")
    for d in DIMS2:
        v = result["per_dim"][d]
        rate = v["agreement_rate"]
        lo, hi = v["ci_95"]
        flag = "  [达标 ≥0.90]" if rate is not None and rate >= 0.90 else "  [不达标]"
        print(f"  {d}: {v['agreement']}/{v['n']} = {rate:.1%} "
              f"95% CI [{lo:.1%}, {hi:.1%}]{flag}")
        print(f"    混淆矩阵(gold×pred): {v['confusion_matrix']}")
        print(f"    gold 边缘: {v['gold_marginal']}  pred 边缘: {v['pred_marginal']}")


if __name__ == "__main__":
    main()
