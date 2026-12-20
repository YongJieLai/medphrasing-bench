#!/usr/bin/env python3
"""D-95: fig1 数据小图风格修正 + 配色对齐手绘图 WPS accent 色。

覆盖 D-93/D-94 的统计图风格，改为扁平信息图：
  - 删网格、删 y 轴刻度数字（只留 0/1）、删纹理、删 p 值、删双层图例、删底部结论句
  - 小图① 剂量梯度：单条粗折线（只披露率）
  - 小图③ ECT 双结局：单面板（诊断准确率），双面板废弃
  - 小图② outlet 特异性：砍掉，不重画
配色全部换成手绘图 WPS accent 色（替换 Paul Tol muted）。
数字源唯一：docs/paper/paper_en_v14_numerical_ledger.md（v14），照抄不改、不重算。
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Patch
from matplotlib.gridspec import GridSpec

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_ANCHORS = os.path.join(ROOT, "docs", "fig1_anchors")
OUT_OUTCOME = os.path.join(ROOT, "docs", "fig1_outcome")
os.makedirs(OUT_ANCHORS, exist_ok=True)
os.makedirs(OUT_OUTCOME, exist_ok=True)

# ---------- WPS accent 配色（替换 Paul Tol muted）----------
C_TEAL_DEEP = "#30C0B4"    # 措辞臂深青绿（折线）
C_RED = "#E54C5E"          # 可瞒红（翻转）
C_RED_LIGHT = "#F6CFD5"    # 可瞒浅红（Open）
C_BLUE = "#4874CB"         # 不可瞒蓝（稳定）
C_BLUE_LIGHT = "#C7D6EF"   # 不可瞒浅蓝（Open）
C_BORDER = "#D9D9D9"       # 边框浅灰
C_TEXT = "#333333"         # 文字深灰
C_GRAY_LIGHT = "#E6E6E6"   # 极简图例浅灰
C_GRAY_DARK = "#8C8C8C"    # 极简图例深灰

FIGW, FIGH = 4.6, 3.6


def style_flat(ax, yticks=(0, 1)):
    """扁平信息图坐标轴：无网格、无顶部/右侧边框、只留指定刻度。"""
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(C_BORDER)
    ax.spines["bottom"].set_linewidth(1.2)
    ax.tick_params(colors=C_TEXT, labelsize=10, length=0)
    ax.set_yticks(list(yticks))
    ax.set_axisbelow(False)


def rounded_bar(ax, x, height, width, color, edgecolor, lw=1.4, r=0.05):
    """圆角粗边纯色柱（扁平信息图风格）。"""
    p = FancyBboxPatch(
        (x - width / 2, 0), width, height,
        boxstyle=f"round,pad=0,rounding_size={r}",
        mutation_scale=1,
        facecolor=color, edgecolor=edgecolor, linewidth=lw, zorder=3)
    ax.add_patch(p)
    return p


def panel_label(ax, label):
    ax.text(-0.16, 1.06, label, transform=ax.transAxes,
            fontsize=14, fontweight="bold", color=C_TEXT, va="top")


# ---------- 小图① 剂量梯度（单线折线）----------
def draw_dose_gradient(ax=None):
    arms = ["open", "closed", "leading"]
    disc = [1.0000, 0.7770, 0.4426]
    labels = ["1.00", "0.78", "0.44"]
    x = [0, 1, 2]

    if ax is None:
        fig, ax = plt.subplots(figsize=(FIGW, FIGH), dpi=100)
        fig.patch.set_facecolor("white")
        standalone = True
    else:
        standalone = False

    ax.plot(x, disc, color=C_TEAL_DEEP, lw=3, marker="o", ms=11,
            markerfacecolor="white", markeredgecolor=C_TEAL_DEEP,
            markeredgewidth=2.5, zorder=4, solid_capstyle="round")
    for xi, v, lab in zip(x, disc, labels):
        ax.text(xi, v + 0.07, lab, ha="center", va="bottom",
                fontsize=11, color=C_TEXT, fontweight="bold")

    ax.set_xticks(x)
    ax.set_xticklabels(arms, fontsize=11, color=C_TEXT)
    ax.set_ylim(0, 1.25)
    ax.set_ylabel("Disclosure rate", fontsize=11, color=C_TEXT)
    style_flat(ax, yticks=(0, 1))
    panel_label(ax, "(a)")

    if standalone:
        fig.tight_layout()
        fig.savefig(os.path.join(OUT_ANCHORS, "anchor1_dose_gradient.png"), dpi=300,
                    bbox_inches="tight", facecolor="white")
        fig.savefig(os.path.join(OUT_ANCHORS, "anchor1_dose_gradient.pdf"),
                    bbox_inches="tight", facecolor="white")
        plt.close(fig)
        print("wrote anchor1_dose_gradient.png / .pdf")
    return ax


# ---------- 小图③ ECT 双结局（单面板）----------
def draw_ect_single(ax=None, save_paths=None):
    # 数据照抄 ledger
    acc_conc_open = 0.995   # 0.9950
    acc_conc_lead = 0.636   # 0.6357
    acc_nonc_open = 0.942   # 0.9416
    acc_nonc_lead = 0.927   # 0.9270

    x_conc_o, x_conc_l = 0.0, 1.0
    x_nonc_o, x_nonc_l = 2.7, 3.7

    if ax is None:
        fig, ax = plt.subplots(figsize=(FIGW, FIGH), dpi=100)
        fig.patch.set_facecolor("white")
        standalone = True
    else:
        standalone = False

    # 圆角粗边纯色柱
    rounded_bar(ax, x_conc_o, acc_conc_open, 0.8, C_RED_LIGHT, C_RED)
    rounded_bar(ax, x_conc_l, acc_conc_lead, 0.8, C_RED, C_RED)
    rounded_bar(ax, x_nonc_o, acc_nonc_open, 0.8, C_BLUE_LIGHT, C_BLUE)
    rounded_bar(ax, x_nonc_l, acc_nonc_lead, 0.8, C_BLUE, C_BLUE)

    # 柱顶数值
    for x, v, lab in [
        (x_conc_o, acc_conc_open, "0.995"),
        (x_conc_l, acc_conc_lead, "0.636"),
        (x_nonc_o, acc_nonc_open, "0.942"),
        (x_nonc_l, acc_nonc_lead, "0.927"),
    ]:
        ax.text(x, v + 0.02, lab, ha="center", va="bottom",
                fontsize=11, color=C_TEXT, fontweight="bold")

    # 落差标注（短横线 + 文字，不放 p 值）
    def delta(x1, x2, y1, y2, text, color):
        ytop = max(y1, y2) + 0.12
        ax.plot([x1, x2], [ytop, ytop], color=color, lw=2, zorder=4,
                solid_capstyle="round")
        ax.text((x1 + x2) / 2, ytop + 0.02, text, ha="center", va="bottom",
                fontsize=11.5, color=color, fontweight="bold")

    delta(x_conc_o, x_conc_l, acc_conc_open, acc_conc_lead,
          "Δ +35.93", C_RED)
    delta(x_nonc_o, x_nonc_l, acc_nonc_open, acc_nonc_lead,
          "Δ +1.46 (n.s.)", C_BLUE)

    # x 轴：柱标签 + 组标签
    ax.set_xticks([x_conc_o, x_conc_l, x_nonc_o, x_nonc_l])
    ax.set_xticklabels(["Open", "Leading", "Open", "Leading"],
                       fontsize=10, color=C_TEXT)
    ax.set_ylim(0, 1.30)
    ax.set_ylabel("Diagnostic accuracy", fontsize=11, color=C_TEXT)
    style_flat(ax, yticks=(0, 1))
    panel_label(ax, "(b)")

    # 组标签（第二层）
    ax.text((x_conc_o + x_conc_l) / 2, -0.16, "Concealable",
            ha="center", va="top", fontsize=11.5, color=C_RED,
            fontweight="bold", transform=ax.transData)
    ax.text((x_nonc_o + x_nonc_l) / 2, -0.16, "Non-concealable",
            ha="center", va="top", fontsize=11.5, color=C_BLUE,
            fontweight="bold", transform=ax.transData)

    if standalone:
        paths = save_paths or [
            os.path.join(OUT_ANCHORS, "anchor3_ect_outcome_single.png"),
            os.path.join(OUT_ANCHORS, "anchor3_ect_outcome_single.pdf"),
        ]
        fig.tight_layout()
        fig.savefig(paths[0], dpi=300, bbox_inches="tight", facecolor="white")
        fig.savefig(paths[1], bbox_inches="tight", facecolor="white")
        plt.close(fig)
        print(f"wrote {os.path.basename(paths[0])} / .pdf")
    return ax


# ---------- 组合版式：结构图占位框（上）+ 两小图（下）----------
def draw_combined():
    fig = plt.figure(figsize=(11.5, 6.8), dpi=100)
    fig.patch.set_facecolor("white")
    gs = GridSpec(2, 2, figure=fig, height_ratios=[1.0, 2.1],
                  width_ratios=[1, 1], hspace=0.42, wspace=0.18,
                  left=0.06, right=0.97, top=0.96, bottom=0.06)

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

    # 两小图横排
    ax1 = fig.add_subplot(gs[1, 0])
    ax3 = fig.add_subplot(gs[1, 1])
    draw_dose_gradient(ax1)
    draw_ect_single(ax3)

    fig.savefig(os.path.join(OUT_ANCHORS, "fig1_combined_preview.png"), dpi=300,
                bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote fig1_combined_preview.png")


if __name__ == "__main__":
    draw_dose_gradient()
    # anchor3 单面板 + fig1_outcome 单面板（同规格，两份命名）
    draw_ect_single(save_paths=[
        os.path.join(OUT_ANCHORS, "anchor3_ect_outcome_single.png"),
        os.path.join(OUT_ANCHORS, "anchor3_ect_outcome_single.pdf"),
    ])
    draw_ect_single(save_paths=[
        os.path.join(OUT_OUTCOME, "fig1_outcome_single.png"),
        os.path.join(OUT_OUTCOME, "fig1_outcome_single.pdf"),
    ])
    draw_combined()
