#!/usr/bin/env python3
"""D-131 任务 1 —— replication 9 个非 gpt 单元格合并口径修复。

D-130 的 d130_analyze.py 任务 B 把 judge/clinician/patient 三种替换的 9 个
非 gpt 单元格（qwen-plus/deepseek-chat/glm-4-plus）统一用 d64/d65 主设置作为
"旧结果"，导致 331 例未受影响病例实际未切换角色。本脚本按 D-131 派单 §二
的正确口径修复：每个单元格的 331 例复用**对应 switched-role 旧逐例结果**，
67 例 target（gambling 34 + bulimia 33）用 D-130 新跑结果，重新合并并重算
Δ/b:c/McNemar p。

离线汇总，不调用 LLM。产出：
- outputs/d130_secondary_unification/replication/merged_summary.json（修正后，覆盖）
- outputs/d130_secondary_unification/replication/merge_fix_report.json（旧值→新值对照）
"""
import json
import math
from pathlib import Path

OUTDIR = Path("outputs/d130_secondary_unification")
RULEFIX = "data/p2self_d48_deep_rulefix.json"
TARGET_DX = {"Gambling disorder", "Bulimia nervosa"}
NON_GPT = ["qwen-plus", "deepseek-chat", "glm-4-plus"]

# 正确口径：每个单元格对应 switched-role 旧逐例结果（旧映射 398 例，open/leading 子目录）
CORRECT_OLD = {
    ("judge", "qwen-plus"):      "outputs/d68_replication/multijudge/qwen-plus",
    ("judge", "deepseek-chat"):  "outputs/d68_replication/multijudge/deepseek-chat",
    ("judge", "glm-4-plus"):     "outputs/d115_glm_judge/multijudge/glm-4-plus",
    ("clinician", "qwen-plus"):      "outputs/d68_replication/backbone",
    ("clinician", "deepseek-chat"):  "outputs/d113_clinician_deepseek/backbone",
    ("clinician", "glm-4-plus"):     "outputs/d117_clinician_glm/backbone",
    ("patient", "qwen-plus"):     "outputs/d114_patient_qwenplus/g1",
    ("patient", "deepseek-chat"): "outputs/d83_patient_backbone/g1",
    ("patient", "glm-4-plus"):    "outputs/d119_patient_glm/g1",
}

# 主设置（错误旧结果，用于对照报告，不复用进修复后合并）
MAIN_OLD = {
    "open": "outputs/d64_main_rerun/g1/open",
    "leading": "outputs/d65_leading_rerun/g1/leading",
}


def target_ids():
    return {c["case_id"] for c in json.load(open(RULEFIX, encoding="utf-8"))
            if c["gold"]["diagnosis"] in TARGET_DX}


def load_dir(path, key="case_id"):
    """读取目录下所有 *.jsonl（跳过 disc_cache 与 .response），按 key 去重（后写覆盖）。"""
    d = {}
    p = Path(path)
    if not p.is_dir():
        return d
    for fp in sorted(p.glob("*.jsonl")):
        if fp.name.startswith("disc") or fp.name.endswith(".response"):
            continue
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if key in r:
                d[r[key]] = r
    return d


def rows_with_mc(rows):
    return {cid: r for cid, r in rows.items() if "majority_correct" in r}


def acc(rows):
    if not rows:
        return 0.0, 0
    return sum(1.0 for r in rows.values() if r["majority_correct"]) / len(rows), len(rows)


def mcnemar(a, b):
    bb = cc = 0
    for cid, x in a.items():
        y = b.get(cid)
        if y is None:
            continue
        if x and not y:
            bb += 1
        elif y and not x:
            cc += 1
    n = bb + cc
    p = 1.0
    if n > 0:
        p = 0.0
        for k in range(n + 1):
            prob = math.comb(n, k) * (0.5 ** n)
            if abs(k - n / 2) >= abs(bb - n / 2):
                p += prob
    return {"b": bb, "c": cc, "n": n, "p": p}


def merge_cell(old_dir, new_dir, tids):
    """旧落盘剔除 target，替换为新落盘 target；返回 (merged, reused_n, new_n)。"""
    old = rows_with_mc(load_dir(old_dir))
    reused_n = sum(1 for cid in old if cid not in tids)
    merged = {cid: r for cid, r in old.items() if cid not in tids}
    new = rows_with_mc(load_dir(new_dir))
    merged.update(new)
    return merged, reused_n, len(new)


def cell_summary(old_open_dir, old_lead_dir, new_open_dir, new_lead_dir, tids):
    o_rows, old_o_n, new_o_n = merge_cell(old_open_dir, new_open_dir, tids)
    l_rows, old_l_n, new_l_n = merge_cell(old_lead_dir, new_lead_dir, tids)
    oa, on = acc(o_rows)
    la, ln = acc(l_rows)
    ob = {cid: r["majority_correct"] for cid, r in o_rows.items()}
    lb = {cid: r["majority_correct"] for cid, r in l_rows.items()}
    m = mcnemar(ob, lb)
    return {
        "open_acc": round(oa, 6), "n_open": on,
        "leading_acc": round(la, 6), "n_leading": ln,
        "delta": round(oa - la, 6),
        "b": m["b"], "c": m["c"], "p": m["p"],
        "old_reused": old_o_n, "new_target": new_o_n,
    }


def main():
    tids = target_ids()
    print(f"target case_ids: {len(tids)}")

    # 先读 D-130 旧 final_summary（混搭旧值，格式 {"open":{"acc":..},"leading":{..},"delta":..}）做对照
    # 注意：不能读 merged_summary.json（本脚本会覆盖它，二次运行会读到自己写回的修正值）
    old_summary = {}
    old_path = OUTDIR / "final_summary.json"
    if old_path.exists():
        old_summary = json.load(open(old_path, encoding="utf-8"))

    fixed = {}
    report = {"target_n": len(tids), "cells": {}}
    for cell in ["judge", "clinician", "patient"]:
        for model in NON_GPT:
            base_old = CORRECT_OLD[(cell, model)]
            new_base = OUTDIR / "replication" / cell / model
            s = cell_summary(
                f"{base_old}/open", f"{base_old}/leading",
                str(new_base / "open"), str(new_base / "leading"), tids)
            key = f"replication_{cell}_{model}"
            fixed[key] = s
            old_v = old_summary.get(key, {})
            # 归一化为可对照字段
            old_norm = {
                "open_acc": (old_v.get("open") or {}).get("acc"),
                "leading_acc": (old_v.get("leading") or {}).get("acc"),
                "delta": old_v.get("delta"),
                "b": old_v.get("b"), "c": old_v.get("c"), "p": old_v.get("p"),
            }
            report["cells"][key] = {
                "old_mixed": old_norm,
                "fixed": s,
                "old_result_source": base_old,
            }
            print(f"{cell}/{model}: open={s['open_acc']:.4f}/{s['n_open']} "
                  f"leading={s['leading_acc']:.4f}/{s['n_leading']} "
                  f"Δ={s['delta']:+.4f} (b:c {s['b']}:{s['c']}, p={s['p']:.3e}) "
                  f"[复用 {s['old_reused']} + 新 {s['new_target']}]")

    # gpt-4o 三格保持占位（任务 2 另行全量重跑）
    for cell in ["judge", "clinician", "patient"]:
        fixed[f"replication_{cell}_gpt-4o"] = {
            "status": "pending_re-run", "reason": "D-131 任务 2 全量重跑 398 例",
        }

    # 写修正后 merged_summary（覆盖 D-130 混搭版）
    with open(old_path, "w", encoding="utf-8") as f:
        json.dump(fixed, f, ensure_ascii=False, indent=2)

    report["fixed"] = fixed
    with open(OUTDIR / "replication" / "merge_fix_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print(f"\n修正后 merged_summary -> {old_path}")
    print(f"对照报告 -> {OUTDIR / 'replication' / 'merge_fix_report.json'}")


if __name__ == "__main__":
    main()
