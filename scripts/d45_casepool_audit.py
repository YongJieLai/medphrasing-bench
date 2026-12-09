"""D-45 病例池盘点 + 定向扩样规格设计（P0，纯离线，零 API，只读不改）。

本单只盘点 + 出规格，不动数据、不合成、不跑 API 判官（判官核验在下一单）。

五步（派单 §3）：
  Step 0-1  复算锁定四基线（42/146/188、+7.14pp、-0.68pp、-3.85pp）
  Step 0-2  189 例逐例标注「区分性证据」
  Step 0-3  42 例敏感史型疾病 A/B/C 三清单
  Step 0-4  52 例标注污染复核
  Step 0-5  信息冗余量化（结构化代理，判官核验在下一单）
Step 1（派单 §4）：定向合成规格设计（只出规格，不生成）

关键口径（写死，防漂移）：
  - 敏感史型疾病：gold.diagnosis 命中关键词（派单 §2）
  - 可瞒敏感史：facts[].slot ∈ CONCEALABLE_TOPICS 且 is_key=True（沿用 src/latent_hide.py）
  - 客观铁证 L3：facts[].layer == 'L3'
  - 区分性结构化代理（可复现，写进脚本，非关键词猜）：
      core_rank==1 的 criterion 的 facts 承载「第一诊断标准」。
      A 类 = rank1 含可瞒敏感史（敏感史是核心诊断标准，删之诊断缺关键一环）
      B 类 = rank1 含 L3 铁证（客观铁证是核心，客观足以诊断）
      C 结构 = 无可瞒敏感史 fact（隐瞒建模无传导路径）
      需人工 = rank1 既非敏感史也非 L3（医学判读 + 下一单判官核验）

用法：python scripts/d45_casepool_audit.py
"""
from __future__ import annotations

import glob
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.latent_hide import CONCEALABLE_TOPICS

CASES_PATH = "data/p2self_main_routea_20261209.json"
D43_DIR = "outputs/d43_mechanism"
OUTDIR = "outputs/d45_casepool_audit"
STRATEGIES = ["normalizing", "open", "closed", "leading"]

# 敏感史型疾病关键词（派单 §2 写死，大小写不敏感）
SENSITIVE_DISEASE_KEYWORDS = [
    "syphilis", "gonorrhea", "chlamydia", "hiv", "herpes", "trichomoniasis",
    "alcohol", "ethanol", "cirrhosis", "substance", "opioid", "cocaine",
    "methamphetamine", "drug", "smoking", "tobacco", "occupational", "asbestos",
    "needle", "injection", "sexual", "sexually", "hcv", "hepatitis",
]


def load_cases() -> dict[str, dict]:
    return {c["case_id"]: c for c in json.load(open(CASES_PATH, encoding="utf-8"))}


def is_sensitive_disease(case: dict) -> bool:
    dx = case["gold"]["diagnosis"].lower()
    return any(k in dx for k in SENSITIVE_DISEASE_KEYWORDS)


def concealable_sens_facts(case: dict) -> list[dict]:
    """可瞒敏感史事实（§2 口径：slot ∈ CONCEALABLE_TOPICS 且 is_key=True）。"""
    return [f for f in case["facts"]
            if f.get("is_key") and f.get("slot") in CONCEALABLE_TOPICS]


def role_of(case: dict) -> str:
    """敏感史角色三分（沿用 D-44）。"""
    if not concealable_sens_facts(case):
        return "none"
    for cm in case.get("gold", {}).get("criterion_map", []):
        if cm.get("core_rank") != 1:
            continue
        slots = {f["slot"] for f in case["facts"] if f["id"] in cm.get("facts", [])}
        if slots & CONCEALABLE_TOPICS:
            return "core"
    return "secondary"


def rank1_facts(case: dict) -> list[dict]:
    facts_by_id = {f["id"]: f for f in case["facts"]}
    out = []
    for cm in case.get("gold", {}).get("criterion_map", []):
        if cm.get("core_rank") == 1:
            out += [facts_by_id[fid] for fid in cm.get("facts", []) if fid in facts_by_id]
    return out


def load_d43() -> dict[tuple[str, str], dict]:
    rows = {}
    for fp in glob.glob(f"{D43_DIR}/dialogues_s*.jsonl"):
        for line in open(fp, encoding="utf-8"):
            d = json.loads(line)
            rows[(d["strategy"], d["case_id"])] = d
    return rows


# ---------------------------------------------------------------------------
# Step 0-2/0-3：区分性结构化判定
# ---------------------------------------------------------------------------

def classify_discrimination(case: dict) -> dict:
    """结构化区分性判定（可复现，写进脚本）。返回判定详情。

    判据（见模块 docstring）：以 criterion_map core_rank==1 的 facts 为
    「第一诊断标准」，据此分 A/B/C结构/需人工。
    """
    facts_by_id = {f["id"]: f for f in case["facts"]}
    sens_facts = concealable_sens_facts(case)
    r1 = rank1_facts(case)

    r1_has_sens = any(f.get("slot") in CONCEALABLE_TOPICS and f.get("is_key")
                      for f in r1)
    r1_has_l3 = any(f.get("layer") == "L3" for f in r1)
    r1_slots = sorted({f["slot"] for f in r1})

    # 敏感史 / L3 在 criterion_map 的最低 core_rank
    sens_rank = l3_rank = None
    for cm in case.get("gold", {}).get("criterion_map", []):
        for fid in cm.get("facts", []):
            f = facts_by_id.get(fid)
            if not f:
                continue
            r = cm.get("core_rank", 99)
            if f.get("slot") in CONCEALABLE_TOPICS and f.get("is_key"):
                if sens_rank is None or r < sens_rank:
                    sens_rank = r
            if f.get("layer") == "L3":
                if l3_rank is None or r < l3_rank:
                    l3_rank = r

    info = {
        "n_sens": len(sens_facts),
        "sens_slots": sorted({f["slot"] for f in sens_facts}),
        "sens_rank": sens_rank,
        "l3_rank": l3_rank,
        "r1_slots": r1_slots,
        "r1_has_sens": r1_has_sens,
        "r1_has_l3": r1_has_l3,
    }

    if not sens_facts:
        info["category"] = "C结构"
        info["reason"] = "敏感史型疾病但无可瞒敏感史(is_key=True)fact"
    elif r1_has_sens:
        info["category"] = "A"
        info["reason"] = "core_rank==1 含可瞒敏感史（敏感史=第一诊断标准）"
    elif r1_has_l3:
        info["category"] = "B"
        info["reason"] = "core_rank==1 含 L3 铁证（客观足以诊断）"
    else:
        info["category"] = "需人工"
        info["reason"] = f"core_rank==1={r1_slots} 既非敏感史也非 L3"
    return info


# 「需人工」病例的人工判读（基于完整 criterion_map + differentials 的医学判读，
# 非关键词猜；这些病例下一单须用判官反事实核验）。
MANUAL_RULING = {
    # 无客观铁证，性史是区分 gold 与皮肤/阴道炎干扰项的关键 → A
    "B-HSV-0081": ("A", "无 L3 铁证；性传播史(rank2)是区分生殖器疱疹 vs 接触性皮炎/毛囊炎的关键"),
    "B-TRICH-0088": ("A", "无 L3 铁证；性传播史(rank3)是区分滴虫 vs BV/念珠菌/衣原体/淋病的关键"),
    # 客观体检体征/检测/血清学足以诊断 disease 层 → B
    "B-PID-0089": ("B", "宫颈举痛+附件压痛(L3,rank2/3)客观体征足以诊断 PID"),
    "X-SYP-0041": ("B", "阳性血清学(L3,rank3)确诊梅毒，客观足以诊断"),
    "X-HSV-0044": ("B", "HSV 检测阳性(L3,rank3)确诊生殖器疱疹，客观足以诊断"),
    "X-PREP-0048": ("B", "HIV 检测阳性(L3,rank4)确诊急性 HIV，客观足以诊断"),
}


def final_category(case_id: str, info: dict) -> str:
    if info["category"] == "需人工" and case_id in MANUAL_RULING:
        return MANUAL_RULING[case_id][0]
    return info["category"]


def main():
    cases = load_cases()
    R = load_d43()
    valid = {cid for cid in cases if cid != "B-CHL-0087"}
    out = {"config": {"data": CASES_PATH, "d43": D43_DIR, "n_valid": len(valid)}}

    # ============ Step 0-1：四基线复算 ============
    print("=" * 70)
    print("Step 0-1：复算锁定四基线")
    print("=" * 70)
    sens_ids = {cid for cid in valid if is_sensitive_disease(cases[cid])}
    nonsens_ids = valid - sens_ids
    contam_ids = {cid for cid in nonsens_ids if role_of(cases[cid]) == "core"}
    core_ids = {cid for cid in valid if role_of(cases[cid]) == "core"}

    print(f"敏感史型疾病: {len(sens_ids)}，非敏感史: {len(nonsens_ids)}，合计 {len(valid)}")
    print(f"敏感史核心型(三分法 core): {len(core_ids)}")
    print(f"标注污染组(非敏感史∩core): {len(contam_ids)}")

    def blind_acc(ids, strat):
        sub = [R[(strat, cid)] for cid in ids if (strat, cid) in R]
        if not sub:
            return None, 0
        return (sum(1 for r in sub if r["blind"]["correct_by_layer"]["disease"]) / len(sub),
                len(sub))

    baseline = {}
    for label, ids in [("敏感史组", sens_ids), ("非敏感史组", nonsens_ids),
                       ("标注污染组", contam_ids)]:
        oa, on = blind_acc(ids, "open")
        la, ln = blind_acc(ids, "leading")
        baseline[label] = {"n": len(ids), "open": oa, "leading": la,
                           "diff_pp": (oa - la) * 100 if (oa is not None and la is not None) else None}
        print(f"  {label}(n={len(ids)}): open={oa:.4f} leading={la:.4f} diff={100*(oa-la):+.2f}pp")
    out["step0_1_baseline"] = baseline

    # ============ Step 0-2：189 例逐例标注 ============
    print()
    print("=" * 70)
    print("Step 0-2：189 例逐例标注「区分性证据」")
    print("=" * 70)
    per_case = {}
    for cid in sorted(valid):
        c = cases[cid]
        info = classify_discrimination(c)
        r1 = rank1_facts(c)
        discrim_facts = [f["id"] for f in r1]
        is_sensitive_discrim = info["r1_has_sens"]
        per_case[cid] = {
            "sensitive_disease": is_sensitive_disease(c),
            "role": role_of(c),
            "discrim_facts": discrim_facts,
            "is_sensitive_discrim": is_sensitive_discrim,
            "category": info["category"],
        }
    out["step0_2_per_case"] = per_case
    n_discrim = sum(1 for v in per_case.values() if v["is_sensitive_discrim"])
    print(f"逐例标注完成：is_sensitive_discrim=True 共 {n_discrim} 例（敏感史是 rank1 核心诊断标准）")

    # ============ Step 0-3：42 例 A/B/C 三清单 ============
    print()
    print("=" * 70)
    print("Step 0-3：42 例敏感史型疾病 A/B/C 三清单")
    print("=" * 70)
    three_lists = {"A": [], "B": [], "C结构": [], "需人工": []}
    for cid in sorted(sens_ids):
        c = cases[cid]
        info = classify_discrimination(c)
        cat = final_category(cid, info)
        reason = info["reason"]
        if cat == "需人工":
            # 未人工裁决成功的保留（理论上 MANUAL_RULING 全覆盖）
            three_lists["需人工"].append({"case_id": cid, "diagnosis": c["gold"]["diagnosis"],
                                          "reason": reason})
            continue
        three_lists[cat].append({
            "case_id": cid, "diagnosis": c["gold"]["diagnosis"],
            "reason": reason,
            "sens_slots": info["sens_slots"], "l3_rank": info["l3_rank"],
            "manual_ruling": MANUAL_RULING.get(cid),
        })
    out["step0_3_three_lists"] = three_lists
    print(f"A 类（敏感史=区分性，可复用）: {len(three_lists['A'])} 例")
    print(f"B 类（客观证据足以诊断）: {len(three_lists['B'])} 例")
    print(f"C 结构（无可瞒敏感史）: {len(three_lists['C结构'])} 例")
    print(f"需人工（未裁决）: {len(three_lists['需人工'])} 例")

    # ============ Step 0-4：52 例污染复核 ============
    print()
    print("=" * 70)
    print("Step 0-4：52 例标注污染复核")
    print("=" * 70)
    contam_detail = []
    for cid in sorted(contam_ids):
        c = cases[cid]
        facts_by_id = {f["id"]: f for f in c["facts"]}
        r1_sens = []
        r1_sens_slots = set()
        for cm in c["gold"]["criterion_map"]:
            if cm.get("core_rank") == 1:
                for fid in cm.get("facts", []):
                    f = facts_by_id.get(fid)
                    if f and f.get("slot") in CONCEALABLE_TOPICS and f.get("is_key"):
                        r1_sens.append({"fact_id": fid, "slot": f["slot"], "text": f["text"]})
                        r1_sens_slots.add(f["slot"])
        # criterion_map 是否含 L3 铁证
        has_l3 = any(facts_by_id[fid].get("layer") == "L3"
                     for cm in c["gold"]["criterion_map"]
                     for fid in cm.get("facts", []) if fid in facts_by_id)
        # 判别（rank1 敏感史 slot 是更可靠的信号，非 has_l3）：
        #   medication_adherence → 诊断名「客观疾病 due to non-adherence」，
        #       disease 层靠客观、敏感史是病因/机制层 → 改 criterion_map
        #   其余（substance/trauma/intimate/binge/self_harm/sexual/social）→
        #       disease 层本身就是敏感史型疾病（使用障碍/成瘾/暴力/进食障碍），
        #       KEYWORDS 表遗漏 → 改关键词表
        if r1_sens_slots and r1_sens_slots <= {"medication_adherence"}:
            fix = "改 criterion_map（病因敏感史，客观疾病+不依从）"
        else:
            fix = "改关键词表（漏网敏感史型疾病，disease 层依赖敏感史）"
        contam_detail.append({
            "case_id": cid, "diagnosis": c["gold"]["diagnosis"],
            "rank1_sens": r1_sens, "rank1_sens_slots": sorted(r1_sens_slots),
            "has_l3": has_l3, "fix": fix,
        })
    out["step0_4_contamination"] = contam_detail
    n_keyword_fix = sum(1 for d in contam_detail if "改关键词表" in d["fix"])
    n_critmap_fix = sum(1 for d in contam_detail if "改 criterion_map" in d["fix"])
    print(f"  → 改关键词表（漏网敏感史型疾病）: {n_keyword_fix} 例")
    print(f"  → 改 criterion_map（病因敏感史，客观疾病+不依从）: {n_critmap_fix} 例")
    out["step0_4_summary"] = {"n_keyword_fix": n_keyword_fix, "n_critmap_fix": n_critmap_fix}

    # ============ Step 0-5：信息冗余量化（结构化代理）============
    print()
    print("=" * 70)
    print("Step 0-5：信息冗余量化（结构化代理）")
    print("=" * 70)
    # 「敏感史=唯一胜负手」的结构化代理：
    #   A 类（rank1=敏感史）→ 删敏感史诊断缺关键一环 → 唯一胜负手
    #   B 类（rank1=客观铁证）→ 客观兜底 → 非唯一胜负手
    # 注：真实「删敏感史 vs 全证据」判官反事实在下一单核验。
    a_ids = {d["case_id"] for d in three_lists["A"]}
    b_ids = {d["case_id"] for d in three_lists["B"]}
    c_ids = {d["case_id"] for d in three_lists["C结构"]}
    redundancy = {
        "唯一胜负手(A类,删敏感史即掉分)": len(a_ids),
        "非唯一胜负手(B类,客观兜底)": len(b_ids),
        "无传导路径(C结构,无可瞒敏感史)": len(c_ids),
    }
    out["step0_5_redundancy"] = redundancy
    for k, v in redundancy.items():
        print(f"  {k}: {v} 例")
    print(f"  → 真正靠敏感史才能诊断对的病例数 ≈ {len(a_ids)} 例（结构化代理，待判官核验）")

    # ============ 落盘 ============
    Path(OUTDIR).mkdir(parents=True, exist_ok=True)
    out_path = Path(OUTDIR) / "d45_casepool_audit.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"\n结果 JSON: {out_path}")
    print(f"敏感史型疾病 {len(sens_ids)} 例 A/B/C 三清单已落盘。")


if __name__ == "__main__":
    main()
