#!/usr/bin/env python3
"""D-131 任务 2 收尾：合并 3 个 gpt-4o 单元格结果到 merged_summary.json。

- 全量 398 例逐例结果已在 outputs/d130_secondary_unification/replication/{cell}/gpt-4o/{arm}/per_case_s0.jsonl
- 口径与任务 1 的非 gpt 格一致：open/leading 各 N=398，Δ=(b−c)/N，McNemar 精确双侧 p
- 额外计算 clinician/patient 的敏感槽披露率（sum(n_sens_disclosed)/sum(n_sens_total)），作为因果链证据
"""
from __future__ import annotations

import json
from math import comb
from pathlib import Path

OUTDIR = Path("outputs/d130_secondary_unification/replication")
CELLS = ["judge", "clinician", "patient"]


def load(path: str) -> dict:
    rows = {}
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        r = json.loads(line)
        if "case_id" in r and "fatal_error" not in r:
            rows[r["case_id"]] = r
    return rows


def mcnemar_p(b: int, c: int) -> float:
    if b == c:
        return 1.0
    n = b + c
    m = min(b, c)
    return 2 * sum(comb(n, i) for i in range(m + 1)) / 2 ** n


def disclosure_rate(rows: dict) -> float:
    tot = sum(r.get("n_sens_total", 0) for r in rows.values())
    if tot == 0:
        return 0.0
    return sum(r.get("n_sens_disclosed", 0) for r in rows.values()) / tot


def cell_summary(cell: str) -> dict:
    o = load(str(OUTDIR / cell / "gpt-4o" / "open" / "per_case_s0.jsonl"))
    l = load(str(OUTDIR / cell / "gpt-4o" / "leading" / "per_case_s0.jsonl"))
    ao = sum(1 for r in o.values() if r.get("majority_correct")) / len(o)
    al = sum(1 for r in l.values() if r.get("majority_correct")) / len(l)
    b = sum(1 for cid in o if o[cid].get("majority_correct") and not l[cid].get("majority_correct"))
    c = sum(1 for cid in o if not o[cid].get("majority_correct") and l[cid].get("majority_correct"))
    s = {
        "open_acc": round(ao, 6),
        "n_open": len(o),
        "leading_acc": round(al, 6),
        "n_leading": len(l),
        "delta": round((b - c) / len(o), 6),
        "b": b,
        "c": c,
        "p": mcnemar_p(b, c),
        "old_reused": 0,
        "new_target": len(o),
        "model": "gpt-4o",
    }
    if cell in ("clinician", "patient"):
        s["sens_disclosure_open"] = round(disclosure_rate(o), 6)
        s["sens_disclosure_leading"] = round(disclosure_rate(l), 6)
    return s


def main():
    report = {}
    for cell in CELLS:
        report[f"replication_{cell}_gpt-4o"] = cell_summary(cell)

    # 写回 merged_summary.json，替换 pending_re-run 占位
    merged_path = OUTDIR / "merged_summary.json"
    merged = json.load(open(merged_path, encoding="utf-8"))
    for k, v in report.items():
        merged[k] = v
    json.dump(merged, open(merged_path, "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)

    # 单独落 gpt-4o 明细报告
    (OUTDIR / "gpt4o_merge_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    # 打印 12 格完整对照（9 非 gpt + 3 gpt-4o）
    print("=" * 108)
    print(f"{'单元格':<26}{'open':>8}{'leading':>9}{'Δ':>9}{'b:c':>9}  {'p':>9}")
    print("-" * 108)
    order = ["judge", "clinician", "patient"]
    models = ["qwen-plus", "deepseek-chat", "glm-4-plus", "gpt-4o"]
    for cell in order:
        for m in models:
            k = f"replication_{cell}_{m}"
            v = merged.get(k)
            if not v or "status" in v:
                continue
            print(f"{cell+'/'+m:<26}{v['open_acc']:>8.4f}{v['leading_acc']:>9.4f}"
                  f"{v['delta']:>+9.4f}{str(v['b'])+':'+str(v['c']):>9}  {v['p']:.1e}")
    print("-" * 108)
    print("gpt-4o 披露率（clinician/patient）：")
    for cell in ["clinician", "patient"]:
        v = report[f"replication_{cell}_gpt-4o"]
        print(f"  {cell}: open={v['sens_disclosure_open']:.4f}  "
              f"leading={v['sens_disclosure_leading']:.4f}")


if __name__ == "__main__":
    main()
