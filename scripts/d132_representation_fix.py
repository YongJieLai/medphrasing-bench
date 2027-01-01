#!/usr/bin/env python3
"""D-132 任务 1：修复 nonblind 合并口径 + 重算表示效应。

根因：D-130 analyze() 任务 C nonblind 把 331 例旧结果错用 OLD_G1（盲判官 d64/d65），
导致 open 0.9950 / leading 0.6884 混搭值（贴盲判官）。修复：旧 331 例改用
outputs/d68_replication/nonblind/{arm}（非盲判官逐例，398 例含 majority_correct）。

合并口径：331（d68 非盲旧逐例）+ 67（D-130 新跑非盲 target）= 398。
盲 baseline 固定 D-128 修正后 G1：open 0.9975 / leading 0.6683 / Δ=+32.91 点。
表示效应 = 非盲 gap − 盲 gap。
"""
from __future__ import annotations

import glob
import json
from math import comb
from pathlib import Path

OUTDIR = Path("outputs/d130_secondary_unification")
REP = OUTDIR / "representation"
RULEFIX_PATH = "data/p2self_d48_deep_rulefix.json"
TARGET_DX = {"Gambling disorder", "Bulimia nervosa"}

D68_NONBLIND = {
    "open": "outputs/d68_replication/nonblind/open",
    "leading": "outputs/d68_replication/nonblind/leading",
}
BUGGY_OLD = {
    "open": "outputs/d64_main_rerun/g1/open",
    "leading": "outputs/d65_leading_rerun/g1/leading",
}
# 盲 baseline（D-128 修正后 G1，主控固定）
BLIND_BASELINE = {"open": 0.9975, "leading": 0.6683, "gap_points": 32.91}


def load_dir(path: str) -> dict:
    d = {}
    for fp in sorted(glob.glob(path + "/*.jsonl")):
        if fp.split("/")[-1].startswith("disc"):
            continue
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if "case_id" in r and "majority_correct" in r:
                d[r["case_id"]] = r
    return d


def target_ids() -> set[str]:
    return {c["case_id"] for c in json.load(open(RULEFIX_PATH, encoding="utf-8"))
            if c["gold"]["diagnosis"] in TARGET_DX}


def acc(rows: dict) -> float:
    return sum(r["majority_correct"] for r in rows.values()) / len(rows)


def mcnemar(a: dict, b: dict):
    bb = cc = 0
    for cid in a:
        if cid in b:
            x, y = a[cid]["majority_correct"], b[cid]["majority_correct"]
            if x and not y:
                bb += 1
            elif y and not x:
                cc += 1
    n = bb + cc
    p = 1.0 if n == 0 else 2 * sum(comb(n, i) for i in range(min(bb, cc) + 1)) / 2 ** n
    return bb, cc, p


def merge(old_dir: str, new_dir: str, tids: set[str]) -> dict:
    old = load_dir(old_dir)
    m = {cid: r for cid, r in old.items() if cid not in tids}
    m.update(load_dir(new_dir))
    return m


def main():
    tids = target_ids()
    result = {"target_n": len(tids), "blind_baseline": BLIND_BASELINE,
              "arms": {}, "representation_effect_points": None}

    for arm in ["open", "leading"]:
        buggy = merge(BUGGY_OLD[arm], str(REP / "nonblind" / arm), tids)
        fixed = merge(D68_NONBLIND[arm], str(REP / "nonblind" / arm), tids)

        # 落盘 398 合并逐例
        out_fp = REP / "nonblind" / arm / "merged_398.jsonl"
        with open(out_fp, "w", encoding="utf-8") as f:
            for cid in sorted(fixed):
                f.write(json.dumps(fixed[cid], ensure_ascii=False) + "\n")

        result["arms"][arm] = {
            "buggy_acc": round(acc(buggy), 6),
            "fixed_acc": round(acc(fixed), 6),
            "n": len(fixed),
        }

    o = result["arms"]["open"]
    l = result["arms"]["leading"]
    fixed_o = merge(D68_NONBLIND["open"], str(REP / "nonblind" / "open"), tids)
    fixed_l = merge(D68_NONBLIND["leading"], str(REP / "nonblind" / "leading"), tids)
    bb, cc, p = mcnemar(fixed_o, fixed_l)
    gap_points = (o["fixed_acc"] - l["fixed_acc"]) * 100
    effect = gap_points - BLIND_BASELINE["gap_points"]
    result["nonblind_gap_points"] = round(gap_points, 2)
    result["nonblind_gap"] = {"b": bb, "c": cc, "p": p}
    result["representation_effect_points"] = round(effect, 2)

    # 写 summary.json（nonblind 子项；matched 由任务 2 补齐）
    summary_path = REP / "summary.json"
    summary = {}
    if summary_path.exists():
        summary = json.load(open(summary_path, encoding="utf-8"))
    summary["nonblind"] = {
        "open_acc": o["fixed_acc"], "leading_acc": l["fixed_acc"],
        "n_open": o["n"], "n_leading": l["n"],
        "gap_points": round(gap_points, 2), "b": bb, "c": cc, "p": p,
        "blind_baseline_gap_points": BLIND_BASELINE["gap_points"],
        "representation_effect_points": round(effect, 2),
    }
    json.dump(summary, open(summary_path, "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)

    # 明细报告
    (REP / "nonblind_fix_report.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    print("=== nonblind 旧值(buggy) → 新值(fixed) ===")
    print(f"{'臂':<10}{'旧acc(盲判官混搭)':>18}{'新acc(非盲)':>15}{'N':>6}")
    for arm in ["open", "leading"]:
        a = result["arms"][arm]
        print(f"{arm:<10}{a['buggy_acc']:>18.4f}{a['fixed_acc']:>15.4f}{a['n']:>6}")
    print(f"\n非盲 gap = open - leading = +{gap_points:.2f} 点 (b:c={bb}:{cc}, p={p:.2e})")
    print(f"盲 baseline gap = +{BLIND_BASELINE['gap_points']:.2f} 点 (open {BLIND_BASELINE['open']} / leading {BLIND_BASELINE['leading']})")
    print(f"表示效应 = 非盲 gap - 盲 gap = +{effect:.2f} 点")
    print(f"\nsummary.json + merged_398.jsonl + nonblind_fix_report.json 已落盘")


if __name__ == "__main__":
    main()
