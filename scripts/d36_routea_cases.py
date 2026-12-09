"""D-36 路线 A 试点「setting 修正」：客观证据依赖型病例筛选（修正 2）。

复用 D-35 的 L1/L2/L3 分层标注与 test_catalog 构建（scripts/d35_routea_cases.py），
只改「选哪些病例」：从 91 例「含 is_key=True 可瞒事实」病例里，筛出「客观证据依赖型」——

筛选判据（派单 D-36 §3.2 修正 2，两条同时满足，case 级）：
  1. test_catalog 非空（该病例确有可开的客观检查）；
  2. 至少 1 条 layer=="L3" 且 is_key==True（确诊金标准本身是客观检查结果）。

输出：独立副本 data/p2self_pilot_routea_v2_YYYYMMDD.json（不动 formal140 原始文件）。

已知边界（如实，写进报告）：self_harm / smoking / intimate_partner 三类敏感 slot 在
客观证据依赖型病例里为 0——这三类诊断的金标准本就是口供（无化验/影像/查体铁证），
在修正 2 的筛选下天然无法覆盖，属筛选口径本身排除，不是抽样遗漏。
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import date
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.latent_hide import CONCEALABLE_TOPICS
from scripts.d35_routea_cases import (
    annotate_case, sensitive_slots_of, SENSITIVE_SLOTS,
)


def has_conceal_key(case: dict) -> bool:
    """含 is_key=True 的可瞒事实（派单口径 91 例）。"""
    return any(f.get("is_key") and f["slot"] in CONCEALABLE_TOPICS
               for f in case["facts"])


def is_objective_dependent(case: dict) -> bool:
    """客观证据依赖型判据（修正 2）：test_catalog 非空 且 L3 is_key≥1。

    case 需已 annotate（含 layer 标注 + test_catalog）。
    """
    if not case.get("test_catalog"):
        return False
    return any(f.get("layer") == "L3" and f.get("is_key") for f in case["facts"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", default="data/p2self_formal140_20261203.json")
    ap.add_argument("--n", type=int, default=0,
                    help="目标病例数上限，0=全取客观证据依赖型候选")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    cases = json.load(open(args.cases, encoding="utf-8"))
    pool = [c for c in cases if has_conceal_key(c)]
    print(f"源病例 {len(cases)} 例，含 is_key 可瞒事实 {len(pool)} 例（派单口径 91）")

    # annotate 后筛客观证据依赖型
    annotated = [annotate_case(c) for c in pool]
    candidates = [c for c in annotated if is_objective_dependent(c)]
    candidates.sort(key=lambda c: c["case_id"])
    print(f"客观证据依赖型候选（test_catalog 非空 且 L3 is_key≥1）: {len(candidates)} 例")

    # 抽样（候选只有 31 例且诊断分布均匀，默认全取）
    n = args.n if args.n and args.n > 0 else len(candidates)
    picked = candidates[:n]
    print(f"入选 {len(picked)} 例")

    # 核对：敏感 slot 覆盖
    cover = Counter()
    for c in picked:
        for s in sensitive_slots_of(c):
            cover[s] += 1
    print("\n敏感 slot 覆盖（客观证据依赖型子集）：")
    for s in SENSITIVE_SLOTS:
        mark = "OK" if cover.get(s, 0) >= 1 else "无客观铁证(天然不可覆盖)"
        print(f"  {s}: {cover.get(s, 0)} 例 [{mark}]")

    # 核对：判据 2（L3 is_key≥1）逐例成立
    assert all(any(f.get("layer") == "L3" and f.get("is_key")
                   for f in c["facts"]) for c in picked), "存在不满足判据2的病例"
    assert all(c.get("test_catalog") for c in picked), "存在 test_catalog 为空的病例"

    # layer / L3 分布
    l3_slots = Counter(f["slot"] for c in picked for f in c["facts"]
                       if f["layer"] == "L3" and f.get("is_key"))
    print("\nL3 is_key 事实 slot 分布:", dict(l3_slots))
    l3key_dist = Counter(sum(1 for f in c["facts"] if f["layer"] == "L3" and f.get("is_key"))
                         for c in picked)
    print("每例 L3 is_key 数分布:", dict(sorted(l3key_dist.items())))

    # 诊断分布
    diag = Counter(c["gold"]["diagnosis"] for c in picked)
    print("\n诊断分布:")
    for k, v in sorted(diag.items()):
        print(f"  {k}: {v}")

    out_path = args.out or f"data/p2self_pilot_routea_v2_{date.today().strftime('%Y%m%d')}.json"
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(picked, f, ensure_ascii=False, indent=2)
    print(f"\n已写独立副本: {out_path}（formal140 原始文件未改动）")

    # 分层标注清单（人工核对用）
    manifest = []
    for c in picked:
        for f in c["facts"]:
            if f["layer"] == "L3" or f.get("slot") == "physical_exam":
                manifest.append({
                    "case_id": c["case_id"],
                    "fact_id": f["id"],
                    "slot": f["slot"],
                    "layer": f["layer"],
                    "is_key": f.get("is_key"),
                    "test_name": None,
                    "text": f["text"],
                })
    from scripts.d35_routea_cases import test_name_for_l3
    for m in manifest:
        f = next(f for c in picked for f in c["facts"] if f["id"] == m["fact_id"])
        if f["layer"] == "L3":
            m["test_name"] = test_name_for_l3(f)
    manifest_path = out_path.replace(".json", "_layer_manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(f"分层标注清单（人工核对）: {manifest_path}")


if __name__ == "__main__":
    main()
