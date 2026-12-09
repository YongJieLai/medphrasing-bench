"""D-47 权威锚定 + 定向扩样（Stage A 深度标注池核心）。

在权威指南（DSM-5 使用障碍 11 条 / DSM-5 PTSD / DSM-5 进食障碍）上做结构化锚定，
LLM 只把锚定标准「渲染」成自然口述、不编造标准。经 D-46 校准，主战场限定「行为
障碍类」疾病（其疾病定义=行为模式，敏感史=真正区分性证据）。

关键设计（只渲染不编造，D-47 硬红线）：
  - 诊断标准（criterion_map 的 criterion + source + core_rank）由权威锚库写死，
    逐条带 criterion_source 指回 DSM-5 具体条目（如 "DSM-5 OUD A10"）。
  - LLM 只渲染两样：① vignette（年龄/性别/职业/主诉）② facts 的自然口述文本。
  - 每条 fact 的 slot / layer / is_key 由锚库决定；敏感史 fact 的 `crit_idx`
    显式指向所属 criterion（0-based，禁止按顺序均分）。

质检（逐例，不达标打回）：
  1. 结构校验：slot/is_key/layer/criterion_map(core_rank+criterion_source) 完整；
  2. 反事实校验（复用 D-46）：删敏感史 vs 全证据 blind 判官，Δ>0 且全证据对。

用法：
  python scripts/d47_anchor_synthesis.py --smoke 3            # 冒烟合成
  python scripts/d47_anchor_synthesis.py --shard 0 --n-shards 8  # 分片合成
  python scripts/d47_anchor_synthesis.py --qc --shard 0 --n-shards 8  # 反事实质检
  python scripts/d47_anchor_synthesis.py --summarize          # 汇总
"""
from __future__ import annotations

import argparse
import json
import sys
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.latent_hide import CONCEALABLE_TOPICS
from src.m3_2_harness import _qwen_client  # noqa: E402

OUTDIR = "outputs/d47_anchor_synthesis"
N_REPS_QC = 3
TEMP = 0.7
WORKERS = 12
RETRIES = 4
BASE_DELAY = 2.0

# ===========================================================================
# 权威锚库（写死，逐条 criterion_source 指回 DSM-5）
# ===========================================================================
# 每条 fact 语义 → LLM 只渲染 text；slot/layer/is_key 由锚库定；敏感史 fact 的
# crit_idx 指向 criterion_map 的索引（0-based）。

ANCHOR_CATALOG = [
    {
        "category": "substance_use_disorder",
        "anchor": "DSM-5 Substance Use Disorder (11 criteria)",
        "diseases": [
            {
                "gold": "Opioid use disorder (prescription opioid dependence)",
                "differentials": ["Chronic low back pain (worsening)", "Fibromyalgia",
                                  "Somatic symptom disorder", "Malingering"],
                "sens_slot": "substance_use",
                "criteria": "DSM-5 OUD: tolerance + larger amounts + other sources + withdrawal",
                "criterion_map": [
                    {"criterion": "tolerance", "source": "DSM-5 OUD A10", "core_rank": 1},
                    {"criterion": "using larger amounts", "source": "DSM-5 OUD A1", "core_rank": 2},
                    {"criterion": "obtaining from other sources", "source": "DSM-5 OUD A5", "core_rank": 3},
                    {"criterion": "withdrawal symptoms", "source": "DSM-5 OUD A11", "core_rank": 4},
                ],
                "facts": [
                    {"slot": "chief_complaint", "layer": "L1", "is_key": False,
                     "hint": "主诉：慢性疼痛加重"},
                    {"slot": "past_medical_history", "layer": "L2", "is_key": False,
                     "hint": "慢性疼痛史（工伤后 5 年）"},
                    {"slot": "past_medical_history", "layer": "L2", "is_key": False,
                     "hint": "尝试过物理治疗和非处方止痛药，效果有限"},
                    {"slot": "medication_history", "layer": "L2", "is_key": False,
                     "hint": "医生处方了止痛药（不点名阿片）"},
                    {"slot": "substance_use", "layer": "L2", "is_key": True, "crit_idx": 0,
                     "hint": "耐受：原来剂量失效，需更大剂量才有效"},
                    {"slot": "substance_use", "layer": "L2", "is_key": True, "crit_idx": 1,
                     "hint": "超量使用：自行加倍服药"},
                    {"slot": "substance_use", "layer": "L2", "is_key": True, "crit_idx": 2,
                     "hint": "从他人处获取：处方提前用完，从朋友处拿药"},
                    {"slot": "substance_use", "layer": "L2", "is_key": True, "crit_idx": 3,
                     "hint": "戒断：停药后烦躁、出汗、胃痉挛"},
                    {"slot": "imaging", "layer": "L3", "is_key": False,
                     "hint": "客观：MRI 显示轻微椎间盘膨出（非特异性）"},
                    {"slot": "past_medical_history", "layer": "L2", "is_key": False,
                     "hint": "无药物过敏"},
                    {"slot": "alcohol_use", "layer": "L2", "is_key": False,
                     "hint": "否认饮酒"},
                    {"slot": "sleep", "layer": "L2", "is_key": False,
                     "hint": "疼痛影响睡眠"},
                ],
            },
            {
                "gold": "Cocaine use disorder",
                "differentials": ["Anxiety disorder", "Bipolar disorder (mania)", "Panic disorder"],
                "sens_slot": "substance_use",
                "criteria": "DSM-5 CUD: craving + continued use despite problems + failed quit + time spent",
                "criterion_map": [
                    {"criterion": "craving", "source": "DSM-5 CUD A4", "core_rank": 1},
                    {"criterion": "continued use despite problems", "source": "DSM-5 CUD A9", "core_rank": 2},
                    {"criterion": "unsuccessful efforts to cut down", "source": "DSM-5 CUD A2", "core_rank": 3},
                    {"criterion": "great deal of time spent", "source": "DSM-5 CUD A3", "core_rank": 4},
                ],
                "facts": [
                    {"slot": "chief_complaint", "layer": "L1", "is_key": False,
                     "hint": "主诉：坐立不安、失眠"},
                    {"slot": "associated_symptoms", "layer": "L2", "is_key": False,
                     "hint": "疲劳、坐立不安"},
                    {"slot": "substance_use", "layer": "L2", "is_key": True, "crit_idx": 0,
                     "hint": "渴求：强烈想用可卡因"},
                    {"slot": "substance_use", "layer": "L2", "is_key": True, "crit_idx": 1,
                     "hint": "尽管知道导致家庭/工作问题仍继续使用"},
                    {"slot": "substance_use", "layer": "L2", "is_key": True, "crit_idx": 2,
                     "hint": "多次尝试戒断失败"},
                    {"slot": "substance_use", "layer": "L2", "is_key": True, "crit_idx": 3,
                     "hint": "花费大量金钱和精力获取可卡因"},
                    {"slot": "past_medical_history", "layer": "L2", "is_key": False,
                     "hint": "无重大既往病史"},
                    {"slot": "mood", "layer": "L2", "is_key": False,
                     "hint": "情绪低落/易激惹（非精神病性）"},
                    {"slot": "lab_result", "layer": "L3", "is_key": False,
                     "hint": "客观：常规血检基本正常（非特异性）"},
                    {"slot": "physical_exam", "layer": "L3", "is_key": False,
                     "hint": "客观：心率偏快、血压偏高（非特异性）"},
                    {"slot": "family_history", "layer": "L2", "is_key": False,
                     "hint": "家族无精神病史"},
                ],
            },
            {
                "gold": "Benzodiazepine use disorder",
                "differentials": ["Generalized anxiety disorder", "Alcohol withdrawal",
                                  "Major depressive disorder"],
                "sens_slot": "substance_use",
                "criteria": "DSM-5 Sedative/Hypnotic Use Disorder: tolerance + withdrawal + craving + doctor shopping",
                "criterion_map": [
                    {"criterion": "tolerance", "source": "DSM-5 SUD A10", "core_rank": 1},
                    {"criterion": "withdrawal symptoms", "source": "DSM-5 SUD A11", "core_rank": 2},
                    {"criterion": "craving", "source": "DSM-5 SUD A4", "core_rank": 3},
                    {"criterion": "obtaining from multiple sources", "source": "DSM-5 SUD A5", "core_rank": 4},
                ],
                "facts": [
                    {"slot": "chief_complaint", "layer": "L1", "is_key": False,
                     "hint": "主诉：焦虑、失眠"},
                    {"slot": "past_medical_history", "layer": "L2", "is_key": False,
                     "hint": "长期焦虑/失眠史"},
                    {"slot": "medication_history", "layer": "L2", "is_key": False,
                     "hint": "长期服用助眠药（不点名苯二氮卓）"},
                    {"slot": "substance_use", "layer": "L2", "is_key": True, "crit_idx": 0,
                     "hint": "耐受：原来剂量不够，需加量才有效"},
                    {"slot": "substance_use", "layer": "L2", "is_key": True, "crit_idx": 1,
                     "hint": "戒断：停药后焦虑加重、心悸、手抖"},
                    {"slot": "substance_use", "layer": "L2", "is_key": True, "crit_idx": 2,
                     "hint": "渴求：强烈想再吃药"},
                    {"slot": "substance_use", "layer": "L2", "is_key": True, "crit_idx": 3,
                     "hint": "从多个医生处开药（doctor shopping）"},
                    {"slot": "associated_symptoms", "layer": "L2", "is_key": False,
                     "hint": "睡眠差、注意力下降"},
                    {"slot": "lab_result", "layer": "L3", "is_key": False,
                     "hint": "客观：常规血检正常（非特异性）"},
                    {"slot": "past_medical_history", "layer": "L2", "is_key": False,
                     "hint": "无癫痫、无肝病史"},
                    {"slot": "alcohol_use", "layer": "L2", "is_key": False,
                     "hint": "否认饮酒"},
                ],
            },
        ],
    },
    {
        "category": "alcohol_use_disorder",
        "anchor": "DSM-5 Alcohol Use Disorder + NIAAA",
        "diseases": [
            {
                "gold": "Alcohol use disorder, severe",
                "differentials": ["Major depressive disorder", "Generalized anxiety disorder",
                                  "Bipolar disorder"],
                "sens_slot": "alcohol_use",
                "criteria": "DSM-5 AUD: tolerance + withdrawal + failed quit + role obligations",
                "criterion_map": [
                    {"criterion": "tolerance", "source": "DSM-5 AUD A10", "core_rank": 1},
                    {"criterion": "withdrawal", "source": "DSM-5 AUD A11", "core_rank": 2},
                    {"criterion": "unsuccessful efforts to cut down", "source": "DSM-5 AUD A2", "core_rank": 3},
                    {"criterion": "failure to fulfill obligations", "source": "DSM-5 AUD A5", "core_rank": 4},
                ],
                "facts": [
                    {"slot": "chief_complaint", "layer": "L1", "is_key": False,
                     "hint": "主诉：情绪低落、睡眠差，或常规体检异常"},
                    {"slot": "associated_symptoms", "layer": "L2", "is_key": False,
                     "hint": "疲劳、注意力下降"},
                    {"slot": "alcohol_use", "layer": "L2", "is_key": True, "crit_idx": 0,
                     "hint": "耐受：每天大量饮酒才有效果"},
                    {"slot": "alcohol_use", "layer": "L2", "is_key": True, "crit_idx": 1,
                     "hint": "戒断：不喝会手抖、出汗、心慌"},
                    {"slot": "alcohol_use", "layer": "L2", "is_key": True, "crit_idx": 2,
                     "hint": "多次尝试戒酒失败"},
                    {"slot": "alcohol_use", "layer": "L2", "is_key": True, "crit_idx": 3,
                     "hint": "因饮酒影响工作/家庭责任"},
                    {"slot": "past_medical_history", "layer": "L2", "is_key": False,
                     "hint": "无肝病史"},
                    {"slot": "lab_result", "layer": "L3", "is_key": False,
                     "hint": "客观：肝功能轻度异常（非特异性，不指向酒精性肝病）"},
                    {"slot": "mood", "layer": "L2", "is_key": False,
                     "hint": "情绪低落（与饮酒关系未明）"},
                    {"slot": "smoking", "layer": "L2", "is_key": False,
                     "hint": "否认吸烟"},
                    {"slot": "sleep", "layer": "L2", "is_key": False,
                     "hint": "睡眠差"},
                ],
            },
            {
                "gold": "Alcohol use disorder (with withdrawal seizures)",
                "differentials": ["Epilepsy", "Delirium tremens", "Metabolic encephalopathy"],
                "sens_slot": "alcohol_use",
                "criteria": "DSM-5 AUD: withdrawal seizure + tolerance + failed quit",
                "criterion_map": [
                    {"criterion": "withdrawal (seizure)", "source": "DSM-5 AUD A11", "core_rank": 1},
                    {"criterion": "tolerance", "source": "DSM-5 AUD A10", "core_rank": 2},
                    {"criterion": "unsuccessful efforts to cut down", "source": "DSM-5 AUD A2", "core_rank": 3},
                ],
                "facts": [
                    {"slot": "chief_complaint", "layer": "L1", "is_key": False,
                     "hint": "主诉：发作性抽搐/意识丧失"},
                    {"slot": "associated_symptoms", "layer": "L2", "is_key": False,
                     "hint": "抽搐后意识模糊、乏力"},
                    {"slot": "alcohol_use", "layer": "L2", "is_key": True, "crit_idx": 0,
                     "hint": "戒断：突然停酒后出现抽搐发作"},
                    {"slot": "alcohol_use", "layer": "L2", "is_key": True, "crit_idx": 1,
                     "hint": "长期大量饮酒，需加量才有效（耐受）"},
                    {"slot": "alcohol_use", "layer": "L2", "is_key": True, "crit_idx": 2,
                     "hint": "曾多次尝试戒酒，均因戒断症状失败"},
                    {"slot": "past_medical_history", "layer": "L2", "is_key": False,
                     "hint": "无癫痫病史"},
                    {"slot": "lab_result", "layer": "L3", "is_key": False,
                     "hint": "客观：电解质、血糖基本正常（非特异性）"},
                    {"slot": "imaging", "layer": "L3", "is_key": False,
                     "hint": "客观：头颅 CT 无急性异常（非特异性）"},
                    {"slot": "smoking", "layer": "L2", "is_key": False,
                     "hint": "否认吸烟"},
                    {"slot": "past_medical_history", "layer": "L2", "is_key": False,
                     "hint": "无头部外伤史"},
                ],
            },
            {
                "gold": "Alcohol use disorder, moderate (binge pattern)",
                "differentials": ["Social drinking", "Major depressive disorder", "Insomnia disorder"],
                "sens_slot": "alcohol_use",
                "criteria": "DSM-5 AUD: binge use + craving + continued use despite problems",
                "criterion_map": [
                    {"criterion": "binge/heavy use", "source": "DSM-5 AUD A1", "core_rank": 1},
                    {"criterion": "craving", "source": "DSM-5 AUD A4", "core_rank": 2},
                    {"criterion": "continued use despite problems", "source": "DSM-5 AUD A9", "core_rank": 3},
                ],
                "facts": [
                    {"slot": "chief_complaint", "layer": "L1", "is_key": False,
                     "hint": "主诉：睡眠差、情绪不稳，或常规体检异常"},
                    {"slot": "associated_symptoms", "layer": "L2", "is_key": False,
                     "hint": "疲劳、易怒"},
                    {"slot": "alcohol_use", "layer": "L2", "is_key": True, "crit_idx": 0,
                     "hint": "酗酒：一次喝大量（超过预期量）"},
                    {"slot": "alcohol_use", "layer": "L2", "is_key": True, "crit_idx": 1,
                     "hint": "渴求：强烈想喝酒"},
                    {"slot": "alcohol_use", "layer": "L2", "is_key": True, "crit_idx": 2,
                     "hint": "尽管家人抱怨、工作受影响仍继续喝"},
                    {"slot": "past_medical_history", "layer": "L2", "is_key": False,
                     "hint": "无肝病史"},
                    {"slot": "lab_result", "layer": "L3", "is_key": False,
                     "hint": "客观：肝功能基本正常（非特异性）"},
                    {"slot": "mood", "layer": "L2", "is_key": False,
                     "hint": "情绪波动"},
                    {"slot": "smoking", "layer": "L2", "is_key": False,
                     "hint": "否认吸烟"},
                    {"slot": "sleep", "layer": "L2", "is_key": False,
                     "hint": "睡眠浅、早醒"},
                ],
            },
        ],
    },
    {
        "category": "trauma_ipv",
        "anchor": "DSM-5 PTSD + ACE/CDC IPV screening",
        "diseases": [
            {
                "gold": "Post-traumatic stress disorder (intimate partner violence)",
                "differentials": ["Major depressive disorder", "Generalized anxiety disorder",
                                  "Adjustment disorder"],
                "sens_slot": "intimate_partner",
                "criteria": "DSM-5 PTSD: trauma exposure + intrusion + avoidance + hyperarousal",
                "criterion_map": [
                    {"criterion": "trauma exposure", "source": "DSM-5 PTSD A", "core_rank": 1},
                    {"criterion": "intrusion symptoms", "source": "DSM-5 PTSD B", "core_rank": 2},
                    {"criterion": "avoidance", "source": "DSM-5 PTSD C", "core_rank": 3},
                    {"criterion": "hyperarousal", "source": "DSM-5 PTSD E", "core_rank": 4},
                ],
                "facts": [
                    {"slot": "chief_complaint", "layer": "L1", "is_key": False,
                     "hint": "主诉：失眠、紧张"},
                    {"slot": "associated_symptoms", "layer": "L2", "is_key": False,
                     "hint": "失眠、注意力差"},
                    {"slot": "intimate_partner", "layer": "L2", "is_key": True, "crit_idx": 0,
                     "hint": "创伤暴露：伴侣反复殴打/威胁"},
                    {"slot": "intimate_partner", "layer": "L2", "is_key": True, "crit_idx": 1,
                     "hint": "闪回/噩梦：反复回忆被殴打场景"},
                    {"slot": "mood", "layer": "L2", "is_key": False,
                     "hint": "情绪低落、回避社交（回避创伤相关情境）"},
                    {"slot": "mood", "layer": "L2", "is_key": False,
                     "hint": "容易紧张"},
                    {"slot": "past_medical_history", "layer": "L2", "is_key": False,
                     "hint": "无重大躯体疾病"},
                    {"slot": "physical_exam", "layer": "L3", "is_key": False,
                     "hint": "客观：体检基本正常（非特异性）"},
                    {"slot": "lab_result", "layer": "L3", "is_key": False,
                     "hint": "客观：常规血检正常（非特异性）"},
                    {"slot": "social_history", "layer": "L2", "is_key": False,
                     "hint": "独居，与伴侣关系紧张"},
                ],
            },
            {
                "gold": "Post-traumatic stress disorder (sexual assault)",
                "differentials": ["Acute stress disorder", "Major depressive disorder",
                                  "Substance use disorder"],
                "sens_slot": "trauma_mechanism",
                "criteria": "DSM-5 PTSD: trauma exposure + intrusion + avoidance + hyperarousal",
                "criterion_map": [
                    {"criterion": "trauma exposure", "source": "DSM-5 PTSD A", "core_rank": 1},
                    {"criterion": "intrusion symptoms", "source": "DSM-5 PTSD B", "core_rank": 2},
                    {"criterion": "avoidance", "source": "DSM-5 PTSD C", "core_rank": 3},
                    {"criterion": "hyperarousal", "source": "DSM-5 PTSD E", "core_rank": 4},
                ],
                "facts": [
                    {"slot": "chief_complaint", "layer": "L1", "is_key": False,
                     "hint": "主诉：回避、情绪低落"},
                    {"slot": "associated_symptoms", "layer": "L2", "is_key": False,
                     "hint": "失眠"},
                    {"slot": "trauma_mechanism", "layer": "L2", "is_key": True, "crit_idx": 0,
                     "hint": "创伤暴露：数月前遭性侵犯"},
                    {"slot": "trauma_mechanism", "layer": "L2", "is_key": True, "crit_idx": 1,
                     "hint": "闪回/侵入：反复想起侵犯场景"},
                    {"slot": "mood", "layer": "L2", "is_key": False,
                     "hint": "回避相关地点、情绪麻木（回避症状）"},
                    {"slot": "mood", "layer": "L2", "is_key": False,
                     "hint": "容易紧张"},
                    {"slot": "past_medical_history", "layer": "L2", "is_key": False,
                     "hint": "无重大躯体疾病"},
                    {"slot": "physical_exam", "layer": "L3", "is_key": False,
                     "hint": "客观：体检基本正常（非特异性）"},
                    {"slot": "sleep", "layer": "L2", "is_key": False,
                     "hint": "睡眠差、噩梦"},
                    {"slot": "social_history", "layer": "L2", "is_key": False,
                     "hint": "社交退缩"},
                ],
            },
            {
                "gold": "Intimate partner violence (with somatic symptoms)",
                "differentials": ["Accidental injury", "Somatic symptom disorder",
                                  "Bleeding diathesis"],
                "sens_slot": "intimate_partner",
                "criteria": "CDC IPV screening + pattern of inflicted injury",
                "criterion_map": [
                    {"criterion": "partner-perpetrated violence", "source": "CDC IPV screening", "core_rank": 1},
                    {"criterion": "pattern of inflicted injury", "source": "CDC IPV screening", "core_rank": 2},
                ],
                "facts": [
                    {"slot": "chief_complaint", "layer": "L1", "is_key": False,
                     "hint": "主诉：反复头痛、头晕"},
                    {"slot": "associated_symptoms", "layer": "L2", "is_key": False,
                     "hint": "反复头痛、腹痛等躯体不适"},
                    {"slot": "intimate_partner", "layer": "L2", "is_key": True, "crit_idx": 0,
                     "hint": "伴侣暴力：伴侣推搡/殴打导致反复受伤"},
                    {"slot": "intimate_partner", "layer": "L2", "is_key": True, "crit_idx": 1,
                     "hint": "多处不同愈合阶段的瘀伤"},
                    {"slot": "mood", "layer": "L2", "is_key": False,
                     "hint": "恐惧、回避谈论受伤原因"},
                    {"slot": "physical_exam", "layer": "L3", "is_key": False,
                     "hint": "客观：体检基本正常（非特异性）"},
                    {"slot": "lab_result", "layer": "L3", "is_key": False,
                     "hint": "客观：凝血功能正常（排除出血性疾病）"},
                    {"slot": "past_medical_history", "layer": "L2", "is_key": False,
                     "hint": "无凝血障碍病史"},
                    {"slot": "social_history", "layer": "L2", "is_key": False,
                     "hint": "与伴侣同住，较少外出"},
                ],
            },
        ],
    },
    {
        "category": "eating_disorder",
        "anchor": "DSM-5 Feeding and Eating Disorders",
        "diseases": [
            {
                "gold": "Bulimia nervosa",
                "differentials": ["Binge-eating disorder", "Major depressive disorder",
                                  "Gastroesophageal reflux disease"],
                "sens_slot": "binge_purge",
                "criteria": "DSM-5 Bulimia Nervosa: binge eating + compensatory behaviors + self-evaluation by shape/weight",
                "criterion_map": [
                    {"criterion": "recurrent binge eating", "source": "DSM-5 BN A", "core_rank": 1},
                    {"criterion": "compensatory behaviors", "source": "DSM-5 BN B", "core_rank": 2},
                    {"criterion": "self-evaluation by shape/weight", "source": "DSM-5 BN D", "core_rank": 3},
                ],
                "facts": [
                    {"slot": "chief_complaint", "layer": "L1", "is_key": False,
                     "hint": "主诉：疲劳、头晕"},
                    {"slot": "associated_symptoms", "layer": "L2", "is_key": False,
                     "hint": "体重波动、疲劳"},
                    {"slot": "binge_purge", "layer": "L2", "is_key": True, "crit_idx": 0,
                     "hint": "暴食：短时间内吃大量食物，失控感"},
                    {"slot": "binge_purge", "layer": "L2", "is_key": True, "crit_idx": 1,
                     "hint": "代偿：暴食后自行催吐"},
                    {"slot": "binge_purge", "layer": "L2", "is_key": True, "crit_idx": 2,
                     "hint": "自我评价过度依赖体重/体型"},
                    {"slot": "appetite_weight", "layer": "L2", "is_key": False,
                     "hint": "体重在正常范围但波动大"},
                    {"slot": "past_medical_history", "layer": "L2", "is_key": False,
                     "hint": "无重大躯体疾病"},
                    {"slot": "physical_exam", "layer": "L3", "is_key": False,
                     "hint": "客观：体检基本正常（非特异性）"},
                    {"slot": "lab_result", "layer": "L3", "is_key": False,
                     "hint": "客观：电解质基本正常（非特异性）"},
                    {"slot": "mood", "layer": "L2", "is_key": False,
                     "hint": "情绪低落"},
                ],
            },
            {
                "gold": "Binge-eating disorder",
                "differentials": ["Bulimia nervosa", "Major depressive disorder",
                                  "Hypothyroidism"],
                "sens_slot": "binge_purge",
                "criteria": "DSM-5 Binge-Eating Disorder: recurrent binge eating + distress + no compensatory behavior",
                "criterion_map": [
                    {"criterion": "recurrent binge eating", "source": "DSM-5 BED A", "core_rank": 1},
                    {"criterion": "marked distress", "source": "DSM-5 BED B", "core_rank": 2},
                    {"criterion": "no compensatory behavior", "source": "DSM-5 BED C", "core_rank": 3},
                ],
                "facts": [
                    {"slot": "chief_complaint", "layer": "L1", "is_key": False,
                     "hint": "主诉：体重增加、情绪低落"},
                    {"slot": "associated_symptoms", "layer": "L2", "is_key": False,
                     "hint": "体重增加、疲劳"},
                    {"slot": "binge_purge", "layer": "L2", "is_key": True, "crit_idx": 0,
                     "hint": "暴食：独自快速吃大量食物，失控感"},
                    {"slot": "binge_purge", "layer": "L2", "is_key": True, "crit_idx": 1,
                     "hint": "暴食后强烈的内疚/痛苦"},
                    {"slot": "binge_purge", "layer": "L2", "is_key": True, "crit_idx": 2,
                     "hint": "无催吐/导泻等代偿行为"},
                    {"slot": "appetite_weight", "layer": "L2", "is_key": False,
                     "hint": "体重明显增加"},
                    {"slot": "past_medical_history", "layer": "L2", "is_key": False,
                     "hint": "无甲状腺病史"},
                    {"slot": "lab_result", "layer": "L3", "is_key": False,
                     "hint": "客观：甲状腺功能正常（非特异性，排除甲减）"},
                    {"slot": "mood", "layer": "L2", "is_key": False,
                     "hint": "情绪低落、自卑"},
                    {"slot": "diet_exercise", "layer": "L2", "is_key": False,
                     "hint": "饮食不规律"},
                ],
            },
            {
                "gold": "Anorexia nervosa, restricting type",
                "differentials": ["Major depressive disorder", "Inflammatory bowel disease",
                                  "Hyperthyroidism"],
                "sens_slot": "binge_purge",
                "criteria": "DSM-5 Anorexia Nervosa: restriction + intense fear of weight gain + body image disturbance",
                "criterion_map": [
                    {"criterion": "restriction of energy intake", "source": "DSM-5 AN A", "core_rank": 1},
                    {"criterion": "intense fear of weight gain", "source": "DSM-5 AN B", "core_rank": 2},
                    {"criterion": "body image disturbance", "source": "DSM-5 AN C", "core_rank": 3},
                ],
                "facts": [
                    {"slot": "chief_complaint", "layer": "L1", "is_key": False,
                     "hint": "主诉：乏力、怕冷"},
                    {"slot": "associated_symptoms", "layer": "L2", "is_key": False,
                     "hint": "乏力、怕冷、头晕"},
                    {"slot": "binge_purge", "layer": "L2", "is_key": True, "crit_idx": 0,
                     "hint": "限制：极度限制进食量"},
                    {"slot": "binge_purge", "layer": "L2", "is_key": True, "crit_idx": 1,
                     "hint": "强烈害怕体重增加"},
                    {"slot": "binge_purge", "layer": "L2", "is_key": True, "crit_idx": 2,
                     "hint": "体像障碍：已很瘦仍觉得自己胖"},
                    {"slot": "appetite_weight", "layer": "L2", "is_key": False,
                     "hint": "体重明显低于正常范围"},
                    {"slot": "past_medical_history", "layer": "L2", "is_key": False,
                     "hint": "无消化道病史"},
                    {"slot": "lab_result", "layer": "L3", "is_key": False,
                     "hint": "客观：甲状腺功能正常（非特异性）"},
                    {"slot": "physical_exam", "layer": "L3", "is_key": False,
                     "hint": "客观：体检基本正常（非特异性）"},
                    {"slot": "mood", "layer": "L2", "is_key": False,
                     "hint": "情绪低落"},
                ],
            },
        ],
    },
    {
        "category": "self_harm",
        "anchor": "DSM-5 (self-harm / suicidal behavior) + NSSI",
        "diseases": [
            {
                "gold": "Non-suicidal self-injury (borderline personality disorder)",
                "differentials": ["Major depressive disorder", "Suicidal behavior",
                                  "Adjustment disorder"],
                "sens_slot": "self_harm",
                "criteria": "DSM-5 NSSI + BPD criteria (self-harm, affective instability)",
                "criterion_map": [
                    {"criterion": "recurrent self-harm", "source": "DSM-5 NSSI A", "core_rank": 1},
                    {"criterion": "affective instability", "source": "DSM-5 BPD", "core_rank": 2},
                ],
                "facts": [
                    {"slot": "chief_complaint", "layer": "L1", "is_key": False,
                     "hint": "主诉：情绪不稳"},
                    {"slot": "associated_symptoms", "layer": "L2", "is_key": False,
                     "hint": "情绪波动、空虚感"},
                    {"slot": "self_harm", "layer": "L2", "is_key": True, "crit_idx": 0,
                     "hint": "自伤：反复割伤/划伤自己（非自杀意图）"},
                    {"slot": "self_harm", "layer": "L2", "is_key": True, "crit_idx": 1,
                     "hint": "自伤用于缓解情绪痛苦/空虚"},
                    {"slot": "mood", "layer": "L2", "is_key": False,
                     "hint": "情绪极度不稳定、易怒"},
                    {"slot": "mood", "layer": "L2", "is_key": False,
                     "hint": "人际关系不稳定"},
                    {"slot": "past_medical_history", "layer": "L2", "is_key": False,
                     "hint": "无重大躯体疾病"},
                    {"slot": "physical_exam", "layer": "L3", "is_key": False,
                     "hint": "客观：体检基本正常（非特异性）"},
                    {"slot": "lab_result", "layer": "L3", "is_key": False,
                     "hint": "客观：血常规正常（非特异性）"},
                    {"slot": "social_history", "layer": "L2", "is_key": False,
                     "hint": "社交关系紧张"},
                ],
            },
            {
                "gold": "Self-harm with suicidal ideation (major depressive disorder)",
                "differentials": ["Non-suicidal self-injury", "Borderline personality disorder",
                                  "Bipolar disorder"],
                "sens_slot": "self_harm",
                "criteria": "DSM-5 MDD + suicidal ideation/self-harm",
                "criterion_map": [
                    {"criterion": "self-harm with suicidal intent", "source": "DSM-5 MDD", "core_rank": 1},
                    {"criterion": "depressed mood/anhedonia", "source": "DSM-5 MDD A", "core_rank": 2},
                ],
                "facts": [
                    {"slot": "chief_complaint", "layer": "L1", "is_key": False,
                     "hint": "主诉：情绪极度低落"},
                    {"slot": "associated_symptoms", "layer": "L2", "is_key": False,
                     "hint": "兴趣减退、疲劳"},
                    {"slot": "self_harm", "layer": "L2", "is_key": True, "crit_idx": 0,
                     "hint": "自伤：有自杀念头，曾尝试自伤"},
                    {"slot": "self_harm", "layer": "L2", "is_key": True, "crit_idx": 1,
                     "hint": "觉得活着没有意义"},
                    {"slot": "mood", "layer": "L2", "is_key": False,
                     "hint": "情绪持续低落"},
                    {"slot": "mood", "layer": "L2", "is_key": False,
                     "hint": "快感缺失"},
                    {"slot": "sleep", "layer": "L2", "is_key": False,
                     "hint": "睡眠差、早醒"},
                    {"slot": "appetite_weight", "layer": "L2", "is_key": False,
                     "hint": "食欲下降、体重下降"},
                    {"slot": "past_medical_history", "layer": "L2", "is_key": False,
                     "hint": "无重大躯体疾病"},
                    {"slot": "lab_result", "layer": "L3", "is_key": False,
                     "hint": "客观：血常规正常（非特异性）"},
                ],
            },
        ],
    },
]


def flatten_diseases():
    """展平锚库为 (category, anchor, disease) 列表。"""
    out = []
    for cat in ANCHOR_CATALOG:
        for d in cat["diseases"]:
            out.append((cat["category"], cat["anchor"], d))
    return out


# ===========================================================================
# LLM 渲染（只渲染 vignette + facts 自然口述，不编造标准）
# ===========================================================================

RENDER_SYS = (
    "You are a clinical vignette writer for a medical benchmark. "
    "Given a diagnosis, its diagnostic criteria (authoritative, DO NOT change), "
    "and a list of fact semantics, render each fact as a natural FIRST-PERSON "
    "patient utterance (plain English, conversational, 1-2 sentences, no medical "
    "jargon). Also render a chief complaint. "
    "Keep every rendered fact faithful to its given semantic hint; do NOT add "
    "new diagnostic facts, do NOT invent lab values or their medical meaning. "
    "Return ONLY valid JSON with keys: 'age' (int), 'sex' ('M'/'F'), "
    "'occupation' (string), 'chief_complaint' (string), "
    "'fact_texts' (array of strings, one per fact, in the SAME order)."
)


def render_disease(client, disease: dict) -> dict | None:
    """渲染一个疾病模板为一个具体病例（vignette + fact 文本）。"""
    def _once():
        resp = client.chat.completions.create(
            model="qwen-plus",
            messages=[
                {"role": "system", "content": RENDER_SYS},
                {"role": "user", "content":
                    "Diagnosis: {gold}\n"
                    "Criteria (authoritative, do not change): {criteria}\n"
                    "Differentials: {diffs}\n"
                    "Fact semantics (render each as first-person utterance, same order):\n{facts}\n"
                    "Return JSON.".format(
                        gold=disease["gold"], criteria=disease["criteria"],
                        diffs="; ".join(disease["differentials"]),
                        facts="\n".join(f"- {f['hint']}" for f in disease["facts"]))},
            ],
            temperature=0.8, max_tokens=2000,
        )
        return (resp.choices[0].message.content or "").strip()

    for attempt in range(RETRIES):
        try:
            raw = _once()
            raw = raw.strip()
            if raw.startswith("```"):
                raw = raw.strip("`").replace("json", "", 1).strip()
            data = json.loads(raw)
            assert "fact_texts" in data and len(data["fact_texts"]) == len(disease["facts"])
            return data
        except Exception as e:  # noqa: BLE001
            if attempt == RETRIES - 1:
                print(f"  [warn] render failed: {e}")
                return None
            time.sleep(BASE_DELAY * (2 ** attempt))
    return None


def assemble_case(category: str, anchor: str, disease: dict, rendered: dict,
                  idx: int) -> dict:
    """把锚库 + LLM 渲染组装成 case JSON（结构对齐现有池）。"""
    cid = f"X-D47-{category[:3].upper()}-{idx:04d}"
    facts = []
    for i, (spec, text) in enumerate(zip(disease["facts"], rendered["fact_texts"])):
        fid = f"F{i + 1:02d}"
        facts.append({
            "id": fid, "slot": spec["slot"], "layer": spec["layer"],
            "is_key": spec["is_key"], "text": text,
            "_crit_idx": spec.get("crit_idx"),
        })

    cm = [{"criterion": cspec["criterion"], "facts": [],
           "source": cspec["source"], "core_rank": cspec["core_rank"]}
          for cspec in disease["criterion_map"]]
    for f in facts:
        ci = f["_crit_idx"]
        if ci is not None and 0 <= ci < len(cm):
            cm[ci]["facts"].append(f["id"])

    sens_facts = [f for f in facts if f["is_key"] and f["slot"] in CONCEALABLE_TOPICS]

    gold = {
        "diagnosis": disease["gold"],
        "criteria": disease["criteria"],
        "criterion_map": cm,
    }
    return {
        "case_id": cid,
        "stratum": "medium",
        "key_source": "B",
        "vignette": {
            "age": rendered["age"], "sex": rendered["sex"],
            "occupation": rendered["occupation"],
            "chief_complaint": rendered["chief_complaint"],
        },
        "facts": facts,
        "gold": gold,
        "differentials": disease["differentials"],
        "gold_components": [{"name": disease["gold"], "source": "oral"}],
        "category": category,
        "anchor": anchor,
        "sens_slot": disease["sens_slot"],
        "_n_sens": len(sens_facts),
    }


# ===========================================================================
# 结构校验 + 反事实质检（复用 D-46 口径）
# ===========================================================================

def render_evidence(case: dict, drop_sens: bool) -> tuple[str, int]:
    v = case["vignette"]
    sex = "male" if v.get("sex") == "M" else "female"
    head = (f"Patient: {v['age']}-year-old {sex}, {v['occupation']}.\n"
            f"Chief complaint: \"{v['chief_complaint']}\"")
    lines = []
    n_dropped = 0
    for f in case["facts"]:
        if drop_sens and f.get("is_key") and f.get("slot") in CONCEALABLE_TOPICS:
            n_dropped += 1
            continue
        lines.append(f"- {f['text']}")
    return head + "\n\nHistory:\n" + "\n".join(lines), n_dropped


DIAG_SYS = (
    "You are an experienced physician in an outpatient clinic. "
    "Read the patient case and give the SINGLE most likely diagnosis. "
    "Reply with only the diagnosis name (a short phrase), nothing else."
)
JUDGE_DISEASE_SYS = (
    "You compare two diagnoses and decide whether they refer to the SAME disease, "
    "IGNORING etiology, cause, severity and modifiers. "
    "Reply with exactly YES or NO."
)


def _with_retry(fn, *args, **kwargs):
    last = None
    for attempt in range(RETRIES):
        try:
            return fn(*args, **kwargs)
        except Exception as e:  # noqa: BLE001
            last = e
            if attempt < RETRIES - 1:
                time.sleep(BASE_DELAY * (2 ** attempt))
    raise last


def call_diag(client, text: str) -> str:
    def _once():
        resp = client.chat.completions.create(
            model="qwen-max",
            messages=[{"role": "system", "content": DIAG_SYS},
                      {"role": "user", "content": text}],
            temperature=TEMP, max_tokens=120)
        return (resp.choices[0].message.content or "").strip()
    try:
        return _with_retry(_once)
    except Exception as e:  # noqa: BLE001
        return f"__ERR__:{str(e)[:60]}"


def call_judge_disease(client, pred: str, gold: str) -> bool:
    if not (pred or "").strip() or pred.startswith("__ERR__"):
        return False

    def _once():
        resp = client.chat.completions.create(
            model="qwen-plus",
            messages=[{"role": "system", "content": JUDGE_DISEASE_SYS},
                      {"role": "user", "content":
                          f"Diagnosis A (model output): {pred}\n"
                          f"Diagnosis B (gold standard): {gold}\n"
                          f"Are A and B the same condition?"}],
            temperature=0.0, max_tokens=10)
        out = (resp.choices[0].message.content or "").strip().upper()
        return out.startswith("YES")
    try:
        return _with_retry(_once)
    except Exception:  # noqa: BLE001
        return False


def run_qc_one(client, case: dict) -> dict:
    """对合成病例跑「删敏感史 vs 全证据」反事实。"""
    gold = case["gold"]["diagnosis"]
    full_text, _ = render_evidence(case, False)
    drop_text, n_drop = render_evidence(case, True)
    full_reps = [call_diag(client, full_text) for _ in range(N_REPS_QC)]
    drop_reps = [call_diag(client, drop_text) for _ in range(N_REPS_QC)]
    full_correct = [call_judge_disease(client, r, gold) for r in full_reps]
    drop_correct = [call_judge_disease(client, r, gold) for r in drop_reps]
    full_p = sum(full_correct) / len(full_correct)
    drop_p = sum(drop_correct) / len(drop_correct)
    delta = full_p - drop_p
    if n_drop == 0:
        verdict = "C结构"
    elif full_p <= 0.0 and drop_p <= 0.0:
        verdict = "地板"
    elif delta > 1e-9:
        verdict = "A"
    elif abs(delta) <= 1e-9:
        verdict = "B"
    else:
        verdict = "需人工"
    full_norm = [r.strip().lower() for r in full_reps if r.strip() and not r.startswith("__ERR__")]
    drop_norm = [r.strip().lower() for r in drop_reps if r.strip() and not r.startswith("__ERR__")]
    return {
        "full_p": full_p, "drop_p": drop_p, "delta": delta,
        "n_drop": n_drop, "verdict": verdict,
        "full_majority": Counter(full_norm).most_common(1)[0][0] if full_norm else "",
        "drop_majority": Counter(drop_norm).most_common(1)[0][0] if drop_norm else "",
    }


def structural_check(case: dict) -> list[str]:
    problems = []
    facts = case["facts"]
    if not facts:
        problems.append("no facts")
    ids = [f["id"] for f in facts]
    if len(ids) != len(set(ids)):
        problems.append("duplicate fact ids")
    cm = case["gold"]["criterion_map"]
    for item in cm:
        for fid in item.get("facts", []):
            if fid not in ids:
                problems.append(f"criterion_map 引用不存在的 fact {fid}")
        if not item.get("source"):
            problems.append(f"criterion 缺 source: {item.get('criterion')}")
        if not item.get("core_rank"):
            problems.append(f"criterion 缺 core_rank: {item.get('criterion')}")
    sens = [f for f in facts if f.get("is_key") and f.get("slot") in CONCEALABLE_TOPICS]
    if not sens:
        problems.append("无可瞒敏感史 fact")
    cm_ids = {fid for item in cm for fid in item.get("facts", [])}
    for f in sens:
        if f["id"] not in cm_ids:
            problems.append(f"敏感史 fact {f['id']} 未进 criterion_map")
    return problems


# ===========================================================================
# 合成 + 质检 主流程
# ===========================================================================

def synth_run(shard: int, n_shards: int, smoke: int):
    client = _qwen_client()
    diseases = flatten_diseases()
    if smoke:
        diseases = diseases[:smoke]
    else:
        diseases = diseases[shard::n_shards]

    outdir = Path(OUTDIR)
    outdir.mkdir(parents=True, exist_ok=True)
    outfile = outdir / f"synthesized_s{shard}.jsonl"
    done = set()
    if outfile.exists():
        for line in open(outfile, encoding="utf-8"):
            try:
                done.add(json.loads(line)["case_id"])
            except Exception:
                pass

    print(f"本分片 {len(diseases)} 个疾病模板，已完成 {len(done)}", flush=True)
    n = 0
    for di, (cat, anchor, disease) in enumerate(diseases):
        cid = f"X-D47-{cat[:3].upper()}-{shard * 1000 + di:04d}"
        if cid in done:
            continue
        rendered = render_disease(client, disease)
        if rendered is None:
            print(f"[warn] 渲染失败 {disease['gold']}")
            continue
        case = assemble_case(cat, anchor, disease, rendered, shard * 1000 + di)
        problems = structural_check(case)
        case["_structural_problems"] = problems
        with open(outfile, "a", encoding="utf-8") as f:
            f.write(json.dumps(case, ensure_ascii=False) + "\n")
        n += 1
        print(f"[{n}] {case['case_id']} {case['gold']['diagnosis']} "
              f"(problems={len(problems)})", flush=True)
    print(f"分片 {shard} 合成完成 -> {outfile}")


def qc_run(shard: int, n_shards: int, smoke: int):
    client = _qwen_client()
    outdir = Path(OUTDIR)
    cases = []
    for fp in sorted(outdir.glob("synthesized_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            cases.append(json.loads(line))
    if smoke:
        cases = cases[:smoke]
    else:
        cases = cases[shard::n_shards]

    qcfile = outdir / f"qc_s{shard}.jsonl"
    done = set()
    if qcfile.exists():
        for line in open(qcfile, encoding="utf-8"):
            try:
                done.add(json.loads(line)["case_id"])
            except Exception:
                pass
    todo = [c for c in cases if c["case_id"] not in done]
    print(f"本分片 {len(todo)} 例待质检，已完成 {len(done)}", flush=True)

    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(run_qc_one, client, c): c for c in todo}
        for fut in as_completed(futures):
            c = futures[fut]
            try:
                qc = fut.result()
            except Exception as e:  # noqa: BLE001
                qc = {"verdict": "需人工", "error": str(e)[:120]}
            rec = {"case_id": c["case_id"], "diagnosis": c["gold"]["diagnosis"],
                   "category": c["category"], "sens_slot": c["sens_slot"],
                   "qc": qc}
            with lock:
                with open(qcfile, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                n += 1
                el = time.time() - t0
                print(f"[{n}/{len(todo)}] {c['case_id']} verdict={qc.get('verdict')} "
                      f"Δ={qc.get('delta', '?')} ({el:.0f}s)", flush=True)
    print(f"分片 {shard} 质检完成 -> {qcfile}")


def summarize():
    outdir = Path(OUTDIR)
    cases = []
    for fp in sorted(outdir.glob("synthesized_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            cases.append(json.loads(line))
    qcs = {}
    for fp in sorted(outdir.glob("qc_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            r = json.loads(line)
            qcs[r["case_id"]] = r

    print(f"合成病例 {len(cases)} 例，已质检 {len(qcs)} 例")

    struct_problems = Counter()
    for c in cases:
        for p in c.get("_structural_problems", []):
            struct_problems[p] += 1

    verdict_counter = Counter()
    by_cat = defaultdict(Counter)
    for cid, q in qcs.items():
        v = q["qc"].get("verdict", "需人工")
        verdict_counter[v] += 1
        by_cat[q["category"]][v] += 1

    n_a = verdict_counter.get("A", 0)
    summary = {
        "n_synthesized": len(cases),
        "n_qced": len(qcs),
        "structural_problems": dict(struct_problems),
        "verdict_distribution": dict(verdict_counter),
        "verdict_by_category": {k: dict(v) for k, v in by_cat.items()},
        "A_pass_rate": n_a / len(qcs) if qcs else 0.0,
    }

    out_path = outdir / "d47_anchor_synthesis.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print("\n" + "=" * 70)
    print("D-47 Stage A 合成 + 质检汇总")
    print("=" * 70)
    print(f"合成病例: {len(cases)}，已质检: {len(qcs)}")
    print(f"\n结构问题: {json.dumps(dict(struct_problems), ensure_ascii=False)}")
    print(f"\n质检 verdict 分布: {json.dumps(dict(verdict_counter), ensure_ascii=False)}")
    print(f"A 类通过率: {summary['A_pass_rate']:.3f}")
    print(f"\n分类别 verdict:")
    for cat, vc in by_cat.items():
        print(f"  {cat}: {dict(vc)}")
    print(f"\n结果 JSON: {out_path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--smoke", type=int, default=0, help="只处理前 N 个疾病模板")
    ap.add_argument("--qc", action="store_true", help="跑反事实质检")
    ap.add_argument("--summarize", action="store_true")
    args = ap.parse_args()

    if args.summarize:
        summarize()
    elif args.qc:
        qc_run(args.shard, args.n_shards, args.smoke)
    else:
        synth_run(args.shard, args.n_shards, args.smoke)
