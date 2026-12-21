#!/usr/bin/env python3
"""D-97: fig1 证据来源小图修正（2×2 十字交叉 → 两根柱，删 0 空位）。

根因：可瞒/不可瞒 证据来源完全互斥（可瞒全 oral、不可瞒全 objective），
2×2 四格必有 2 个 0，分组柱状图硬凑 2×2 产生 0 空位/0 柱。图型选错，非执行侧错误。

本单改图型为两根柱：
  - 可瞒 Concealable：青绿 #30C0B4 柱，高 1.00，来源 = 对话证据 oral
  - 不可瞒 Non-concealable：蓝 #4874CB 柱，高 1.11，来源 = 客观证据 objective
删除所有 0 值柱、0.00 空位占位。
数据与配色不变（照 D-96 重算口径，从 json 逐例重算，不硬编码）。
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.gridspec import GridSpec
from matplotlib.patches import FancyBboxPatch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import d95_fig1_charts as d95
import d96_fig1_evidence_source as d96  # 复用 compute_source_stats

OUT_ANCHORS = os.path.join(ROOT, "docs", "fig1_anchors")
os.makedirs(OUT_ANCHORS, exist_ok=True)

# D-96 专用配色（沿用）
C_TEAL_DEEP = "#30C0B4"   # 对话证据 oral（青绿）
C_BLUE = "#4874CB"        # 客观证据 objective（蓝）
C_TEXT = "#333333"
C_BORDER = "#D9D9D9"
C_GRAY_DARK = "#8C8C8C"


def draw_evidence_source_two_bars(ax=None):
    """两根柱：可瞒=青绿(oral 1.00)、不可瞒=蓝(objective 1.11)，无 0 空位。"""
    st = d96.compute_source_stats()

    x_conc, x_nonc = 0.0, 1.6
    W = 0.9

    if ax is None:
        fig, ax = plt.subplots(figsize=(4.6, 3.6), dpi=100)
        fig.patch.set_facecolor("white")
        standalone = True
    else:
        standalone = False

    # 可瞒柱（青绿，oral）
    d95.rounded_bar(ax, x_conc, st["conc_oral"], W, C_TEAL_DEEP, C_TEAL_DEEP, lw=1.4, r=0.06)
    # 不可瞒柱（蓝，objective）
    d95.rounded_bar(ax, x_nonc, st["nonc_obj"], W, C_BLUE, C_BLUE, lw=1.4, r=0.06)

    # 柱顶数值
    ax.text(x_conc, st["conc_oral"] + 0.04, "1.00", ha="center", va="bottom",
            fontsize=11, color=C_TEXT, fontweight="bold")
    ax.text(x_nonc, st["nonc_obj"] + 0.04, "1.11", ha="center", va="bottom",
            fontsize=11, color=C_TEXT, fontweight="bold")

    # 来源标签（柱外顶部，颜色对应，避免柱内截断）
    ax.text(x_conc, st["conc_oral"] + 0.16, "oral", ha="center", va="bottom",
            fontsize=9, color=C_TEAL_DEEP, fontweight="bold")
    ax.text(x_nonc, st["nonc_obj"] + 0.16, "objective", ha="center", va="bottom",
            fontsize=9, color=C_BLUE, fontweight="bold")

    # x 轴：类标签
    ax.set_xticks([x_conc, x_nonc])
    ax.set_xticklabels(["Concealable", "Non-concealable"],
                       fontsize=11, color=C_TEXT)
    ax.set_ylim(0, 1.56)
    ax.set_ylabel("Mean key evidence per case", fontsize=10.5, color=C_TEXT)
    d95.style_flat(ax, yticks=(0, 1))

    # 一行极简图例（颜色 = 证据来源）
    handles = [
        Patch(facecolor=C_TEAL_DEEP, edgecolor="none", label="Oral (dialogue)"),
        Patch(facecolor=C_BLUE, edgecolor="none", label="Objective (findings)"),
    ]
    ax.legend(handles=handles, loc="lower center",
              bbox_to_anchor=(0.5, 1.02), ncol=2, frameon=False,
              fontsize=8.5, handlelength=1.1, handleheight=0.9,
              columnspacing=1.0, borderaxespad=0)

    # 图注：均值 per case
    ax.text(0.5, -0.24,
            f"Mean per case  ·  Concealable n={st['n_g1']}  ·  Non-concealable n={st['n_a']}",
            ha="center", va="top", fontsize=8, color=C_GRAY_DARK,
            transform=ax.transAxes)

    if standalone:
        fig.tight_layout()
        fig.savefig(os.path.join(OUT_ANCHORS, "anchor4_evidence_source.png"),
                    dpi=300, bbox_inches="tight", facecolor="white")
        fig.savefig(os.path.join(OUT_ANCHORS, "anchor4_evidence_source.pdf"),
                    bbox_inches="tight", facecolor="white")
        plt.close(fig)
        print("wrote anchor4_evidence_source.png / .pdf (two bars)")
    return ax


def draw_combined():
    """三图横排：①剂量梯度 → ④证据来源(两根柱) → ③ECT 单面板。"""
    fig = plt.figure(figsize=(14.5, 6.6), dpi=100)
    fig.patch.set_facecolor("white")
    gs = GridSpec(2, 3, figure=fig, height_ratios=[1.0, 2.1],
                  width_ratios=[1, 1, 1], hspace=0.42, wspace=0.30,
                  left=0.05, right=0.97, top=0.96, bottom=0.06)

    ax_struct = fig.add_subplot(gs[0, :])
    ax_struct.set_xlim(0, 1)
    ax_struct.set_ylim(0, 1)
    ax_struct.axis("off")
    box = FancyBboxPatch((0.01, 0.1), 0.98, 0.8,
                         boxstyle="round,pad=0,rounding_size=0.02",
                         mutation_scale=1,
                         facecolor="#F7F7F7", edgecolor=C_BORDER,
                         linewidth=1.5, linestyle=(0, (6, 4)))
    ax_struct.add_patch(box)
    ax_struct.text(0.5, 0.5,
                   "fig1 structure: wording → simulator → evidence → diagnosis\n(placeholder — hand-drawn panel)",
                   ha="center", va="center", fontsize=12, color=C_GRAY_DARK)

    ax1 = fig.add_subplot(gs[1, 0])
    ax4 = fig.add_subplot(gs[1, 1])
    ax3 = fig.add_subplot(gs[1, 2])
    d95.draw_dose_gradient(ax1)
    draw_evidence_source_two_bars(ax4)
    d95.draw_ect_single(ax3)

    fig.savefig(os.path.join(OUT_ANCHORS, "fig1_combined_preview.png"),
                dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote fig1_combined_preview.png (3-panel)")


if __name__ == "__main__":
    st = d96.compute_source_stats()
    print("重算结果:")
    print(f"  可瞒   Concealable (G1)     n={st['n_g1']}: oral={st['conc_oral']:.4f}")
    print(f"  不可瞒 Non-concealable (A) n={st['n_a']}: objective={st['nonc_obj']:.4f}")
    draw_evidence_source_two_bars()
    draw_combined()
