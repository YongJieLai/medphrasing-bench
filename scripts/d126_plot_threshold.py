"""D-126 实验 A 曲线图：Δ(k) = acc_open(k) - acc_leading(k) 作为诊断阈值 k 的函数。

输出 SVG + PDF，字体对齐 fig_threshold.pdf 的 Times 风格（Nimbus Roman）。
数据来自 outputs/d126_threshold_isolation/threshold_isolation.json。
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

OUTDIR = Path("outputs/d126_threshold_isolation")
DATA = OUTDIR / "threshold_isolation.json"


def setup_font():
    for name in ["Nimbus Roman", "Liberation Serif"]:
        try:
            font_manager.findfont(name, fallback_to_default=False)
            plt.rcParams["font.family"] = "serif"
            plt.rcParams["font.serif"] = [name]
            return name
        except Exception:
            continue
    plt.rcParams["font.family"] = "serif"
    return "serif"


def main():
    font_name = setup_font()
    d = json.load(open(DATA, encoding="utf-8"))
    sampled = d["sampled"]
    faithful = d["faithful"]

    ks = sorted(sampled, key=int)
    k_int = [int(k) for k in ks]
    d_sampled = [sampled[k]["delta"] * 100 for k in ks]  # pp
    d_faithful = [faithful[k]["delta"] * 100 for k in ks]

    fig, ax = plt.subplots(figsize=(5.6, 3.4), dpi=200)
    ax.plot(k_int, d_sampled, "-o", color="#1f77b4", lw=1.8, ms=4.5,
            label="fixed disclosure (open 1.00 / leading 0.4426)")
    ax.plot(k_int, d_faithful, "-s", color="#d62728", lw=1.8, ms=4.5,
            label="D-49 observed disclosure")

    # 真实阈值 k=2
    ax.axvline(2, color="0.35", ls="--", lw=1.0)
    ax.annotate("true threshold\n($\\geq$2/11)", xy=(2, d_sampled[1]),
                xytext=(2.6, d_sampled[1] - 6), fontsize=8,
                arrowprops=dict(arrowstyle="-", color="0.35", lw=0.7))

    ax.set_xlabel("Diagnostic threshold $k$ ($\\geq k$ criteria met)")
    ax.set_ylabel("$\\Delta(k)$ = open $-$ leading (pp)")
    ax.set_xticks(range(1, 12))
    ax.set_xlim(0.6, 11.4)
    ax.set_ylim(-8, max(d_sampled) + 12)
    ax.axhline(0, color="0.6", lw=0.7)
    ax.grid(axis="y", ls=":", lw=0.6, alpha=0.5)
    ax.legend(frameon=False, fontsize=8, loc="center right")
    ax.set_title("Threshold as amplifier: $\\Delta(k)$ grows with $k$ up to the\n"
                 "criterion count, then vanishes ($k>4$)", fontsize=9)

    fig.tight_layout()
    for ext in ["svg", "pdf"]:
        fig.savefig(OUTDIR / f"d126_threshold_isolation.{ext}", bbox_inches="tight")
    plt.close(fig)

    print(f"曲线图已生成（字体 {font_name}）：")
    print(f"  {OUTDIR}/d126_threshold_isolation.svg")
    print(f"  {OUTDIR}/d126_threshold_isolation.pdf")
    print(f"\nΔ(k) 峰值位置：采样 k=4 ({d_sampled[3]:.2f}pp)，忠实 k=4 ({d_faithful[3]:.2f}pp)")
    print(f"真实阈值 k=2：采样 {d_sampled[1]:.2f}pp，忠实 {d_faithful[1]:.2f}pp")
    print(f"k=1：采样 {d_sampled[0]:.2f}pp，忠实 {d_faithful[0]:.2f}pp")


if __name__ == "__main__":
    main()
