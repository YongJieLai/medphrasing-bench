#!/usr/bin/env python3
"""D-132 任务 2 收尾：计算 matched probe（4 判官 × 2 变体 × 2 臂）结果并写入 summary.json。

口径（与派单一致）：
- 每判官、每臂，blind 与 q_visible 逐例配对（同 case_id）。
- acc(blind) / acc(q_visible)，Δ = acc(q_visible) − acc(blind)。
- b = #(blind 对 & q_visible 错)，c = #(blind 错 & q_visible 对)。
  → Δ = (c − b) / N。
- McNemar 精确双侧 p（b,c）。
"""
from __future__ import annotations

import json
import glob
import sys
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.d130_secondary_unification import OUTDIR, MATCHED_JUDGES

JUDGE_DIR = Path(OUTDIR) / "representation/matched/judge"
SUMMARY_PATH = Path(OUTDIR) / "representation/summary.json"


def mcnemar_p(b: int, c: int) -> float:
    if b == c:
        return 1.0
    n = b + c
    m = min(b, c)
    # 精确双侧：2 * P(X <= m) under Binomial(n, 0.5)
    return 2 * sum(comb(n, i) for i in range(m + 1)) / (2 ** n)


def load_judge() -> dict:
    """返回 {(case_id, arm, model, variant): majority_correct}，剔除 fatal_error。"""
    out: dict = {}
    for fp in sorted(JUDGE_DIR.glob("judge_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if "fatal_error" in r or "model" not in r:
                continue
            out[(r["case_id"], r["arm"], r["model"], r["variant"])] = bool(
                r.get("majority_correct"))
    return out


def main() -> None:
    data = load_judge()
    arms = ["open", "leading"]
    variants = ["blind", "q_visible"]

    matched: dict = {}
    print(f"{'判官':<14}{'臂':<9}{'acc(blind)':>11}{'acc(qvis)':>11}"
          f"{'Δ(qvis-blind)':>14}{'b:c':>8}  {'p':>10}  {'N':>4}")
    print("-" * 88)
    for model in MATCHED_JUDGES:
        for arm in arms:
            blind = {cid: data[(cid, arm, model, "blind")]
                     for cid in {k[0] for k in data if k[1] == arm}
                     if (cid, arm, model, "blind") in data}
            qvis = {cid: data[(cid, arm, model, "q_visible")]
                    for cid in blind
                    if (cid, arm, model, "q_visible") in data}
            common = set(blind) & set(qvis)
            N = len(common)
            acc_b = sum(blind[c] for c in common) / N if N else 0.0
            acc_q = sum(qvis[c] for c in common) / N if N else 0.0
            b = sum(1 for c in common if blind[c] and not qvis[c])
            cc = sum(1 for c in common if not blind[c] and qvis[c])
            delta = (cc - b) / N if N else 0.0
            p = mcnemar_p(b, cc)
            matched[f"{model}__{arm}"] = {
                "acc_blind": round(acc_b, 6),
                "acc_q_visible": round(acc_q, 6),
                "delta": round(delta, 6),
                "b": b,
                "c": cc,
                "p": p,
                "n": N,
            }
            print(f"{model:<14}{arm:<9}{acc_b:>11.4f}{acc_q:>11.4f}"
                  f"{delta:>+14.4f}{f'{b}:{cc}':>8}  {p:>10.2e}  {N:>4}")

    # 读现有 summary.json（保留 nonblind 子项）
    summary = {}
    if SUMMARY_PATH.exists():
        summary = json.load(open(SUMMARY_PATH, encoding="utf-8"))
    summary["matched"] = matched
    SUMMARY_PATH.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n已写入 {SUMMARY_PATH}（matched 子项 {len(matched)} 组）")


if __name__ == "__main__":
    main()
