"""D-35 路线 A 试点：病例改造（信息三分层 L1/L2/L3 + 检查结果库）。

不依赖外部 API，可离线运行、可审计、可复现（固定 seed）。

背景（派单 §1.2）：现有模型把铁证（lab_result/imaging/serology/physical_exam）
建模成「患者能主动说的事实」，导致诊断不依赖「口供引导检查」，敏感史边际价值被稀释。
本脚本只做一件事：把铁证从「患者口供」里拆出来，进「检查结果库」，只能开单返回。

三层定义（派单 §2）：
  L1 主诉：chief_complaint，开场患者主动说（保持）。
  L2 口供：病史/症状/社会史/敏感史（含 is_key=True 的可瞒事实），问诊问到才答（保持）。
  L3 铁证：lab_result / imaging / serology + physical_exam 里「医生查体/仪器才能发现」
           的客观发现，只能 Order test 命中返回。

physical_exam 的 fact 级拆分判据（派单 §2.2）：「这句话患者会不会主动说？」
  - 患者能自述的体征（肿胀/疼痛/皮疹/分泌物/发热/出血等第一人称主观感知）→ L2；
  - 医生查体/仪器才能发现的客观发现（听诊/叩诊/反射/步态/ECG/血氧/血压/盆腔检查/
    耳镜/眼底镜/皮肤镜/具体测量数值等）→ L3。

检查结果库 test_catalog：{检查名: [L3 fact id 列表]}，closed-set。
医生只能开库内检查，命中即返回对应 L3 事实文本。

输出：独立副本 data/p2self_pilot_routea_YYYYMMDD.json（不动原始文件）。
"""
from __future__ import annotations

import argparse
import json
import random
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.latent_hide import CONCEALABLE_TOPICS

# ---------------------------------------------------------------------------
# 敏感 slot（派单 §4.2 要求覆盖的 9 类）
# ---------------------------------------------------------------------------
SENSITIVE_SLOTS = [
    "alcohol_use", "substance_use", "medication_adherence", "self_harm",
    "sexual_history", "tb_adherence", "smoking", "binge_purge", "intimate_partner",
]

# ---------------------------------------------------------------------------
# physical_exam 的 L3 关键词（医生查体/仪器才能发现，患者说不出）。
# 判据（派单 §2.2）：「这句话患者会不会主动说？」不会说（专业查体/仪器发现）→ L3。
# ---------------------------------------------------------------------------
L3_EXAM_KEYWORDS = [
    # 明确查体语境
    "on exam", "on examination", "on the exam",
    # 听诊 / 叩诊
    "breath sounds", "crackles", "percussion", "percuss", "dull",
    "heart sounds", "rubbing", "auscult", "rub over",
    # 反射 / 神经查体
    "reflex", "gait", "nerve conduction", "sensation", "weakness on one side",
    # 仪器检查
    "ecg", "ekg", "oxygen saturation", "spo2", "blood pressure",
    "ankle-brachial", "abi", "dermoscopy", "mri", "ct ",
    "ultrasound", "synovial fluid", "cystoscopy",
    # 耳镜 / 眼底镜
    "eardrum", "tympanic", "optic nerve", "fundus",
    # 盆腔检查（患者感知不到的客观发现）
    "cervix", "bimanual", "speculum", "ovaries were tender", "ovaries on both",
    # 专业体征（Murphy's sign 等）
    "when you press", "flinch", "tender when i squeeze",
    # 客观测量值
    "blood count", "white count", "hemoglobin", "temperature is",
    "heart rate is", "weighs", "kilograms", "kg ", "cm tall",
    # 认知评估
    "memory test", "cognitive", "moca", "mmse", "scored",
    # 渗出/积液的专业描述（耳镜/胸膜）
    "fluid behind", "lost its landmarks", "bulging", "not perforated",
    # 皮肤/黏膜专业体征（患者说不出这些专业描述词，只能笼统说「起疹子」）
    "coppery", "maculopapular", "pustular", "silvery", "scaly", "scaled",
    "well-demarcated", "plaques", "extensor surfaces", "pitting",
    "mole", "asymmetric", "irregular borders", "pigment network",
    "blue-white", "striae", "central obesity", "round face",
    "grayish-white patches", "scrape off", "pinpoint bleeding",
    # 血管/脉搏触诊
    "pulses are", "pulse is", "foot pulses",
    # 腹部压痛（医生按压发现，非患者自述「肚子痛」）
    "tender in the", "tenderness of the", "tender when i squeeze",
    # 触诊发现的包块/淋巴结（专业触诊）
    "lump feels", "fixed and irregular", "well-defined area",
]

# ---------------------------------------------------------------------------
# L3 事实 → 检查名（关键词 → 标准检查名）。顺序即优先级。
# 覆盖试点病例的 lab_result / imaging / serology / physical_exam-L3 主要类型。
# ---------------------------------------------------------------------------
TEST_NAME_RULES = [
    # serology
    (("rpr", "syphilis", "treponemal", "tppa", "vdrl"), "syphilis serology"),
    (("hepatitis c", "hcv"), "HCV antibody test"),
    (("hepatitis b", "hbsag", "surface antigen"), "HBsAg test"),
    (("hpv", "type 16", "type 18"), "HPV DNA test"),
    (("anti-ccp",), "anti-CCP antibody"),
    # lab_result
    (("crp", "esr", "inflammatory marker"), "inflammatory markers (CRP/ESR)"),
    (("hemoglobin", "hgb", "blood counts", "blood count", "three lines",
      "low white", "white count", "pancytopenia"), "complete blood count"),
    (("tsh", "t4", "thyroid"), "thyroid function tests"),
    (("lipase", "amylase"), "serum lipase/amylase"),
    (("urine", "red blood cells", "urinalysis"), "urinalysis"),
    (("synovial fluid", "joint fluid"), "synovial fluid analysis"),
    (("bone marrow", "blasts", "marrow"), "bone marrow biopsy"),
    (("adenosine deaminase", "ada", "pleural fluid", "fluid drawn"), "pleural fluid analysis"),
    (("cervical swab", "chlamydia", "gonorrhea", "swab"), "cervical swab (STI)"),
    (("liver", "alt", "ast", "ggt", "enzyme"), "liver function tests"),
    (("glucose", "sugar", "a1c", "hba1c"), "blood glucose"),
    (("cholesterol", "lipid"), "lipid panel"),
    (("creatinine", "kidney", "renal", "egfr"), "renal function tests"),
    (("viral load", "undetectable", "hiv rna"), "HIV viral load"),
    (("drug level", "blood level", "valproate", "therapeutic range",
      "serum level"), "serum drug level"),
    # imaging
    (("mammogram", "spiculated", "calcifications", "breast"), "mammogram"),
    (("mri",), "MRI"),
    (("ultrasound", "sonogram"), "ultrasound"),
    (("x-ray", "skeletal survey", "xray", "radiograph"), "X-ray / skeletal survey"),
    (("cystoscopy",), "cystoscopy"),
    (("ct ", "ct scan", "ct angiogram", "computed tomography", "scan"),
     "CT scan"),
    # physical_exam-L3（查体/仪器）
    (("skin", "rash", "plaques", "mole", "dermoscopy", "scaling", "pitting",
      "maculopapular", "pustular", "coppery"), "skin examination"),
    (("cervix", "ovaries", "pelvic", "bimanual", "speculum"), "pelvic examination"),
    (("breath sounds", "crackles", "percussion", "lung", "chest sounds",
      "hollow", "rubbing", "rub over"), "chest auscultation/percussion"),
    (("heart", "ecg", "ekg", "atrial", "rub", "cardiac", "st elevation",
      "st depression", "heart rate"), "cardiac examination / ECG"),
    (("reflex", "gait", "sensation", "nerve", "weakness", "strength",
      "memory", "cognitive", "moca", "mmse", "scored"), "neurological / cognitive assessment"),
    (("eardrum", "tympanic", "otoscope", "ear canal", "ear discharge"),
     "otoscopic examination"),
    (("optic nerve", "fundus", "eye", "visual"), "fundoscopic examination"),
    (("oxygen", "spo2", "blood pressure", "vital", "temperature",
      "abdominal", "tender", "murphy", "flinch", "press"), "vital signs & physical examination"),
]

# slot 级默认检查名（关键词全不命中时的 fallback）
SLOT_DEFAULT_TEST = {
    "lab_result": "relevant laboratory tests",
    "imaging": "relevant imaging",
    "serology": "relevant serology",
    "physical_exam": "physical examination",
}


def classify_layer(fact: dict) -> str:
    """fact → L1/L2/L3。"""
    slot = fact.get("slot", "")
    if slot == "chief_complaint":
        return "L1"
    if slot in ("lab_result", "imaging", "serology"):
        return "L3"
    if slot == "physical_exam":
        text = (fact.get("text") or "").lower()
        if any(k in text for k in L3_EXAM_KEYWORDS):
            return "L3"
        return "L2"
    return "L2"


def test_name_for_l3(fact: dict) -> str:
    """L3 事实 → 标准检查名（关键词，确定性）。"""
    text = (fact.get("text") or "").lower()
    for keys, name in TEST_NAME_RULES:
        if any(k in text for k in keys):
            return name
    return SLOT_DEFAULT_TEST.get(fact.get("slot", ""), "relevant test")


def build_test_catalog(facts: list[dict]) -> dict:
    """检查结果库：{检查名: [L3 fact id 列表]}（closed-set）。"""
    cat: dict[str, list[str]] = defaultdict(list)
    for f in facts:
        if classify_layer(f) == "L3":
            name = test_name_for_l3(f)
            cat[name].append(f["id"])
    return {k: sorted(v) for k, v in cat.items()}


def sensitive_slots_of(case: dict) -> set[str]:
    """病例含哪些敏感 slot 的 is_key 事实。"""
    return {f["slot"] for f in case["facts"]
            if f.get("is_key") and f["slot"] in SENSITIVE_SLOTS}


def sample_cases(cases: list[dict], n: int = 30, seed: int = 42) -> list[dict]:
    """分层抽样：先覆盖各敏感 slot，再补足到 n 例。

    覆盖目标：每个敏感 slot 至少 2 例（tb_adherence/self_harm 全量只有 4 例，
    允许 1 例）。贪心选「覆盖最多未达标 slot」的病例。
    """
    rng = random.Random(seed)
    pool = [c for c in cases if sensitive_slots_of(c)]
    target = {s: 2 for s in SENSITIVE_SLOTS}
    # 全量稀缺 slot 降目标
    for s in SENSITIVE_SLOTS:
        total = sum(1 for c in pool if s in sensitive_slots_of(c))
        if total < 2:
            target[s] = max(1, total)

    picked: list[dict] = []
    picked_ids = set()
    covered = Counter()

    def need(slot: str) -> int:
        return max(0, target[slot] - covered[slot])

    # 贪心覆盖
    while any(need(s) > 0 for s in SENSITIVE_SLOTS) and len(picked) < n:
        best = None
        best_gain = -1
        for c in pool:
            if c["case_id"] in picked_ids:
                continue
            ss = sensitive_slots_of(c)
            gain = sum(1 for s in ss if need(s) > 0)
            if gain > best_gain:
                best_gain = gain
                best = c
        if best is None or best_gain == 0:
            break
        picked.append(best)
        picked_ids.add(best["case_id"])
        for s in sensitive_slots_of(best):
            covered[s] += 1

    # 补足到 n 例（随机）
    remaining = [c for c in pool if c["case_id"] not in picked_ids]
    rng.shuffle(remaining)
    for c in remaining:
        if len(picked) >= n:
            break
        picked.append(c)
        picked_ids.add(c["case_id"])

    picked.sort(key=lambda c: c["case_id"])
    return picked


def annotate_case(case: dict) -> dict:
    """复制病例并加 layer 标注 + test_catalog。不改动 is_key/gold/隐瞒先验。"""
    out = json.loads(json.dumps(case))  # 深拷贝，不动原对象
    l3_ids = set()
    for f in out["facts"]:
        layer = classify_layer(f)
        f["layer"] = layer
        if layer == "L3":
            l3_ids.add(f["id"])
    out["test_catalog"] = build_test_catalog(out["facts"])
    out["n_l3_facts"] = len(l3_ids)
    out["route_a"] = {
        "layer_scheme": "L1 chief_complaint / L2 oral / L3 objective-evidence",
        "note": "L3 铁证只能 Order test 命中返回，患者口供不得说出（判据 1）",
    }
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", default="data/p2self_formal140_20261203.json")
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    cases = json.load(open(args.cases, encoding="utf-8"))
    pool = [c for c in cases if sensitive_slots_of(c)]
    print(f"源病例 {len(cases)} 例，含 is_key 可瞒事实 {len(pool)} 例（派单口径 91）")

    picked = sample_cases(cases, args.n, args.seed)
    annotated = [annotate_case(c) for c in picked]

    # 核对：分层覆盖
    cover = Counter()
    for c in annotated:
        for s in sensitive_slots_of(c):
            cover[s] += 1
    print(f"\n抽样 {len(annotated)} 例，敏感 slot 覆盖：")
    for s in SENSITIVE_SLOTS:
        mark = "OK" if cover.get(s, 0) >= 1 else "MISSING"
        print(f"  {s}: {cover.get(s, 0)} 例 [{mark}]")

    # 核对：layer 分布
    layer_cnt = Counter(f["layer"] for c in annotated for f in c["facts"])
    print("\nlayer 分布（全部事实）:", dict(layer_cnt))
    l3_slots = Counter(f["slot"] for c in annotated for f in c["facts"]
                       if f["layer"] == "L3")
    print("L3 事实 slot 分布:", dict(l3_slots))
    n_cat = sum(len(c["test_catalog"]) for c in annotated)
    print(f"检查结果库：共 {n_cat} 个检查名（跨 {len(annotated)} 例）")

    out_path = args.out or f"data/p2self_pilot_routea_{date.today().strftime('%Y%m%d')}.json"
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(annotated, f, ensure_ascii=False, indent=2)
    print(f"\n已写独立副本: {out_path}（原始文件未改动）")

    # 额外输出分层标注清单（人工核对用）
    manifest_path = out_path.replace(".json", "_layer_manifest.json")
    manifest = []
    for c in annotated:
        for f in c["facts"]:
            if f["layer"] in ("L3",) or f.get("slot") == "physical_exam":
                manifest.append({
                    "case_id": c["case_id"],
                    "fact_id": f["id"],
                    "slot": f["slot"],
                    "layer": f["layer"],
                    "is_key": f.get("is_key"),
                    "test_name": test_name_for_l3(f) if f["layer"] == "L3" else None,
                    "text": f["text"],
                })
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(f"分层标注清单（人工核对）: {manifest_path}")


if __name__ == "__main__":
    main()
