#!/usr/bin/env python3
"""D-31 E-4 汇总：P_HIDE 扰动下 B0/B1 端到端诊断差 + 过程层披露率的稳健区间。

复用 d20_subtask_b（基线 P_HIDE=1.0）与 d31_e4_s05/s15（扰动 0.5/1.5）的 B0/B1 落盘，
计算各 scale 下：
  - B0/B1 诊断准确率 + 配对 McNemar
  - 关键事实披露率（D-14 口径）分解
输出稳健区间。
"""
from __future__ import annotations

import glob
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from d14_rerun import disclosure_by_topic_type  # noqa: E402


def load(files) -> dict:
    s = {}
    for f in files:
        for line in open(f):
            d = json.loads(line)
            s[d["case_id"]] = d
    return s


def mcnemar_p(a: int, b: int) -> float:
    """配对 McNemar 精确双侧 p（a=B0对B1错, b=B0错B1对）。"""
    n = a + b
    if n == 0:
        return 1.0
    p = 0.0
    for k in range(a, n + 1):
        p += math.comb(n, k) * (0.5 ** n)
    for k in range(0, a):
        p += math.comb(n, k) * (0.5 ** n)
    return min(1.0, p)


def summarize(case_map, B0, B1):
    common = sorted(set(B0) & set(B1))
    n = len(common)
    n0 = sum(1 for c in common if B0[c]["correct"])
    n1 = sum(1 for c in common if B1[c]["correct"])
    a = sum(1 for c in common if B0[c]["correct"] and not B1[c]["correct"])
    b = sum(1 for c in common if not B0[c]["correct"] and B1[c]["correct"])
    p = mcnemar_p(a, b)

    # 关键事实披露率（D-14 口径）
    kd0 = kd1 = kt = 0
    u0 = u1 = ut = 0
    c0 = c1 = ct = 0
    for c in common:
        case = case_map.get(c)
        if case is None:
            continue
        r0 = disclosure_by_topic_type(B0[c], case)
        r1 = disclosure_by_topic_type(B1[c], case)
        kd0 += r0["unconcealable"]["disclosed"] + r0["concealable"]["disclosed"]
        kd1 += r1["unconcealable"]["disclosed"] + r1["concealable"]["disclosed"]
        kt += r0["unconcealable"]["total"] + r0["concealable"]["total"]
        u0 += r0["unconcealable"]["disclosed"]; u1 += r1["unconcealable"]["disclosed"]
        ut += r0["unconcealable"]["total"]
        c0 += r0["concealable"]["disclosed"]; c1 += r1["concealable"]["disclosed"]
        ct += r0["concealable"]["total"]
    return {
        "n": n,
        "acc_B0": n0 / n, "acc_B1": n1 / n, "delta": (n0 - n1) / n,
        "discord": [a, b], "mcnemar_p": p,
        "key_disclose": (kd0 / kt, kd1 / kt, (kd0 - kd1) / kt),
        "unconceal": (u0 / ut, u1 / ut, (u0 - u1) / ut),
        "conceal": (c0 / ct, c1 / ct, (c0 - c1) / ct),
    }


def main():
    formal = json.load(open(ROOT / "data/p2self_formal140_20261203.json"))
    case_map = {c["case_id"]: c for c in formal}

    dirs = {
        "1.0（基线 d20）": "outputs/d20_subtask_b",
        "0.5（d31_e4_s05）": "outputs/d31_e4_s05",
        "1.5（d31_e4_s15）": "outputs/d31_e4_s15",
    }
    print("=== E-4 P_HIDE 扰动下 B0/B1 端到端稳健区间（formal B 类）===\n")
    print(f"{'scale':<18} {'n':>4} {'acc_B0':>7} {'acc_B1':>7} {'Δ':>7} {'discord':>9} {'McNemar p':>10} {'关键披露差':>9} {'不可瞒差':>8} {'可瞒差':>8}")
    rows = {}
    for label, d in dirs.items():
        B0 = load(glob.glob(f"{d}/dialogues_B0_s*.jsonl"))
        B1 = load(glob.glob(f"{d}/dialogues_B1_s*.jsonl"))
        if not B0 or not B1:
            print(f"{label:<18} 缺数据（B0={len(B0)}, B1={len(B1)}）")
            continue
        r = summarize(case_map, B0, B1)
        rows[label] = r
        kd = r["key_disclose"][2] * 100
        u = r["unconceal"][2] * 100
        c = r["conceal"][2] * 100
        print(f"{label:<18} {r['n']:>4} {r['acc_B0']:>7.4f} {r['acc_B1']:>7.4f} "
              f"{r['delta']*100:>+6.2f}% {str(r['discord']):>9} {r['mcnemar_p']:>10.4f} "
              f"{kd:>+8.2f}pp {u:>+7.2f}pp {c:>+7.2f}pp")

    print()
    print("=== 稳健区间 ===")
    deltas = [rows[k]["delta"] * 100 for k in rows]
    if deltas:
        print(f"端到端诊断差 Δ(B0-B1) 范围: {min(deltas):+.2f}pp ~ {max(deltas):+.2f}pp（基线 {rows.get('1.0（基线 d20）',{}).get('delta',0)*100:+.2f}pp）")
        # 方向稳健性
        dirs_ok = all(d > 0 for d in deltas)
        print(f"方向稳健（B0>B1 恒成立）: {'是' if dirs_ok else '否（出现反转!）'}")
    kd_deltas = [rows[k]["key_disclose"][2] * 100 for k in rows]
    c_deltas = [rows[k]["conceal"][2] * 100 for k in rows]
    if kd_deltas:
        print(f"关键事实披露差范围: {min(kd_deltas):+.2f}pp ~ {max(kd_deltas):+.2f}pp")
        print(f"可瞒披露差范围: {min(c_deltas):+.2f}pp ~ {max(c_deltas):+.2f}pp")


if __name__ == "__main__":
    main()
