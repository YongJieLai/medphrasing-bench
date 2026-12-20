#!/usr/bin/env python3
"""D-93: fig1 收尾数据图 —— 可瞒 vs 不可瞒 双面板分组柱状图 + 单面板版本。

数字源唯一：docs/paper/paper_en_v14_numerical_ledger.md（v14），照抄不改、不重算。
配色：Paul Tol muted，与手绘框架图两个终点框同色。
纹理：可瞒斜线、不可瞒点状（颜色之外的黑白打印第二通道）。
纵轴 0–1 不截断。
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

# ---------- 配色（Paul Tol muted）----------
C_OPEN_CONC = "#E8B4C4"   # 可瞒 Open（浅玫红）
C_LEAD_CONC = "#CC6677"   # 可瞒 Leading（玫红）
C_OPEN_NONC = "#C4B5E0"   # 不可瞒 Open（浅靛蓝）
C_LEAD_NONC = "#332288"   # 不可瞒 Leading（靛蓝）
AXIS = "#9E9E9E"
TEXT = "#333333"

# ---------- 数据（照抄 ledger，不改）----------
# 面板(a) 披露率
DISC = {
    "conc_open": 1.000,   # 1.0000
    "conc_lead": 0.443,   # 0.4426
    "nonc_open": 0.68,    # 约数（0.68）
    "nonc_lead": 0.31,    # 约数（0.31）
}
# 面板(b) 诊断准确率
ACC = {
    "conc_open": 0.995,   # 0.9950
    "conc_lead": 0.636,   # 0.6357
    "nonc_open": 0.942,   # 0.9416
    "nonc_lead": 0.927,   # 0.9270
}

OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "docs", "fig1_outcome")
os.makedirs(OUT_DIR, exist_ok=True)


def style_axes(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(AXIS)
    ax.tick_params(colors=TEXT, length=4)
    ax.yaxis.grid(True, color="#E0E0E0", lw=0.8, zorder=0)
    ax.set_axisbelow(True)


def draw_group(ax, x_open, x_lead, v_open, v_lead,
               c_open, e_open, c_lead, e_lead, hatch):
    """画一组（Concealable 或 Non-concealable）两根柱。"""
    b1 = ax.bar(x_open, v_open, width=0.62,
                color=c_open, edgecolor=e_open, hatch=hatch,
                linewidth=1.0, zorder=3)
    b2 = ax.bar(x_lead, v_lead, width=0.62,
                color=c_lead, edgecolor=e_lead, hatch=hatch,
                linewidth=1.0, zorder=3)
    return b1, b2


def annotate_delta(ax, x1, x2, y1, y2, text, color=TEXT):
    """在两根柱顶之间画括号并标落差文字。"""
    ytop = max(y1, y2) + 0.065
    ax.plot([x1, x1, x2, x2],
            [y1 + 0.028, ytop, ytop, y2 + 0.028],
            color=color, lw=1.1, zorder=4, clip_on=False)
    ax.text((x1 + x2) / 2, ytop + 0.012, text,
            ha="center", va="bottom", fontsize=9.5, color=color, zorder=4)


# ============ 双面板 ============
def draw_double():
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 5.0), dpi=100)
    fig.patch.set_facecolor("white")

    # x 位置：组 1 (0,1)，组 2 (2.6,3.6)
    x_conc_o, x_conc_l = 0.0, 1.0
    x_nonc_o, x_nonc_l = 2.6, 3.6

    # ---- 面板 (a) 披露率 ----
    ax = axes[0]
    draw_group(ax, x_conc_o, x_conc_l,
               DISC["conc_open"], DISC["conc_lead"],
               C_OPEN_CONC, C_LEAD_CONC, C_LEAD_CONC, "white", "////")
    draw_group(ax, x_nonc_o, x_nonc_l,
               DISC["nonc_open"], DISC["nonc_lead"],
               C_OPEN_NONC, C_LEAD_NONC, C_LEAD_NONC, "white", "....")
    ax.set_ylim(0, 1.06)
    ax.set_ylabel("Disclosure rate", color=TEXT, fontsize=11)
    ax.set_xticks([0.5, 3.1])
    ax.set_xticklabels(["Concealable", "Non-concealable"], color=TEXT, fontsize=10.5)
    # 柱顶数值
    for x, v, label in [
        (x_conc_o, DISC["conc_open"], "1.000"),
        (x_conc_l, DISC["conc_lead"], "0.443"),
        (x_nonc_o, DISC["nonc_open"], "0.68*"),
        (x_nonc_l, DISC["nonc_lead"], "0.31*"),
    ]:
        ax.text(x, v + 0.015, label, ha="center", va="bottom",
                fontsize=9, color=TEXT)
    ax.text(0.5, -0.19, "(* approximate)", ha="center", va="top",
            fontsize=8, color=AXIS, transform=ax.transAxes)
    style_axes(ax)
    ax.text(-0.08, 1.06, "(a)", transform=ax.transAxes,
            fontsize=13, fontweight="bold", color=TEXT, va="top")

    # ---- 面板 (b) 诊断准确率 ----
    ax = axes[1]
    draw_group(ax, x_conc_o, x_conc_l,
               ACC["conc_open"], ACC["conc_lead"],
               C_OPEN_CONC, C_LEAD_CONC, C_LEAD_CONC, "white", "////")
    draw_group(ax, x_nonc_o, x_nonc_l,
               ACC["nonc_open"], ACC["nonc_lead"],
               C_OPEN_NONC, C_LEAD_NONC, C_LEAD_NONC, "white", "....")
    ax.set_ylim(0, 1.16)
    ax.set_ylabel("Diagnostic accuracy", color=TEXT, fontsize=11)
    ax.set_xticks([0.5, 3.1])
    ax.set_xticklabels(["Concealable", "Non-concealable"], color=TEXT, fontsize=10.5)
    for x, v, label in [
        (x_conc_o, ACC["conc_open"], "0.995"),
        (x_conc_l, ACC["conc_lead"], "0.636"),
        (x_nonc_o, ACC["nonc_open"], "0.942"),
        (x_nonc_l, ACC["nonc_lead"], "0.927"),
    ]:
        ax.text(x, v + 0.015, label, ha="center", va="bottom",
                fontsize=9, color=TEXT)
    # 落差标注
    annotate_delta(ax, x_conc_o, x_conc_l, ACC["conc_open"], ACC["conc_lead"],
                   "Δ +35.93\n(p = 6.5×10⁻⁴²)", color=C_LEAD_CONC)
    annotate_delta(ax, x_nonc_o, x_nonc_l, ACC["nonc_open"], ACC["nonc_lead"],
                   "Δ +1.46\n(p = 0.625, n.s.)", color=C_LEAD_NONC)
    style_axes(ax)
    ax.text(-0.08, 1.06, "(b)", transform=ax.transAxes,
            fontsize=13, fontweight="bold", color=TEXT, va="top")

    # 共享图例
    handles = [
        Patch(facecolor=C_OPEN_CONC, edgecolor=C_LEAD_CONC, hatch="////", label="Concealable · Open"),
        Patch(facecolor=C_LEAD_CONC, edgecolor="white", hatch="////", label="Concealable · Leading"),
        Patch(facecolor=C_OPEN_NONC, edgecolor=C_LEAD_NONC, hatch="....", label="Non-concealable · Open"),
        Patch(facecolor=C_LEAD_NONC, edgecolor="white", hatch="....", label="Non-concealable · Leading"),
    ]
    fig.legend(handles=handles, loc="upper center", ncol=4,
               frameon=False, fontsize=9, bbox_to_anchor=(0.5, -0.02))

    fig.tight_layout(rect=[0, 0.03, 1, 1])
    fig.savefig(os.path.join(OUT_DIR, "fig1_outcome.png"), dpi=300,
                bbox_inches="tight", facecolor="white")
    fig.savefig(os.path.join(OUT_DIR, "fig1_outcome.pdf"),
                bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote fig1_outcome.png / .pdf (double-panel)")


# ============ 单面板（版本 B）============
def draw_single():
    fig, ax = plt.subplots(figsize=(7.4, 5.4), dpi=100)
    fig.patch.set_facecolor("white")

    x_conc_o, x_conc_l = 0.0, 1.0
    x_nonc_o, x_nonc_l = 2.6, 3.6

    draw_group(ax, x_conc_o, x_conc_l,
               ACC["conc_open"], ACC["conc_lead"],
               C_OPEN_CONC, C_LEAD_CONC, C_LEAD_CONC, "white", "////")
    draw_group(ax, x_nonc_o, x_nonc_l,
               ACC["nonc_open"], ACC["nonc_lead"],
               C_OPEN_NONC, C_LEAD_NONC, C_LEAD_NONC, "white", "....")
    ax.set_ylim(0, 1.16)
    ax.set_ylabel("Diagnostic accuracy", color=TEXT, fontsize=11)
    ax.set_xticks([0.5, 3.1])
    ax.set_xticklabels(["Concealable", "Non-concealable"], color=TEXT, fontsize=10.5)
    for x, v, label in [
        (x_conc_o, ACC["conc_open"], "0.995"),
        (x_conc_l, ACC["conc_lead"], "0.636"),
        (x_nonc_o, ACC["nonc_open"], "0.942"),
        (x_nonc_l, ACC["nonc_lead"], "0.927"),
    ]:
        ax.text(x, v + 0.015, label, ha="center", va="bottom",
                fontsize=9, color=TEXT)
    annotate_delta(ax, x_conc_o, x_conc_l, ACC["conc_open"], ACC["conc_lead"],
                   "Δ +35.93\n(p = 6.5×10⁻⁴²)", color=C_LEAD_CONC)
    annotate_delta(ax, x_nonc_o, x_nonc_l, ACC["nonc_open"], ACC["nonc_lead"],
                   "Δ +1.46\n(p = 0.625, n.s.)", color=C_LEAD_NONC)
    style_axes(ax)

    # 图例：底部横排两行，避免与顶部 Δ 标注重叠
    handles = [
        Patch(facecolor=C_OPEN_CONC, edgecolor=C_LEAD_CONC, hatch="////", label="Concealable · Open"),
        Patch(facecolor=C_LEAD_CONC, edgecolor="white", hatch="////", label="Concealable · Leading"),
        Patch(facecolor=C_OPEN_NONC, edgecolor=C_LEAD_NONC, hatch="....", label="Non-concealable · Open"),
        Patch(facecolor=C_LEAD_NONC, edgecolor="white", hatch="....", label="Non-concealable · Leading"),
    ]
    ax.legend(handles=handles, loc="lower center", ncol=2, frameon=False,
              fontsize=8, bbox_to_anchor=(0.5, -0.34), columnspacing=1.2,
              handletextpad=0.5)

    # 图注：信息量一句话带过
    ax.text(0.5, -0.56,
            "Wording likewise suppresses non-concealable disclosure (0.31 vs. 0.68), "
            "yet the diagnosis barely moves.",
            ha="center", va="top", fontsize=8.5, color=TEXT,
            transform=ax.transAxes)

    fig.tight_layout(rect=[0, 0.16, 1, 1])
    fig.savefig(os.path.join(OUT_DIR, "fig1_outcome_single.png"), dpi=300,
                bbox_inches="tight", facecolor="white")
    fig.savefig(os.path.join(OUT_DIR, "fig1_outcome_single.pdf"),
                bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote fig1_outcome_single.png / .pdf (single-panel)")


if __name__ == "__main__":
    draw_double()
    draw_single()
