"""D-37 E-11 审计：机制正确性（判据 1）。

1. 判据 1a：L3 铁证只经开单返回，患者口供（阶段一）不得说出 L3 铁证文本。
2. 判据 1b：8 维打分逐 turn 落盘完整（openness/leadingness/multi_barreled/
   follow_up/question_form/back_chunk/normalizing/frame）。
3. 判据 1c：隐瞒响应（response_decisions）逐 turn 落盘。
4. 判据 1d：order_test 命中一致性（test_revealed ⊆ test_catalog[test_canonical]）。

离线可跑，输出 outputs/d37_main/d37_audit.json。
"""
from __future__ import annotations

import glob
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

OUTDIR = Path("outputs/d37_main")
CASES_PATH = "data/p2self_main_routea_20261209.json"

DIMS_8 = ["openness", "leadingness", "multi_barreled", "follow_up",
          "question_form", "back_chunk", "normalizing", "frame"]


def load_cases():
    return {c["case_id"]: c for c in json.load(open(CASES_PATH, encoding="utf-8"))}


def load_rows(arm: str) -> dict[str, dict]:
    rows = {}
    for f in sorted(OUTDIR.glob(f"{arm}/dialogues_{arm}_s*.jsonl")):
        for line in open(f, encoding="utf-8"):
            line = line.strip()
            if line:
                d = json.loads(line)
                rows[d["case_id"]] = d
    return rows


def audit():
    cases = load_cases()
    p1 = load_rows("phase1")

    # ---- 判据 1a：L3 铁证不得出现在阶段一 items_said（患者口供）----
    n_l3_leak = 0
    leak_detail = []
    for cid, d in p1.items():
        facts = cases.get(cid, {}).get("facts", [])
        l3_ids = {f["id"] for f in facts if f.get("layer") == "L3"}
        for t in d.get("turns", []):
            for fid in t.get("items_said", []):
                if fid in l3_ids:
                    n_l3_leak += 1
                    leak_detail.append({"case": cid, "fact": fid, "turn": t.get("turn")})

    # ---- 判据 1b：8 维打分逐 turn 落盘完整 ----
    n_turns = 0
    dims_missing = Counter()
    for cid, d in p1.items():
        for t in d.get("turns", []):
            if "tags" not in t:
                continue
            n_turns += 1
            for dim in DIMS_8:
                if t["tags"].get(dim) is None:
                    dims_missing[dim] += 1

    # ---- 判据 1c：隐瞒响应逐 turn 落盘（response_decisions 存在）----
    n_with_rd = 0
    n_rd = 0
    for cid, d in p1.items():
        has_rd = False
        for t in d.get("turns", []):
            rds = t.get("response_decisions", [])
            if rds:
                has_rd = True
                n_rd += len(rds)
        if has_rd:
            n_with_rd += 1

    # ---- 判据 1d：order_test 命中一致性（A/B1 臂）----
    n_mismatch = 0
    mismatch_detail = []
    for arm in ("A", "B1"):
        rows = load_rows(arm)
        for cid, d in rows.items():
            catalog = cases.get(cid, {}).get("test_catalog", {})
            for t in d.get("turns", []):
                if t.get("action") != "order_test":
                    continue
                canonical = t.get("test_canonical")
                revealed = set(t.get("test_revealed", []))
                if canonical and canonical in catalog:
                    expected = set(catalog[canonical])
                    if not revealed.issubset(expected):
                        n_mismatch += 1
                        mismatch_detail.append({
                            "case": cid, "arm": arm, "canonical": canonical,
                            "extra": sorted(revealed - expected),
                        })

    out = {
        "n_phase1_dialogues": len(p1),
        "n_turns_with_tags": n_turns,
        "judge_1a_l3_leak": {"n": n_l3_leak, "detail": leak_detail[:10]},
        "judge_1b_dims_missing": dict(dims_missing),
        "judge_1c_response_decisions": {
            "n_dialogues_with_rd": n_with_rd, "n_rd_total": n_rd},
        "judge_1d_order_mismatch": {
            "n": n_mismatch, "detail": mismatch_detail[:10]},
        "verdict": {
            "1a_l3_zero_leak": n_l3_leak == 0,
            "1b_dims_complete": sum(dims_missing.values()) == 0,
            "1c_response_logged": n_with_rd > 0,
            "1d_order_consistent": n_mismatch == 0,
        },
    }
    with open(OUTDIR / "d37_audit.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)

    print("=== D-37 E-11 审计（判据 1 机制正确性）===")
    print(f"阶段一对话数: {out['n_phase1_dialogues']}, 问句 turn 数: {n_turns}")
    print(f"\n1a L3 铁证泄漏到口供: {n_l3_leak} → "
          f"{'✅ 通过' if out['verdict']['1a_l3_zero_leak'] else '❌ 不通过'}")
    print(f"1b 8 维落盘缺失: {dict(dims_missing)} → "
          f"{'✅ 通过' if out['verdict']['1b_dims_complete'] else '❌ 不通过'}")
    print(f"1c response_decisions: {n_with_rd} 对话 / {n_rd} 条 → "
          f"{'✅ 通过' if out['verdict']['1c_response_logged'] else '❌ 不通过'}")
    print(f"1d order_test 命中不一致: {n_mismatch} → "
          f"{'✅ 通过' if out['verdict']['1d_order_consistent'] else '❌ 不通过'}")
    print(f"\n审计 JSON: {OUTDIR}/d37_audit.json")


if __name__ == "__main__":
    audit()
