#!/usr/bin/env python3
"""Recolor the paper's two remaining legacy data figures (fig_boundary,
fig_threshold) into the AgentFigureGallery / Nature NPG palette.

These two figures are single-column (width=\\linewidth) three-panel layouts in
the ACL two-column paper. The original PDFs used a seaborn slate-blue palette
and had two text-collision spots: the dose-curve labels in fig_boundary(c) and
the DSM-5 annotation vs. legend in fig_threshold(b). This script keeps the
single-column-safe layout and data (verbatim from 04_experiments.tex /
appendix_details.tex) while swapping in the NPG palette, top/right-spine-off
axes, a light dashed grid, and re-placing the colliding labels.

Numerical red line: zero changes. All numbers below are copied from the
current latex_acl/sections/*.tex.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.gridspec import GridSpec

ROOT = Path(__file__).resolve().parents[1]
FIGS = ROOT / "latex_acl" / "figs"

# ---------- Nature NPG palette ----------
INK = "#1F2329"
GRID = "#D9DEE6"
MID = "#7B8794"
C_BLUE = "#3C5488"    # NPG[3]  deep blue  (open / baseline / dose bars / qwen-max)
C_CYAN = "#4DBBD5"    # NPG[1]  cyan       (closed arm)
C_RED = "#E64B35"     # NPG[0]  red        (leading arm / rule step)
C_GREEN = "#00A087"   # NPG[2]  green      (dose curve / deepseek-chat)
C_ORANGE = "#F39B7F"  # NPG[4]  orange     (qwen-plus)


def apply_style(figsize: tuple[float, float]) -> None:
    plt.rcParams.update({
        "figure.figsize": figsize,
        "figure.dpi": 160,
        "savefig.dpi": 320,
        "axes.linewidth": 0.9,
        "axes.labelsize": 8.6,
        "axes.titlesize": 9.0,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "xtick.labelsize": 8.0,
        "ytick.labelsize": 8.0,
        "legend.fontsize": 7.6,
        "font.family": "serif",
        "font.serif": ["Nimbus Roman", "Liberation Serif", "DejaVu Serif"],
        "mathtext.fontset": "stix",
        "pdf.fonttype": 42,
        "svg.fonttype": "none",
    })


def bare_ax(ax: plt.Axes) -> None:
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#3A4652")
        ax.spines[s].set_linewidth(0.9)
    ax.tick_params(length=2.4, width=0.6, color="#3A4652")
    ax.grid(True, axis="y", color=GRID, lw=0.7, ls="--", zorder=0)
    ax.set_axisbelow(True)


def panel_title(ax: plt.Axes, line1: str, line2: str) -> None:
    ax.set_title(f"{line1}\n{line2}", loc="left", pad=5, fontsize=9.0, color=INK, linespacing=1.25)


def add_bracket(ax: plt.Axes, x1: float, x2: float, y: float, text: str, dy: float = 0.030) -> None:
    ax.plot([x1, x1, x2, x2], [y - dy * 0.35, y, y, y - dy * 0.35], color=INK, lw=0.9, clip_on=False)
    ax.text((x1 + x2) / 2.0, y + dy * 0.15, text, ha="center", va="bottom",
            fontsize=8.6, color=INK)


def save(fig: plt.Figure, name: str) -> None:
    path = FIGS / f"{name}.pdf"
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"wrote {path}")


# ============================================================
# fig_boundary  (Section 4.4)
# ============================================================
def fig_boundary() -> None:
    apply_style((7.2, 2.9))
    fig = plt.figure()
    gs = GridSpec(1, 3, figure=fig, wspace=0.36, left=0.06, right=0.985,
                  top=0.80, bottom=0.20)

    # ---- (a) three-arm ordered gradient ----
    ax = fig.add_subplot(gs[0, 0])
    arms = ["Open", "Closed", "Leading"]
    vals = [0.9950, 0.9146, 0.6357]
    colors = [C_BLUE, C_CYAN, C_RED]
    x = np.arange(3, dtype=float)
    ax.bar(x, vals, width=0.60, color=colors, edgecolor=colors,
           linewidth=0.8, alpha=0.95, zorder=2)
    for xi, v in zip(x, vals):
        ax.text(xi, v + 0.035, f"{v:.3f}", ha="center", va="bottom",
                fontsize=9.0, fontweight="semibold", color=INK)
    add_bracket(ax, 0, 1, 1.16, "+8.04***")
    add_bracket(ax, 1, 2, 1.30, "+27.89***")
    add_bracket(ax, 0, 2, 1.44, "+35.93***")
    ax.set_xticks(x)
    ax.set_xticklabels(arms)
    ax.set_ylabel("Disease-level accuracy", fontsize=8.6)
    ax.set_ylim(0, 1.54)
    bare_ax(ax)
    panel_title(ax, "Behavior-defined pool", "(open > closed > leading)")

    # ---- (b) organic control ----
    ax = fig.add_subplot(gs[0, 1])
    ovals = [0.9416, 0.9270]
    ox = np.arange(2, dtype=float)
    ax.bar(ox, ovals, width=0.48, color=[C_BLUE, C_RED],
           edgecolor=[C_BLUE, C_RED], linewidth=0.8, alpha=0.95, zorder=2)
    for xi, v in zip(ox, ovals):
        ax.text(xi, v + 0.035, f"{v:.3f}", ha="center", va="bottom",
                fontsize=9.0, fontweight="semibold", color=INK)
    add_bracket(ax, 0, 1, 1.16, "+1.46 n.s.")
    ax.text(0.5, 1.30, "other 4 arms within 1 pt of open", ha="center", va="bottom",
            fontsize=6.6, color=MID)
    ax.set_xticks(ox)
    ax.set_xticklabels(["Open", "Leading"])
    ax.set_ylabel("Disease-level accuracy", fontsize=8.6)
    ax.set_ylim(0, 1.42)
    bare_ax(ax)
    panel_title(ax, "Organic control", "(flat, p = 0.625)")

    # ---- (c) continuous dose curve ----
    ax = fig.add_subplot(gs[0, 2])
    share = [0.0, 0.13, 0.5, 1.0]
    effect = [1.46, 1.1, 6.17, 35.93]
    ax.plot(share, effect, color=C_GREEN, lw=2.0, marker="o", ms=5.0,
            markerfacecolor="white", markeredgecolor=C_GREEN, markeredgewidth=1.5,
            zorder=3)
    # label placement: keep every label clear of the curve and of the x tick labels
    # (dx, dy) offsets; the two bottom labels are spread vertically so they read apart
    label_specs = [
        (0.0, 1.46, 0.0, 4.5, "left", "bottom"),
        (0.13, 1.1, 0.0, 1.9, "center", "bottom"),
        (0.5, 6.17, 0.0, 2.4, "center", "bottom"),
        (1.0, 35.93, 0.0, 2.6, "center", "bottom"),
    ]
    for sx, e, dx, dy, ha, va in label_specs:
        ax.text(sx + dx, e + dy, f"+{e:g}", ha=ha, va=va, fontsize=8.0, color=INK)
    ax.set_xlabel("Behavior-defined share (%)", fontsize=8.6)
    ax.set_ylabel("Open vs. leading (Δ, pp)", fontsize=8.6)
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.set_xticklabels(["0", "25", "50", "75", "100"])
    ax.set_ylim(0, 44)
    bare_ax(ax)
    panel_title(ax, "Continuous dose curve", "(0%→100%: +1.46→+35.93)")

    fig.suptitle("The disease-ontology boundary", x=0.065, y=0.985, ha="left",
                 fontsize=12, fontweight="bold", color=INK)
    save(fig, "fig_boundary")


# ============================================================
# fig_threshold  (Section 4.5)
# ============================================================
def fig_threshold() -> None:
    apply_style((7.2, 2.9))
    fig = plt.figure()
    gs = GridSpec(1, 3, figure=fig, wspace=0.36, left=0.06, right=0.985,
                  top=0.80, bottom=0.20)
    k = np.arange(5, dtype=float)

    # ---- (a) observational dose decomposition ----
    ax = fig.add_subplot(gs[0, 0])
    drop = [0.000, 0.065, 0.239, 0.507, 1.000]
    ns = [59, 62, 88, 142, 47]
    ax.bar(k, drop, width=0.60, color=C_BLUE, edgecolor=C_BLUE,
           linewidth=0.8, alpha=0.95, zorder=2)
    for xi, v in zip(k, drop):
        ax.text(xi, v + 0.035, f"{v:.3f}", ha="center", va="bottom",
                fontsize=8.6, fontweight="semibold", color=INK)
    ax.set_xticks(k)
    ax.set_xticklabels([f"{int(xi)}\nn={n}" for xi, n in zip(k, ns)], fontsize=5.8)
    ax.set_xlabel("Behavior facts concealed (k)", fontsize=8.6)
    ax.set_ylabel("Marginal diagnostic drop", fontsize=8.6)
    ax.set_ylim(0, 1.16)
    bare_ax(ax)
    panel_title(ax, "Dose decomposition", "(observational)")

    # ---- (b) prospective fact deletion, three judges ----
    ax = fig.add_subplot(gs[0, 1])
    curves = [
        ("qwen-max", C_BLUE, "o", [0.000, 0.400, 0.631, 0.938, 0.967]),
        ("qwen-plus", C_ORANGE, "s", [0.000, 0.362, 0.747, 0.956, 0.996]),
        ("deepseek-chat", C_GREEN, "^", [0.007, 0.533, 0.876, 0.953, 0.952]),
    ]
    for name, color, marker, acc in curves:
        ax.plot(k, acc, color=color, lw=1.8, marker=marker, ms=5.0,
                markerfacecolor="white", markeredgecolor=color, markeredgewidth=1.4,
                label=name, zorder=3)
    ax.axvline(1.5, color=C_RED, ls="--", lw=1.0, zorder=1)
    ax.text(1.56, 0.04, "DSM-5\ncriterion\n(≥2)", fontsize=7.0, color=C_RED,
            rotation=0, va="bottom", ha="left", linespacing=1.1)
    ax.set_xticks(k)
    ax.set_xticklabels(["0", "1", "2", "3", "4"])
    ax.set_xlabel("Sensitive-history facts retained (k)", fontsize=7.0)
    ax.set_ylabel("Disease-level accuracy", fontsize=8.6)
    ax.set_ylim(0, 1.12)
    bare_ax(ax)
    ax.legend(frameon=True, facecolor="white", edgecolor="none", loc="lower right",
              fontsize=7.4, handlelength=1.2, borderpad=0.4)
    panel_title(ax, "Prospective fact deletion", "(3 judges)")

    # ---- (c) deterministic DSM-5 rule counter ----
    ax = fig.add_subplot(gs[0, 2])
    rule = [0.0, 0.0, 0.746, 0.746, 1.0]
    ax.step(k, rule, where="post", color=C_RED, lw=2.0, zorder=3)
    ax.scatter(k, rule, s=22, color=C_RED, zorder=4)
    ax.annotate("+0.746 jump\n(k = 1 → 2)", xy=(1.5, 0.5), xytext=(2.05, 0.56),
                fontsize=7.8, color=INK, ha="left", va="center",
                arrowprops=dict(arrowstyle="->", lw=0.8, color=INK))
    ax.axvline(1.5, color=GRID, ls="--", lw=1.0, zorder=1)
    ax.set_xticks(k)
    ax.set_xticklabels(["0", "1", "2", "3", "4"])
    ax.set_xlabel("Sensitive-history facts retained (k)", fontsize=7.0)
    ax.set_ylabel("Rule accuracy", fontsize=8.6)
    ax.set_ylim(0, 1.12)
    ax.set_yticks([0, 0.25, 0.5, 0.746, 1.0])
    bare_ax(ax)
    panel_title(ax, "Deterministic DSM-5", "rule counter (zero-LLM)")

    fig.suptitle("Evidence-chain thresholding", x=0.065, y=0.985, ha="left",
                 fontsize=12, fontweight="bold", color=INK)
    save(fig, "fig_threshold")


if __name__ == "__main__":
    fig_boundary()
    fig_threshold()
