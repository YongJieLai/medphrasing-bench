#!/usr/bin/env python3
"""D-33 E-8 汇总：无铁证（no-fe）病例库三轴诊断差 + 配对 McNemar。

派单 §2.4 判据（写死）：
  主　：Veracity（B3−B1）诊断差，配对 McNemar p<0.05
  次　：Volume（B0−B1）仍显著
  阴性：Backstop（C2−C1）应不显著（无客观检查可兜；若显著=建模有问题，停下回报）

两种结果都能写（禁止预设/挑拣）：
  显著   = 口供有效，只是平时被铁证掩盖；
  不显著 = 口供对诊断价值确实有限。

用法：python scripts/d33_e8_summarize.py --dir outputs/nofe
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import os
from collections import defaultdict


def load(files) -> dict:
    s = {}
    for f in files:
        for line in open(f, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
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
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="outputs/nofe")
    args = ap.parse_args()

    baselines = ["B0", "B1", "B3", "C1", "C2"]
    data = {}
    for b in baselines:
        files = glob.glob(f"{args.dir}/dialogues_{b}_s*.jsonl")
        data[b] = load(files)
        print(f"  {b}: {len(data[b])} 例落盘")

    if len(data["B1"]) == 0:
        print("\n!!! 无落盘数据，请先跑 pipeline：")
        print("  python scripts/d14_rerun.py data/p2self_nofe_*.json --baseline B0/B1/B3/C1/C2 --out outputs/nofe --shard i --n-shards N")
        return

    axes = [
        ("说多少 Volume（B0 vs B1）", data["B0"], data["B1"]),
        ("诱导披露 Veracity（B3 vs B1）", data["B3"], data["B1"]),
        ("检查兜底 Backstop（C2 vs C1）", data["C2"], data["C1"]),
    ]

    print("\n=== E-8 无铁证三轴诊断差（配对 McNemar）===")
    print(f"{'轴':<30} {'n':>4} {'acc_A':>7} {'acc_B':>7} {'Δ':>8} {'discord':>9} {'p':>9} {'显著?':>5}")
    results = {}
    for label, A, B in axes:
        r = axis(label, A, B)
        results[label] = r
        sig = "是" if r["p"] < 0.05 else "否"
        print(f"{label:<30} {r['n']:>4} {r['acc_A']:>7.4f} {r['acc_B']:>7.4f} "
              f"{r['delta']*100:>+7.2f}% {str(r['discord']):>9} {r['p']:>9.4f} {sig:>5}")

    # 判据判定（派单 §2.4）
    vol = results["说多少 Volume（B0 vs B1）"]
    ver = results["诱导披露 Veracity（B3 vs B1）"]
    bck = results["检查兜底 Backstop（C2 vs C1）"]
    print("\n=== 判据（派单 §2.4）===")
    print(f"  主　Veracity（B3−B1）p<0.05：{ver['p']:.4f} → {'✅ 显著' if ver['p']<0.05 else '❌ 不显著'}")
    print(f"  次　Volume（B0−B1）仍显著：{vol['p']:.4f} → {'✅ 显著' if vol['p']<0.05 else '❌ 不显著'}")
    bck_sig = bck["p"] < 0.05
    print(f"  阴性 Backstop（C2−C1）应不显著：{bck['p']:.4f} → "
          f"{'⚠️ 显著（建模有问题，停下回报）' if bck_sig else '✅ 不显著（符合预期）'}")

    # 写 JSON（供主控重算）
    os.makedirs("outputs/d33_e8", exist_ok=True)
    out = "outputs/d33_e8/nofe_results.json"
    payload = {
        "note": "E-8 无铁证反事实消融。禁止预设结果；两结果都能写。",
        "axes": results,
        "verdict": {
            "veracity_significant": ver["p"] < 0.05,
            "volume_significant": vol["p"] < 0.05,
            "backstop_significant": bck_sig,
        },
    }
    with open(out, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n结果 JSON: {out}")


if __name__ == "__main__":
    main()
