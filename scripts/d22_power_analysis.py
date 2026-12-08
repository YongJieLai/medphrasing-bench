#!/usr/bin/env python3
"""D-20261204-22 动作 1：功效分析（纯计算，读 D-20 discord 对）。

回应审稿 W1（致命）：「诊断准确率太粗 vs 样本量太小」在数据上无法区分。
本脚本用精确 McNemar + bootstrap 功效曲线，把「效应真实但功效不足」与「无效应」
区分开：

  - 给定 D-20 落盘的 discord 对（说多少 B0vsB1=12:4 / 诱导披露 B3vsB1=9:5 /
    检查兜底 C2vsC1=4:2），算双侧精确 McNemar p；
  - 在备择假设「discord 比例 = 观测值」下，算当前 n=98 对三个效应的精确功效；
  - 反推坐实「说多少传导 p<0.05」所需的最小 discord 对 / 最小 B 类病例数；
  - bootstrap 功效曲线（样本量 → 功效）。

写死判据 P1：n=98 对「说多少 9.2pp」的功效 < 80%（坐实 W1 的「功效不足」半边）。

不重跑对话、不碰任何机制，纯离线。
"""
from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass

import numpy as np


# D-20 落盘的三组 discord 对（本脚本实测自 outputs/d20_subtask_b，见 run 输出）。
# 说多少：B0 vs B1；诱导披露：B3 vs B1；检查兜底：C2 vs C1。
EFFECTS = {
    "openness_说多少_B0vsB1":  {"disc_a": 12, "disc_b": 4,  "n_common": 96, "delta_pp": 9.2},
    "veracity_诱导披露_B3vsB1": {"disc_a": 9,  "disc_b": 5,  "n_common": 97, "delta_pp": 5.1},
    "backstop_检查兜底_C2vsC1": {"disc_a": 4,  "disc_b": 2,  "n_common": 98, "delta_pp": 2.0},
}


@dataclass
class PowerResult:
    disc_a: int
    disc_b: int
    n_disc: int
    p_obs: float          # 双侧精确 McNemar p
    ratio: float          # 观测 discord 比例 = a/(a+b)
    power_n98: float      # 当前 discord 对下（按 n_common 外推）的功效
    min_disc: int         # 达到 80% 功效的最小 discord 对
    min_n_cases: int      # 达到 80% 功效的最小 B 类病例数（按当前 discord 密度外推）


def exact_mcnemar_p(a: int, b: int) -> float:
    """双侧精确 McNemar（二项检验，零假设 discord 比例 = 0.5）。

    与 scripts/d14_rerun.py 的 _mcnemar_paired 口径一致：对每个 k∈[0,n]，
    P=0.5 下的概率，累加 |k - n/2| >= |a - n/2| 的项。
    """
    n = a + b
    if n == 0:
        return 1.0
    p = 0.0
    half = n / 2.0
    dev = abs(a - half)
    for k in range(n + 1):
        prob = math.comb(n, k) * (0.5 ** n)
        if abs(k - half) >= dev - 1e-12:
            p += prob
    return p


def rejection_region(n: int, alpha: float = 0.05) -> set[int]:
    """给定总 discord 对 n，返回双侧精确 McNemar 拒绝域（p < alpha 的 k 值集合）。

    拒绝域按「a-only discord 数 k」记；对称性保证 k 与 n-k 同属/同不属于拒绝域。
    """
    rej = set()
    for k in range(n + 1):
        if exact_mcnemar_p(k, n - k) < alpha:
            rej.add(k)
    return rej


def power_exact(p_alt: float, n: int, alpha: float = 0.05) -> float:
    """精确功效：备择假设 discord 比例 = p_alt，总 discord 对 = n。

    power = Σ_{k ∈ 拒绝域} C(n,k) p_alt^k (1-p_alt)^(n-k)。
    """
    if n <= 0 or p_alt <= 0.0 or p_alt >= 1.0:
        return float("nan")
    rej = rejection_region(n, alpha)
    power = 0.0
    for k in rej:
        power += math.comb(n, k) * (p_alt ** k) * ((1.0 - p_alt) ** (n - k))
    return power


def min_discord_for_power(p_alt: float, target: float = 0.80, alpha: float = 0.05,
                          n_max: int = 200) -> int | None:
    """达到 target 功效所需的最小 discord 对（网格搜索 n=2..n_max，偶数）。"""
    for n in range(2, n_max + 1, 2):
        if power_exact(p_alt, n, alpha) >= target:
            return n
    return None


def min_significant_discord(p_alt: float, alpha: float = 0.05,
                            n_max: int = 200) -> int | None:
    """最小显著 discord 对（口径 1：单次 p<alpha）。

    严格保持备择 discord 比例 p_alt，取 k=round(p_alt*n)，找最小偶数 n 使
    exact_mcnemar_p(k, n-k) < alpha。用于反推「这次扩样恰好显著」的样本量。
    """
    for n in range(2, n_max + 1, 2):
        k = round(p_alt * n)
        if k <= 0 or k >= n:
            continue
        if exact_mcnemar_p(k, n - k) < alpha:
            return n
    return None


def bootstrap_power(p_alt: float, n: int, n_boot: int = 20000, rng=None,
                    alpha: float = 0.05) -> float:
    """bootstrap 功效：模拟 n 个 discord 对，比例 p_alt，估计精确 McNemar 拒绝率。"""
    if rng is None:
        rng = np.random.default_rng(42)
    if n <= 0 or p_alt <= 0.0 or p_alt >= 1.0:
        return float("nan")
    rej = rejection_region(n, alpha)
    count = 0
    for _ in range(n_boot):
        k = int(rng.binomial(n, p_alt))
        if k in rej:
            count += 1
    return count / n_boot


def power_curve(p_alt: float, n_points: int = 20, n_max: int = 200,
                alpha: float = 0.05) -> list[dict]:
    """样本量 → 功效曲线（偶数 discord 对数）。"""
    ns = np.linspace(2, n_max, n_points, dtype=int)
    ns = [int(n) if int(n) % 2 == 0 else int(n) + 1 for n in ns]
    return [{"n_disc": int(n), "power": power_exact(p_alt, n, alpha)} for n in ns]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="outputs/d22_power_analysis/power_report.json")
    ap.add_argument("--n-boot", type=int, default=20000)
    args = ap.parse_args()

    import os
    os.makedirs("outputs/d22_power_analysis", exist_ok=True)

    report = {"effects": {}, "P1": {}}
    print("=" * 80)
    print("D-22 动作 1：功效分析（精确 McNemar + bootstrap）")
    print("=" * 80)

    for name, e in EFFECTS.items():
        a, b = e["disc_a"], e["disc_b"]
        n_disc = a + b
        ratio = a / n_disc if n_disc else float("nan")
        p_obs = exact_mcnemar_p(a, b)

        # 当前 discord 密度（对/例）用于外推样本量
        density = n_disc / e["n_common"] if e["n_common"] else 0.0
        power_n98 = power_exact(ratio, n_disc)
        min_disc = min_discord_for_power(ratio, target=0.80)
        min_n_cases = math.ceil(min_disc / density) if (min_disc and density) else None
        min_sig = min_significant_discord(ratio)
        min_sig_cases = math.ceil(min_sig / density) if (min_sig and density) else None

        # bootstrap 交叉验证
        rng = np.random.default_rng(42)
        boot = bootstrap_power(ratio, n_disc, n_boot=args.n_boot, rng=rng)

        # 功效曲线
        curve = power_curve(ratio)

        res = PowerResult(a, b, n_disc, p_obs, ratio, power_n98,
                          min_disc, min_n_cases)

        report["effects"][name] = {
            "disc_a": a, "disc_b": b, "n_disc": n_disc,
            "delta_pp": e["delta_pp"], "n_common": e["n_common"],
            "observed_ratio": ratio,
            "mcnemar_p": p_obs,
            "power_at_current_discord": power_n98,
            "bootstrap_power": boot,
            "min_discord_for_80pct": min_disc,
            "min_B_cases_for_80pct": min_n_cases,
            "min_discord_for_significance": min_sig,
            "min_B_cases_for_significance": min_sig_cases,
            "power_curve": curve,
        }

        print(f"\n【{name}】 delta={e['delta_pp']}pp, discord {a}:{b} (n={n_disc})")
        print(f"  精确 McNemar p = {p_obs:.4f}")
        print(f"  观测 discord 比例 = {ratio:.3f}")
        print(f"  当前 discord 对下的功效 = {power_n98:.3f} (bootstrap {boot:.3f})")
        print(f"  最小显著 discord 对 = {min_sig}（单次 p<0.05，≈ {min_sig_cases} 例）")
        print(f"  达 80% 功效需最小 discord 对 = {min_disc}（≈ {min_n_cases} 例）")

    # P1 判据：n=98 对说多少 9.2pp 功效 < 80%
    openness = report["effects"]["openness_说多少_B0vsB1"]
    p1_ok = openness["power_at_current_discord"] < 0.80
    report["P1"] = {
        "power_at_n98_openness": openness["power_at_current_discord"],
        "power_lt_80pct": bool(p1_ok),
        "conclusion": ("成立：n=98 对 9.2pp 的功效 <80%，坐实审稿 W1 的「功效不足」半边"
                       if p1_ok else "不成立"),
    }
    print(f"\n【P1 判据】n=98 对说多少 9.2pp 功效 = {openness['power_at_current_discord']:.3f} "
          f"< 80% → {report['P1']['conclusion']}")

    with open(args.out, "w") as f:
        json.dump(report, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n报告 -> {args.out}")


if __name__ == "__main__":
    main()
