#!/usr/bin/env python3
"""D-96: fig1 证据来源对比小图（可瞒 vs 不可瞒：对话证据 vs 客观证据）。

机制说明图（fig1 第 3 锚点），非结果图——不标 p 值、不标误差棒。
数据源（论文当前引用，逐例重算 gold_components 的 source 字段）：
  - 可瞒 Concealable：data/p2self_d48_deep.json（G1 behavior-defined 主池，398 例）
  - 不可瞒 Non-concealable：data/p2self_formal140_20261203.json 中 key_source == "A" 的 35 例
口径：source == "oral" 记为对话证据，source == "objective" 记为客观证据。
禁用 data/p2self_main_routea_20261209.json（非论文当前引用）。

验证锚点：
  - G1(398) 全 oral，objective 计数 = 0
  - class A(35) 全 objective，oral 计数 = 0
"""
import os
import sys
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Patch
from matplotlib.gridspec import GridSpec

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import d95_fig1_charts as d95  # 复用配色与扁平风格函数

OUT_ANCHORS = os.path.join(ROOT, "docs", "fig1_anchors")
os.makedirs(OUT_ANCHORS, exist_ok=True)

# ---------- D-96 专用配色（沿用 D-95 WPS accent，只引入青绿+蓝，不引入新色）----------
C_TEAL_DEEP = "#30C0B4"   # 对话证据 oral（青绿）
C_BLUE = "#4874CB"        # 客观证据 objective（蓝）
C_TEXT = "#333333"        # 文字深灰
C_BORDER = "#D9D9D9"      # 边框浅灰
C_GRAY_DARK = "#8C8C8C"   # 0 值灰色小字


def compute_source_stats():
    """从两个 json 逐例重算 gold_components source 统计，返回四组均值。"""
    g1 = json.load(open(os.path.join(ROOT, "data", "p2self_d48_deep.json")))
    formal = json.load(open(os.path.join(ROOT, "data", "p2self_formal140_20261203.json")))

    def count(cases, src):
        return sum(1 for c in cases for comp in c["gold_components"]
                   if comp.get("source") == src)

    # 可瞒：G1 主池（398）
    n_g1 = len(g1)
    oral_g1 = count(g1, "oral")
    obj_g1 = count(g1, "objective")

    # 不可瞒：class A（key_source == "A"）
    classA = [c for c in formal if c.get("key_source") == "A"]
    n_a = len(classA)
    oral_a = count(classA, "oral")
    obj_a = count(classA, "objective")

    # 验证锚点
    assert n_g1 == 398, f"G1 例数 {n_g1} != 398"
    assert n_a == 35, f"class A 例数 {n_a} != 35"
    assert oral_g1 == 398 and obj_g1 == 0, \
        f"G1 source 分布异常: oral={oral_g1}, objective={obj_g1}"
    assert oral_a == 0 and obj_a == 39, \
        f"class A source 分布异常: oral={oral_a}, objective={obj_a}"

    return {
        "n_g1": n_g1, "n_a": n_a,
        "conc_oral": oral_g1 / n_g1,   # 1.00
        "conc_obj": obj_g1 / n_g1,     # 0.00
        "nonc_oral": oral_a / n_a,     # 0.00
        "nonc_obj": obj_a / n_a,       # 1.114... -> 1.11
    }


def draw_evidence_source(ax=None):
    """2 组 × 2 柱十字交叉分组柱状图（可瞒=青绿高 / 不可瞒=蓝高）。"""
    st = compute_source_stats()

    # 四位数值（两位小数展示）
    vals = {
        "conc_oral": st["conc_oral"],
        "conc_obj": st["conc_obj"],
        "nonc_oral": st["nonc_oral"],
        "nonc_obj": st["nonc_obj"],
    }
    labels = {
        "conc_oral": "1.00",
        "conc_obj": "0.00",
        "nonc_oral": "0.00",
        "nonc_obj": "1.11",
    }

    # 柱位：组内 oral / objective 相邻，两组间留空
    x_conc_oral, x_conc_obj = 0.0, 1.0
    x_nonc_oral, x_nonc_obj = 2.7, 3.7

    if ax is None:
        fig, ax = plt.subplots(figsize=(4.6, 3.6), dpi=100)
        fig.patch.set_facecolor("white")
        standalone = True
    else:
        standalone = False

    W = 0.8

    # 画柱：非 0 画实心圆角柱，0 值留空只标灰色小字
    bars = [
        (x_conc_oral, vals["conc_oral"], C_TEAL_DEEP, labels["conc_oral"], True),
        (x_conc_obj, vals["conc_obj"], C_BLUE, labels["conc_obj"], False),
        (x_nonc_oral, vals["nonc_oral"], C_TEAL_DEEP, labels["nonc_oral"], False),
        (x_nonc_obj, vals["nonc_obj"], C_BLUE, labels["nonc_obj"], True),
    ]
    for x, v, color, lab, is_nonzero in bars:
        if is_nonzero:
            d95.rounded_bar(ax, x, v, W, color, color, lw=1.4, r=0.06)
            ax.text(x, v + 0.04, lab, ha="center", va="bottom",
                    fontsize=11, color=C_TEXT, fontweight="bold")
        else:
            # 空位：柱位留空，柱根部（x 轴上方）标灰色 0.00
            ax.text(x, 0.03, lab, ha="center", va="bottom",
                    fontsize=9, color=C_GRAY_DARK)

    # x 轴：柱标签（证据来源）+ 组标签（疾病类别）
    ax.set_xticks([x_conc_oral, x_conc_obj, x_nonc_oral, x_nonc_obj])
    ax.set_xticklabels(["Oral", "Objective", "Oral", "Objective"],
                       fontsize=10, color=C_TEXT)

    ax.set_ylim(0, 1.42)
    ax.set_ylabel("Mean key evidence per case", fontsize=10.5, color=C_TEXT)
    d95.style_flat(ax, yticks=(0, 1))

    # 组标签（第二层，中性深灰，不引入新色）
    ax.text((x_conc_oral + x_conc_obj) / 2, -0.22, "Concealable",
            ha="center", va="top", fontsize=11, color=C_TEXT, fontweight="bold")
    ax.text((x_nonc_oral + x_nonc_obj) / 2, -0.22, "Non-concealable",
            ha="center", va="top", fontsize=11, color=C_TEXT, fontweight="bold")

    # 一行极简图例（颜色 = 证据来源），放顶部横排，避开柱顶数值
    handles = [
        Patch(facecolor=C_TEAL_DEEP, edgecolor="none", label="Oral (dialogue)"),
        Patch(facecolor=C_BLUE, edgecolor="none", label="Objective (findings)"),
    ]
    ax.legend(handles=handles, loc="lower center",
              bbox_to_anchor=(0.5, 1.02), ncol=2, frameon=False,
              fontsize=8.5, handlelength=1.1, handleheight=0.9,
              columnspacing=1.0, borderaxespad=0)

    # 图注：均值 per case，n=398 / n=35（放最底，避开组标签）
    ax.text(0.5, -0.32,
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
        print("wrote anchor4_evidence_source.png / .pdf")
    return ax


def draw_combined():
    """三图横排：①剂量梯度 → ④证据来源 → ③ECT 单面板 + 结构图占位框。"""
    fig = plt.figure(figsize=(14.5, 6.6), dpi=100)
    fig.patch.set_facecolor("white")
    gs = GridSpec(2, 3, figure=fig, height_ratios=[1.0, 2.1],
                  width_ratios=[1, 1, 1], hspace=0.42, wspace=0.30,
                  left=0.05, right=0.97, top=0.96, bottom=0.06)

    # 结构图占位框（整宽）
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

    # 三小图横排
    ax1 = fig.add_subplot(gs[1, 0])
    ax4 = fig.add_subplot(gs[1, 1])
    ax3 = fig.add_subplot(gs[1, 2])
    d95.draw_dose_gradient(ax1)
    draw_evidence_source(ax4)
    d95.draw_ect_single(ax3)

    fig.savefig(os.path.join(OUT_ANCHORS, "fig1_combined_preview.png"),
                dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote fig1_combined_preview.png (3-panel)")


if __name__ == "__main__":
    st = compute_source_stats()
    print("重算结果:")
    print(f"  可瞒   Concealable (G1)     n={st['n_g1']}: oral={st['conc_oral']:.4f}  objective={st['conc_obj']:.4f}")
    print(f"  不可瞒 Non-concealable (A) n={st['n_a']}: oral={st['nonc_oral']:.4f}  objective={st['nonc_obj']:.4f}")
    draw_evidence_source()
    draw_combined()
