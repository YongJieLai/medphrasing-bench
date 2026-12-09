"""D-37 E-10（离线）：formal + expand 全集信息三分层（L1/L2/L3 + test_catalog）。

复用 `scripts/d35_routea_cases.py` 的 annotate_case（L1/L2/L3 分层 + 检查结果库），
对 formal 全 140 例 + expand 全量做分层，输出独立副本 + 分层清单，不动原始文件。

判据（派单 E-10）：
  - 每条 lab_result/imaging/serology 事实必须全进 L3；
  - physical_exam 按 classify_layer 的「专业关键词」判据 fact 级拆分；
  - 每例生成 test_catalog。
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.d35_routea_cases import (
    annotate_case,
    classify_layer,
    test_name_for_l3,
)

SOURCES = {
    "formal140": "data/p2self_formal140_20261203.json",
    "expand": "data/p2self_expand_20261208.json",
}

OBJECTIVE_SLOTS = {"lab_result", "imaging", "serology"}


def build_manifest(cases: list[dict]) -> list[dict]:
    """生成分层清单：所有 L3 事实 + 所有 physical_exam 事实（fact 级拆分核对）。"""
    manifest = []
    for c in cases:
        for f in c["facts"]:
            layer = f.get("layer")
            if layer == "L3" or f["slot"] == "physical_exam":
                manifest.append({
                    "case_id": c["case_id"],
                    "fact_id": f["id"],
                    "slot": f["slot"],
                    "layer": layer,
                    "is_key": f.get("is_key"),
                    "test_name": test_name_for_l3(f) if layer == "L3" else None,
                    "text": f["text"],
                })
    return manifest


def process(name: str, src: str, date_str: str) -> dict:
    cases = json.load(open(src, encoding="utf-8"))
    annotated = [annotate_case(c) for c in cases]

    out_path = f"data/p2self_{name}_routea_{date_str}.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(annotated, f, ensure_ascii=False, indent=2)

    manifest = build_manifest(annotated)
    manifest_path = f"data/p2self_{name}_routea_{date_str}_layer_manifest.json"
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    # 判据核对
    layer_cnt = Counter(f["layer"] for c in annotated for f in c["facts"])
    l3_slots = Counter(f["slot"] for c in annotated for f in c["facts"]
                       if f["layer"] == "L3")
    # 判据 1：客观检查 slot 全部进 L3
    obj_not_l3 = [f for c in annotated for f in c["facts"]
                  if f["slot"] in OBJECTIVE_SLOTS and f["layer"] != "L3"]
    # physical_exam fact 级拆分
    pe_l2 = pe_l3 = 0
    for c in annotated:
        for f in c["facts"]:
            if f["slot"] == "physical_exam":
                if f["layer"] == "L3":
                    pe_l3 += 1
                else:
                    pe_l2 += 1
    n_cat = sum(len(c["test_catalog"]) for c in annotated)
    n_l3_key = sum(1 for c in annotated for f in c["facts"]
                   if f["layer"] == "L3" and f.get("is_key"))

    return {
        "name": name,
        "n_cases": len(annotated),
        "out": out_path,
        "manifest": manifest_path,
        "layer_dist": dict(layer_cnt),
        "l3_slots": dict(l3_slots),
        "objective_not_l3": len(obj_not_l3),
        "pe_l2": pe_l2,
        "pe_l3": pe_l3,
        "n_test_names": n_cat,
        "n_l3_key": n_l3_key,
    }


def main():
    date_str = date.today().strftime("%Y%m%d")
    print(f"=== D-37 E-10 全集信息三分层（日期 {date_str}）===\n")
    results = {}
    for name, src in SOURCES.items():
        r = process(name, src, date_str)
        results[name] = r
        print(f"[{name}] 病例数 {r['n_cases']}")
        print(f"  layer 分布（全部事实）: {r['layer_dist']}")
        print(f"  L3 事实 slot 分布: {r['l3_slots']}")
        print(f"  客观检查未进 L3（应 0）: {r['objective_not_l3']}")
        print(f"  physical_exam fact 级拆分: L2={r['pe_l2']} L3={r['pe_l3']}")
        print(f"  检查结果库检查名数（跨全例）: {r['n_test_names']}")
        print(f"  L3 且 is_key=True 事实数: {r['n_l3_key']}")
        print(f"  副本: {r['out']}")
        print(f"  manifest: {r['manifest']}")
        print()

    # 汇总 json
    summary = {
        "date": date_str,
        "sources": SOURCES,
        "results": results,
        "verdict_objective_all_l3": all(
            r["objective_not_l3"] == 0 for r in results.values()),
    }
    sum_path = f"outputs/d37_main/e10_layer_summary.json"
    Path(sum_path).parent.mkdir(parents=True, exist_ok=True)
    with open(sum_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2, default=str)
    print(f"汇总: {sum_path}")
    print(f"\n判据「客观检查全进 L3」: "
          f"{'✅ 通过' if summary['verdict_objective_all_l3'] else '❌ 不通过'}")


if __name__ == "__main__":
    main()
