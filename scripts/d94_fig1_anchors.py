#!/usr/bin/env python3
"""D-94: fig1 三张数据锚点小图（剂量梯度 / outlet 特异性 / ECT 双结局）。

数字源唯一：docs/paper/paper_en_v14_numerical_ledger.md（v14），照抄不改、不重算。
配色：Paul Tol muted，与结构图、D-93 同源。
小图③ 复用 D-93 的数字与配色，直接复制其输出文件。
"""
import os
import shutil
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D

AXIS = "#9E9E9E"
TEXT = "#333333"

# 小图① 青绿系（措辞臂渐进，不用玫红/靛蓝）
C_OPEN = "#99CCBB"
C_CLOSED = "#66B5A3"
C_LEADING = "#44AA99"
# 小图② 主链橙 + 旁路灰
C_MAIN = "#EE7733"
C_SIDE = "#BDBDBD"

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "fig1_anchors")
os.makedirs(OUT, exist_ok=True)

FIGW, FIGH = 4.4, 3.5


def style_axes(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(AXIS)
    ax.tick_params(colors=TEXT, length=3, labelsize=8.5)
    ax.yaxis.grid(True, color="#E0E0E0", lw=0.7, zorder=0)
    ax.set_axisbelow(True)


def panel_label(ax, label):
    ax.text(-0.16, 1.04, label, transform=ax.transAxes,
            fontsize=12, fontweight="bold", color=TEXT, va="top")


# ---------- 小图① 剂量梯度（折线图）----------
def draw_anchor1():
    arms = ["open", "closed", "leading"]
    disc = [1.0000, 0.7770, 0.4426]
    acc = [0.9950, 0.9271, 0.6357]
    x = [0, 1, 2]
    grad_colors = [C_OPEN, C_CLOSED, C_LEADING]

    fig, ax = plt.subplots(figsize=(FIGW, FIGH), dpi=100)
    fig.patch.set_facecolor("white")

    # 披露率实线
    ax.plot(x, disc, color=C_LEADING, lw=1.8, marker="o", ms=6,
            linestyle="-", zorder=4, label="Disclosure rate")
    # 准确率虚线
    ax.plot(x, acc, color=C_CLOSED, lw=1.8, marker="s", ms=6,
            linestyle="--", zorder=4, label="Diagnostic accuracy")
    # 措辞臂渐进色 marker（open 浅 → leading 深）
    for xi, c in zip(x, grad_colors):
        ax.plot(xi, disc[xi], marker="o", ms=6, mfc=c, mec=C_LEADING, zorder=5)
        ax.plot(xi, acc[xi], marker="s", ms=6, mfc=c, mec=C_CLOSED, zorder=5)

    ax.set_xticks(x)
    ax.set_xticklabels(arms, color=TEXT, fontsize=9)
    ax.set_ylim(0, 1.08)
    ax.set_ylabel("Rate", color=TEXT, fontsize=9)
    style_axes(ax)
    panel_label(ax, "(a)")

    # 方向锚定小字
    ax.text(0.5, 0.02,
            "direction anchored by Callon field survey (open 100% > closed 58% > leading 22%)",
            ha="center", va="bottom", fontsize=6.6, color=AXIS,
            transform=ax.transAxes)

    handles = [
        Line2D([], [], color=C_LEADING, lw=1.8, marker="o", ms=6,
               linestyle="-", label="Disclosure rate"),
        Line2D([], [], color=C_CLOSED, lw=1.8, marker="s", ms=6,
               linestyle="--", label="Diagnostic accuracy"),
    ]
    ax.legend(handles=handles, loc="upper right", frameon=False, fontsize=7.5)

    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "anchor1_dose_gradient.png"), dpi=300,
                bbox_inches="tight", facecolor="white")
    fig.savefig(os.path.join(OUT, "anchor1_dose_gradient.pdf"),
                bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote anchor1_dose_gradient.png / .pdf")


# ---------- 小图② outlet 特异性（柱状图）----------
def draw_anchor2():
    outlets = ["Disclosure", "Completeness", "Spillover", "Agreement"]
    vals = [35.93, 0.4, 0.4, 0.4]   # 三个旁路 <1（仅象征高度，标注 <1pt）
    colors = [C_MAIN, C_SIDE, C_SIDE, C_SIDE]
    hatches = ["////", "", "", ""]

    fig, ax = plt.subplots(figsize=(FIGW, FIGH), dpi=100)
    fig.patch.set_facecolor("white")

    bars = ax.bar(range(4), vals, width=0.6,
                  color=colors, edgecolor=TEXT, linewidth=0.8, zorder=3)
    for b, h in zip(bars, hatches):
        if h:
            b.set_hatch(h)

    ax.set_xticks(range(4))
    ax.set_xticklabels(outlets, color=TEXT, fontsize=8.5, rotation=12, ha="right")
    ax.set_ylim(0, 38.5)
    ax.set_ylabel("Δ diagnostic accuracy (pp)", color=TEXT, fontsize=9)
    style_axes(ax)
    panel_label(ax, "(b)")

    # 柱顶标注
    ax.text(0, 35.93 + 0.6, "+35.93", ha="center", va="bottom",
            fontsize=9, color=C_MAIN, fontweight="bold")
    for i in (1, 2, 3):
        ax.text(i, 0.4 + 0.5, "<1pt", ha="center", va="bottom",
                fontsize=8, color=AXIS)

    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "anchor2_outlet_specificity.png"), dpi=300,
                bbox_inches="tight", facecolor="white")
    fig.savefig(os.path.join(OUT, "anchor2_outlet_specificity.pdf"),
                bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote anchor2_outlet_specificity.png / .pdf")


# ---------- 小图③ 复用 D-93 ----------
def copy_anchor3():
    src_dir = os.path.join(ROOT, "docs", "fig1_outcome")
    pairs = [
        ("fig1_outcome.png", "anchor3_ect_outcome.png"),
        ("fig1_outcome.pdf", "anchor3_ect_outcome.pdf"),
        ("fig1_outcome_single.png", "anchor3_ect_outcome_single.png"),
        ("fig1_outcome_single.pdf", "anchor3_ect_outcome_single.pdf"),
    ]
    for src, dst in pairs:
        shutil.copy(os.path.join(src_dir, src), os.path.join(OUT, dst))
        print(f"copied {src} -> {dst}")


# ---------- 拼版预览（三张小图横排）----------
def draw_combined():
    from PIL import Image
    files = [
        os.path.join(OUT, "anchor1_dose_gradient.png"),
        os.path.join(OUT, "anchor2_outlet_specificity.png"),
        os.path.join(OUT, "anchor3_ect_outcome_single.png"),
    ]
    imgs = [Image.open(f).convert("RGB") for f in files]
    # 统一高度
    h = min(im.height for im in imgs)
    resized = []
    for im in imgs:
        w = int(im.width * h / im.height)
        resized.append(im.resize((w, h), Image.LANCZOS))
    gap = 14
    total_w = sum(im.width for im in resized) + gap * (len(resized) - 1)
    canvas = Image.new("RGB", (total_w, h), "white")
    x = 0
    for im in resized:
        canvas.paste(im, (x, 0))
        x += im.width + gap
    canvas.save(os.path.join(OUT, "fig1_combined_preview.png"), dpi=(300, 300))
    print("wrote fig1_combined_preview.png")


if __name__ == "__main__":
    draw_anchor1()
    draw_anchor2()
    copy_anchor3()
    draw_combined()
