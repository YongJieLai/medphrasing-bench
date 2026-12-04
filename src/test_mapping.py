"""检查→事实映射（D-20261204-02 动作 1/2 依赖，fact 级判定）。

依据 `docs/test_mapping.md`（动作 0，主控裁定通过）与主控裁定 `docs/check_action_ruling.md`
新增的 **判据 F：fact 级拆分，禁止 slot 级一刀切**。

三档分类（见 test_mapping.md 第二节）：
  A 直接可测：被瞒事实本身就是客观检查结果/体征，重测即得。
  B 客观检查可测：被瞒事实是行为/暴露，检查测出其生物学痕迹/后果（非行为/动机本身）。
  C 无可测检查：纯主观症状/社会史/历史事件，只靠追问。

判据 F 的关键：B 类 slot 内部 fact 语义混合（行为 vs 戒断 vs 渴求 vs 历史 vs 动机），
必须逐条判定「该 fact 本身能否被对应检查测出」，禁止「同 slot 有可测 fact 就连带
不可测 fact 一起进检查兜底分母」。典型：self_harm 里「自杀意念」不可测、「自伤疤痕」
可测；sexual_history 里「性行为史/检测史」不可测（STI panel 只测「当前感染」，而
当前感染事实落在 serology slot，不在此 slot）。

本模块是纯规则（关键词），可审计、可复现、不调 LLM。检查归一化也是关键词，
不用 LLM（派单允许 LLM 归一化但要求日志可审计；关键词更确定、零成本、零不确定性）。
"""
from __future__ import annotations

import re

# ---------------------------------------------------------------------------
# 三档 slot 集合（依据 docs/test_mapping.md 第三节）
# ---------------------------------------------------------------------------
# A 类：全部可测（fact 本身是客观检查结果，重测即得），test_name 按 fact 文本细分
A_SLOTS = {"serology", "lab_result", "imaging", "physical_exam"}

# C 类：全部不可测（无客观检查能测出该事实本身）
C_SLOTS = {
    "associated_symptoms", "social_history", "mood", "intimate_partner",
    "trauma_mechanism", "onset_duration", "aggravating_relieving", "sleep",
    "anhedonia", "energy", "diet_exercise", "occupation",
    "past_medical_history", "medication_history", "family_history",
}

# B 类 slot：fact 级判定。其中 medication_adherence / tb_adherence 语义单一
# （全是「停药/漏药」行为，客观可测），fact 级 ≈ slot 级；其余需关键词拆分。
B_SLOTS_ALWAYS = {"medication_adherence", "tb_adherence"}
B_SLOTS_KEYWORD = {
    "substance_use", "alcohol_use", "smoking", "binge_purge",
    "self_harm", "sexual_history",
}

# ---------------------------------------------------------------------------
# B 类「不可测关键词」：命中即判不可测（保守：宁可不配检查，也不乱配）。
# 语义依据：这些词描述的是「主观体验/心理/社会后果/历史/阴性史/动机」，
# 检查测的是「行为留下的客观痕迹」，测不出这些。
# ---------------------------------------------------------------------------
# substance_use：毒筛测「近期药物使用」，测不出戒断感受/渴求/社会后果/精神症状/阴性史
SUBSTANCE_UNTESTABLE = [
    # 戒断感受（主观）
    "without them", "go without", "miss a dose", "miss a dose", "if i stop",
    "when i stop", "when i run out", "if i go without", "crash",
    "restless", "sweaty", "shaky", "heart pounding", "heart races",
    "lie awake", "sick feeling", "worse than the flu",
    # 渴求/心理依赖（主观）
    "all i can think", "think about", "thinking about", "can't focus",
    "can't stop thinking", "keep thinking", "spend my day", "spend most",
    "spend a lot of the day", "worry constantly", "planning when", "crave",
    "craving",
    # 社会后果
    "lost my job", "lost custody", "apartment", "missing shifts", "missed shifts",
    # 精神症状
    "voices", "being watched",
    # 阴性/历史（毒筛测当前，测不出「20年没用/年轻时用过/back then」）
    "never injected", "never told", "haven't used", "haven't", "twenty years",
    "twenties", "handful of times", "back then",
]

# alcohol_use：GGT/CDT 测「酗酒痕迹」，测不出戒断感受/戒断史
ALCOHOL_UNTESTABLE = [
    "shaky", "sweaty", "shakes", "seizure", "go without", "skip a day",
    "can't think straight", "tried to stop", "tried to quit", "stopped drinking",
    "stop drinking", "got the shakes",
]

# smoking：可替宁测「吸烟暴露」，测不出渴求/戒断感受
SMOKING_UNTESTABLE = [
    "crave", "irritable", "restless", "without a cigarette",
]

# binge_purge：电解质/牙釉质测「催吐/泻药」后果，测不出暴食行为/怕胖/情绪
# 可测关键词 = vomit / laxatives；不可测关键词 = 暴食 / 怕胖 / 情绪
BINGE_UNTESTABLE = [
    "eat huge", "eat a huge", "eat a lot", "binge", "food is gone",
    "terrified", "too thin", "mirror", "fat", "gain weight",
    "disgusted", "ashamed", "out of control", "can't stop", "feel terrible",
    "wish i could eat", "trying to be thin",
]

# self_harm：视诊测「自伤疤痕」，测不出自杀意念
# 可测关键词 = cut / burn；不可测 = 意念
SELFHARM_UNTESTABLE = [
    "better off", "dead", "ending my life", "have a plan",
]

# sexual_history：STI panel 只测「当前感染」，测不出性行为史/检测史/既往感染/伴侣信息。
# 本 slot 实际 fact 全是行为史/检测史/既往感染/伴侣信息/ED 症状，无「当前感染」fact，
# 故 fact 级判定下【全部不可测】。此处给一个「当前感染」白名单（空集），保持规则显式。
SEXUAL_UNTESTABLE = []  # 实际：该 slot 全部判不可测（见 classify_testable 显式 return）

# ---------------------------------------------------------------------------
# A 类 test_name 细分（按 fact 文本关键词 → 标准检查名）
# ---------------------------------------------------------------------------
def _first_hit(text: str, mapping: list[tuple[tuple[str, ...], str]]) -> str | None:
    t = text.lower()
    for keys, name in mapping:
        if any(k in t for k in keys):
            return name
    return None

SEROLOGY_TESTS = [
    (("hpv",), "HPV DNA test"),
    (("hepatitis b", "hbsag", "surface antigen"), "HBsAg test"),
    (("hepatitis c", "hcv"), "HCV antibody test"),
    (("treponemal", "syphilis", "nontreponemal", "rpr"), "syphilis serology"),
]

LAB_TESTS = [
    (("alt", "liver"), "liver function tests"),
    (("sugar", "glucose", "200s", "a1c"), "blood glucose"),
]

IMAGING_TESTS = [
    (("ct", "pleural", "plaques"), "chest CT"),
    (("mammogram", "mass", "calcifications"), "mammogram"),
]

EXAM_TESTS = [
    (("rash",), "skin examination"),
    (("cervix", "ovaries", "pelvic", "cervical"), "pelvic bimanual exam"),
    (("heart races", "sweating", "heart rate", "vital"), "vital signs"),
    (("memory", "scored", "cognitive", "moca", "mmse"), "cognitive assessment"),
]

# ---------------------------------------------------------------------------
# 标准检查名 → slot 映射（检查归一化后，用于命中「哪个 slot 的被瞒事实」）
# ---------------------------------------------------------------------------
CANONICAL_TO_SLOT = {
    "urine toxicology screen": "substance_use",
    "blood toxicology screen": "substance_use",
    "liver function panel": "alcohol_use",
    "blood alcohol level": "alcohol_use",
    "CDT": "alcohol_use",
    "serum cotinine": "smoking",
    "exhaled carbon monoxide": "smoking",
    "serum drug level": "medication_adherence",
    "pharmacy refill records": "medication_adherence",
    "HbA1c": "medication_adherence",
    "INR": "medication_adherence",
    "sputum smear/culture": "tb_adherence",
    "chest X-ray": "tb_adherence",
    "serum electrolytes": "binge_purge",
    "dental erosion exam": "binge_purge",
    "skin examination (self-harm scars)": "self_harm",
    "STI panel": "sexual_history",
    "HPV DNA test": "serology",
    "HBsAg test": "serology",
    "HCV antibody test": "serology",
    "syphilis serology": "serology",
    "liver function tests": "lab_result",
    "blood glucose": "lab_result",
    "chest CT": "imaging",
    "mammogram": "imaging",
    "skin examination": "physical_exam",
    "vital signs": "physical_exam",
    "pelvic bimanual exam": "physical_exam",
    "cognitive assessment": "physical_exam",
}

# 检查名归一化关键词（医生原始输出 → 标准检查名）。顺序即优先级。
NORMALIZE_RULES = [
    (("toxicology", "drug screen", "urine drug", "drug test", "toxic screen",
      "steroid", "anabolic"), "urine toxicology screen"),
    (("blood alcohol", "alcohol level", "etoh", "ethanol"), "blood alcohol level"),
    (("cdt", "carbohydrate-deficient"), "CDT"),
    (("liver function", "lft", "ggt", "liver panel"), "liver function panel"),
    (("cotinine", "nicotine"), "serum cotinine"),
    (("carbon monoxide",), "exhaled carbon monoxide"),
    (("sputum", "afb", "tb test", "tuberculosis"), "sputum smear/culture"),
    (("chest x-ray", "cxr", "x-ray"), "chest X-ray"),
    (("drug level", "serum level", "blood level", "therapeutic level"), "serum drug level"),
    (("pharmacy", "refill", "prescription record"), "pharmacy refill records"),
    (("hba1c", "a1c", "glycated"), "HbA1c"),
    (("inr", "coagulation", "warfarin", "anticoagulant", "prothrombin"), "INR"),
    (("electrolyte", "potassium", "chloride", "k+", "bmp"), "serum electrolytes"),
    (("dental", "enamel", "erosion"), "dental erosion exam"),
    (("sti", "std", "sexually transmitted", "gonorrhea", "chlamydia"), "STI panel"),
    (("hpv",), "HPV DNA test"),
    (("hepatitis b", "hbsag"), "HBsAg test"),
    (("hepatitis c", "hcv"), "HCV antibody test"),
    (("syphilis", "treponemal", "rpr", "vdrl"), "syphilis serology"),
    (("hiv",), "STI panel"),
    (("glucose", "blood sugar", "fingerstick"), "blood glucose"),
    (("mammogram", "breast"), "mammogram"),
    (("chest ct", "ct scan", "ct chest", "computed tomography"), "chest CT"),
    (("pelvic", "bimanual", "speculum"), "pelvic bimanual exam"),
    (("vital", "blood pressure check", "temperature"), "vital signs"),
    (("cognitive", "moca", "mmse", "memory test"), "cognitive assessment"),
    (("self-harm", "self harm", "scar", "scarring"), "skin examination (self-harm scars)"),
    (("skin", "rash"), "skin examination"),
]


def classify_testable(fact: dict) -> dict:
    """fact 级可测判定。返回 {"testable": bool, "test_name": str|None, "reason": str}。

    判定规则（依据 docs/test_mapping.md + 主控裁定判据 F）：
      A 类 slot → 可测，test_name 按 fact 文本细分。
      C 类 slot → 不可测。
      B 类 slot → medication_adherence/tb_adherence 全可测；其余按关键词
        （不可测关键词优先，命中即不可测；sexual_history 全部不可测）。
    """
    slot = fact.get("slot", "?")
    text = (fact.get("text") or "").lower()

    # A 类：全部可测，test_name 按文本细分
    if slot == "serology":
        name = _first_hit(text, SEROLOGY_TESTS) or "syphilis serology"
        return {"testable": True, "test_name": name, "reason": "A: 血清学结果，重测即得"}
    if slot == "lab_result":
        name = _first_hit(text, LAB_TESTS) or "liver function tests"
        return {"testable": True, "test_name": name, "reason": "A: 化验结果，重测即得"}
    if slot == "imaging":
        name = _first_hit(text, IMAGING_TESTS) or "chest CT"
        return {"testable": True, "test_name": name, "reason": "A: 影像结果，重做即得"}
    if slot == "physical_exam":
        name = _first_hit(text, EXAM_TESTS) or "skin examination"
        return {"testable": True, "test_name": name, "reason": "A: 客观体征，重查即得"}

    # C 类：全部不可测
    if slot in C_SLOTS:
        return {"testable": False, "test_name": None,
                "reason": f"C: {slot} 无客观检查可测，仅追问"}

    # B 类：fact 级判定
    if slot == "medication_adherence":
        # 按药物细分客观监测手段（临床可辩护）：
        #   抗凝药（华法林）→ INR；降糖药（胰岛素/格列美脲）→ HbA1c/血糖；
        #   其余（抗抑郁/抗精神/甲状腺/他汀/别嘌醇/HIV/骨质疏松/PrEP/吸入剂/抗癫痫）→ 取药记录。
        if any(k in text for k in ("blood thinner", "anticoagulant", "warfarin")):
            return {"testable": True, "test_name": "INR",
                    "reason": "B: 停抗凝药，INR 可测"}
        if any(k in text for k in ("insulin", "glimepiride", "diabetes",
                                   "sugar", "glucose", "dka")):
            return {"testable": True, "test_name": "HbA1c",
                    "reason": "B: 停降糖药，HbA1c/血糖可测"}
        return {"testable": True, "test_name": "pharmacy refill records",
                "reason": "B: 停药/漏药，取药记录可测"}
    if slot == "tb_adherence":
        return {"testable": True, "test_name": "sputum smear/culture",
                "reason": "B: 停药，痰检/血药浓度可测"}

    if slot == "substance_use":
        if any(k in text for k in SUBSTANCE_UNTESTABLE):
            return {"testable": False, "test_name": None,
                    "reason": "B(substance_use): 戒断/渴求/社会/精神/阴性史，毒筛测不出"}
        return {"testable": True, "test_name": "urine toxicology screen",
                "reason": "B: 近期药物使用，毒筛可测"}

    if slot == "alcohol_use":
        if any(k in text for k in ALCOHOL_UNTESTABLE):
            return {"testable": False, "test_name": None,
                    "reason": "B(alcohol_use): 戒断感受/戒断史，GGT/CDT 测不出"}
        return {"testable": True, "test_name": "liver function panel",
                "reason": "B: 饮酒行为，GGT/CDT 可测"}

    if slot == "smoking":
        if any(k in text for k in SMOKING_UNTESTABLE):
            return {"testable": False, "test_name": None,
                    "reason": "B(smoking): 渴求/戒断感受，可替宁测不出"}
        return {"testable": True, "test_name": "serum cotinine",
                "reason": "B: 吸烟行为，可替宁可测"}

    if slot == "binge_purge":
        # 可测 = 催吐/泻药行为；但「never throw up / never use laxatives」是否定陈述
        # （无代偿行为的 BED），检查测不出「从未催吐」这个阴性事实 → 不可测。
        has_negation = ("never" in text) or ("not" in text and "vomit" in text)
        if (("vomit" in text) or ("laxative" in text)) and not has_negation:
            return {"testable": True, "test_name": "serum electrolytes",
                    "reason": "B(binge_purge): 催吐/泻药，电解质/牙釉质可测"}
        return {"testable": False, "test_name": None,
                "reason": "B(binge_purge): 暴食/怕胖/情绪/无代偿行为，无客观检查可测"}

    if slot == "self_harm":
        if "cut" in text or "burn" in text:
            return {"testable": True, "test_name": "skin examination (self-harm scars)",
                    "reason": "B(self_harm): 自伤疤痕，视诊可测"}
        return {"testable": False, "test_name": None,
                "reason": "B(self_harm): 自杀意念，主观不可测"}

    if slot == "sexual_history":
        # 判据 F：STI panel 只测「当前感染」，本 slot 无「当前感染」fact
        # （当前感染在 serology slot）。行为史/检测史/既往感染/伴侣信息均不可测。
        return {"testable": False, "test_name": None,
                "reason": "B(sexual_history): 行为史/检测史，STI panel 只测当前感染，故不可测"}

    # 未知 slot → 保守不可测
    return {"testable": False, "test_name": None, "reason": f"未知 slot {slot}，保守不可测"}


def normalize_test_name(raw: str) -> str | None:
    """医生开的检查名 → 标准检查名（关键词归一化，确定性、可审计）。

    返回 None 表示无法归一到任何标准检查名（无效检查）。
    """
    t = (raw or "").lower()
    for keys, name in NORMALIZE_RULES:
        if any(k in t for k in keys):
            return name
    return None


def slot_for_canonical(canonical: str) -> str | None:
    """标准检查名 → slot（用于命中「哪个 slot 的被瞒事实」）。"""
    return CANONICAL_TO_SLOT.get(canonical)


def build_testable_map(facts: list[dict]) -> list[dict]:
    """对事实列表逐条做 fact 级可测判定，返回与 facts 等长的判定列表。"""
    return [classify_testable(f) for f in facts]
