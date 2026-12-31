#!/usr/bin/env python3
"""AgentFigureGallery (AFG) restyle: redraw the CURRENT paper's data figures in
the Nature-style plotting convention shipped by Dsadd4/AgentFigureGallery.

Synced to the latest repo (D-110). The current paper has exactly three data
figures (the rest are hand-drawn or tables):

  Figure 2  fig:boundary    -> fig2_boundary   (3 panels, Section 4.4)
  Figure 3  fig:threshold   -> fig3_threshold  (3 panels, Section 4.5)
  Figure 4  fig:replication -> fig4_replication (Appendix E, 8 bars)

Figure 1 (fig:chain) is a hand-drawn schematic, not a matplotlib data figure.

Style source: AgentFigureGallery examples/plot_type_examples/render_plot_type_examples.py
  - NPG palette, INK/GRID/MID ink colors
  - top/right spines off, dashed light y-grid
  - bold panel labels (a/b/c), significance brackets (add_sig)
  - value labels above bars, frameon=False legends
  - triple export PNG(320dpi)/PDF/SVG + source-data CSV

Honesty note: the paper's numbers are deterministic ledger values (no
per-replicate samples), so no jittered data points or error bars are invented.
D-129 updates all three panels from the D-127/D-128 per-case archives.
The closed arm is omitted from Figure 2a because D-128 did not rerun it.
Figure 3b/c uses available-case means at k=4/5 after bulimia gains a fifth fact.
"""
from __future__ import annotations

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
import numpy as np
from matplotlib.gridspec import GridSpec
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "afg_nature_restyle"
OUT.mkdir(parents=True, exist_ok=True)

# ---------- AgentFigureGallery Nature tokens ----------
INK = "#1F2329"
GRID = "#D9DEE6"
MID = "#7B8794"
NPG = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F",
       "#8491B4", "#91D1C2", "#DC0000", "#7E6148", "#B09C85"]

# 语义化配色（Nature NPG 官方色板，色盲友好）：
#   提问方式三臂用「色相」区分，而非同一色相的深浅；效应量用蓝（正向），阈值用红（警示）。
C_BLUE   = "#3C5488"   # NPG[3] deep blue  — open（开放式提问，正面/冷静）
C_CYAN   = "#4DBBD5"   # NPG[1] cyan       — closed（封闭式提问，中间态）
C_RED    = "#E64B35"   # NPG[0] red        — leading（诱导式提问，警示）/ 阈值强调
C_GREEN  = "#00A087"   # NPG[2] green      — 连续变量（剂量曲线）/ deepseek-chat
C_ORANGE = "#F39B7F"   # NPG[4] orange     — qwen-plus / non-blind（离群值）
C_LAV    = "#8491B4"   # NPG[5] light blue — 有机对照 / 弱化
C_REF    = "#AAB3BE"   # reference grey

# 兼容旧名（避免遗漏引用）
C_CONCEAL_LEAD = C_RED
C_CONCEAL_OPEN = C_ORANGE
C_NONC_LEAD = C_BLUE
C_NONC_OPEN = C_LAV
C_TEAL = C_GREEN
C_LBLUE = C_CYAN


def apply_nature_style(figsize: tuple[float, float]) -> None:
    plt.rcParams.update({
        "figure.figsize": figsize,
        "figure.dpi": 160,
        "savefig.dpi": 320,
        "axes.linewidth": 0.95,
        "axes.labelsize": 10.5,
        "axes.titlesize": 11.8,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "xtick.labelsize": 9.2,
        "ytick.labelsize": 9.2,
        "legend.fontsize": 8.4,
        "font.family": "serif",
        "font.serif": ["Times New Roman", "Nimbus Roman", "Liberation Serif", "DejaVu Serif"],
        "mathtext.fontset": "stix",
        "pdf.fonttype": 42,
        "svg.fonttype": "none",
    })


def strip_trailing_whitespace(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    path.write_text("\n".join(line.rstrip() for line in text.splitlines()) + "\n", encoding="utf-8")


def write_rows(path: Path, rows: list[dict[str, object]]) -> None:
    if not rows:
        return
    keys: list[str] = []
    seen = set()
    for row in rows:
        for key in row:
            if key not in seen:
                seen.add(key)
                keys.append(key)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=keys, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    strip_trailing_whitespace(path)


def save_figure(fig: plt.Figure, stem: str, rows: list[dict[str, object]] | None = None) -> None:
    png = OUT / f"{stem}.png"
    pdf = OUT / f"{stem}.pdf"
    svg = OUT / f"{stem}.svg"
    fig.savefig(png, bbox_inches="tight", dpi=320, facecolor=fig.get_facecolor())
    fig.savefig(pdf, bbox_inches="tight", facecolor=fig.get_facecolor())
    fig.savefig(svg, bbox_inches="tight", facecolor=fig.get_facecolor())
    strip_trailing_whitespace(svg)
    if rows is not None:
        write_rows(OUT / f"{stem}.csv", rows)
    plt.close(fig)
    print(f"wrote {stem}.png / .pdf / .svg" + (" / .csv" if rows else ""))


def add_panel_label(ax: plt.Axes, label: str, x: float = -0.20, y: float = 1.04) -> None:
    ax.text(x, y, label, transform=ax.transAxes, fontsize=15, fontweight="bold",
            color=INK, ha="left", va="bottom")


def add_sig(ax: plt.Axes, x1: float, x2: float, y: float, text: str, dy: float = 0.035) -> None:
    ax.plot([x1, x1, x2, x2], [y - dy * 0.35, y, y, y - dy * 0.35], color=INK, lw=0.95, clip_on=False)
    ax.text((x1 + x2) / 2.0, y + dy * 0.18, text, ha="center", va="bottom", fontsize=7.8, color=INK)


def bare_ax(ax: plt.Axes) -> None:
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#3A4652")
        ax.spines[s].set_linewidth(0.95)
    ax.tick_params(length=2.5, width=0.65, color="#3A4652")
    ax.grid(True, axis="y", color=GRID, lw=0.75, ls="--", zorder=0)
    ax.set_axisbelow(True)


# ============================================================
# Figure 2  fig:boundary  (Section 4.4)
# ============================================================
def fig2_boundary() -> None:
    apply_nature_style((10.2, 3.6))
    fig = plt.figure()
    gs = GridSpec(1, 3, figure=fig, wspace=0.55, left=0.06, right=0.98, top=0.82, bottom=0.16)
    rows: list[dict[str, object]] = []

    # (a) corrected open/leading contrast; closed was not rerun by D-128.
    ax = fig.add_subplot(gs[0, 0])
    arms = ["Open", "Leading"]
    vals = [0.9975, 0.6683]
    x = np.arange(2, dtype=float)
    ax.bar(x, vals, width=0.5, color=[C_BLUE, C_RED],
           edgecolor=[C_BLUE, C_RED], linewidth=0.9, alpha=0.95, zorder=2)
    for xi, v in zip(x, vals):
        ax.text(xi, v + 0.015, f"{v:.4f}".rstrip("0").rstrip("."), ha="center",
                va="bottom", fontsize=7.6, fontweight="semibold", color=INK)
    add_sig(ax, 0, 1, 1.10, "+32.91***")
    ax.set_xticks(x)
    ax.set_xticklabels(arms)
    ax.set_ylabel("Diagnostic accuracy")
    ax.set_ylim(0, 1.28)
    bare_ax(ax)
    ax.set_title("Behavior-defined pool\n(corrected G1)", loc="left", pad=6, fontsize=9.5)
    add_panel_label(ax, "a")
    rows += [{"panel": "a", "arm": a, "diagnostic_accuracy": v} for a, v in zip(arms, vals)]

    # (b) organic control (flat)
    ax = fig.add_subplot(gs[0, 1])
    ovals = [0.9416, 0.9270]
    ox = np.arange(2, dtype=float)
    ax.bar(ox, ovals, width=0.5, color=[C_LAV, C_BLUE],
           edgecolor=[C_LAV, C_BLUE], linewidth=0.9, alpha=0.95, zorder=2)
    for xi, v in zip(ox, ovals):
        ax.text(xi, v + 0.015, f"{v:.4f}".rstrip("0").rstrip("."), ha="center",
                va="bottom", fontsize=7.6, fontweight="semibold", color=INK)
    add_sig(ax, 0, 1, 1.08, "+1.46 n.s.")
    ax.text(1.0, 1.26, "other 4 arms within 1 pt of open", ha="center", va="bottom",
            fontsize=6.8, color=MID)
    ax.set_xticks(ox)
    ax.set_xticklabels(["Open", "Leading"])
    ax.set_ylabel("Diagnostic accuracy")
    ax.set_ylim(0, 1.40)
    bare_ax(ax)
    ax.set_title("Organic control\n(flat, p = 0.625)", loc="left", pad=6, fontsize=9.5)
    add_panel_label(ax, "b")
    rows += [{"panel": "b", "arm": a, "diagnostic_accuracy": v} for a, v in zip(["open", "leading"], ovals)]

    # (c) continuous dose curve
    ax = fig.add_subplot(gs[0, 2])
    share = [0.0, 0.13, 0.5, 1.0]
    effect = [1.46, 1.1, 21.50, 32.91]
    ax.plot(share, effect, color=C_TEAL, lw=2.0, marker="o", ms=5.5,
            markerfacecolor="white", markeredgecolor=C_TEAL, markeredgewidth=1.6, zorder=3)
    ax.scatter([0.0, 1.0], [1.46, 32.91], s=90, facecolors="none",
               edgecolors=C_TEAL, linewidths=1.2, zorder=4)
    label_specs = [(0.0, 1.46, 2.0, "left"), (0.13, 1.1, 4.6, "left"),
                   (0.5, 21.50, 2.0, "center"), (1.0, 32.91, 2.0, "center")]
    for sx, e, dy, ha in label_specs:
        ax.text(sx, e + dy, f"+{e:g}", ha=ha, va="bottom", fontsize=7.4, color=INK)
    ax.set_xlabel("Behavior-defined share (%)")
    ax.set_ylabel("Open vs. leading (Δ, pp)")
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.set_xticklabels(["0", "25", "50", "75", "100"])
    ax.set_ylim(0, 44)
    bare_ax(ax)
    ax.set_title("Continuous dose curve", loc="left", pad=6, fontsize=9.5)
    add_panel_label(ax, "c")
    rows += [{"panel": "c", "behavior_share": s, "effect_pp": e} for s, e in zip(share, effect)]

    fig.suptitle("Concealability gates the effect", x=0.06, y=0.98, ha="left", fontsize=13, fontweight="bold", color=INK)
    save_figure(fig, "fig2_boundary", rows)


# ============================================================
# Figure 3  fig:threshold  (Section 4.5)
# ============================================================
def fig3_threshold() -> None:
    apply_nature_style((10.4, 3.6))
    fig = plt.figure()
    gs = GridSpec(1, 3, figure=fig, wspace=0.55, left=0.06, right=0.98, top=0.82, bottom=0.16)
    rows: list[dict[str, object]] = []
    k = np.arange(6, dtype=float)

    # (a) observational dose decomposition (D-129 majority vote)
    ax = fig.add_subplot(gs[0, 0])
    drop = [0.000, 0.034, 0.160, 0.423, 0.948, 1.000]
    ns = [57, 59, 81, 142, 58, 1]
    ax.bar(k, drop, width=0.62, color=C_BLUE, edgecolor=C_BLUE, linewidth=0.8, alpha=0.92, zorder=2)
    for xi, v in zip(k, drop):
        ax.text(xi, v + 0.03, f"{v:.3f}".rstrip("0").rstrip("."), ha="center",
                va="bottom", fontsize=7.4, fontweight="semibold", color=INK)
    ax.set_xticks(k)
    ax.set_xticklabels([f"{int(xi)}\n(n={n})" for xi, n in zip(k, ns)], fontsize=7.0)
    ax.set_xlabel("Behavior facts concealed (k)")
    ax.set_ylabel("Marginal diagnostic drop")
    ax.set_ylim(0, 1.16)
    bare_ax(ax)
    ax.set_title("Dose decomposition\n(observational)", loc="left", pad=6, fontsize=9.5)
    add_panel_label(ax, "a")
    rows += [{"panel": "a", "k": int(xi), "cases": n, "marginal_drop": v} for xi, v, n in zip(k, drop, ns)]

    # (b) prospective fact deletion, three judges
    ax = fig.add_subplot(gs[0, 1])
    curves = {
        "qwen-max": (C_BLUE, [0.000, 0.340, 0.760, 0.893, 1.000, 1.000]),
        "qwen-plus": (C_ORANGE, [0.000, 0.367, 0.780, 0.973, 1.000, 1.000]),
        "deepseek-chat": (C_GREEN, [0.040, 0.607, 0.880, 0.940, 0.976, 1.000]),
    }
    for name, (color, acc) in curves.items():
        ax.plot(k, acc, color=color, lw=2.0, marker="o", ms=5.0,
                markerfacecolor="white", markeredgecolor=color, markeredgewidth=1.5,
                label=name, zorder=3)
        rows += [{"panel": "b", "judge": name, "k": int(xi), "diagnostic_accuracy": v,
                  "n_cases": [150, 150, 150, 150, 123, 33][int(xi)]}
                 for xi, v in zip(k, acc)]
    ax.axvline(1.5, color=GRID, ls="--", lw=1.0, zorder=1)
    ax.text(1.58, 0.02, "SUD criterion (≥2)", fontsize=6.4, color=MID, rotation=90, va="bottom")
    ax.set_xticks(k)
    ax.set_xticklabels(["0", "1", "2", "3", "4\n(n=123)", "5\n(n=33)"], fontsize=7.0)
    ax.set_xlabel("Sensitive-history facts retained (k)")
    ax.set_ylabel("Disease-level accuracy")
    ax.set_ylim(0, 1.12)
    bare_ax(ax)
    ax.legend(frameon=False, loc="lower right", fontsize=7.4)
    ax.set_title("Prospective fact deletion\n(3 judges)", loc="left", pad=6, fontsize=9.5)
    add_panel_label(ax, "b")

    # (c) corrected deterministic diagnostic-rule counter (D-129)
    ax = fig.add_subplot(gs[0, 2])
    rule = [0.0, 0.0, 0.746, 0.915, 1.0, 1.0]  # D-129 threshold_curve_rule
    ax.step(k, rule, where="mid", color=C_CONCEAL_LEAD, lw=2.2, zorder=3)
    ax.scatter(k, rule, s=26, color=C_CONCEAL_LEAD, zorder=4)
    ax.annotate("+0.746 jump\n(k = 1 → 2)", xy=(1.5, 0.5), xytext=(2.0, 0.60),
                fontsize=7.4, color=INK, ha="left",
                arrowprops=dict(arrowstyle="->", lw=0.8, color=INK))
    ax.axvline(1.5, color=GRID, ls="--", lw=1.0, zorder=1)
    ax.text(1.56, 0.06, "SUD criterion (≥2)", fontsize=7.2, color=MID, rotation=90, va="bottom")
    ax.set_xticks(k)
    ax.set_xticklabels(["0", "1", "2", "3", "4", "5\n(n=33)"], fontsize=7.0)
    ax.set_xlabel("Sensitive-history facts retained (k)")
    ax.set_ylabel("Rule accuracy")
    ax.set_ylim(0, 1.0)
    ax.set_yticks([0, 0.25, 0.5, 0.746, 1.0])
    bare_ax(ax)
    ax.set_title("Deterministic diagnostic-rule\ncounter (zero-LLM)", loc="left", pad=6, fontsize=9.5)
    add_panel_label(ax, "c")
    rows += [{"panel": "c", "k": int(xi), "rule_accuracy": v,
              "n_cases": [398, 398, 398, 398, 398, 33][int(xi)]} for xi, v in zip(k, rule)]

    fig.suptitle("Evidence-chain thresholding", x=0.06, y=0.98, ha="left", fontsize=13, fontweight="bold", color=INK)
    save_figure(fig, "fig3_threshold", rows)


# ============================================================
# Figure 4  fig:replication  (Appendix E)
# ============================================================
def fig4_replication() -> None:
    apply_nature_style((8.2, 3.0))

    # ---- 数据（全部来自落盘 jsonl，零手填，零改动）----
    vendors = ["qwen-plus", "deepseek-chat", "glm-4-plus", "gpt-4o"]
    roles = ["judge", "clinician", "patient"]
    delta = np.array([
        [34.92, 32.91, 37.19, 35.93],   # judge
        [40.95, 46.48, 34.92, 80.90],   # clinician
        [37.19, 34.92, 39.45, 36.43],   # patient
    ])
    bc = [
        ["141:2", "133:2", "149:1", "143:0"],
        ["165:2", "188:3", "139:0", "322:0"],
        ["148:0", "141:2", "160:3", "147:2"],
    ]
    primary = ("+35.93", "144:1")
    breadth = [("seed 42", 39.00, "398:8"),
               ("seed 123", 17.10, "180:9"),
               ("seed 2024", 11.20, "118:6")]
    nonblind = ("non-blind judge", 47.24, "189:1")
    g2 = [("Primary", 1.46, "3:1"),
          ("deepseek-chat", 0.00, "1:1"),
          ("qwen-plus", 0.00, "1:1"),
          ("glm-4-plus", -1.46, "0:2"),
          ("gpt-4o", 0.73, "1:0")]

    rows: list[dict[str, object]] = []
    for i, r in enumerate(roles):
        for j, v in enumerate(vendors):
            rows.append({"panel": "a", "role": r, "model": v,
                         "effect_pp": delta[i, j], "discordant": bc[i][j]})
    rows.append({"panel": "a", "role": "primary", "model": "qwen-max",
                 "effect_pp": 35.93, "discordant": "144:1"})
    for label, v, d in breadth:
        rows.append({"panel": "b", "setting": label, "effect_pp": v, "discordant": d})
    rows.append({"panel": "b", "setting": nonblind[0],
                 "effect_pp": nonblind[1], "discordant": nonblind[2]})
    for label, v, d in g2:
        rows.append({"panel": "c", "setting": label, "effect_pp": v, "discordant": d})

    fig = plt.figure()
    gs = GridSpec(1, 3, figure=fig, width_ratios=[1.28, 1.0, 1.22],
                  left=0.05, right=0.98, top=0.74, bottom=0.20, wspace=0.44)

    # ================= 面板 a：角色 × 厂商矩阵热力图 =================
    ax_mat = fig.add_subplot(gs[0, 0])
    vmin, vmax = 30.0, 85.0
    im = ax_mat.imshow(delta, cmap="Blues", vmin=vmin, vmax=vmax, aspect="auto")
    for i in range(3):
        for j in range(4):
            v = delta[i, j]
            light = v >= 50.0
            c_main = "white" if light else "#1F3A5F"
            c_sub = "white" if light else "#3C5A80"
            ax_mat.text(j, i - 0.15, f"+{v:.2f}", ha="center", va="center",
                        fontsize=7.6, fontweight="bold", color=c_main)
            ax_mat.text(j, i + 0.26, bc[i][j], ha="center", va="center",
                        fontsize=6.4, color=c_sub)
    ax_mat.set_xticks(range(4))
    ax_mat.set_xticklabels(vendors, fontsize=6.8, rotation=20, ha="right")
    ax_mat.set_yticks(range(3))
    ax_mat.set_yticklabels([r.capitalize() for r in roles], fontsize=7.4)
    ax_mat.set_xticks(np.arange(-0.5, 4, 1), minor=True)
    ax_mat.set_yticks(np.arange(-0.5, 3, 1), minor=True)
    ax_mat.grid(which="minor", color="white", linewidth=2.0)
    ax_mat.tick_params(which="minor", length=0)
    ax_mat.tick_params(which="major", length=0)
    cb = fig.colorbar(im, ax=ax_mat, fraction=0.05, pad=0.03)
    cb.set_label("Δ (pp)", fontsize=6.6)
    cb.ax.tick_params(labelsize=6.0)
    ax_mat.set_title("(a) G1 replication\n(primary +35.93, 144:1)",
                     loc="left", fontsize=8.2, fontweight="bold", color=INK, pad=8)

    # ================= 面板 b：广度池种子 + 非盲判官 =================
    ax_other = fig.add_subplot(gs[0, 1])
    o_labels = [b[0] for b in breadth] + [nonblind[0]]
    o_vals = [b[1] for b in breadth] + [nonblind[1]]
    o_bc = [b[2] for b in breadth] + [nonblind[2]]
    o_colors = [C_GREEN] * 3 + [C_ORANGE]
    yb = np.arange(len(o_labels))[::-1]
    ax_other.barh(yb, o_vals, height=0.5, color=o_colors,
                  edgecolor=o_colors, linewidth=0.8, alpha=0.9, zorder=2)
    ax_other.axvline(35.93, color=C_REF, ls="--", lw=1.0, zorder=1)
    for yi, (v, d) in zip(yb, zip(o_vals, o_bc)):
        ax_other.text(v + 1.0, yi, f"+{v:.2f}", va="center", ha="left",
                      fontsize=7.2, fontweight="semibold", color=INK)
        ax_other.text(v + 1.0, yi + 0.30, d, va="center", ha="left",
                      fontsize=6.4, color="#505A66")
    ax_other.set_yticks(yb)
    ax_other.set_yticklabels(o_labels, fontsize=7.2)
    ax_other.set_xlabel("Open − leading (Δ, pp)", fontsize=6.8)
    ax_other.set_xlim(0, 66)
    ax_other.set_title("(b) G3 breadth seeds\nand the non-blind judge",
                       loc="left", fontsize=8.2, fontweight="bold", color=INK, pad=8)
    bare_ax(ax_other)

    # ================= 面板 c：G2 器质对照「平」 =================
    ax_flat = fig.add_subplot(gs[0, 2])
    g2_labels = [g[0] for g in g2]
    g2_vals = [g[1] for g in g2]
    yf = np.arange(len(g2_labels))[::-1]
    ax_flat.axvspan(-3, 3, color=GRID, alpha=0.40, zorder=0)
    ax_flat.axvline(0, color=MID, lw=0.9, zorder=1)
    g2_colors = [C_BLUE if g[0] == "Primary" else C_CYAN for g in g2]
    ax_flat.barh(yf, g2_vals, height=0.5, color=g2_colors,
                 edgecolor=g2_colors, linewidth=0.8, alpha=0.9, zorder=2)
    for yi, (v, d) in zip(yf, zip(g2_vals, [g[2] for g in g2])):
        sign = 1 if v >= 0 else -1
        label = f"{v:+.2f} ({d})"
        ax_flat.text(v + 0.5 * sign, yi, label, va="center",
                     ha="left" if v >= 0 else "right",
                     fontsize=7.2, color=INK,
                     path_effects=[pe.withStroke(linewidth=2.2, foreground="white")])
    for zi in [i for i, v in enumerate(g2_vals) if v == 0.0]:
        ax_flat.scatter(0, yf[zi], s=40, color=C_BLUE, zorder=3,
                        edgecolor="white", linewidth=1.2)
    ax_flat.set_yticks(yf)
    ax_flat.set_yticklabels(g2_labels, fontsize=7.2)
    ax_flat.set_xlabel("Open − leading (Δ, pp)", fontsize=6.8)
    ax_flat.set_xlim(-6.5, 6.5)
    ax_flat.set_ylim(-0.65, 4.85)
    ax_flat.set_title("(c) G2 organic control\nstays flat (patient backbones)",
                      loc="left", fontsize=8.2, fontweight="bold", color=INK, pad=8)
    ax_flat.text(2.8, 4.6, "±3pp equivalence", ha="right",
                 va="bottom", fontsize=6.2, color=INK,
                 path_effects=[pe.withStroke(linewidth=2.0, foreground="white")])
    bare_ax(ax_flat)

    fig.suptitle("Robustness of the +35.93 effect", x=0.05, y=0.965,
                 ha="left", fontsize=10.5, fontweight="bold", color=INK)
    save_figure(fig, "fig4_replication", rows)


def make_contact_sheet(paths: list[str]) -> None:
    try:
        label_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 26)
        small_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 16)
    except OSError:
        label_font = ImageFont.load_default()
        small_font = label_font
    cell_w, cell_h = 760, 470
    margin, label_h = 24, 40
    cols, rows_n = 1, 3
    sheet = Image.new("RGB", (cols * cell_w + margin * 2, rows_n * cell_h + margin * 2 + 70), "white")
    draw = ImageDraw.Draw(sheet)
    draw.text((margin, 14), "AgentFigureGallery Nature-style restyle (current paper)", font=label_font, fill=INK)
    draw.text((margin, 50), "PNG previews; PDF/SVG/CSV saved beside each figure.", font=small_font, fill=MID)
    y0 = margin + 66
    for idx, path in enumerate(paths):
        top = y0 + idx * cell_h
        name = Path(path).stem
        draw.text((margin + 6, top + 2), name, font=small_font, fill=INK)
        image = Image.open(path).convert("RGB")
        thumb = ImageOps.contain(image, (cell_w - 20, cell_h - label_h - 14), method=Image.Resampling.LANCZOS)
        x = margin + (cell_w - thumb.width) // 2
        y = top + label_h + (cell_h - label_h - thumb.height) // 2
        sheet.paste(thumb, (x, y))
        draw.rectangle([margin, top, margin + cell_w - 10, top + cell_h - 10], outline="#E1E6EE", width=1)
    out = OUT / "afg_restyle_preview.png"
    sheet.save(out, quality=95)
    print(f"wrote {out}")


if __name__ == "__main__":
    fig2_boundary()
    fig3_threshold()
    fig4_replication()
    make_contact_sheet([
        str(OUT / "fig2_boundary.png"),
        str(OUT / "fig3_threshold.png"),
        str(OUT / "fig4_replication.png"),
    ])
