#!/usr/bin/env python3
"""D-31 E-5 汇总：Veracity/Backstop 扩样到 n=150 的端到端转移。

合并 D-20 formal（98 例）+ D-23 expand（54 例）的 B0/B1/B3/C1/C2/B3C2 落盘，
算三轴（说多少 B0vsB1 / 诱导披露 Veracity B3vsB1 / 检查兜底 Backstop C2vsC1）
在 n≈150 下的诊断准确率差 + 配对 McNemar。

红线 1 触发检查：若 Veracity（B3−B1）扩样后显著，脚本打印「REDLINE-1 触发」，
执行侧须停下回报主控，不得擅自改口径。
"""
from __future__ import annotations

import glob
import json
import math
from collections import defaultdict


def load(files) -> dict:
    s = {}
    for f in files:
        for line in open(f):
            d = json.loads(line)
            s[d["case_id"]] = d
    return s


def mcnemar_p(a: int, b: int) -> float:
    """配对 McNemar 精确双侧 p（a=A对B错, b=A错B对）。"""
    n = a + b
    if n == 0:
        return 1.0
    p_one = sum(math.comb(n, k) for k in range(a, n + 1)) * (0.5 ** n)
    return min(1.0, 2 * p_one)


def axis(label, A, B):
    """A vs B 配对：诊断准确率差 + discord + McNemar p。"""
    common = set(A) & set(B)
    n = len(common)
    if n == 0:
        return {"label": label, "n": 0}
    na = sum(1 for c in common if A[c]["correct"])
    nb = sum(1 for c in common if B[c]["correct"])
    a_disc = sum(1 for c in common if A[c]["correct"] and not B[c]["correct"])
    b_disc = sum(1 for c in common if not A[c]["correct"] and B[c]["correct"])
    p = mcnemar_p(a_disc, b_disc)
    return {
        "label": label, "n": n,
        "acc_A": na / n, "acc_B": nb / n,
        "delta": (na - nb) / n,
        "discord": [a_disc, b_disc], "p": p,
    }


def main():
    formal_dir = "outputs/d20_subtask_b"
    expand_dir = "outputs/d23_expand"

    baselines = ["B0", "B1", "B3", "C1", "C2", "B3C2"]
    data = {}
    for b in baselines:
        formal = load(glob.glob(f"{formal_dir}/dialogues_{b}_s*.jsonl"))
        expand = load(glob.glob(f"{expand_dir}/dialogues_{b}_s*.jsonl"))
        # 合并：expand 优先覆盖（实际无冲突，X-* vs B-*）
        merged = {**formal, **expand}
        data[b] = merged
        print(f"  {b}: formal={len(formal)}, expand={len(expand)}, merged={len(merged)}")

    print()
    axes = [
        ("说多少 Volume（B0 vs B1）", data["B0"], data["B1"]),
        ("诱导披露 Veracity（B3 vs B1）", data["B3"], data["B1"]),
        ("检查兜底 Backstop（C2 vs C1）", data["C2"], data["C1"]),
    ]

    print("=== 三轴 n≈150 端到端转移（合并 formal + expand）===")
    print(f"{'轴':<32} {'n':>4} {'acc_A':>7} {'acc_B':>7} {'Δ':>8} {'discord':>9} {'McNemar p':>10} {'显著?':>6}")
    for label, A, B in axes:
        r = axis(label, A, B)
        sig = "是" if r["p"] < 0.05 else "否"
        print(f"{label:<32} {r['n']:>4} {r['acc_A']:>7.4f} {r['acc_B']:>7.4f} "
              f"{r['delta']*100:>+7.2f}% {str(r['discord']):>9} {r['p']:>10.4f} {sig:>6}")

    # 红线 1 检查：Veracity 是否显著
    veracity = axis("Veracity", data["B3"], data["B1"])
    print()
    if veracity["p"] < 0.05:
        print("!!! REDLINE-1 触发：扩样后 Veracity（B3−B1）显著，必须停下回报主控，不得擅自改口径 !!!")
    else:
        print(f"Veracity（B3−B1）扩样后 p={veracity['p']:.4f}，不显著，未触发红线 1。")

    # 附：B3C2 作为参考（诱导披露+检查兜底组合）
    b3c2 = axis("B3C2 vs B1", data["B3C2"], data["B1"])
    print(f"参考 B3C2 vs B1: n={b3c2['n']}, Δ={b3c2['delta']*100:+.2f}pp, p={b3c2['p']:.4f}")


if __name__ == "__main__":
    main()
