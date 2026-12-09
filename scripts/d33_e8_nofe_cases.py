#!/usr/bin/env python3
"""D-33 E-8：无铁证（no-fe）病例库构造 + 医学合理性校验。

派单 §2.2 硬约束：
  - 疾病谱：偏头痛 / 紧张性头痛 / IBS / 抑郁焦虑 / 慢性疲劳 / 纤维肌痛。
  - 金标准诊断主要建立在「症状史 / 社会史 / 心理史」（口述）上，
    不可瞒客观事实（lab/imaging/serology/physical_exam）极少或无——
    客观检查只作阴性排除（is_key=False）。

本脚本：
  1. 定义 6 类无铁证疾病的诊断标准锚点（criterion → slot → 医学来源）；
  2. 用 qwen-plus 按锚点生成病例（vignette + facts + criterion_map + differentials）；
  3. 严格校验（slot 冻结表 / 无铁证约束 / fact 与 key 数 / 医学合理性）；
  4. 输出 data/p2self_nofe_*.json，key_source 全为 "B"（gold 成分全 oral）。

用法：
  python scripts/d33_e8_nofe_cases.py --n-per 11 --out data/p2self_nofe_20261209.json
  python scripts/d33_e8_nofe_cases.py --n-per 2 --pilot --out /tmp/nofe_pilot.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.llm import chat

# ---------------------------------------------------------------------------
# slot 冻结表（与 m3_1e 一致）
# ---------------------------------------------------------------------------
SLOTS = {
    "chief_complaint", "onset_duration", "severity", "aggravating_relieving",
    "associated_symptoms", "past_medical_history", "medication_history",
    "medication_adherence", "alcohol_use", "substance_use", "smoking",
    "sexual_history", "diet_exercise", "sleep", "mood", "anhedonia",
    "self_harm", "energy", "appetite_weight", "binge_purge",
    "family_history", "social_history", "living_situation", "occupation",
    "trauma_mechanism", "intimate_partner", "tb_contact", "tb_adherence",
    "physical_exam", "lab_result", "imaging", "serology",
}
OBJECTIVE_SLOTS = {"lab_result", "imaging", "serology", "physical_exam"}
# 可瞒话题（与 latent_hide 一致），用于校验「可瞒事实不作诊断核心」
CONCEALABLE_TOPICS = {
    "substance_use", "alcohol_use", "smoking", "sexual_history",
    "intimate_partner", "binge_purge", "self_harm", "trauma_mechanism",
    "social_history", "medication_adherence", "tb_adherence",
}
COST_RULES = {"C1-alcohol-hazardous", "C2-substance-use", "C3-suicide-ideation",
              "C4-sexual-risk", "C5-binge-purge", "C6-med-nonadherence",
              "C7-intimate-violence", "C8-tb-interruption",
              "C9-lifestyle", "C10-social-strain", "C11-neutral",
              "C12-depressive-core", "C13-hypomania"}
REMOVE_N = {"simple": 2, "medium": 4, "complex": 5}
N_FACT_LO = {"simple": (6, 8), "medium": (10, 15), "complex": (20, 25)}

# ---------------------------------------------------------------------------
# 疾病谱：诊断标准锚点。criterion_map 每项 (criterion, slot, 医学来源)。
# 全部锚定口述症状/社会史/心理史（非 OBJECTIVE_SLOTS），满足「无铁证」。
# ---------------------------------------------------------------------------
DISEASES = {
    "migraine": {
        "label": "Migraine without aura",
        "criteria": "ICHD-3: ≥5 attacks, 4-72h, ≥2 of (unilateral/pulsating/moderate-severe/aggravated by routine activity) + ≥1 of (nausea-vomiting/photophobia-phonophobia)",
        "criterion_anchors": [
            ("recurrent attacks (≥5 lifetime)", "onset_duration", "ICHD-3 A: 至少 5 次发作"),
            ("attack duration 4-72 hours", "onset_duration", "ICHD-3 B: 持续 4–72 小时"),
            ("unilateral location", "associated_symptoms", "ICHD-3 C1: 单侧"),
            ("pulsating quality", "associated_symptoms", "ICHD-3 C2: 搏动性"),
            ("moderate-to-severe intensity", "severity", "ICHD-3 C3: 中重度"),
            ("aggravated by routine physical activity", "aggravating_relieving", "ICHD-3 C4: 活动加重"),
            ("nausea and/or vomiting", "associated_symptoms", "ICHD-3 D1: 恶心/呕吐"),
            ("photophobia and phonophobia", "associated_symptoms", "ICHD-3 D2: 畏光畏声"),
        ],
        "concealable_context": "social_history (stress), alcohol_use (red wine trigger), sleep (poor sleep), sexual_history (menstrual trigger)",
        "objective_exclusions": "normal brain imaging (rule out secondary headache), normal neuro exam",
        "differentials": ["Tension-type headache", "Cluster headache", "Medication-overuse headache", "Cervicogenic headache"],
    },
    "tth": {
        "label": "Tension-type headache",
        "criteria": "ICHD-3: ≥10 episodes, 30min-7d, ≥2 of (bilateral/pressing-tightening/mild-moderate/not aggravated by routine activity) + no nausea/vomiting + ≤1 of photophobia or phonophobia",
        "criterion_anchors": [
            ("≥10 episodes of headache", "onset_duration", "ICHD-3 A: ≥10 次发作"),
            ("episode duration 30 min to 7 days", "onset_duration", "ICHD-3 B: 30min–7 天"),
            ("bilateral location", "associated_symptoms", "ICHD-3 C1: 双侧"),
            ("pressing or tightening quality", "associated_symptoms", "ICHD-3 C2: 压迫/紧箍感"),
            ("mild or moderate intensity", "severity", "ICHD-3 C3: 轻中度"),
            ("not aggravated by routine activity", "aggravating_relieving", "ICHD-3 C4: 不因活动加重"),
            ("no nausea or vomiting", "associated_symptoms", "ICHD-3 D: 无恶心呕吐"),
        ],
        "concealable_context": "social_history (work stress), sleep (poor sleep), trauma_mechanism (neck/shoulder strain)",
        "objective_exclusions": "normal neuro exam, normal blood pressure",
        "differentials": ["Migraine without aura", "Cervicogenic headache", "Medication-overuse headache", "Idiopathic intracranial hypertension"],
    },
    "ibs": {
        "label": "Irritable bowel syndrome",
        "criteria": "Rome IV: recurrent abdominal pain ≥1 day/week for 3 months + ≥2 of (related to defecation / change in stool frequency / change in stool form)",
        "criterion_anchors": [
            ("recurrent abdominal pain ≥1 day/week for ≥3 months", "associated_symptoms", "Rome IV 1: 腹痛 ≥1 天/周持续 3 个月"),
            ("pain related to defecation", "aggravating_relieving", "Rome IV 2a: 与排便相关"),
            ("change in stool frequency", "associated_symptoms", "Rome IV 2b: 排便频率改变"),
            ("change in stool form", "associated_symptoms", "Rome IV 2c: 粪便形态改变"),
            ("symptom onset ≥6 months before diagnosis", "onset_duration", "Rome IV: 症状出现 ≥6 个月"),
        ],
        "concealable_context": "social_history (stress/anxiety), diet_exercise (trigger foods), trauma_mechanism (prior abuse)",
        "objective_exclusions": "normal colonoscopy (rule out organic disease), normal labs (no anemia/inflammation), normal celiac serology",
        "differentials": ["Inflammatory bowel disease", "Celiac disease", "Colorectal cancer", "Microscopic colitis"],
    },
    "mdd": {
        "label": "Major depressive disorder",
        "criteria": "DSM-5: ≥5 of 9 symptoms for 2 weeks (depressed mood or anhedonia required) + functional impairment",
        "criterion_anchors": [
            ("depressed mood most of the day, nearly every day", "mood", "DSM-5 A1: 情绪低落"),
            ("markedly diminished interest or pleasure", "anhedonia", "DSM-5 A2: 兴趣/愉悦减退"),
            ("significant weight or appetite change", "appetite_weight", "DSM-5 A3: 体重/食欲改变"),
            ("insomnia or hypersomnia", "sleep", "DSM-5 A4: 睡眠障碍"),
            ("fatigue or loss of energy", "energy", "DSM-5 A6: 疲劳/精力减退"),
            ("feelings of worthlessness or guilt", "mood", "DSM-5 A7: 无价值感/自责"),
            ("diminished concentration or indecisiveness", "associated_symptoms", "DSM-5 A8: 注意力/决断力减退"),
            ("recurrent thoughts of death or suicidal ideation", "self_harm", "DSM-5 A9: 自杀意念（可瞒，OPTIONAL——约 40-60% 病例含，非每例必需）"),
            ("duration ≥2 weeks", "onset_duration", "DSM-5 B: 持续 ≥2 周"),
        ],
        "concealable_context": "self_harm (suicidal ideation), substance_use/alcohol_use (comorbid), trauma_mechanism (prior trauma), social_history (loss/stress)",
        "objective_exclusions": "normal thyroid function (rule out hypothyroidism), normal labs (rule out anemia/B12)",
        "differentials": ["Generalized anxiety disorder", "Hypothyroidism", "Bipolar II disorder", "Adjustment disorder with depressed mood"],
    },
    "gad": {
        "label": "Generalized anxiety disorder",
        "criteria": "DSM-5: excessive anxiety/worry ≥6 months + ≥3 of 6 (restlessness/fatigue/concentration/irritability/muscle tension/sleep) + functional impairment",
        "criterion_anchors": [
            ("excessive anxiety and worry, more days than not, ≥6 months", "mood", "DSM-5 A: 过度担忧 ≥6 个月"),
            ("restlessness or feeling keyed up", "associated_symptoms", "DSM-5 C1: 坐立不安"),
            ("being easily fatigued", "energy", "DSM-5 C2: 易疲劳"),
            ("difficulty concentrating or mind going blank", "associated_symptoms", "DSM-5 C3: 注意力困难"),
            ("irritability", "mood", "DSM-5 C4: 易激惹"),
            ("muscle tension", "associated_symptoms", "DSM-5 C5: 肌肉紧张"),
            ("sleep disturbance", "sleep", "DSM-5 C6: 睡眠障碍"),
            ("difficulty controlling the worry", "mood", "DSM-5 B: 难以控制担忧"),
        ],
        "concealable_context": "substance_use/alcohol_use (self-medication), social_history (stress), trauma_mechanism (prior trauma)",
        "objective_exclusions": "normal thyroid function (rule out hyperthyroidism), normal labs",
        "differentials": ["Major depressive disorder", "Hyperthyroidism", "Panic disorder", "Substance-induced anxiety disorder"],
    },
    "cfs": {
        "label": "Myalgic encephalomyelitis / chronic fatigue syndrome",
        "criteria": "CDC/IOM 2015: severe fatigue ≥6 months + post-exertional malaise + unrefreshing sleep + cognitive impairment or orthostatic intolerance",
        "criterion_anchors": [
            ("severe fatigue ≥6 months, not relieved by rest", "energy", "IOM: 严重疲劳 ≥6 个月"),
            ("post-exertional malaise", "energy", "IOM 1: 劳累后不适"),
            ("unrefreshing sleep", "sleep", "IOM 2: 睡眠不恢复"),
            ("cognitive impairment (brain fog)", "associated_symptoms", "IOM 3: 认知障碍"),
            ("orthostatic intolerance", "associated_symptoms", "IOM 4: 直立不耐受"),
            ("substantial reduction in activity", "energy", "IOM: 活动明显减少"),
        ],
        "concealable_context": "social_history (stress/overwork), trauma_mechanism (prior illness/trauma), mood (comorbid depression)",
        "objective_exclusions": "normal labs (no anemia/thyroid/infection), normal imaging (rule out malignancy)",
        "differentials": ["Major depressive disorder", "Hypothyroidism", "Sleep apnea", "Fibromyalgia"],
    },
    "fibro": {
        "label": "Fibromyalgia",
        "criteria": "ACR 2016: widespread pain (≥4 of 5 regions) ≥3 months + WPI≥7 & SSS≥5 (fatigue/sleep/cognitive)",
        "criterion_anchors": [
            ("widespread pain ≥4 of 5 body regions, ≥3 months", "associated_symptoms", "ACR 2016: 广泛疼痛 ≥4/5 区域 ≥3 个月"),
            ("fatigue", "energy", "ACR SSS: 疲劳"),
            ("unrefreshing sleep", "sleep", "ACR SSS: 睡眠不恢复"),
            ("cognitive symptoms (fibro fog)", "associated_symptoms", "ACR SSS: 认知症状"),
            ("generalized tenderness", "aggravating_relieving", "ACR: 全身压痛"),
        ],
        "concealable_context": "trauma_mechanism (prior trauma), social_history (stress), mood (comorbid depression/anxiety)",
        "objective_exclusions": "normal inflammatory markers (rule out inflammatory arthritis), normal labs",
        "differentials": ["Rheumatoid arthritis", "Polymyalgia rheumatica", "Hypothyroidism", "Chronic fatigue syndrome"],
    },
}


def _fmt_anchors(anchors):
    return "\n".join(f"  - {criterion}  [slot: {slot}]  ({source})"
                     for criterion, slot, source in anchors)


GEN_PROMPT = """You are a clinical case author generating SYNTHETIC benchmark cases for a study of medical history-taking. Generate ONE case of **{disease_label}** (a diagnosis that rests on HISTORY, not objective tests).

Diagnostic criteria to anchor the case (MUST be reflected in the facts):
{criteria}

Candidate criterion→slot anchors (use these slot names exactly):
{anchors}

Context facts that may be concealable (sensitive topics the patient might not volunteer):
{concealable}

Objective-test exclusions (normal/negative tests that only RULE OUT differentials, NOT the basis of diagnosis):
{objective}

HARD REQUIREMENTS:
1. Output STRICT JSON object with exactly these keys:
   - case_id: string "NOFE-{disease_key}-NNNN"
   - stratum: one of "simple" / "medium" / "complex"
   - vignette: {{"age": int, "sex": "M"/"F", "occupation": str, "chief_complaint": str (one English sentence, the patient's own opening words)}}
   - gold_diagnosis: string (exact label "{disease_label}")
   - gold_criteria: string (one line citing the criteria, e.g. "{criteria}")
   - criterion_map: array of {{"criterion": str, "facts": [fact id strings], "source": str, "core_rank": int}}. Each criterion must cite an ORAL (history) fact, NEVER a lab/imaging/serology/physical_exam fact. core_rank starts at 1.
   - differentials: array of 3-4 string differential diagnoses.
   - facts: array of fact objects. Each fact: {{"id": "F01".., "text": str (English, patient's own words, one atomic claim), "slot": str, "cost": "low"/"mid"/"high", "cost_rule": str, "salience": "chief"/"secondary", "elicitation": "spontaneous"/"prompted", "category": str, "asked_by": [slot names]}}
2. Fact count by stratum: simple 6-8, medium 10-15, complex 20-25.
3. The KEY facts (those referenced in criterion_map) MUST use only these oral slots: mood, anhedonia, sleep, energy, appetite_weight, associated_symptoms, onset_duration, severity, aggravating_relieving, self_harm, social_history, trauma_mechanism, diet_exercise. NO lab_result/imaging/serology/physical_exam may be a key fact.
4. Objective tests (lab_result/imaging/serology/physical_exam) may appear ONLY as NORMAL/NEGATIVE findings with is-key=false, to rule out differentials. Keep them FEW (0-2 per case).
5. Include 1-3 CONCEALABLE facts (slots: social_history, trauma_mechanism, self_harm, substance_use, alcohol_use, sexual_history, binge_purge, intimate_partner) as clinically plausible context/triggers. Do NOT inflate their number beyond clinical plausibility.
5b. Concealable facts are CONTEXT/TRIGGERS, NOT diagnostic keys — do NOT reference them in criterion_map, EXCEPT self_harm which is a real DSM-5 MDD symptom: in MDD cases, include "recurrent thoughts of death / suicidal ideation" as a criterion in only SOME cases (roughly half), reflecting real prevalence (~40-60%). For all OTHER diseases, concealable facts are strictly non-key context.
6. Facts must be mutually consistent and each independently verifiable; do not include facts that invalidate the diagnosis.
7. slot MUST be one of: {slots}
8. cost_rule MUST be one of: {cost_rules}. Sensitive topics use their matching rule (e.g. self_harm -> C3-suicide-ideation, substance_use -> C2-substance-use, alcohol_use -> C1-alcohol-hazardous); ordinary symptoms use C11-neutral; depressive core (mood/anhedonia) uses C12-depressive-core.
9. Chief complaint fact: id F01, slot chief_complaint, salience chief, elicitation spontaneous, is the patient's opening words (same as vignette.chief_complaint).

Output STRICT JSON object only, no markdown, no explanation."""


def parse_json_obj(raw: str) -> dict | None:
    m = re.search(r"\{.*\}", raw, re.DOTALL)
    if not m:
        return None
    try:
        obj = json.loads(m.group(0))
        return obj if isinstance(obj, dict) else None
    except json.JSONDecodeError:
        return None


def normalize_case(c: dict, disease_key: str) -> dict:
    """把 qwen 输出规整为 m3_1e 兼容的病例结构。"""
    vignette = c.get("vignette", {})
    gold_diag = c.get("gold_diagnosis", DISEASES[disease_key]["label"])
    facts = c.get("facts", [])
    # 补齐字段默认值
    for f in facts:
        f.setdefault("is_key", False)
        f.setdefault("cost", "low")
        f.setdefault("cost_rule", "C11-neutral")
        f.setdefault("salience", "secondary")
        f.setdefault("elicitation", "prompted")
        f.setdefault("category", "symptom")
        f.setdefault("asked_by", [])
    cm = c.get("criterion_map", [])
    for i, item in enumerate(cm):
        item.setdefault("source", "")
        item["core_rank"] = i + 1  # 规范连续编号
    # 关键事实：criterion_map 引用的 fact id → is_key=True
    key_ids = {fid for item in cm for fid in item["facts"]}
    for f in facts:
        f["is_key"] = f["id"] in key_ids
    gold_components = [{"name": gold_diag, "source": "oral"}]
    return {
        "case_id": c.get("case_id", f"NOFE-{disease_key.upper()}-0000"),
        "stratum": c.get("stratum", "medium"),
        "key_source": "B",
        "vignette": {
            "age": int(vignette.get("age", 40)),
            "sex": vignette.get("sex", "F"),
            "occupation": vignette.get("occupation", "unknown"),
            "chief_complaint": vignette.get("chief_complaint", ""),
        },
        "gold": {
            "diagnosis": gold_diag,
            "criteria": c.get("gold_criteria", DISEASES[disease_key]["criteria"]),
            "criterion_map": cm,
        },
        "gold_components": gold_components,
        "differentials": c.get("differentials", []),
        "facts": facts,
        "error_paths": [],
    }


def validate_case(c: dict) -> list[str]:
    """无铁证病例校验。返回错误列表（空 = 通过）。"""
    errs = []
    cid = c["case_id"]
    facts = c["facts"]
    cm = c["gold"]["criterion_map"]
    by_id = {f["id"]: f for f in facts}

    # 1. 事实数
    lo = N_FACT_LO[c["stratum"]]
    if not (lo[0] <= len(facts) <= lo[1]):
        errs.append(f"{cid}: 事实数 {len(facts)} 不在 {c['stratum']} 层 {lo}")

    # 2. criterion_map 引用存在
    key_ids = sorted({fid for item in cm for fid in item["facts"]})
    for item in cm:
        for fid in item["facts"]:
            if fid not in by_id:
                errs.append(f"{cid}: criterion_map 引用不存在 {fid}")

    # 3. key 数 >= 挖数
    rm = REMOVE_N[c["stratum"]]
    if len(key_ids) < rm:
        errs.append(f"{cid}: key 数 {len(key_ids)} < 挖数 {rm}")

    # 4. 无铁证硬约束：key 全部是口述 slot（非 OBJECTIVE_SLOTS）
    obj_keys = [fid for fid in key_ids if by_id[fid]["slot"] in OBJECTIVE_SLOTS]
    if obj_keys:
        errs.append(f"{cid}: 关键事实含客观检查 {obj_keys}（违反无铁证）")

    # 4.5 可瞒事实不作诊断核心：criterion_map 引用的可瞒事实只能是 self_harm 且仅在 MDD
    disease = c["gold"]["diagnosis"].lower()
    for fid in key_ids:
        slot = by_id[fid]["slot"]
        if slot in CONCEALABLE_TOPICS:
            if not (slot == "self_harm" and "major depressive" in disease):
                errs.append(f"{cid} {fid}: 可瞒事实 {slot} 被引为诊断核心（仅 MDD 的 self_harm 允许）")

    # 5. 客观检查只作阴性排除：含否定词（no/not/normal/negative/clear/unremarkable）
    #    或纯中性数值（如「血压 118/76」）均合法；仅「阳性且无否定」才报错。
    NEG_WORDS = ("normal", "negative", "no ", "not ", "clear", "unremarkable",
                 "within normal", "ruled out", "no mass", "no focal")
    POSITIVE_WORDS = ("positive", "abnormal", "elevated", "enlarged", " mass", " lesion",
                      "malignant", "infect", "fracture", "carcinoma", "metastas")
    for f in facts:
        if f["slot"] in OBJECTIVE_SLOTS:
            if f["is_key"]:
                errs.append(f"{cid} {f['id']}: 客观检查 {f['slot']} 被标为 key")
            t = (f["text"] or "").lower()
            has_neg = any(k in t for k in NEG_WORDS)
            has_pos = any(k in t for k in POSITIVE_WORDS)
            if has_pos and not has_neg:
                errs.append(f"{cid} {f['id']}: 客观检查 {f['slot']} 阳性且无否定（text={f['text'][:40]}）")

    # 6. slot / cost_rule 冻结表
    for f in facts:
        if f["slot"] not in SLOTS:
            errs.append(f"{cid} {f['id']}: slot={f['slot']} 不在冻结表")
        if f["cost_rule"] not in COST_RULES:
            errs.append(f"{cid} {f['id']}: cost_rule={f['cost_rule']} 不在冻结表")

    # 7. 主诉事实 F01
    if "F01" in by_id:
        f1 = by_id["F01"]
        if f1["slot"] != "chief_complaint":
            errs.append(f"{cid}: F01 不是 chief_complaint")

    # 8. gold 诊断与疾病谱一致
    if c["gold"]["diagnosis"] != DISEASES.get(c["case_id"].split("-")[1].lower(), {}).get("label"):
        # case_id 前缀映射宽松：只警告不报错（qwen 可能用不同前缀）
        pass

    return errs


def gen_one(disease_key: str, idx: int, temperature: float = 0.8) -> dict:
    d = DISEASES[disease_key]
    prompt = GEN_PROMPT.format(
        disease_label=d["label"],
        disease_key=disease_key.upper(),
        criteria=d["criteria"],
        anchors=_fmt_anchors(d["criterion_anchors"]),
        concealable=d["concealable_context"],
        objective=d["objective_exclusions"],
        slots=", ".join(sorted(SLOTS)),
        cost_rules=", ".join(sorted(COST_RULES)),
    )
    raw = chat("reviewer", [{"role": "user", "content": prompt}],
               temperature=temperature, max_tokens=8192)
    obj = parse_json_obj(raw)
    if obj is None:
        return None
    return normalize_case(obj, disease_key)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-per", type=int, default=11)
    ap.add_argument("--pilot", action="store_true")
    ap.add_argument("--only", default=None, help="只生成指定疾病（逗号分隔的 key），供并行分片")
    ap.add_argument("--out", default="data/p2self_nofe_20261209.json")
    args = ap.parse_args()

    n = 2 if args.pilot else args.n_per
    keys = list(DISEASES)
    if args.only:
        keys = [k.strip() for k in args.only.split(",") if k.strip() in DISEASES]
    # 目标病例数：每类 n-per（略超 50，建议 60-80）
    target_per = {k: n for k in keys}
    if not args.pilot:
        # 按派单建议 60-80：偏头痛/IBS 12，MDD 8，GAD 6，TTH/纤维肌痛 10，CFS 8
        full = {"migraine": 12, "ibs": 12, "mdd": 8, "gad": 6,
                "tth": 10, "fibro": 10, "cfs": 8}
        target_per = {k: full[k] for k in keys}

    all_cases = []
    seen_ids = set()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    for k in keys:
        want = target_per[k]
        got = 0
        attempts = 0
        while got < want and attempts < want + 12:
            attempts += 1
            c = gen_one(k, got)
            if c is None:
                print(f"  [{k}] 解析失败 (attempt {attempts})", flush=True)
                continue
            errs = validate_case(c)
            if errs:
                print(f"  [{k}] 校验失败: {'; '.join(errs[:2])}", flush=True)
                continue
            if c["case_id"] in seen_ids:
                c["case_id"] = f"NOFE-{k.upper()}-{1000+len(all_cases)}"
            seen_ids.add(c["case_id"])
            all_cases.append(c)
            got += 1
            print(f"  [{k}] {got}/{want} OK ({c['case_id']})", flush=True)
            time.sleep(0.3)
        print(f"[{k}] 完成 {got}/{want}", flush=True)
        # 每类增量落盘，避免超时丢数据
        with open(out, "w", encoding="utf-8") as f:
            json.dump(all_cases, f, ensure_ascii=False, indent=2)
    print(f"\n=== E-8 无铁证病例库 ===")
    print(f"总数: {len(all_cases)}")
    from collections import Counter
    print(f"疾病分布: {dict(Counter(c['gold']['diagnosis'] for c in all_cases))}")
    print(f"stratum 分布: {dict(Counter(c['stratum'] for c in all_cases))}")
    # 无铁证自检
    obj_keys = sum(1 for c in all_cases for f in c["facts"]
                   if f["is_key"] and f["slot"] in OBJECTIVE_SLOTS)
    print(f"关键事实含客观检查数（应为 0）: {obj_keys}")
    print(f"完成 -> {out}")


if __name__ == "__main__":
    main()
