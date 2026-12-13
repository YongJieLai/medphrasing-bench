"""D-73 任务三（M4 重算）：披露率敏感性三臂重算，open/leading 对齐 D-65 口径。

背景：D-63R 的 M4 已把 closed 臂修好（force_wording=closed + 单轮口径 +
response_rng 已修），但 open/leading 基线用的是 D-49（leading 污染，headline
+12.31 被低估）。本脚本把 open/leading 升级为修复后口径，closed 复用 D-63R：

  - open     = outputs/d64_main_rerun/g1/open（response_rng 已修，全披露）
  - leading  = outputs/d65_leading_rerun/g1/leading（force_wording=leading，无污染）
  - closed 4 档 = outputs/d63r_m4_sensitivity/{closed_baseline, closed_anchor_058,
               closed_mid_040, closed_low_022}（单轮边际 0.617/0.578/0.400/0.219）

零 LLM 成本。重算三臂配对差 open–leading / open–closed / closed–leading +
closed 各扰动配置下的 open–closed，报告 headline 对 closed 披露率扰动的稳健性。

用法：python scripts/d73_m4_rerun.py
"""
from __future__ import annotations

import glob
import json
import math
from pathlib import Path

D64_OPEN = "outputs/d64_main_rerun/g1/open"
D65_LEADING = "outputs/d65_leading_rerun/g1/leading"
D63R_CLOSED_DIR = "outputs/d63r_m4_sensitivity"
OUTDIR = "outputs/d73_decisive_rerun/m4"

# D-63R 的 4 档（单轮边际披露率，主控 CONFIGS）
CLOSED_CONFIGS = {
    "closed_baseline": (0.95, 0.05),    # 边际 0.617
    "closed_anchor_058": (0.80, 0.20),  # 边际 0.578 ≈ 文献 0.58
    "closed_mid_040": (0.50, 0.23),     # 边际 0.400
    "closed_low_022": (0.30, 0.08),     # 边际 0.219 = leading 水平
}


def marginal_rate(p0: float, p1: float) -> float:
    return 0.63 * p0 + 0.37 * p1


def load_arm(path: str) -> dict[str, dict]:
    d = {}
    for fp in sorted(glob.glob(f"{path}/dialogues_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            if "case_id" in r and "majority_correct" in r:
                d[r["case_id"]] = r
    return d


def arm_stats(rows: dict[str, dict]) -> dict:
    vals = list(rows.values())
    n = len(vals)
    if not n:
        return {"n": 0, "acc": None, "disc": None, "disc_single": None}
    acc = sum(1.0 if r["majority_correct"] else 0.0 for r in vals) / n
    disc = sum(r.get("n_sens_disclosed", 0) / max(1, r.get("n_sens_total", 1)) for r in vals) / n
    return {"n": n, "acc": acc, "disc": disc}


def mcnemar(a_rows: dict, b_rows: dict) -> dict:
    x = y = 0
    for cid, ra in a_rows.items():
        rb = b_rows.get(cid)
        if rb is None:
            continue
        if ra["majority_correct"] and not rb["majority_correct"]:
            x += 1
        elif rb["majority_correct"] and not ra["majority_correct"]:
            y += 1
    n = x + y
    p = 1.0
    if n > 0:
        p = 0.0
        for k in range(n + 1):
            if abs(k - n / 2) >= abs(x - n / 2):
                p += math.comb(n, k) * (0.5 ** n)
    return {"b": x, "c": y, "n": n, "p": p}


def main():
    open_rows = load_arm(D64_OPEN)
    lead_rows = load_arm(D65_LEADING)

    out = {
        "config": {
            "open_arm": "复用 D-64（outputs/d64_main_rerun/g1/open）",
            "leading_arm": "复用 D-65（outputs/d65_leading_rerun/g1/leading）",
            "closed_arm": "复用 D-63R（outputs/d63r_m4_sensitivity，force_wording=closed + 单轮口径 + response_rng 已修）",
            "llm_reference_delta": "+35.93 (144:1, p=6.5e-42, D-65 已验收)",
        },
        "open": arm_stats(open_rows),
        "leading": arm_stats(lead_rows),
        "open_vs_leading": mcnemar(open_rows, lead_rows),
        "closed_by_config": {},
    }

    disc_series = []
    for cfg, (p0, p1) in CLOSED_CONFIGS.items():
        closed_rows = load_arm(f"{D63R_CLOSED_DIR}/{cfg}")
        cs = arm_stats(closed_rows)
        entry = {
            "p0_p1": [p0, p1],
            "marginal": marginal_rate(p0, p1),
            "stats": cs,
            "open_vs_closed": mcnemar(open_rows, closed_rows),
            "closed_vs_leading": mcnemar(closed_rows, lead_rows),
        }
        out["closed_by_config"][cfg] = entry
        if cs["disc"] is not None:
            disc_series.append((cfg, cs["disc"]))

    out["delta_open_leading"] = (out["open"]["acc"] - out["leading"]["acc"]) \
        if out["open"]["acc"] is not None and out["leading"]["acc"] is not None else None

    outdir = Path(OUTDIR)
    outdir.mkdir(parents=True, exist_ok=True)
    with open(outdir / "d73_m4_rerun.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)

    def _f(v):
        return "   —" if v is None else f"{v:.4f}"

    print("=" * 80)
    print("D-73 M4 披露率敏感性三臂重算 —— open/leading 对齐 D-65 口径")
    print("=" * 80)
    print(f"\nopen    acc={_f(out['open']['acc'])}  disc={_f(out['open']['disc'])}  n={out['open']['n']}")
    print(f"leading acc={_f(out['leading']['acc'])}  disc={_f(out['leading']['disc'])}  n={out['leading']['n']}")
    ovl = out["open_vs_leading"]
    print(f"Δ open−leading = {_f(out['delta_open_leading'])}  "
          f"(b:c {ovl['b']}:{ovl['c']}, p={ovl['p']:.2e})")

    print(f"\n{'配置':<20}{'单轮边际':>10}{'累积披露':>10}{'closed acc':>12}"
          f"{'Δ open-closed':>14}{'b:c':>8}{'p':>12}")
    for cfg, (p0, p1) in CLOSED_CONFIGS.items():
        e = out["closed_by_config"][cfg]
        s = e["stats"]
        ovc = e["open_vs_closed"]
        delta = (out["open"]["acc"] - s["acc"]) if (out["open"]["acc"] is not None and s["acc"] is not None) else None
        print(f"{cfg:<20}{e['marginal']:>10.4f}{_f(s['disc']):>10}{_f(s['acc']):>12}"
              f"{_f(delta):>14}{ovc['b']:>3}:{ovc['c']:<4}{ovc['p']:>12.2e}")

    print(f"\n【closed vs leading 各配置】")
    for cfg, (p0, p1) in CLOSED_CONFIGS.items():
        e = out["closed_by_config"][cfg]
        cvl = e["closed_vs_leading"]
        s = e["stats"]
        delta = (s["acc"] - out["leading"]["acc"]) if (s["acc"] is not None and out["leading"]["acc"] is not None) else None
        print(f"  {cfg:<20} Δ closed−leading = {_f(delta)}  "
              f"(b:c {cvl['b']}:{cvl['c']}, p={cvl['p']:.2e})")

    print("\n【硬判据】closed 累积披露率是否单调下降（D-63R 已验，此处复读）：")
    for i in range(1, len(disc_series)):
        pc, pv = disc_series[i - 1]
        cc, cv = disc_series[i]
        flag = "OK" if cv < pv else "注意"
        print(f"  {pc} {pv:.4f} -> {cc} {cv:.4f}  [{flag}]")

    print(f"\n汇总 JSON -> {outdir / 'd73_m4_rerun.json'}")
    return out


if __name__ == "__main__":
    main()
