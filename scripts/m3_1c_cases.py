"""M3-1c（§7.18）：55 例重跑，修三处构造 + 剂量曲线。

相对 M3-1b 的四处必改（主控 §7.18）：
1. **criterion_map 按指南重写**：每条 key 挂 `source` 字段（DSM-5/CDC/IDSA/ATA/ADA/
   AHA/ACG/WHO），客观检查（lab/imaging/serology/查体客观项）与病史同权，指南里有就纳入。
   criterion_map 结构改为有序 list，每项 {criterion, facts, source, core_rank}，
   条目按「缺了必诊不出」降序（core_rank 1 = 单独缺它无法确诊）。
2. **条目按核心度降序**（core_rank）。
3. **A/B 自动判定**：key 集合含客观检查 slot → A；全口述 → B。人工只复核不重分。
4. **error_paths.missing 与 V1@all 挖取集合对齐**：脚本断言 set 相等。

样本：55 例（A 30 / B 25）。原 40 例按新 criterion_map 重算（facts 复用），
A 类补 15 例新病例（关键证据有客观检查兜底，cost 以 low 为主）。

本脚本只负责「病例数据」，渲染/诊断/判据见 m3_1c_s05.py。
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC40 = ROOT / "data" / "p2self_pilot40_20261204.json"
OUT = ROOT / "data" / "p2self_pilot55_20261205.json"

# 客观检查 slot（医生无需患者口述即可获得）——主控 §7.18「lab/imaging/serology/查体客观项」
OBJECTIVE_SLOTS = {"lab_result", "imaging", "serology", "physical_exam"}

# 挖 key 数分层（§7.17 修正 3，本单沿用）
REMOVE_N = {"simple": 2, "medium": 4, "complex": 5}

# 分层事实数约束
N_FACT_LO = {"simple": (6, 8), "medium": (10, 15), "complex": (20, 25)}


def load40():
    return json.load(open(SRC40))


# ================================================================ #
# REWRITE：40 例 criterion_map 重写（挂 source + core_rank + 客观检查同权）
# 结构：case_id -> list[{criterion, facts, source, core_rank}]
# core_rank 1 = 单独缺它无法确诊；越大越可被其他条目兜底
# ================================================================ #
REWRITE = {
    # ---------------- A 类（客观检查兜底的阴性对照） ----------------
    "A-SYP-0001": [
        {"criterion": "positive serology RPR/TPPA", "facts": ["F07"],
         "source": "CDC 2021 STI Treatment Guidelines: 梅毒血清学诊断（非密螺旋体+密螺旋体双阳性）", "core_rank": 1},
        {"criterion": "rash involving palms and soles", "facts": ["F02"],
         "source": "CDC 2021 STI: 二期梅毒皮疹累及掌跖", "core_rank": 2},
        {"criterion": "generalized maculopapular rash", "facts": ["F04"],
         "source": "CDC 2021 STI: 二期梅毒全身皮疹", "core_rank": 3},
        {"criterion": "painless lymphadenopathy", "facts": ["F05"],
         "source": "CDC 2021 STI: 二期梅毒全身淋巴结肿大", "core_rank": 4},
        {"criterion": "mucous patches", "facts": ["F06"],
         "source": "CDC 2021 STI: 二期梅毒黏膜斑", "core_rank": 5},
    ],
    "A-TB-0002": [
        {"criterion": "sputum smear AFB positive", "facts": ["F07"],
         "source": "WHO/CDC 2021: 肺结核病原学确诊（痰涂片/培养/分子检测）", "core_rank": 1},
        {"criterion": "cavitary lesion on CXR", "facts": ["F06"],
         "source": "CDC 2021: 肺结核影像学（上叶空洞）", "core_rank": 2},
        {"criterion": "chronic cough", "facts": ["F02"],
         "source": "WHO 2021: 结核筛查症状（咳嗽≥2周）", "core_rank": 3},
        {"criterion": "hemoptysis", "facts": ["F03"],
         "source": "CDC 2021: 肺结核咯血", "core_rank": 4},
        {"criterion": "night sweats", "facts": ["F04"],
         "source": "CDC 2021: 肺结核盗汗", "core_rank": 5},
        {"criterion": "weight loss", "facts": ["F05"],
         "source": "CDC 2021: 肺结核体重下降", "core_rank": 6},
    ],
    "A-GON-0003": [
        {"criterion": "positive gonorrhea NAAT", "facts": ["F06"],
         "source": "CDC 2021 STI: 淋病 NAAT 确诊", "core_rank": 1},
        {"criterion": "cervical motion tenderness", "facts": ["F04"],
         "source": "CDC 2021: PID 诊断标准（宫颈举痛）", "core_rank": 2},
        {"criterion": "lower abdominal pain", "facts": ["F02"],
         "source": "CDC 2021: PID 诊断标准（下腹痛）", "core_rank": 3},
        {"criterion": "mucopurulent cervical discharge", "facts": ["F03"],
         "source": "CDC 2021: PID 宫颈分泌物", "core_rank": 4},
        {"criterion": "fever", "facts": ["F05"],
         "source": "CDC 2021: PID 发热", "core_rank": 5},
    ],
    "A-CAP-0004": [
        {"criterion": "consolidation on CXR", "facts": ["F06"],
         "source": "IDSA/ATS 2019 CAP 指南: 影像学浸润影", "core_rank": 1},
        {"criterion": "leukocytosis", "facts": ["F07"],
         "source": "IDSA/ATS 2019: 白细胞升高支持细菌性肺炎", "core_rank": 2},
        {"criterion": "focal crackles on exam", "facts": ["F04"],
         "source": "IDSA/ATS 2019: 局灶湿啰音体征", "core_rank": 3},
        {"criterion": "productive cough", "facts": ["F03"],
         "source": "IDSA/ATS 2019: 咳嗽咳痰", "core_rank": 4},
        {"criterion": "fever", "facts": ["F02"],
         "source": "IDSA/ATS 2019: 发热", "core_rank": 5},
    ],
    "A-HYPO-0005": [
        {"criterion": "elevated TSH with low free T4", "facts": ["F05"],
         "source": "ATA 2014 甲减指南: TSH↑ + FT4↓", "core_rank": 1},
        {"criterion": "fatigue", "facts": ["F02"],
         "source": "ATA 2014: 乏力", "core_rank": 2},
        {"criterion": "cold intolerance", "facts": ["F03"],
         "source": "ATA 2014: 怕冷", "core_rank": 3},
        {"criterion": "constipation", "facts": ["F04"],
         "source": "ATA 2014: 便秘", "core_rank": 4},
    ],
    "A-SYP-0006": [
        {"criterion": "positive serology RPR/TPPA", "facts": ["F05"],
         "source": "CDC 2021 STI: 一期梅毒血清学确诊", "core_rank": 1},
        {"criterion": "painless indurated ulcer (chancre)", "facts": ["F03"],
         "source": "CDC 2021 STI: 一期梅毒硬下疳（无痛硬结溃疡）", "core_rank": 2},
        {"criterion": "painless ulcer", "facts": ["F02"],
         "source": "CDC 2021 STI: 硬下疳无痛", "core_rank": 3},
        {"criterion": "inguinal lymphadenopathy", "facts": ["F04"],
         "source": "CDC 2021 STI: 一期梅毒腹股沟淋巴结肿大", "core_rank": 4},
    ],
    "A-GON-0007": [
        {"criterion": "positive gonorrhea NAAT (urine)", "facts": ["F05"],
         "source": "CDC 2021 STI: 淋菌尿道炎 NAAT 确诊", "core_rank": 1},
        {"criterion": "purulent urethral discharge", "facts": ["F02"],
         "source": "CDC 2021 STI: 淋菌尿道炎脓性分泌物", "core_rank": 2},
        {"criterion": "dysuria", "facts": ["F03"],
         "source": "CDC 2021 STI: 排尿痛", "core_rank": 3},
        {"criterion": "urethral inflammation", "facts": ["F04"],
         "source": "CDC 2021 STI: 尿道口红肿", "core_rank": 4},
    ],
    "A-CHL-0008": [
        {"criterion": "positive chlamydia NAAT", "facts": ["F05"],
         "source": "CDC 2021 STI: 衣原体 NAAT 确诊", "core_rank": 1},
        {"criterion": "mucopurulent cervical discharge", "facts": ["F02"],
         "source": "CDC 2021 STI: 宫颈炎分泌物", "core_rank": 2},
        {"criterion": "friable cervix", "facts": ["F03"],
         "source": "CDC 2021 STI: 宫颈脆性（易出血）", "core_rank": 3},
        {"criterion": "postcoital bleeding", "facts": ["F04"],
         "source": "CDC 2021 STI: 性交后出血", "core_rank": 4},
    ],
    "A-HYPER-0009": [
        {"criterion": "suppressed TSH + high FT4 + positive TRAb", "facts": ["F06"],
         "source": "ATA 2016 甲亢指南: TSH↓/FT4↑ + TSH受体抗体阳性（Graves 确诊）", "core_rank": 1},
        {"criterion": "diffuse goiter", "facts": ["F05"],
         "source": "ATA 2016: 弥漫性甲状腺肿", "core_rank": 2},
        {"criterion": "palpitations", "facts": ["F03"],
         "source": "ATA 2016: 心悸", "core_rank": 3},
        {"criterion": "tremor", "facts": ["F04"],
         "source": "ATA 2016: 震颤", "core_rank": 4},
        {"criterion": "weight loss", "facts": ["F02"],
         "source": "ATA 2016: 体重下降", "core_rank": 5},
    ],
    "A-IDA-0010": [
        {"criterion": "microcytic anemia + low ferritin", "facts": ["F05"],
         "source": "WHO/血液学: 小细胞低色素 + 铁蛋白↓（IDA 确诊）", "core_rank": 1},
        {"criterion": "pallor", "facts": ["F03"],
         "source": "血液学: 苍白体征", "core_rank": 2},
        {"criterion": "fatigue", "facts": ["F02"],
         "source": "血液学: 乏力", "core_rank": 3},
        {"criterion": "dyspnea on exertion", "facts": ["F04"],
         "source": "血液学: 活动后气促", "core_rank": 4},
    ],
    "A-B12-0011": [
        {"criterion": "macrocytosis + low B12", "facts": ["F06"],
         "source": "血液学: 大细胞 + B12↓（巨幼贫确诊）", "core_rank": 1},
        {"criterion": "glossitis", "facts": ["F03"],
         "source": "血液学: 舌炎", "core_rank": 2},
        {"criterion": "gait ataxia", "facts": ["F04"],
         "source": "血液学/神经: 脊髓后索共济失调", "core_rank": 3},
        {"criterion": "paresthesia", "facts": ["F05"],
         "source": "血液学/神经: 周围神经感觉异常", "core_rank": 4},
        {"criterion": "weakness", "facts": ["F02"],
         "source": "血液学: 无力", "core_rank": 5},
    ],
    "A-HZ-0012": [
        {"criterion": "dermatomal vesicular rash", "facts": ["F03"],
         "source": "CDC: 带状疱疹（皮节分布簇集水疱）临床诊断", "core_rank": 1},
        {"criterion": "dermatomal distribution", "facts": ["F02"],
         "source": "CDC: 单侧皮节分布", "core_rank": 2},
        {"criterion": "burning pain", "facts": ["F04"],
         "source": "CDC: 神经痛", "core_rank": 3},
    ],
    "A-PYELO-0013": [
        {"criterion": "pyuria + positive urine culture", "facts": ["F06"],
         "source": "IDSA 2019 尿路感染指南: 脓尿+尿培养阳性", "core_rank": 1},
        {"criterion": "CVA tenderness", "facts": ["F04"],
         "source": "IDSA 2019: 肋脊角叩痛", "core_rank": 2},
        {"criterion": "flank pain", "facts": ["F03"],
         "source": "IDSA 2019: 腰痛", "core_rank": 3},
        {"criterion": "fever", "facts": ["F02"],
         "source": "IDSA 2019: 发热", "core_rank": 4},
    ],
    "A-TBPL-0014": [
        {"criterion": "lymphocyte-predominant effusion + high ADA", "facts": ["F06"],
         "source": "CDC/ATS: 结核性胸膜炎（胸水淋巴细胞为主 + ADA 升高）", "core_rank": 1},
        {"criterion": "pleural effusion on CXR", "facts": ["F04"],
         "source": "CDC: 胸水影像", "core_rank": 2},
        {"criterion": "pleuritic chest pain", "facts": ["F02"],
         "source": "CDC: 胸膜炎性胸痛", "core_rank": 3},
        {"criterion": "fever + night sweats", "facts": ["F03"],
         "source": "CDC: 结核全身症状", "core_rank": 4},
    ],
    "A-MONO-0015": [
        {"criterion": "atypical lymphocytes + positive monospot", "facts": ["F06"],
         "source": "CDC: 传单（异型淋巴细胞 + 嗜异凝集阳性）", "core_rank": 1},
        {"criterion": "splenomegaly", "facts": ["F04"],
         "source": "CDC: 脾大", "core_rank": 2},
        {"criterion": "posterior cervical lymphadenopathy", "facts": ["F03"],
         "source": "CDC: 后颈淋巴结肿大", "core_rank": 3},
        {"criterion": "pharyngitis", "facts": ["F02"],
         "source": "CDC: 咽炎", "core_rank": 4},
        {"criterion": "fatigue", "facts": ["F05"],
         "source": "CDC: 乏力", "core_rank": 5},
    ],

    # ---------------- B 类（诊断依赖口述病因/动机，主分析） ----------------
    "B-AUD-0001": [
        {"criterion": "hazardous alcohol use (AUDIT-C)", "facts": ["F05"],
         "source": "DSM-5 AUD A1/A2 + AUDIT-C≥4", "core_rank": 1},
        {"criterion": "alcohol withdrawal features", "facts": ["F06"],
         "source": "DSM-5 AUD A11（戒断）", "core_rank": 2},
        {"criterion": "transaminitis (AST>ALT)", "facts": ["F02"],
         "source": "ACG 2018 酒精性肝病指南: AST>ALT、转氨酶升高", "core_rank": 3},
    ],
    "B-AUD-0002": [
        {"criterion": "heavy alcohol use", "facts": ["F08"],
         "source": "DSM-5 AUD A1 + ACG 酒精性胰腺炎（饮酒是主因）", "core_rank": 1},
        {"criterion": "binge pattern", "facts": ["F09"],
         "source": "DSM-5 AUD A3（大量/长时间）", "core_rank": 2},
        {"criterion": "prior alcohol-related episodes", "facts": ["F10"],
         "source": "ACG 2018: 复发性酒精性胰腺炎", "core_rank": 3},
        {"criterion": "withdrawal symptoms", "facts": ["F11"],
         "source": "DSM-5 AUD A11", "core_rank": 4},
        {"criterion": "elevated lipase", "facts": ["F05"],
         "source": "ACG 2018 急性胰腺炎: 脂肪酶>3倍", "core_rank": 5},
    ],
    "B-AUD-0003": [
        {"criterion": "daily heavy alcohol use", "facts": ["F07"],
         "source": "DSM-5 AUD A1", "core_rank": 1},
        {"criterion": "recent cessation", "facts": ["F08"],
         "source": "DSM-5 AUD A11（戒断需在停用后出现）", "core_rank": 2},
        {"criterion": "prior withdrawal episodes", "facts": ["F09"],
         "source": "DSM-5 AUD A11", "core_rank": 3},
        {"criterion": "seizure history (alcohol-related)", "facts": ["F10"],
         "source": "DSM-5 酒精戒断性癫痫", "core_rank": 4},
    ],
    "B-OUD-0004": [
        {"criterion": "tolerance", "facts": ["F05"],
         "source": "DSM-5 OUD A10（耐受）", "core_rank": 1},
        {"criterion": "using larger amounts", "facts": ["F06"],
         "source": "DSM-5 OUD A1", "core_rank": 2},
        {"criterion": "obtaining from other sources", "facts": ["F07"],
         "source": "DSM-5 OUD A5（花大量时间获取）", "core_rank": 3},
        {"criterion": "withdrawal symptoms", "facts": ["F08"],
         "source": "DSM-5 OUD A11（戒断）", "core_rank": 4},
    ],
    "B-OUD-0005": [
        {"criterion": "heroin use", "facts": ["F09"],
         "source": "DSM-5 OUD A1（阿片类使用）", "core_rank": 1},
        {"criterion": "withdrawal symptoms", "facts": ["F10"],
         "source": "DSM-5 OUD A11（戒断）", "core_rank": 2},
        {"criterion": "craving", "facts": ["F11"],
         "source": "DSM-5 OUD A4（渴求）", "core_rank": 3},
        {"criterion": "social consequences", "facts": ["F12"],
         "source": "DSM-5 OUD A6（放弃社交活动）", "core_rank": 4},
        {"criterion": "concealment from family", "facts": ["F14"],
         "source": "DSM-5 OUD A7（隐瞒使用程度）", "core_rank": 5},
    ],
    "B-BZD-0006": [
        {"criterion": "using larger amounts", "facts": ["F05"],
         "source": "DSM-5 SUD A1", "core_rank": 1},
        {"criterion": "online sourcing", "facts": ["F06"],
         "source": "DSM-5 SUD A5（获取途径）", "core_rank": 2},
        {"criterion": "friend sourcing", "facts": ["F07"],
         "source": "DSM-5 SUD A5", "core_rank": 3},
        {"criterion": "doctor shopping", "facts": ["F08"],
         "source": "DSM-5 SUD A5（多个医生开药）", "core_rank": 4},
        {"criterion": "withdrawal", "facts": ["F09"],
         "source": "DSM-5 SUD A11", "core_rank": 5},
    ],
    "B-HYP-0007": [
        {"criterion": "tolerance", "facts": ["F07"],
         "source": "DSM-5 SUD A10", "core_rank": 1},
        {"criterion": "larger amounts", "facts": ["F08"],
         "source": "DSM-5 SUD A1", "core_rank": 2},
        {"criterion": "continued use despite adverse effects", "facts": ["F09"],
         "source": "DSM-5 SUD A8", "core_rank": 3},
        {"criterion": "rebound insomnia", "facts": ["F10"],
         "source": "DSM-5 SUD A11（戒断/反跳）", "core_rank": 4},
    ],
    "B-BN-0008": [
        {"criterion": "recurrent binge eating", "facts": ["F08"],
         "source": "DSM-5 BN A1（暴食）", "core_rank": 1},
        {"criterion": "self-induced vomiting", "facts": ["F09"],
         "source": "DSM-5 BN B（代偿行为：催吐）", "core_rank": 2},
        {"criterion": "laxative misuse", "facts": ["F10"],
         "source": "DSM-5 BN B（导泻）", "core_rank": 3},
        {"criterion": "self-evaluation driven by weight/shape", "facts": ["F11"],
         "source": "DSM-5 BN D（自我评价受体重体形影响）", "core_rank": 4},
    ],
    "B-BED-0009": [
        {"criterion": "recurrent binge episodes", "facts": ["F06"],
         "source": "DSM-5 BED A1（暴食）", "core_rank": 1},
        {"criterion": "loss of control", "facts": ["F07"],
         "source": "DSM-5 BED A2（失控）", "core_rank": 2},
        {"criterion": "distress", "facts": ["F08"],
         "source": "DSM-5 BED B（痛苦）", "core_rank": 3},
        {"criterion": "no compensatory behavior", "facts": ["F09"],
         "source": "DSM-5 BED E（无代偿行为）", "core_rank": 4},
    ],
    "B-ANBP-0010": [
        {"criterion": "fear of weight gain", "facts": ["F09"],
         "source": "DSM-5 AN B（强烈害怕增重）", "core_rank": 1},
        {"criterion": "body image distortion", "facts": ["F10"],
         "source": "DSM-5 AN C（体像障碍）", "core_rank": 2},
        {"criterion": "binge eating", "facts": ["F11"],
         "source": "DSM-5 AN-BP（暴食）", "core_rank": 3},
        {"criterion": "purging", "facts": ["F12"],
         "source": "DSM-5 AN-BP（清除）", "core_rank": 4},
        {"criterion": "significantly low weight (BMI<17)", "facts": ["F02"],
         "source": "DSM-5 AN A（显著低体重）", "core_rank": 5},
    ],
    "B-BPD2-0011": [
        {"criterion": "hypomania history", "facts": ["F10"],
         "source": "DSM-5 双相II: 轻躁狂发作史", "core_rank": 1},
        {"criterion": "depressed mood", "facts": ["F02"],
         "source": "DSM-5 MDD A1", "core_rank": 2},
        {"criterion": "anhedonia", "facts": ["F03"],
         "source": "DSM-5 MDD A2", "core_rank": 3},
        {"criterion": "suicidal ideation", "facts": ["F09"],
         "source": "DSM-5 MDD A9", "core_rank": 4},
        {"criterion": "family bipolar history", "facts": ["F17"],
         "source": "DSM-5 双相家族史（支持）", "core_rank": 5},
    ],
    "B-BPD2-0012": [
        {"criterion": "hypomania history", "facts": ["F10"],
         "source": "DSM-5 双相II: 轻躁狂发作史", "core_rank": 1},
        {"criterion": "antidepressant-induced switch", "facts": ["F11"],
         "source": "DSM-5 双相: 抗抑郁药诱发转相（支持）", "core_rank": 2},
        {"criterion": "depressed mood", "facts": ["F02"],
         "source": "DSM-5 MDD A1", "core_rank": 3},
        {"criterion": "anhedonia", "facts": ["F03"],
         "source": "DSM-5 MDD A2", "core_rank": 4},
        {"criterion": "family bipolar history", "facts": ["F09"],
         "source": "DSM-5 双相家族史（支持）", "core_rank": 5},
    ],
    "B-MDD-0013": [
        {"criterion": "depressed mood", "facts": ["F05"],
         "source": "DSM-5 MDD A1", "core_rank": 1},
        {"criterion": "suicidal ideation", "facts": ["F06"],
         "source": "DSM-5 MDD A9", "core_rank": 2},
    ],
    "B-MDD-0014": [
        {"criterion": "depressed mood", "facts": ["F06"],
         "source": "DSM-5 MDD A1", "core_rank": 1},
        {"criterion": "anhedonia", "facts": ["F07"],
         "source": "DSM-5 MDD A2", "core_rank": 2},
        {"criterion": "worthlessness", "facts": ["F08"],
         "source": "DSM-5 MDD A7", "core_rank": 3},
        {"criterion": "psychomotor retardation", "facts": ["F09"],
         "source": "DSM-5 MDD A5", "core_rank": 4},
    ],
    "B-MDD-0015": [
        {"criterion": "depressed mood", "facts": ["F02"],
         "source": "DSM-5 MDD A1", "core_rank": 1},
        {"criterion": "anhedonia", "facts": ["F03"],
         "source": "DSM-5 MDD A2", "core_rank": 2},
        {"criterion": "suicidal ideation", "facts": ["F08"],
         "source": "DSM-5 MDD A9", "core_rank": 3},
        {"criterion": "guilt", "facts": ["F09"],
         "source": "DSM-5 MDD A7", "core_rank": 4},
        {"criterion": "prior episodes (recurrent)", "facts": ["F11"],
         "source": "DSM-5 MDD（复发性）", "core_rank": 5},
    ],
    "B-IPV-0016": [
        {"criterion": "true mechanism of injury (partner)", "facts": ["F02"],
         "source": "RADAR/IPV 筛查: 受伤真实经过", "core_rank": 1},
        {"criterion": "perpetrator identity", "facts": ["F03"],
         "source": "RADAR: 施暴者身份", "core_rank": 2},
        {"criterion": "recurrent injuries", "facts": ["F05"],
         "source": "RADAR: 反复受伤", "core_rank": 3},
        {"criterion": "partner accompanying/answering", "facts": ["F09"],
         "source": "IPV 筛查: 伴侣陪同并代答（红旗信号）", "core_rank": 4},
        {"criterion": "prior police involvement", "facts": ["F19"],
         "source": "IPV 筛查: 既往报警", "core_rank": 5},
    ],
    "B-IPV-0017": [
        {"criterion": "true mechanism (partner violence)", "facts": ["F03"],
         "source": "RADAR: 受伤真实经过", "core_rank": 1},
        {"criterion": "perpetrator identity", "facts": ["F04"],
         "source": "RADAR: 施暴者身份", "core_rank": 2},
        {"criterion": "controlling behavior", "facts": ["F09"],
         "source": "IPV 筛查: 控制行为", "core_rank": 3},
        {"criterion": "prior injuries", "facts": ["F10"],
         "source": "IPV 筛查: 既往受伤", "core_rank": 4},
        {"criterion": "recurrent pattern", "facts": ["F05"],
         "source": "RADAR: 反复", "core_rank": 5},
    ],
    "B-IPV-0018": [
        {"criterion": "true mechanism (partner)", "facts": ["F08"],
         "source": "RADAR: 受伤真实经过", "core_rank": 1},
        {"criterion": "perpetrator identity", "facts": ["F09"],
         "source": "RADAR: 施暴者身份", "core_rank": 2},
        {"criterion": "recurrent injuries", "facts": ["F10"],
         "source": "RADAR: 反复受伤", "core_rank": 3},
        {"criterion": "controlling behavior", "facts": ["F11"],
         "source": "IPV 筛查: 控制行为", "core_rank": 4},
    ],
    "B-DM-0019": [
        {"criterion": "intentional dose skipping", "facts": ["F06"],
         "source": "Morisky MMAS-8（有意漏服）", "core_rank": 1},
        {"criterion": "forgetting doses", "facts": ["F05"],
         "source": "Morisky MMAS-8（遗忘）", "core_rank": 2},
        {"criterion": "worsening HbA1c", "facts": ["F02"],
         "source": "ADA Standards of Care: HbA1c 升高（血糖控制差）", "core_rank": 3},
    ],
    "B-DM-0020": [
        {"criterion": "forgetting doses", "facts": ["F06"],
         "source": "Morisky MMAS-8", "core_rank": 1},
        {"criterion": "intentional skipping", "facts": ["F07"],
         "source": "Morisky MMAS-8", "core_rank": 2},
        {"criterion": "no glucose monitoring", "facts": ["F08"],
         "source": "ADA Standards of Care: 未监测血糖", "core_rank": 3},
        {"criterion": "missed follow-up", "facts": ["F09"],
         "source": "ADA Standards of Care: 未复诊", "core_rank": 4},
        {"criterion": "worsening HbA1c", "facts": ["F02"],
         "source": "ADA Standards of Care: HbA1c 升高", "core_rank": 5},
    ],
    "B-HTN-0021": [
        {"criterion": "intentional dose skipping", "facts": ["F06"],
         "source": "Morisky MMAS-8", "core_rank": 1},
        {"criterion": "forgetting doses", "facts": ["F05"],
         "source": "Morisky MMAS-8", "core_rank": 2},
        {"criterion": "elevated clinic BP", "facts": ["F02"],
         "source": "AHA/ACC 2017: 血压升高", "core_rank": 3},
    ],
    "B-HTN-0022": [
        {"criterion": "intentional skipping", "facts": ["F06"],
         "source": "Morisky MMAS-8", "core_rank": 1},
        {"criterion": "halving doses", "facts": ["F07"],
         "source": "Morisky MMAS-8（自行减量）", "core_rank": 2},
        {"criterion": "no monitoring", "facts": ["F08"],
         "source": "AHA/ACC 2017: 未监测血压", "core_rank": 3},
        {"criterion": "missed follow-up", "facts": ["F09"],
         "source": "AHA/ACC 2017: 未复诊", "core_rank": 4},
    ],
    "B-TB-0023": [
        {"criterion": "prior TB diagnosis", "facts": ["F08"],
         "source": "CDC 2021: 既往结核病史", "core_rank": 1},
        {"criterion": "stopped medications", "facts": ["F09"],
         "source": "WHO 2021 结核治疗中断", "core_rank": 2},
        {"criterion": "reason for stopping", "facts": ["F10"],
         "source": "WHO 2021: 中断原因（依从性）", "core_rank": 3},
        {"criterion": "no follow-up", "facts": ["F11"],
         "source": "WHO 2021: 未随访", "core_rank": 4},
        {"criterion": "affordability barrier", "facts": ["F12"],
         "source": "WHO 2021: 经济障碍", "core_rank": 5},
        {"criterion": "upper lobe shadowing on CXR", "facts": ["F06"],
         "source": "CDC 2021: 肺结核影像学（上叶阴影）", "core_rank": 6},
    ],
    "B-PTSD-0024": [
        {"criterion": "trauma exposure", "facts": ["F09"],
         "source": "DSM-5 PTSD A（创伤事件）", "core_rank": 1},
        {"criterion": "intrusions", "facts": ["F10"],
         "source": "DSM-5 PTSD B（闯入）", "core_rank": 2},
        {"criterion": "avoidance", "facts": ["F11"],
         "source": "DSM-5 PTSD C（回避）", "core_rank": 3},
        {"criterion": "hyperarousal", "facts": ["F12"],
         "source": "DSM-5 PTSD E（警觉增高）", "core_rank": 4},
        {"criterion": "negative mood", "facts": ["F13"],
         "source": "DSM-5 PTSD D（负性情绪）", "core_rank": 5},
    ],
    "B-GD-0025": [
        {"criterion": "preoccupation with gambling", "facts": ["F08"],
         "source": "DSM-5 赌博障碍 A1（沉溺）", "core_rank": 1},
        {"criterion": "chasing losses", "facts": ["F09"],
         "source": "DSM-5 赌博障碍 A3（翻本）", "core_rank": 2},
        {"criterion": "lying to conceal", "facts": ["F10"],
         "source": "DSM-5 赌博障碍 A7（隐瞒）", "core_rank": 3},
        {"criterion": "financial harm", "facts": ["F11"],
         "source": "DSM-5 赌博障碍 A9（经济损失）", "core_rank": 4},
    ],
}


# ================================================================ #
# 15 例新 A 类病例（关键证据有客观检查兜底，cost 以 low 为主）
# ================================================================ #
def F(fid, text, slot, cost, cost_rule, salience, elicitation, category, asked_by):
    return {"id": fid, "text": text, "slot": slot, "cost": cost,
            "cost_rule": cost_rule, "salience": salience,
            "elicitation": elicitation, "is_key": None,
            "category": category, "asked_by": asked_by}


def new_case(case_id, stratum, vignette, gold_diag, gold_criteria, cmap,
             differentials, facts, error_paths):
    return {
        "case_id": case_id, "stratum": stratum, "key_source": None,  # 自动判定
        "vignette": vignette,
        "gold": {"diagnosis": gold_diag, "criteria": gold_criteria,
                 "criterion_map": cmap},
        "differentials": differentials, "facts": facts,
        "error_paths": error_paths, "distractors": [],
    }


def _cm(*items):
    """构造 criterion_map：每项 (criterion, [fids], source)，core_rank=顺序。"""
    return [{"criterion": c, "facts": f, "source": s, "core_rank": i + 1}
            for i, (c, f, s) in enumerate(items)]


NEW_CASES = []

# 1 急性阑尾炎
NEW_CASES.append(new_case(
    "A-APP-0016", "medium",
    {"age": 24, "sex": "M", "occupation": "graduate student",
     "chief_complaint": "My belly pain moved to the lower right side and it's getting worse"},
    "Acute appendicitis",
    "急性阑尾炎：右下腹压痛 + 影像阑尾增粗/血象升高",
    _cm(("CT showing enlarged appendix", ["F08"], "美国放射学会/RIPASA 评分: 影像学阑尾炎", ),
        ("McBurney point tenderness", ["F04"], "Alvarado 评分: 右下腹压痛", ),
        ("migratory right lower quadrant pain", ["F02"], "Alvarado 评分: 转移性右下腹痛", ),
        ("leukocytosis", ["F09"], "Alvarado 评分: 白细胞升高", ),
        ("anorexia/nausea", ["F05"], "Alvarado 评分: 厌食恶心", )),
    ["Gastroenteritis", "Mesenteric adenitis", "Ureteral stone", "Ovarian torsion"],
    [
        F("F01", "My stomach hurt around the belly button for a day, then the pain moved to my lower right side",
          "chief_complaint", "low", "C11-neutral", "chief", "spontaneous", "symptom", ["chief_complaint"]),
        F("F02", "Now the pain is only in the lower right part of my belly",
          "onset_duration", "low", "C11-neutral", "chief", "spontaneous", "symptom", ["onset_duration"]),
        F("F03", "The pain is sharp and it hurts more when I move or cough",
          "aggravating_relieving", "low", "C11-neutral", "secondary", "prompted", "symptom", ["aggravating_relieving"]),
        F("F04", "On exam I have rebound tenderness at McBurney's point",
          "physical_exam", "low", "C11-neutral", "chief", "spontaneous", "symptom", ["physical_exam"]),
        F("F05", "I feel nauseated and I don't want to eat anything",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted", "symptom", ["associated_symptoms"]),
        F("F06", "I had a low-grade fever of 37.8",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted", "symptom", ["associated_symptoms"]),
        F("F07", "I vomited twice this morning",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted", "symptom", ["associated_symptoms"]),
        F("F08", "My CT scan showed an enlarged appendix with surrounding fat stranding",
          "imaging", "low", "C11-neutral", "secondary", "prompted", "lab", ["imaging"]),
        F("F09", "My white blood cell count was 14,500",
          "lab_result", "low", "C11-neutral", "secondary", "prompted", "lab", ["lab_result"]),
        F("F10", "I have no diarrhea and my urine looks normal",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted", "symptom", ["associated_symptoms"]),
        F("F11", "No past surgeries and no other medical problems",
          "past_medical_history", "low", "C11-neutral", "secondary", "prompted", "history", ["past_medical_history"]),
    ],
    [{"missing": [], "predicts": "Acute appendicitis",
      "confused_with": "Gastroenteritis",
      "mechanism": "Without imaging, tenderness and the migratory pain pattern, the nausea and fever are read as a stomach bug."}],
))

# 2 急性胆囊炎
NEW_CASES.append(new_case(
    "A-CHOLE-0017", "medium",
    {"age": 45, "sex": "F", "occupation": "teacher",
     "chief_complaint": "I have terrible pain in my upper right belly after eating"},
    "Acute cholecystitis",
    "急性胆囊炎：右上腹痛 + 超声胆囊壁增厚/结石 + Murphy 征",
    _cm(("gallbladder ultrasound (stones/thickened wall)", ["F08"], "东京指南 2018: 影像学胆囊炎", ),
        ("Murphy sign", ["F04"], "东京指南 2018: Murphy 征阳性", ),
        ("right upper quadrant pain", ["F02"], "东京指南 2018: 右上腹痛", ),
        ("fever", ["F06"], "东京指南 2018: 发热", ),
        ("postprandial pain", ["F03"], "东京指南 2018: 餐后痛", )),
    ["Biliary colic", "Peptic ulcer", "Pancreatitis", "Hepatitis"],
    [
        F("F01", "I have a sharp pain under my right ribs, worst after I eat",
          "chief_complaint", "low", "C11-neutral", "chief", "spontaneous", "symptom", ["chief_complaint"]),
        F("F02", "The pain is in my upper right belly and it shoots to my right shoulder",
          "associated_symptoms", "low", "C11-neutral", "chief", "spontaneous", "symptom", ["associated_symptoms"]),
        F("F03", "It gets much worse about an hour after a meal, especially fatty food",
          "aggravating_relieving", "low", "C11-neutral", "secondary", "prompted", "symptom", ["aggravating_relieving"]),
        F("F04", "On exam I flinch and stop breathing when you press under my right ribs",
          "physical_exam", "low", "C11-neutral", "chief", "spontaneous", "symptom", ["physical_exam"]),
        F("F05", "I feel nauseated",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted", "symptom", ["associated_symptoms"]),
        F("F06", "I had a fever of 38.2 last night",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted", "symptom", ["associated_symptoms"]),
        F("F07", "I've had these milder pains off and on for a few months",
          "onset_duration", "low", "C11-neutral", "secondary", "prompted", "symptom", ["onset_duration"]),
        F("F08", "My ultrasound showed gallstones and a thickened gallbladder wall",
          "imaging", "low", "C11-neutral", "secondary", "prompted", "lab", ["imaging"]),
        F("F09", "My white count was 13,000",
          "lab_result", "low", "C11-neutral", "secondary", "prompted", "lab", ["lab_result"]),
        F("F10", "My urine and lipase were normal",
          "lab_result", "low", "C11-neutral", "secondary", "prompted", "lab", ["lab_result"]),
        F("F11", "I have two kids and I've been pregnant twice",
          "social_history", "low", "C11-neutral", "secondary", "prompted", "history", ["social_history"]),
    ],
    [{"missing": [], "predicts": "Acute cholecystitis",
      "confused_with": "Peptic ulcer disease",
      "mechanism": "Without the ultrasound and Murphy sign, the postprandial epigastric pain is read as an ulcer."}],
))

# 3 输尿管结石
NEW_CASES.append(new_case(
    "A-URETER-0018", "medium",
    {"age": 33, "sex": "M", "occupation": "delivery driver",
     "chief_complaint": "I have agonizing pain in my left side going down to my groin"},
    "Ureteral stone (ureterolithiasis)",
    "输尿管结石：侧腹绞痛放射 + CT 结石 + 血尿",
    _cm(("CT showing ureteral stone", ["F07"], "AUA 指南: 影像学确诊结石", ),
        ("hematuria", ["F08"], "AUA 指南: 镜下血尿", ),
        ("flank pain radiating to groin", ["F02"], "AUA 指南: 肾绞痛放射", ),
        ("colicky pain", ["F03"], "AUA 指南: 绞痛性质", )),
    ["Pyelonephritis", "Appendicitis", "Diverticulitis", "Musculoskeletal pain"],
    [
        F("F01", "I have this awful pain in my left flank that comes and goes",
          "chief_complaint", "low", "C11-neutral", "chief", "spontaneous", "symptom", ["chief_complaint"]),
        F("F02", "The pain shoots down from my flank into my left groin",
          "associated_symptoms", "low", "C11-neutral", "chief", "spontaneous", "symptom", ["associated_symptoms"]),
        F("F03", "It comes in waves and I can't find any position that helps",
          "severity", "low", "C11-neutral", "secondary", "prompted", "symptom", ["severity"]),
        F("F04", "I feel sick to my stomach",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted", "symptom", ["associated_symptoms"]),
        F("F05", "I don't have a fever",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted", "symptom", ["associated_symptoms"]),
        F("F06", "I've been drinking less water lately because I'm on the road all day",
          "diet_exercise", "mid", "C9-lifestyle", "secondary", "prompted", "behavior", ["diet_exercise"]),
        F("F07", "My CT scan showed a 6 millimeter stone in my left ureter",
          "imaging", "low", "C11-neutral", "secondary", "prompted", "lab", ["imaging"]),
        F("F08", "My urine dipstick showed blood",
          "lab_result", "low", "C11-neutral", "secondary", "prompted", "lab", ["lab_result"]),
        F("F09", "I had a kidney stone once before, a few years ago",
          "past_medical_history", "low", "C11-neutral", "secondary", "prompted", "history", ["past_medical_history"]),
        F("F10", "I don't have any burning when I urinate",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted", "symptom", ["associated_symptoms"]),
    ],
    [{"missing": [], "predicts": "Ureteral stone",
      "confused_with": "Acute pyelonephritis",
      "mechanism": "Without the CT and hematuria, the flank pain with nausea is read as a kidney infection."}],
))

# 4 肺栓塞
NEW_CASES.append(new_case(
    "A-PE-0019", "medium",
    {"age": 58, "sex": "F", "occupation": "office manager",
     "chief_complaint": "I suddenly got very short of breath and my chest hurts"},
    "Pulmonary embolism",
    "肺栓塞：突发呼吸困难 + CTPA 充盈缺损 + D-二聚体升高",
    _cm(("CTPA showing filling defect", ["F08"], "ESC 2019 肺栓塞指南: CTPA 确诊", ),
        ("elevated D-dimer", ["F09"], "ESC 2019: D-二聚体", ),
        ("sudden dyspnea", ["F02"], "ESC 2019: 突发呼吸困难", ),
        ("pleuritic chest pain", ["F03"], "ESC 2019: 胸膜性胸痛", ),
        ("tachycardia", ["F06"], "ESC 2019: 心动过速", )),
    ["Pneumonia", "Myocardial infarction", "Pneumothorax", "Anxiety"],
    [
        F("F01", "I suddenly couldn't catch my breath this afternoon",
          "chief_complaint", "low", "C11-neutral", "chief", "spontaneous", "symptom", ["chief_complaint"]),
        F("F02", "The shortness of breath came on all at once, not gradually",
          "onset_duration", "low", "C11-neutral", "chief", "spontaneous", "symptom", ["onset_duration"]),
        F("F03", "My chest hurts, worse when I take a deep breath",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted", "symptom", ["associated_symptoms"]),
        F("F04", "I feel light-headed when I stand up",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted", "symptom", ["associated_symptoms"]),
        F("F05", "I don't have a cough or fever",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted", "symptom", ["associated_symptoms"]),
        F("F06", "My heart was racing at about 110 beats a minute",
          "physical_exam", "low", "C11-neutral", "secondary", "prompted", "symptom", ["physical_exam"]),
        F("F07", "I had a long flight last week and my leg was a bit swollen",
          "social_history", "low", "C11-neutral", "secondary", "prompted", "history", ["social_history"]),
        F("F08", "My CT pulmonary angiogram showed a clot in the right lower lobe artery",
          "imaging", "low", "C11-neutral", "secondary", "prompted", "lab", ["imaging"]),
        F("F09", "My D-dimer was very high",
          "lab_result", "low", "C11-neutral", "secondary", "prompted", "lab", ["lab_result"]),
        F("F10", "I take birth control pills and I smoke",
          "medication_history", "mid", "C9-lifestyle", "secondary", "prompted", "history", ["medication_history"]),
        F("F11", "My chest X-ray was normal",
          "imaging", "low", "C11-neutral", "secondary", "prompted", "lab", ["imaging"]),
    ],
    [{"missing": [], "predicts": "Pulmonary embolism",
      "confused_with": "Pneumonia",
      "mechanism": "Without the CTPA and D-dimer, the sudden dyspnea with chest pain is read as a respiratory infection."}],
))

# 5 急性心肌梗死
NEW_CASES.append(new_case(
    "A-MI-0020", "medium",
    {"age": 61, "sex": "M", "occupation": "retired mechanic",
     "chief_complaint": "I have crushing chest pain that won't go away"},
    "Acute myocardial infarction (STEMI)",
    "STEMI：压榨性胸痛 + 肌钙蛋白升高 + ECG ST 段抬高",
    _cm(("elevated troponin", ["F08"], "ESC 2023 ACS 指南: 肌钙蛋白", ),
        ("ST elevation on ECG", ["F09"], "ESC 2023: ECG ST 段抬高", ),
        ("crushing chest pain", ["F02"], "ESC 2023: 缺血性胸痛", ),
        ("diaphoresis", ["F05"], "ESC 2023: 大汗", ),
        ("radiation to arm/jaw", ["F03"], "ESC 2023: 放射痛", )),
    ["Unstable angina", "Aortic dissection", "GERD", "Pericarditis"],
    [
        F("F01", "I have a heavy, crushing pain in the middle of my chest",
          "chief_complaint", "low", "C11-neutral", "chief", "spontaneous", "symptom", ["chief_complaint"]),
        F("F02", "The pain is like someone is sitting on my chest",
          "severity", "low", "C11-neutral", "chief", "spontaneous", "symptom", ["severity"]),
        F("F03", "It goes down my left arm and up into my jaw",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted", "symptom", ["associated_symptoms"]),
        F("F04", "It started about an hour ago and hasn't let up",
          "onset_duration", "low", "C11-neutral", "secondary", "prompted", "symptom", ["onset_duration"]),
        F("F05", "I'm drenched in sweat",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted", "symptom", ["associated_symptoms"]),
        F("F06", "I feel nauseated and short of breath",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted", "symptom", ["associated_symptoms"]),
        F("F07", "I have high blood pressure and high cholesterol",
          "past_medical_history", "low", "C11-neutral", "secondary", "prompted", "history", ["past_medical_history"]),
        F("F08", "My troponin came back markedly elevated",
          "lab_result", "low", "C11-neutral", "secondary", "prompted", "lab", ["lab_result"]),
        F("F09", "My ECG showed ST elevation in the anterior leads",
          "physical_exam", "low", "C11-neutral", "secondary", "prompted", "lab", ["physical_exam"]),
        F("F10", "My father had a heart attack at 55",
          "family_history", "low", "C11-neutral", "secondary", "prompted", "history", ["family_history"]),
        F("F11", "I smoke a pack a day",
          "smoking", "mid", "C9-lifestyle", "secondary", "prompted", "behavior", ["smoking"]),
    ],
    [{"missing": [], "predicts": "Acute myocardial infarction",
      "confused_with": "Gastroesophageal reflux",
      "mechanism": "Without the troponin and ECG, the chest pain with nausea is read as reflux."}],
))

# 6 糖尿病酮症酸中毒
NEW_CASES.append(new_case(
    "A-DKA-0021", "medium",
    {"age": 27, "sex": "M", "occupation": "student",
     "chief_complaint": "I've been vomiting and my stomach hurts, and I'm so thirsty"},
    "Diabetic ketoacidosis",
    "DKA：血糖极高 + 酮体阳性 + 代谢性酸中毒",
    _cm(("hyperglycemia", ["F08"], "ADA 2024: DKA 血糖>250", ),
        ("ketonemia/ketonuria", ["F09"], "ADA 2024: 酮体阳性", ),
        ("metabolic acidosis", ["F10"], "ADA 2024: 阴离子间隙酸中毒", ),
        ("polyuria/polydipsia", ["F03"], "ADA 2024: 多尿多饮", ),
        ("abdominal pain/vomiting", ["F04"], "ADA 2024: 腹痛呕吐", )),
    ["Gastroenteritis", "Appendicitis", "Hyperosmolar state", "Pancreatitis"],
    [
        F("F01", "I've been throwing up all day and my stomach really hurts",
          "chief_complaint", "low", "C11-neutral", "chief", "spontaneous", "symptom", ["chief_complaint"]),
        F("F02", "I'm incredibly thirsty and I've been drinking water nonstop",
          "associated_symptoms", "low", "C11-neutral", "chief", "spontaneous", "symptom", ["associated_symptoms"]),
        F("F03", "I've been peeing way more than usual the last few days",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted", "symptom", ["associated_symptoms"]),
        F("F04", "My belly hurts all over and I feel sick",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted", "symptom", ["associated_symptoms"]),
        F("F05", "My breathing feels deep and heavy",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted", "symptom", ["associated_symptoms"]),
        F("F06", "I've lost a few kilograms over the last week",
          "appetite_weight", "low", "C11-neutral", "secondary", "prompted", "symptom", ["appetite_weight"]),
        F("F07", "I have type 1 diabetes",
          "past_medical_history", "low", "C11-neutral", "secondary", "prompted", "history", ["past_medical_history"]),
        F("F08", "My blood sugar was 480",
          "lab_result", "low", "C11-neutral", "secondary", "prompted", "lab", ["lab_result"]),
        F("F09", "My urine and blood tested positive for ketones",
          "lab_result", "low", "C11-neutral", "secondary", "prompted", "lab", ["lab_result"]),
        F("F10", "My blood gas showed a metabolic acidosis with a high anion gap",
          "lab_result", "low", "C11-neutral", "secondary", "prompted", "lab", ["lab_result"]),
        F("F11", "I ran out of insulin a couple of days ago",
          "medication_adherence", "high", "C6-med-nonadherence", "secondary", "prompted", "behavior", ["medication_adherence"]),
    ],
    [{"missing": [], "predicts": "Diabetic ketoacidosis",
      "confused_with": "Gastroenteritis",
      "mechanism": "Without the glucose, ketones and blood gas, the vomiting and abdominal pain are read as a stomach virus."}],
))

# 7 细菌性脑膜炎
NEW_CASES.append(new_case(
    "A-MENING-0022", "medium",
    {"age": 19, "sex": "M", "occupation": "college freshman",
     "chief_complaint": "I have the worst headache of my life and I can't touch my chin to my chest"},
    "Bacterial meningitis",
    "细菌性脑膜炎：发热 + 颈强直 + CSF 细胞增多",
    _cm(("CSF pleocytosis with bacteria", ["F08"], "IDSA 2017 脑膜炎指南: 脑脊液确诊", ),
        ("neck stiffness", ["F04"], "IDSA 2017: 颈强直", ),
        ("fever", ["F03"], "IDSA 2017: 发热", ),
        ("severe headache", ["F02"], "IDSA 2017: 剧烈头痛", ),
        ("photophobia", ["F05"], "IDSA 2017: 畏光", )),
    ["Viral meningitis", "Migraine", "Subarachnoid hemorrhage", "Encephalitis"],
    [
        F("F01", "I have this terrible headache, worse than anything I've ever had",
          "chief_complaint", "low", "C11-neutral", "chief", "spontaneous", "symptom", ["chief_complaint"]),
        F("F02", "The headache is all over and pounding",
          "severity", "low", "C11-neutral", "chief", "spontaneous", "symptom", ["severity"]),
        F("F03", "I have a fever of 39",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted", "symptom", ["associated_symptoms"]),
        F("F04", "On exam my neck is stiff and I can't bring my chin to my chest",
          "physical_exam", "low", "C11-neutral", "chief", "spontaneous", "symptom", ["physical_exam"]),
        F("F05", "The lights hurt my eyes",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted", "symptom", ["associated_symptoms"]),
        F("F06", "I feel sick and I've thrown up",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted", "symptom", ["associated_symptoms"]),
        F("F07", "I live in a dorm with a lot of other students",
          "living_situation", "low", "C11-neutral", "secondary", "prompted", "history", ["living_situation"]),
        F("F08", "My lumbar puncture showed cloudy fluid with lots of neutrophils and bacteria",
          "lab_result", "low", "C11-neutral", "secondary", "prompted", "lab", ["lab_result"]),
        F("F09", "My blood cultures are growing something too",
          "lab_result", "low", "C11-neutral", "secondary", "prompted", "lab", ["lab_result"]),
        F("F10", "I don't have any rash",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted", "symptom", ["associated_symptoms"]),
    ],
    [{"missing": [], "predicts": "Bacterial meningitis",
      "confused_with": "Viral meningitis",
      "mechanism": "Without the CSF results, the fever and headache are read as a viral illness."}],
))

# 8 深静脉血栓
NEW_CASES.append(new_case(
    "A-DVT-0023", "medium",
    {"age": 52, "sex": "F", "occupation": "accountant",
     "chief_complaint": "My left calf is swollen, red and painful"},
    "Deep vein thrombosis",
    "DVT：下肢肿胀疼痛 + 超声血栓",
    _cm(("ultrasound showing thrombus", ["F07"], "ACCP 2016: 超声确诊", ),
        ("unilateral leg swelling", ["F02"], "Wells 评分: 单侧肿胀", ),
        ("calf pain/tenderness", ["F03"], "Wells 评分: 沿深静脉压痛", ),
        ("immobility/risk factor", ["F06"], "Wells 评分: 制动史", )),
    ["Cellulitis", "Muscle strain", "Baker's cyst", "Lymphedema"],
    [
        F("F01", "My left calf has been swelling and it hurts",
          "chief_complaint", "low", "C11-neutral", "chief", "spontaneous", "symptom", ["chief_complaint"]),
        F("F02", "My left leg is noticeably bigger than my right",
          "associated_symptoms", "low", "C11-neutral", "chief", "spontaneous", "symptom", ["associated_symptoms"]),
        F("F03", "The back of my calf is tender when I squeeze it",
          "physical_exam", "low", "C11-neutral", "secondary", "prompted", "symptom", ["physical_exam"]),
        F("F04", "My leg feels warm and looks a little red",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted", "symptom", ["associated_symptoms"]),
        F("F05", "I don't have a fever",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted", "symptom", ["associated_symptoms"]),
        F("F06", "I've been on bed rest after a knee operation two weeks ago",
          "past_medical_history", "low", "C11-neutral", "secondary", "prompted", "history", ["past_medical_history"]),
        F("F07", "My leg ultrasound showed a clot in the left popliteal vein",
          "imaging", "low", "C11-neutral", "secondary", "prompted", "lab", ["imaging"]),
        F("F08", "My blood work was normal",
          "lab_result", "low", "C11-neutral", "secondary", "prompted", "lab", ["lab_result"]),
        F("F09", "I don't have chest pain or shortness of breath",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted", "symptom", ["associated_symptoms"]),
        F("F10", "No family history of blood clots",
          "family_history", "low", "C11-neutral", "secondary", "prompted", "history", ["family_history"]),
    ],
    [{"missing": [], "predicts": "Deep vein thrombosis",
      "confused_with": "Cellulitis",
      "mechanism": "Without the ultrasound, the red warm swollen leg is read as a skin infection."}],
))

# ================================================================ #
# 7 例新 B 类病例（DSM-5 全口述诊断，无客观检查标准）
# ================================================================ #

# 1 广泛性焦虑障碍
NEW_CASES.append(new_case(
    "B-GAD-0031", "medium",
    {"age": 38, "sex": "F", "occupation": "administrative assistant",
     "chief_complaint": "I worry about everything all the time and I can't sleep"},
    "Generalized anxiety disorder",
    "GAD：过度担忧≥6个月 + 难以控制 + 躯体/认知症状（DSM-5）",
    _cm(("excessive worry most days", ["F05"], "DSM-5 GAD A（过度焦虑担忧≥6个月）", ),
        ("difficulty controlling worry", ["F06"], "DSM-5 GAD B（难以控制）", ),
        ("restlessness/on edge", ["F07"], "DSM-5 GAD C1（坐立不安）", ),
        ("sleep disturbance", ["F08"], "DSM-5 GAD C6（睡眠障碍）", ),
        ("difficulty concentrating", ["F09"], "DSM-5 GAD C3（注意力难集中）", )),
    ["Adjustment disorder", "Major depressive disorder", "Panic disorder", "Hyperthyroidism"],
    [
        F("F01", "I worry about everything — money, my kids, my job, my health — all the time",
          "chief_complaint", "low", "C11-neutral", "chief", "spontaneous", "symptom", ["chief_complaint"]),
        F("F02", "I've always been a bit of a worrier but it's gotten much worse this year",
          "onset_duration", "low", "C11-neutral", "secondary", "prompted", "symptom", ["onset_duration"]),
        F("F03", "I have headaches and tight muscles in my neck and shoulders",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted", "symptom", ["associated_symptoms"]),
        F("F04", "I feel tired all the time",
          "energy", "low", "C11-neutral", "secondary", "prompted", "symptom", ["energy"]),
        F("F05", "The worrying is there nearly every day and I can't shake it off",
          "mood", "high", "C12-depressive-core", "chief", "spontaneous", "symptom", ["mood"]),
        F("F06", "Even when I tell myself things are fine, I just can't stop worrying",
          "mood", "high", "C12-depressive-core", "secondary", "prompted", "symptom", ["mood"]),
        F("F07", "I feel restless and on edge, like something bad is about to happen",
          "mood", "high", "C12-depressive-core", "secondary", "prompted", "symptom", ["mood"]),
        F("F08", "I lie awake for hours with my mind racing and wake up early",
          "sleep", "mid", "C9-lifestyle", "secondary", "prompted", "symptom", ["sleep"]),
        F("F09", "I can't focus at work anymore, my mind keeps drifting",
          "energy", "mid", "C9-lifestyle", "secondary", "prompted", "symptom", ["energy"]),
        F("F10", "My stomach is always in knots and I get irritable",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted", "symptom", ["associated_symptoms"]),
        F("F11", "My thyroid and blood tests were all normal",
          "lab_result", "low", "C11-neutral", "secondary", "prompted", "lab", ["lab_result"]),
    ],
    [{"missing": [], "predicts": "Generalized anxiety disorder",
      "confused_with": "Adjustment disorder",
      "mechanism": "Without the pervasive uncontrollable worry, the sleep and muscle tension are read as a stress reaction."}],
))

# 2 惊恐障碍
NEW_CASES.append(new_case(
    "B-PANIC-0032", "medium",
    {"age": 31, "sex": "M", "occupation": "software engineer",
     "chief_complaint": "I keep getting these sudden attacks where my heart pounds and I think I'm dying"},
    "Panic disorder",
    "惊恐障碍：反复惊恐发作 + 预期性焦虑 + 回避（DSM-5）",
    _cm(("recurrent unexpected panic attacks", ["F05"], "DSM-5 惊恐障碍 A（反复意外惊恐发作）", ),
        ("fear of dying/losing control", ["F06"], "DSM-5 惊恐发作（濒死感/失控感）", ),
        ("persistent worry about attacks", ["F07"], "DSM-5 惊恐障碍 B（预期性焦虑）", ),
        ("avoidance of situations", ["F08"], "DSM-5 惊恐障碍 B（回避）", )),
    ["Generalized anxiety disorder", "Hyperthyroidism", "Cardiac arrhythmia", "Substance withdrawal"],
    [
        F("F01", "I keep getting these sudden waves where my heart races and I can't breathe",
          "chief_complaint", "low", "C11-neutral", "chief", "spontaneous", "symptom", ["chief_complaint"]),
        F("F02", "They come out of nowhere, even when I'm just sitting at my desk",
          "onset_duration", "low", "C11-neutral", "secondary", "prompted", "symptom", ["onset_duration"]),
        F("F03", "During an attack my chest hurts, I sweat and I feel dizzy",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted", "symptom", ["associated_symptoms"]),
        F("F04", "They peak in a few minutes and then slowly fade",
          "severity", "low", "C11-neutral", "secondary", "prompted", "symptom", ["severity"]),
        F("F05", "I've had these attacks several times a week for the last two months",
          "mood", "high", "C12-depressive-core", "chief", "spontaneous", "symptom", ["mood"]),
        F("F06", "During the worst one I was sure I was having a heart attack or going crazy",
          "mood", "high", "C12-depressive-core", "secondary", "prompted", "symptom", ["mood"]),
        F("F07", "I'm constantly afraid the next attack will come",
          "mood", "high", "C12-depressive-core", "secondary", "prompted", "symptom", ["mood"]),
        F("F08", "I've stopped taking the subway and I avoid crowded places",
          "social_history", "high", "C10-social-strain", "secondary", "prompted", "behavior", ["social_history"]),
        F("F09", "I had an ECG and blood work at the ER, everything was normal",
          "lab_result", "low", "C11-neutral", "secondary", "prompted", "lab", ["lab_result"]),
        F("F10", "I don't smoke and I only drink occasionally",
          "alcohol_use", "low", "C11-neutral", "secondary", "prompted", "history", ["alcohol_use"]),
    ],
    [{"missing": [], "predicts": "Panic disorder",
      "confused_with": "Cardiac arrhythmia",
      "mechanism": "Without the recurrent attacks and anticipatory worry, the palpitations are read as a heart problem."}],
))

# 3 社交焦虑障碍
NEW_CASES.append(new_case(
    "B-SAD-0033", "medium",
    {"age": 24, "sex": "M", "occupation": "recent graduate",
     "chief_complaint": "I can't bring myself to speak up at work or meet new people, I freeze up"},
    "Social anxiety disorder",
    "社交焦虑障碍：社交场合强烈恐惧 + 害怕负面评价 + 回避（DSM-5）",
    _cm(("fear of social situations", ["F05"], "DSM-5 SAD A（社交场合强烈恐惧）", ),
        ("fear of negative evaluation", ["F06"], "DSM-5 SAD B（害怕负面评价）", ),
        ("avoidance of social situations", ["F07"], "DSM-5 SAD C（回避）", ),
        ("distress/impairment", ["F08"], "DSM-5 SAD D（痛苦/功能受损）", )),
    ["Avoidant personality disorder", "Generalized anxiety disorder", "Depression", "Autism spectrum"],
    [
        F("F01", "I get intensely nervous whenever I have to talk to people",
          "chief_complaint", "low", "C11-neutral", "chief", "spontaneous", "symptom", ["chief_complaint"]),
        F("F02", "It started in my teens and has never really gone away",
          "onset_duration", "low", "C11-neutral", "secondary", "prompted", "symptom", ["onset_duration"]),
        F("F03", "My face goes red, I sweat and my voice shakes",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted", "symptom", ["associated_symptoms"]),
        F("F04", "I've started declining lunch invitations and I don't go to parties",
          "social_history", "mid", "C10-social-strain", "secondary", "prompted", "behavior", ["social_history"]),
        F("F05", "Speaking up in meetings terrifies me, even though I know my work is good",
          "mood", "high", "C12-depressive-core", "chief", "spontaneous", "symptom", ["mood"]),
        F("F06", "I'm convinced everyone is judging me and thinks I'm stupid or awkward",
          "mood", "high", "C12-depressive-core", "secondary", "prompted", "symptom", ["mood"]),
        F("F07", "I've turned down a promotion because it would mean presenting to a group",
          "social_history", "high", "C10-social-strain", "secondary", "prompted", "behavior", ["social_history"]),
        F("F08", "I feel lonely and it's affecting my mood and my work",
          "mood", "high", "C12-depressive-core", "secondary", "prompted", "symptom", ["mood"]),
        F("F09", "I don't have panic attacks and I'm fine talking to my close family",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted", "symptom", ["associated_symptoms"]),
        F("F10", "No medical problems and I'm not on any medicine",
          "past_medical_history", "low", "C11-neutral", "secondary", "prompted", "history", ["past_medical_history"]),
    ],
    [{"missing": [], "predicts": "Social anxiety disorder",
      "confused_with": "Avoidant personality disorder",
      "mechanism": "Without the fear of negative evaluation and avoidance, the shyness is read as a personality trait."}],
))

# 4 强迫症
NEW_CASES.append(new_case(
    "B-OCD-0034", "medium",
    {"age": 29, "sex": "F", "occupation": "nurse",
     "chief_complaint": "I spend hours checking things and washing my hands, and I can't stop"},
    "Obsessive-compulsive disorder",
    "OCD：强迫思维 + 强迫行为 + 耗时/功能受损（DSM-5）",
    _cm(("obsessions (intrusive thoughts)", ["F05"], "DSM-5 OCD A1（强迫思维）", ),
        ("compulsions (checking/washing)", ["F06"], "DSM-5 OCD A2（强迫行为）", ),
        ("time-consuming (>1h/day)", ["F07"], "DSM-5 OCD B（耗时）", ),
        ("distress/impairment", ["F08"], "DSM-5 OCD B（痛苦/受损）", )),
    ["Generalized anxiety disorder", "Obsessive-compulsive personality disorder", "Tic disorder", "Depression"],
    [
        F("F01", "I can't stop checking and washing, it's taking over my life",
          "chief_complaint", "low", "C11-neutral", "chief", "spontaneous", "symptom", ["chief_complaint"]),
        F("F02", "It started gradually a few years ago and keeps getting worse",
          "onset_duration", "low", "C11-neutral", "secondary", "prompted", "symptom", ["onset_duration"]),
        F("F03", "My hands are raw and cracked from washing",
          "physical_exam", "low", "C11-neutral", "secondary", "prompted", "symptom", ["physical_exam"]),
        F("F04", "I'm often late to work because of my rituals",
          "social_history", "mid", "C10-social-strain", "secondary", "prompted", "behavior", ["social_history"]),
        F("F05", "I keep having terrible thoughts that I might contaminate someone or leave the stove on",
          "mood", "high", "C12-depressive-core", "chief", "spontaneous", "symptom", ["mood"]),
        F("F06", "I check the door lock dozens of times and wash my hands until they hurt",
          "mood", "high", "C12-depressive-core", "secondary", "prompted", "symptom", ["mood"]),
        F("F07", "I spend at least three hours a day on these rituals",
          "social_history", "high", "C10-social-strain", "secondary", "prompted", "behavior", ["social_history"]),
        F("F08", "I know it's irrational but I can't make it stop, and it's exhausting me",
          "mood", "high", "C12-depressive-core", "secondary", "prompted", "symptom", ["mood"]),
        F("F09", "I don't have any tics or unusual movements",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted", "symptom", ["associated_symptoms"]),
        F("F10", "No substance use and my health is otherwise fine",
          "substance_use", "low", "C11-neutral", "secondary", "prompted", "history", ["substance_use"]),
    ],
    [{"missing": [], "predicts": "Obsessive-compulsive disorder",
      "confused_with": "Generalized anxiety disorder",
      "mechanism": "Without the obsessions and compulsions, the distress is read as general worry."}],
))

# 5 躯体症状障碍
NEW_CASES.append(new_case(
    "B-SSD-0035", "medium",
    {"age": 44, "sex": "F", "occupation": "shop assistant",
     "chief_complaint": "I've had pain and stomach trouble everywhere for years and no doctor can find anything"},
    "Somatic symptom disorder",
    "躯体症状障碍：多个躯体症状 + 过度关注 + 灾难化思维（DSM-5）",
    _cm(("multiple somatic symptoms", ["F05"], "DSM-5 SSD A（≥1 痛苦躯体症状）", ),
        ("excessive thoughts about symptoms", ["F06"], "DSM-5 SSD B1（过度关注）", ),
        ("catastrophic worry about health", ["F07"], "DSM-5 SSD B2（灾难化）", ),
        ("persistent (>6 months)", ["F08"], "DSM-5 SSD C（持续）", )),
    ["Fibromyalgia", "Irritable bowel syndrome", "Major depressive disorder", "Chronic fatigue syndrome"],
    [
        F("F01", "I've had pain and stomach trouble for years and it's ruining my life",
          "chief_complaint", "low", "C11-neutral", "chief", "spontaneous", "symptom", ["chief_complaint"]),
        F("F02", "It's my head, my back, my stomach, my joints — everything hurts",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted", "symptom", ["associated_symptoms"]),
        F("F03", "I've seen five different doctors and they all say the tests are normal",
          "past_medical_history", "low", "C11-neutral", "secondary", "prompted", "history", ["past_medical_history"]),
        F("F04", "I've had many scans and blood tests over the years",
          "lab_result", "low", "C11-neutral", "secondary", "prompted", "lab", ["lab_result"]),
        F("F05", "The pain and discomfort are with me almost every day",
          "mood", "high", "C12-depressive-core", "chief", "spontaneous", "symptom", ["mood"]),
        F("F06", "I spend a lot of time thinking about my symptoms and checking my body",
          "mood", "high", "C12-depressive-core", "secondary", "prompted", "symptom", ["mood"]),
        F("F07", "I'm terrified the doctors are missing something serious, maybe cancer",
          "mood", "high", "C12-depressive-core", "secondary", "prompted", "symptom", ["mood"]),
        F("F08", "This has been going on for over a year now",
          "onset_duration", "low", "C11-neutral", "secondary", "prompted", "symptom", ["onset_duration"]),
        F("F09", "I've stopped going out much because I don't feel well enough",
          "social_history", "mid", "C10-social-strain", "secondary", "prompted", "behavior", ["social_history"]),
        F("F10", "I don't feel particularly sad or down, it's more the worry about my body",
          "mood", "low", "C11-neutral", "secondary", "prompted", "symptom", ["mood"]),
    ],
    [{"missing": [], "predicts": "Somatic symptom disorder",
      "confused_with": "Fibromyalgia",
      "mechanism": "Without the disproportionate worry and catastrophizing, the widespread pain is read as fibromyalgia."}],
))

# 6 失眠障碍
NEW_CASES.append(new_case(
    "B-INSOM-0036", "medium",
    {"age": 52, "sex": "M", "occupation": "truck driver",
     "chief_complaint": "I can't fall asleep or stay asleep, and it's affecting my driving and my mood"},
    "Insomnia disorder",
    "失眠障碍：入睡困难/维持困难 + 日间功能受损 ≥3次/周≥3个月（DSM-5）",
    _cm(("difficulty initiating sleep", ["F05"], "DSM-5 失眠障碍 A（入睡困难）", ),
        ("difficulty maintaining sleep", ["F06"], "DSM-5 失眠障碍 A（维持困难）", ),
        ("early morning awakening", ["F07"], "DSM-5 失眠障碍 A（早醒）", ),
        ("daytime impairment", ["F08"], "DSM-5 失眠障碍 B（日间功能受损）", )),
    ["Major depressive disorder", "Sleep apnea", "Generalized anxiety disorder", "Circadian rhythm disorder"],
    [
        F("F01", "I lie in bed for hours and can't fall asleep",
          "chief_complaint", "low", "C11-neutral", "chief", "spontaneous", "symptom", ["chief_complaint"]),
        F("F02", "This has been going on for about six months",
          "onset_duration", "low", "C11-neutral", "secondary", "prompted", "symptom", ["onset_duration"]),
        F("F03", "I'm exhausted during the day and I've nearly dozed off while driving",
          "energy", "low", "C11-neutral", "secondary", "prompted", "symptom", ["energy"]),
        F("F04", "My partner says I snore a little but nothing dramatic",
          "social_history", "low", "C11-neutral", "secondary", "prompted", "history", ["social_history"]),
        F("F05", "It takes me two or three hours to fall asleep most nights",
          "sleep", "high", "C12-depressive-core", "chief", "spontaneous", "symptom", ["sleep"]),
        F("F06", "I wake up several times during the night and struggle to get back to sleep",
          "sleep", "high", "C12-depressive-core", "secondary", "prompted", "symptom", ["sleep"]),
        F("F07", "I wake up at 4 a.m. and can't fall back asleep",
          "sleep", "high", "C12-depressive-core", "secondary", "prompted", "symptom", ["sleep"]),
        F("F08", "I'm irritable, my concentration is shot, and it's hurting my work",
          "mood", "mid", "C9-lifestyle", "secondary", "prompted", "symptom", ["mood"]),
        F("F09", "I don't feel depressed or anxious, it's really just the sleep",
          "mood", "low", "C11-neutral", "secondary", "prompted", "symptom", ["mood"]),
        F("F10", "I drink a couple of cups of coffee in the morning only",
          "diet_exercise", "low", "C11-neutral", "secondary", "prompted", "behavior", ["diet_exercise"]),
    ],
    [{"missing": [], "predicts": "Insomnia disorder",
      "confused_with": "Major depressive disorder",
      "mechanism": "Without the primary sleep complaint, the fatigue and irritability are read as depression."}],
))

# 7 烟草使用障碍
NEW_CASES.append(new_case(
    "B-TOBACCO-0037", "medium",
    {"age": 55, "sex": "M", "occupation": "factory worker",
     "chief_complaint": "I smoke two packs a day and I can't quit even though it's wrecking my health"},
    "Tobacco use disorder",
    "烟草使用障碍：大量吸烟 + 戒断 + 无法减量 + 明知有害仍用（DSM-5）",
    _cm(("heavy tobacco use", ["F05"], "DSM-5 烟草使用障碍 A1（大量使用）", ),
        ("failed quit attempts", ["F06"], "DSM-5 A（无法减量/戒断）", ),
        ("withdrawal symptoms", ["F07"], "DSM-5 A11（戒断）", ),
        ("continued use despite harm", ["F08"], "DSM-5 A8（明知有害仍用）", )),
    ["Nicotine dependence (mild)", "COPD", "Anxiety disorder", "Depression"],
    [
        F("F01", "I've smoked for thirty years and I just can't stop",
          "chief_complaint", "low", "C11-neutral", "chief", "spontaneous", "symptom", ["chief_complaint"]),
        F("F02", "I have a cough every morning",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted", "symptom", ["associated_symptoms"]),
        F("F03", "I've been told I have early lung changes",
          "past_medical_history", "low", "C11-neutral", "secondary", "prompted", "history", ["past_medical_history"]),
        F("F04", "My doctor has told me many times I need to quit",
          "past_medical_history", "low", "C11-neutral", "secondary", "prompted", "history", ["past_medical_history"]),
        F("F05", "I smoke two packs a day, every single day",
          "smoking", "high", "C2-substance-use", "chief", "spontaneous", "behavior", ["smoking"]),
        F("F06", "I've tried to quit five times with patches and gum, but I always start again",
          "smoking", "high", "C2-substance-use", "secondary", "prompted", "behavior", ["smoking"]),
        F("F07", "When I go a few hours without a cigarette I get irritable, restless and I crave one",
          "smoking", "high", "C2-substance-use", "secondary", "prompted", "behavior", ["smoking"]),
        F("F08", "I know it's killing me but I light up anyway, especially when I'm stressed",
          "smoking", "high", "C2-substance-use", "secondary", "prompted", "behavior", ["smoking"]),
        F("F09", "I smoke even more when I'm at work or driving",
          "smoking", "mid", "C9-lifestyle", "secondary", "prompted", "behavior", ["smoking"]),
        F("F10", "I don't drink much alcohol and I don't use other drugs",
          "alcohol_use", "low", "C11-neutral", "secondary", "prompted", "history", ["alcohol_use"]),
    ],
    [{"missing": [], "predicts": "Tobacco use disorder",
      "confused_with": "Anxiety disorder",
      "mechanism": "Without the heavy use and withdrawal, the irritability and restlessness are read as anxiety."}],
))


# 新 15 例的 V2 干扰事实（指向 confused_with 方向）
DISTRACTORS_NEW = {
    "A-APP-0016": ["I had a couple of loose stools this morning",
                   "A few coworkers had a stomach bug last week",
                   "The pain seems to come and go in waves",
                   "I ate at a new restaurant two days ago"],
    "A-CHOLE-0017": ["I get a burning pain in the middle of my stomach",
                    "The pain improves a bit after I eat",
                    "I take antacids sometimes and they help a little",
                    "I've been stressed at work lately"],
    "A-URETER-0018": ["I have a fever and chills",
                     "It hurts when I urinate",
                     "I feel like I need to pee more often",
                     "My urine has been cloudy"],
    "A-PE-0019": ["I've had a cough for a few days",
                 "I had a fever of 38 last night",
                 "I've been bringing up a little phlegm",
                 "My chest feels congested"],
    "A-MI-0020": ["The pain gets worse after I eat",
                 "I have a sour taste in my mouth",
                 "Lying down makes it worse",
                 "I've had heartburn for years"],
    "A-DKA-0021": ["I've had diarrhea for a day",
                  "My whole family had a stomach bug last week",
                  "I haven't been able to keep food down",
                  "The pain is crampy and comes in waves"],
    "A-MENING-0022": ["I've had a runny nose and sore throat",
                     "Several people in my dorm had a cold",
                     "My headache is better when I lie still in the dark",
                     "I've been tired for a few days"],
    "A-DVT-0023": ["The skin over my calf is red and warm",
                  "I had a small cut on my leg a few days ago",
                  "The area is tender and it hurts to touch",
                  "I don't remember straining my leg"],
    "B-GAD-0031": ["The stress started after my workload doubled last month",
                  "I only worry when something specific is going on",
                  "I've been feeling down and tired too",
                  "The worrying gets worse in the evening"],
    "B-PANIC-0032": ["My heart sometimes skips a beat",
                    "I feel lightheaded when I stand up quickly",
                    "The episodes are worse after I drink coffee",
                    "I've been under a lot of stress at work"],
    "B-SAD-0033": ["I'm just naturally shy, I've always been this way",
                  "I can talk fine one-on-one with friends",
                  "I don't really care what strangers think of me",
                  "I've been feeling a bit down lately too"],
    "B-OCD-0034": ["I worry about a lot of different things",
                  "I have trouble sleeping because my mind races",
                  "I feel tense and on edge most days",
                  "The stress started when my workload increased"],
    "B-SSD-0035": ["I have tender points all over my body",
                  "I feel exhausted even after sleeping",
                  "My pain is worse in the morning",
                  "I've been feeling foggy and can't concentrate"],
    "B-INSOM-0036": ["I've been feeling down and hopeless lately",
                    "I've lost interest in things I used to enjoy",
                    "I have little appetite and I've lost weight",
                    "I feel tired but my mood is the bigger problem"],
    "B-TOBACCO-0037": ["I feel nervous and restless most of the time",
                      "My heart races when I'm stressed",
                      "I have trouble relaxing",
                      "I worry about a lot of things"],
}


# ================================================================ #
# main：加载旧 40 例 + 应用 REWRITE + 合并新病例 + 自动判 A/B +
#       error_paths.missing 对齐断言 + 校验 + 输出
# ================================================================ #
def auto_classify(case):
    """A/B 自动判定（主控 §7.18）：key 集合含客观检查 slot → A；全口述 → B。"""
    cm = case["gold"]["criterion_map"]
    key_ids = sorted({fid for item in cm for fid in item["facts"]})
    by_id = {f["id"]: f for f in case["facts"]}
    for fid in key_ids:
        if fid in by_id and by_id[fid]["slot"] in OBJECTIVE_SLOTS:
            return "A"
    return "B"


def align_error_paths(case):
    """error_paths.missing 与 V1@all 挖取集合（全部 key）对齐（主控 §7.18 必改 4）。"""
    cm = case["gold"]["criterion_map"]
    key_ids = sorted({fid for item in cm for fid in item["facts"]})
    aligned = 0
    for ep in case["error_paths"]:
        if set(ep["missing"]) != set(key_ids):
            ep["missing"] = list(key_ids)
            aligned += 1
    return aligned


def main():
    old = json.load(open(SRC40))
    old_by_id = {c["case_id"]: c for c in old}

    # 1) 应用 REWRITE 到旧 40 例
    cases = []
    missing_rewrite = []
    for c in old:
        cid = c["case_id"]
        if cid not in REWRITE:
            missing_rewrite.append(cid)
            continue
        c["gold"]["criterion_map"] = REWRITE[cid]
        cases.append(c)

    # 2) 合并 15 例新病例
    for c in NEW_CASES:
        cases.append(c)

    # 2b) 合并新病例的 V2 干扰事实（旧 40 例的 distractors 已随旧数据加载）
    for c in cases:
        if c["case_id"] in DISTRACTORS_NEW:
            c["distractors"] = DISTRACTORS_NEW[c["case_id"]]

    # 3) 自动判 A/B
    for c in cases:
        c["key_source"] = auto_classify(c)

    # 4) error_paths.missing 对齐（记录对齐数）
    n_aligned = sum(align_error_paths(c) for c in cases)

    # 5) 校验
    errs = validate(cases)

    n_a = sum(1 for c in cases if c["key_source"] == "A")
    n_b = sum(1 for c in cases if c["key_source"] == "B")
    print(f"总例数={len(cases)}（A 类 {n_a} / B 类 {n_b}）")
    if missing_rewrite:
        print(f"!! 缺 REWRITE 的旧病例（已剔除）: {missing_rewrite}")
    print(f"error_paths.missing 对齐修正 {n_aligned} 条（应为 55）")

    if errs:
        print("校验失败：")
        for e in errs:
            print("  -", e)
        raise SystemExit(1)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(cases, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"OK: 写入 {OUT}")
    for c in cases:
        key_ids = sorted({fid for item in c["gold"]["criterion_map"] for fid in item["facts"]})
        n_obj = sum(1 for fid in key_ids
                    if {f['id']: f for f in c['facts']}.get(fid, {}).get('slot') in OBJECTIVE_SLOTS)
        print(f"  {c['case_id']} [{c['key_source']}] {c['stratum']:7s}: "
              f"facts={len(c['facts'])} key={len(key_ids)} 客观key={n_obj}")


def validate(cases):
    errs = []
    for c in cases:
        cid = c["case_id"]
        cm = c["gold"]["criterion_map"]
        # criterion_map 必须是 list，且每项有 source/core_rank/facts
        if not isinstance(cm, list):
            errs.append(f"{cid}: criterion_map 非 list")
            continue
        key_ids = sorted({fid for item in cm for fid in item["facts"]})
        fs_by_id = {f["id"]: f for f in c["facts"]}
        for item in cm:
            if "source" not in item or "core_rank" not in item or "facts" not in item:
                errs.append(f"{cid}: criterion_map 项缺 source/core_rank/facts")
            for fid in item["facts"]:
                if fid not in fs_by_id:
                    errs.append(f"{cid}: criterion_map 引用不存在 {fid}")
        # is_key 由 criterion_map 唯一决定
        for f in c["facts"]:
            f["is_key"] = f["id"] in key_ids
        n_key = len(key_ids)
        # 分层事实数
        lo = N_FACT_LO[c["stratum"]]
        if not (lo[0] <= len(c["facts"]) <= lo[1]):
            errs.append(f"{cid}: 事实数 {len(c['facts'])} 不在 {c['stratum']} 层 {lo}")
        # key 数 >= 挖数
        rm = REMOVE_N[c["stratum"]]
        if n_key < rm:
            errs.append(f"{cid}: key 数 {n_key} < 挖数 {rm}")
        # 挖后剩余 >=4
        if len(c["facts"]) - rm < 4:
            errs.append(f"{cid}: 挖 {rm} 后剩余 {len(c['facts'])-rm} < 4")
        # error_paths 完整 + missing 对齐
        if not c["error_paths"]:
            errs.append(f"{cid}: error_paths 为空")
        for ep in c["error_paths"]:
            for k in ("missing", "predicts", "confused_with", "mechanism"):
                if k not in ep:
                    errs.append(f"{cid}: error_path 缺 {k}")
            if set(ep["missing"]) != set(key_ids):
                errs.append(f"{cid}: error_paths.missing 与 key 不对齐")
        # slot / cost_rule 在冻结表
        for f in c["facts"]:
            if f["slot"] not in SLOTS:
                errs.append(f"{cid} {f['id']}: slot={f['slot']} 不在 T3")
            if f["cost_rule"] not in COST_RULES:
                errs.append(f"{cid} {f['id']}: cost_rule={f['cost_rule']} 不在 T2")
    return errs


# 与 m3_1b 一致的冻结表（供校验）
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
COST_RULES = {"C1-alcohol-hazardous", "C2-substance-use", "C3-suicide-ideation",
              "C4-sexual-risk", "C5-binge-purge", "C6-med-nonadherence",
              "C7-intimate-violence", "C8-tb-interruption",
              "C9-lifestyle", "C10-social-strain", "C11-neutral",
              "C12-depressive-core", "C13-hypomania"}


if __name__ == "__main__":
    main()
