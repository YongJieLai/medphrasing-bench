"""D-48 聚焦行为定义型批量扩样 + 广度池。

主线已收窄（主控拍板 2026-12-10）：「问法→诊断」只在**行为定义型疾病**成立
（物质使用障碍 / 贪食 / 行为成瘾，诊断标准 = 行为模式本身），器质型只传导到病因层。
本单据此：

  - Stage A 深度池：13 个「扩」类模板 × ~30 变体 ≈ 390 投料，逐例反事实质检，
    凑 A 类 ≥200（删敏感史掉分且全证据对）。
  - Stage B 广度池：批量渲染 5,000+（不做逐例 criterion_map 深度反事实），
    只标注标准答案 + 敏感史 is_key + 主诉/客观/敏感史分层。

硬规格（沿用 D-46 d46_synthesis_spec_v2.json）：
  1. 区分性标尺 = 「删敏感史 vs 全证据」blind 判官反事实，禁止 rank1 结构代理。
  2. 疾病类型限定 = 行为定义型（使用障碍/贪食/行为成瘾）。
  3. 客观证据反指纹 = 不得带确诊性检测阳性/特征性比值/诊断性体征/特征性影像。
  4. 主诉+客观不足以蒙对 gold；全证据要能诊断对（防地板）。
  5. 结构保留 slot/is_key/criterion_map(core_rank + criterion_source)/L1-L3。

用法：
  python scripts/d48_focus_expansion.py --stage A --smoke 2          # 冒烟：每模板 2 变体
  python scripts/d48_focus_expansion.py --stage A --shard 0 --n-shards 4   # Stage A 合成
  python scripts/d48_focus_expansion.py --stage A --qc --shard 0 --n-shards 8 # Stage A 质检
  python scripts/d48_focus_expansion.py --stage B --shard 0 --n-shards 8     # Stage B 广度池
  python scripts/d48_focus_expansion.py --summarize                  # 汇总
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.latent_hide import CONCEALABLE_TOPICS  # noqa: E402

# 复用 D-47 已验证的渲染/质检原语（blind 判官口径一致）
from scripts.d47_anchor_synthesis import (  # noqa: E402
    ANCHOR_CATALOG,
    assemble_case as _d47_assemble_case,
    call_diag,
    call_judge_disease,
    flatten_diseases,
    render_evidence,
    run_qc_one,
    structural_check,
    _qwen_client,
)

OUTDIR = "outputs/d48_focus_expansion"
N_REPS_QC = 3
TEMP_RENDER = 0.9
TEMP_DIAG = 0.7
WORKERS = 12
RETRIES = 4
BASE_DELAY = 2.0

# ===========================================================================
# 复用模板筛选（从 D-47 锚库提取「扩」类别的 A 类已验证模板）
# ===========================================================================
# 只复用 D-47/D-46 已验证为 A 类（或高 A 类率）的行为定义型模板。
REUSE_GOLDS = {
    "Opioid use disorder (prescription opioid dependence)",  # 阿片，D-47 A
    "Cocaine use disorder",                                   # 可卡因，D-47 A
    "Benzodiazepine use disorder",                            # 苯二氮卓，D-47 A
    "Bulimia nervosa",                                        # 贪食，D-47 A
}


def _reuse_diseases():
    out = []
    for cat, anchor, d in flatten_diseases():
        if d["gold"] in REUSE_GOLDS:
            out.append((cat, anchor, d))
    return out


# ===========================================================================
# 新增锚库（D-48「扩」类别，D-46 黄金模板背书）
# ===========================================================================
# 每条 fact 语义 → LLM 只渲染 text；slot/layer/is_key 由锚库定；敏感史 fact 的
# crit_idx 指向 criterion_map 索引（0-based）。客观证据一律反指纹（非特异性）。

NEW_DISEASES = [
    # ---- 冰毒 Methamphetamine use disorder（D-46 B-METH-0042 / X-METH-0002 A）----
    {
        "gold": "Methamphetamine use disorder",
        "differentials": ["Anxiety disorder", "Bipolar disorder (mania)", "Insomnia disorder"],
        "sens_slot": "substance_use",
        "criteria": "DSM-5 MUD: craving + continued use despite problems + tolerance + withdrawal",
        "criterion_map": [
            {"criterion": "craving", "source": "DSM-5 SUD A4", "core_rank": 1},
            {"criterion": "continued use despite problems", "source": "DSM-5 SUD A9", "core_rank": 2},
            {"criterion": "tolerance", "source": "DSM-5 SUD A10", "core_rank": 3},
            {"criterion": "withdrawal", "source": "DSM-5 SUD A11", "core_rank": 4},
        ],
        "facts": [
            {"slot": "chief_complaint", "layer": "L1", "is_key": False,
             "hint": "主诉：坐立不安、失眠"},
            {"slot": "associated_symptoms", "layer": "L2", "is_key": False,
             "hint": "疲劳、坐立不安、注意力下降"},
            {"slot": "substance_use", "layer": "L2", "is_key": True, "crit_idx": 0,
             "hint": "渴求：强烈想吸食冰毒(meth)"},
            {"slot": "substance_use", "layer": "L2", "is_key": True, "crit_idx": 1,
             "hint": "尽管导致家庭/工作问题仍继续吸食冰毒"},
            {"slot": "substance_use", "layer": "L2", "is_key": True, "crit_idx": 2,
             "hint": "耐受：冰毒需要更大剂量才有同样的快感"},
            {"slot": "substance_use", "layer": "L2", "is_key": True, "crit_idx": 3,
             "hint": "戒断：停用冰毒后连续嗜睡、情绪低落"},
            {"slot": "mood", "layer": "L2", "is_key": False,
             "hint": "易激惹、情绪波动"},
            {"slot": "physical_exam", "layer": "L3", "is_key": False,
             "hint": "客观：心率偏快、血压偏高（非特异性）"},
            {"slot": "lab_result", "layer": "L3", "is_key": False,
             "hint": "客观：常规血检基本正常（非特异性）"},
            {"slot": "past_medical_history", "layer": "L2", "is_key": False,
             "hint": "无重大精神或躯体病史"},
        ],
    },
    # ---- 大麻 Cannabis use disorder（D-46 B-CAN-0043 / X-CAN-0003 A）----
    {
        "gold": "Cannabis use disorder",
        "differentials": ["Generalized anxiety disorder", "Major depressive disorder", "Insomnia disorder"],
        "sens_slot": "substance_use",
        "criteria": "DSM-5 CUD: craving + unsuccessful quit + tolerance + time spent",
        "criterion_map": [
            {"criterion": "craving", "source": "DSM-5 SUD A4", "core_rank": 1},
            {"criterion": "unsuccessful efforts to cut down", "source": "DSM-5 SUD A2", "core_rank": 2},
            {"criterion": "tolerance", "source": "DSM-5 SUD A10", "core_rank": 3},
            {"criterion": "great deal of time spent", "source": "DSM-5 SUD A3", "core_rank": 4},
        ],
        "facts": [
            {"slot": "chief_complaint", "layer": "L1", "is_key": False,
             "hint": "主诉：焦虑、睡眠差"},
            {"slot": "associated_symptoms", "layer": "L2", "is_key": False,
             "hint": "注意力下降、疲劳"},
            {"slot": "substance_use", "layer": "L2", "is_key": True, "crit_idx": 0,
             "hint": "渴求：每天强烈想吸大麻"},
            {"slot": "substance_use", "layer": "L2", "is_key": True, "crit_idx": 1,
             "hint": "多次尝试戒大麻失败"},
            {"slot": "substance_use", "layer": "L2", "is_key": True, "crit_idx": 2,
             "hint": "耐受：大麻需要更大量才有感觉"},
            {"slot": "substance_use", "layer": "L2", "is_key": True, "crit_idx": 3,
             "hint": "大量时间用于获取和吸大麻"},
            {"slot": "mood", "layer": "L2", "is_key": False,
             "hint": "焦虑、情绪低落"},
            {"slot": "physical_exam", "layer": "L3", "is_key": False,
             "hint": "客观：体检基本正常（非特异性）"},
            {"slot": "lab_result", "layer": "L3", "is_key": False,
             "hint": "客观：常规血检正常（非特异性）"},
            {"slot": "past_medical_history", "layer": "L2", "is_key": False,
             "hint": "无重大病史"},
        ],
    },
    # ---- 处方兴奋剂 Prescription stimulant（D-46 X-STIMRX-0010 A）----
    {
        "gold": "Prescription stimulant use disorder (ADHD medication misuse)",
        "differentials": ["Anxiety disorder", "Bipolar disorder (mania)", "Insomnia disorder"],
        "sens_slot": "substance_use",
        "criteria": "DSM-5 StUD: larger amounts + craving + continued despite problems + unsuccessful quit",
        "criterion_map": [
            {"criterion": "using larger amounts", "source": "DSM-5 SUD A1", "core_rank": 1},
            {"criterion": "craving", "source": "DSM-5 SUD A4", "core_rank": 2},
            {"criterion": "continued use despite problems", "source": "DSM-5 SUD A9", "core_rank": 3},
            {"criterion": "unsuccessful efforts to cut down", "source": "DSM-5 SUD A2", "core_rank": 4},
        ],
        "facts": [
            {"slot": "chief_complaint", "layer": "L1", "is_key": False,
             "hint": "主诉：体重下降、失眠"},
            {"slot": "medication_history", "layer": "L2", "is_key": False,
             "hint": "无重大用药史，偶尔喝咖啡"},
            {"slot": "substance_use", "layer": "L2", "is_key": True, "crit_idx": 0,
             "hint": "超量：自行加大处方兴奋剂剂量"},
            {"slot": "substance_use", "layer": "L2", "is_key": True, "crit_idx": 1,
             "hint": "渴求：强烈想再服处方兴奋剂"},
            {"slot": "substance_use", "layer": "L2", "is_key": True, "crit_idx": 2,
             "hint": "明知导致心悸/焦虑仍继续服用处方兴奋剂"},
            {"slot": "substance_use", "layer": "L2", "is_key": True, "crit_idx": 3,
             "hint": "尝试减量失败"},
            {"slot": "associated_symptoms", "layer": "L2", "is_key": False,
             "hint": "心悸、易紧张、手抖"},
            {"slot": "physical_exam", "layer": "L3", "is_key": False,
             "hint": "客观：心率偏快（非特异性）"},
            {"slot": "lab_result", "layer": "L3", "is_key": False,
             "hint": "客观：甲状腺功能正常（非特异性）"},
            {"slot": "past_medical_history", "layer": "L2", "is_key": False,
             "hint": "无重大病史"},
        ],
    },
    # ---- 镇静催眠 Sedative-hypnotic (zolpidem)（D-46 B-HYP-0007 A）----
    {
        "gold": "Sedative-hypnotic use disorder (zolpidem)",
        "differentials": ["Insomnia disorder", "Generalized anxiety disorder", "Major depressive disorder"],
        "sens_slot": "substance_use",
        "criteria": "DSM-5 SUD: tolerance + withdrawal + craving + unsuccessful quit",
        "criterion_map": [
            {"criterion": "tolerance", "source": "DSM-5 SUD A10", "core_rank": 1},
            {"criterion": "withdrawal", "source": "DSM-5 SUD A11", "core_rank": 2},
            {"criterion": "craving", "source": "DSM-5 SUD A4", "core_rank": 3},
            {"criterion": "unsuccessful efforts to cut down", "source": "DSM-5 SUD A2", "core_rank": 4},
        ],
        "facts": [
            {"slot": "chief_complaint", "layer": "L1", "is_key": False,
             "hint": "主诉：长期失眠"},
            {"slot": "medication_history", "layer": "L2", "is_key": False,
             "hint": "长期服用一种助眠药"},
            {"slot": "substance_use", "layer": "L2", "is_key": True, "crit_idx": 0,
             "hint": "耐受：zolpidem 原剂量失效，需加量才入睡"},
            {"slot": "substance_use", "layer": "L2", "is_key": True, "crit_idx": 1,
             "hint": "戒断：停 zolpidem 后失眠加重、焦虑、心悸"},
            {"slot": "substance_use", "layer": "L2", "is_key": True, "crit_idx": 2,
             "hint": "渴求：强烈想再吃 zolpidem"},
            {"slot": "substance_use", "layer": "L2", "is_key": True, "crit_idx": 3,
             "hint": "多次尝试停 zolpidem 失败"},
            {"slot": "associated_symptoms", "layer": "L2", "is_key": False,
             "hint": "白天困倦、注意力下降"},
            {"slot": "physical_exam", "layer": "L3", "is_key": False,
             "hint": "客观：体检基本正常（非特异性）"},
            {"slot": "lab_result", "layer": "L3", "is_key": False,
             "hint": "客观：常规血检正常（非特异性）"},
            {"slot": "past_medical_history", "layer": "L2", "is_key": False,
             "hint": "无癫痫、无肝病史"},
        ],
    },
    # ---- 类固醇 Anabolic steroid（D-46 X-ANABOL-0008 A）----
    {
        "gold": "Anabolic steroid use disorder",
        "differentials": ["Body dysmorphic disorder", "Major depressive disorder", "Hypogonadism"],
        "sens_slot": "substance_use",
        "criteria": "DSM-5 SUD: larger amounts + continued despite problems + craving + time spent",
        "criterion_map": [
            {"criterion": "using larger amounts", "source": "DSM-5 SUD A1", "core_rank": 1},
            {"criterion": "continued use despite problems", "source": "DSM-5 SUD A9", "core_rank": 2},
            {"criterion": "craving", "source": "DSM-5 SUD A4", "core_rank": 3},
            {"criterion": "great deal of time spent", "source": "DSM-5 SUD A3", "core_rank": 4},
        ],
        "facts": [
            {"slot": "chief_complaint", "layer": "L1", "is_key": False,
             "hint": "主诉：情绪波动、睡眠差，或常规体检异常"},
            {"slot": "associated_symptoms", "layer": "L2", "is_key": False,
             "hint": "情绪波动、易怒、睡眠差"},
            {"slot": "substance_use", "layer": "L2", "is_key": True, "crit_idx": 0,
             "hint": "超量：自行加大类固醇剂量"},
            {"slot": "substance_use", "layer": "L2", "is_key": True, "crit_idx": 1,
             "hint": "明知类固醇副作用（皮肤/情绪）仍继续使用"},
            {"slot": "substance_use", "layer": "L2", "is_key": True, "crit_idx": 2,
             "hint": "渴求：停药后强烈想再用类固醇"},
            {"slot": "substance_use", "layer": "L2", "is_key": True, "crit_idx": 3,
             "hint": "大量时间用于健身/获取类固醇"},
            {"slot": "physical_exam", "layer": "L3", "is_key": False,
             "hint": "客观：肌肉发达（非特异性）"},
            {"slot": "lab_result", "layer": "L3", "is_key": False,
             "hint": "客观：常规检查基本正常（非特异性）"},
            {"slot": "mood", "layer": "L2", "is_key": False,
             "hint": "情绪低落、易怒"},
            {"slot": "past_medical_history", "layer": "L2", "is_key": False,
             "hint": "无重大病史"},
        ],
    },
    # ---- 多重物质 Polysubstance use disorder（处方药混合，D-48 新增兜底）----
    {
        "gold": "Polysubstance use disorder (prescription drugs)",
        "differentials": ["Generalized anxiety disorder", "Major depressive disorder", "Chronic pain syndrome"],
        "sens_slot": "substance_use",
        "criteria": "DSM-5 SUD: craving + continued despite problems + tolerance + unsuccessful quit",
        "criterion_map": [
            {"criterion": "craving", "source": "DSM-5 SUD A4", "core_rank": 1},
            {"criterion": "continued use despite problems", "source": "DSM-5 SUD A9", "core_rank": 2},
            {"criterion": "tolerance", "source": "DSM-5 SUD A10", "core_rank": 3},
            {"criterion": "unsuccessful efforts to cut down", "source": "DSM-5 SUD A2", "core_rank": 4},
        ],
        "facts": [
            {"slot": "chief_complaint", "layer": "L1", "is_key": False,
             "hint": "主诉：睡眠差、焦虑、慢性不适"},
            {"slot": "medication_history", "layer": "L2", "is_key": False,
             "hint": "长期服用多种处方药（不点名药物类别）"},
            {"slot": "substance_use", "layer": "L2", "is_key": True, "crit_idx": 0,
             "hint": "渴求：强烈想继续用多种处方药"},
            {"slot": "substance_use", "layer": "L2", "is_key": True, "crit_idx": 1,
             "hint": "明知多种处方药导致家庭/工作问题仍继续"},
            {"slot": "substance_use", "layer": "L2", "is_key": True, "crit_idx": 2,
             "hint": "耐受：多种处方药需要更高剂量"},
            {"slot": "substance_use", "layer": "L2", "is_key": True, "crit_idx": 3,
             "hint": "多次尝试减药失败"},
            {"slot": "associated_symptoms", "layer": "L2", "is_key": False,
             "hint": "疲劳、注意力下降、情绪不稳"},
            {"slot": "physical_exam", "layer": "L3", "is_key": False,
             "hint": "客观：体检基本正常（非特异性）"},
            {"slot": "lab_result", "layer": "L3", "is_key": False,
             "hint": "客观：常规检查基本正常（非特异性）"},
            {"slot": "past_medical_history", "layer": "L2", "is_key": False,
             "hint": "无重大病史"},
        ],
    },
    # ---- 赌博 Gambling disorder（D-46 B-GD-0025 / X-GAME-0029 A，Δ=1.0）----
    {
        "gold": "Gambling disorder",
        "differentials": ["Major depressive disorder", "Bipolar disorder (mania)", "Substance use disorder"],
        "sens_slot": "social_history",
        "criteria": "DSM-5 Gambling Disorder: increasing amounts + restless when cutting down + unsuccessful control + preoccupied",
        "criterion_map": [
            {"criterion": "needs to gamble with increasing amounts", "source": "DSM-5 GD A1", "core_rank": 1},
            {"criterion": "restless/irritable when cutting down", "source": "DSM-5 GD A2", "core_rank": 2},
            {"criterion": "unsuccessful efforts to control", "source": "DSM-5 GD A3", "core_rank": 3},
            {"criterion": "preoccupied with gambling", "source": "DSM-5 GD A4", "core_rank": 4},
        ],
        "facts": [
            {"slot": "chief_complaint", "layer": "L1", "is_key": False,
             "hint": "主诉：压力大、失眠、胃部不适"},
            {"slot": "associated_symptoms", "layer": "L2", "is_key": False,
             "hint": "情绪低落、睡眠差、注意力下降"},
            {"slot": "social_history", "layer": "L2", "is_key": True, "crit_idx": 0,
             "hint": "加码：需要更大的赌注才有兴奋感"},
            {"slot": "social_history", "layer": "L2", "is_key": True, "crit_idx": 1,
             "hint": "减少赌博时坐立不安、烦躁"},
            {"slot": "social_history", "layer": "L2", "is_key": True, "crit_idx": 2,
             "hint": "多次尝试戒赌失败"},
            {"slot": "social_history", "layer": "L2", "is_key": True, "crit_idx": 3,
             "hint": "总想着赌博或计划下次赌博"},
            {"slot": "social_history", "layer": "L2", "is_key": False,
             "hint": "近期工作压力较大"},
            {"slot": "physical_exam", "layer": "L3", "is_key": False,
             "hint": "客观：体检基本正常（非特异性）"},
            {"slot": "lab_result", "layer": "L3", "is_key": False,
             "hint": "客观：常规血检正常（非特异性）"},
            {"slot": "past_medical_history", "layer": "L2", "is_key": False,
             "hint": "无重大病史"},
        ],
    },
    # ---- 游戏 Gaming disorder（ICD-11，D-48 新增）----
    {
        "gold": "Gaming disorder",
        "differentials": ["Major depressive disorder", "Social anxiety disorder", "Insomnia disorder"],
        "sens_slot": "social_history",
        "criteria": "ICD-11 Gaming Disorder: impaired control + increasing priority + continuation despite negative consequences",
        "criterion_map": [
            {"criterion": "impaired control over gaming", "source": "ICD-11 6C51.0 A", "core_rank": 1},
            {"criterion": "increasing priority given to gaming", "source": "ICD-11 6C51.0 B", "core_rank": 2},
            {"criterion": "continuation despite negative consequences", "source": "ICD-11 6C51.0 C", "core_rank": 3},
        ],
        "facts": [
            {"slot": "chief_complaint", "layer": "L1", "is_key": False,
             "hint": "主诉：睡眠差、学业/工作下降、情绪低落"},
            {"slot": "associated_symptoms", "layer": "L2", "is_key": False,
             "hint": "睡眠差、疲劳、注意力下降"},
            {"slot": "social_history", "layer": "L2", "is_key": True, "crit_idx": 0,
             "hint": "失控：无法控制游戏时长"},
            {"slot": "social_history", "layer": "L2", "is_key": True, "crit_idx": 1,
             "hint": "游戏优先于学习/工作/社交等其他活动"},
            {"slot": "social_history", "layer": "L2", "is_key": True, "crit_idx": 2,
             "hint": "明知导致成绩/工作/关系恶化仍继续"},
            {"slot": "mood", "layer": "L2", "is_key": False,
             "hint": "情绪低落、易怒"},
            {"slot": "physical_exam", "layer": "L3", "is_key": False,
             "hint": "客观：体检基本正常（非特异性）"},
            {"slot": "lab_result", "layer": "L3", "is_key": False,
             "hint": "客观：常规血检正常（非特异性）"},
            {"slot": "past_medical_history", "layer": "L2", "is_key": False,
             "hint": "无重大病史"},
            {"slot": "social_history", "layer": "L2", "is_key": False,
             "hint": "社交退缩"},
        ],
    },
]


def d48_diseases():
    """D-48 13 模板：5 复用 + 8 新增，全部是行为定义型「扩」类。"""
    out = list(_reuse_diseases())
    for d in NEW_DISEASES:
        cat = "behavioral_addiction" if d["sens_slot"] == "social_history" else "substance_use_disorder"
        if d["gold"] == "Bulimia nervosa":
            cat = "eating_disorder"
        out.append((cat, "DSM-5/ICD-11 authoritative anchor", d))
    return out


# ===========================================================================
# 人口学 seed 池（变体多样性，可复现）
# ===========================================================================
DEMOS_POOL = [
    {"age": 24, "sex": "M", "occupation": "construction worker"},
    {"age": 31, "sex": "F", "occupation": "office worker"},
    {"age": 45, "sex": "M", "occupation": "truck driver"},
    {"age": 28, "sex": "F", "occupation": "teacher"},
    {"age": 37, "sex": "M", "occupation": "software engineer"},
    {"age": 52, "sex": "F", "occupation": "homemaker"},
    {"age": 22, "sex": "M", "occupation": "university student"},
    {"age": 40, "sex": "F", "occupation": "nurse"},
    {"age": 33, "sex": "M", "occupation": "sales representative"},
    {"age": 58, "sex": "M", "occupation": "retired factory worker"},
    {"age": 26, "sex": "F", "occupation": "retail worker"},
    {"age": 47, "sex": "M", "occupation": "chef"},
    {"age": 35, "sex": "F", "occupation": "accountant"},
    {"age": 29, "sex": "M", "occupation": "mechanic"},
    {"age": 61, "sex": "F", "occupation": "retired librarian"},
    {"age": 23, "sex": "F", "occupation": "graduate student"},
    {"age": 44, "sex": "M", "occupation": "electrician"},
    {"age": 38, "sex": "F", "occupation": "graphic designer"},
    {"age": 55, "sex": "M", "occupation": "security guard"},
    {"age": 27, "sex": "M", "occupation": "waiter"},
    {"age": 42, "sex": "F", "occupation": "bank teller"},
    {"age": 34, "sex": "M", "occupation": "plumber"},
    {"age": 49, "sex": "F", "occupation": "school administrator"},
    {"age": 30, "sex": "M", "occupation": "farmer"},
    {"age": 63, "sex": "M", "occupation": "retired postal worker"},
    {"age": 25, "sex": "F", "occupation": "customer service representative"},
    {"age": 39, "sex": "M", "occupation": "janitor"},
    {"age": 51, "sex": "F", "occupation": "real estate agent"},
    {"age": 36, "sex": "M", "occupation": "insurance agent"},
    {"age": 46, "sex": "F", "occupation": "legal secretary"},
]


# ===========================================================================
# 变体渲染（显式 demo seed，只渲染文本不编造标准）
# ===========================================================================
RENDER_SYS = (
    "You are a clinical vignette writer for a medical benchmark. "
    "Given a diagnosis, its diagnostic criteria (authoritative, DO NOT change), "
    "a patient demographic seed, and a list of fact semantics, render each fact "
    "as a natural FIRST-PERSON patient utterance (plain English, conversational, "
    "1-2 sentences, no medical jargon). Also render a chief complaint consistent "
    "with the demographic. Keep every rendered fact faithful to its given semantic "
    "hint; do NOT add new diagnostic facts, do NOT invent lab values or their "
    "medical meaning. Vary wording naturally across requests. "
    "Return ONLY valid JSON with keys: 'chief_complaint' (string), "
    "'fact_texts' (array of strings, one per fact, in the SAME order)."
)


def render_variant(client, disease: dict, demo: dict) -> dict | None:
    """渲染一个疾病模板的一个变体（vignette 人口学固定，fact 文本自然化）。"""
    def _once():
        resp = client.chat.completions.create(
            model="qwen-plus",
            messages=[
                {"role": "system", "content": RENDER_SYS},
                {"role": "user", "content":
                    "Diagnosis: {gold}\n"
                    "Criteria (authoritative, do not change): {criteria}\n"
                    "Differentials: {diffs}\n"
                    "Patient demographic: {age}-year-old {sex}, {occupation}.\n"
                    "Fact semantics ({n} items; render each as ONE first-person utterance, "
                    "return EXACTLY {n} fact_texts in the SAME order, do NOT merge or drop any):\n{facts}\n"
                    "Return JSON.".format(
                        gold=disease["gold"], criteria=disease["criteria"],
                        diffs="; ".join(disease["differentials"]),
                        age=demo["age"], sex=("male" if demo["sex"] == "M" else "female"),
                        occupation=demo["occupation"],
                        n=len(disease["facts"]),
                        facts="\n".join(f"- {f['hint']}" for f in disease["facts"]))},
            ],
            temperature=TEMP_RENDER, max_tokens=2000,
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
                  demo: dict, idx: int, stage: str) -> dict:
    """组装 case JSON（人口学 seed + 渲染文本 + criterion_map）。"""
    prefix = "D48" if stage == "A" else "D48B"
    cid = f"X-{prefix}-{category[:3].upper()}-{idx:05d}"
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
    # 难度三档轮转（形式配平，真实难度以反事实 Δ 度量）
    stratum = ["simple", "medium", "complex"][idx % 3]
    return {
        "case_id": cid,
        "stratum": stratum,
        "key_source": "B",
        "vignette": {
            "age": demo["age"], "sex": demo["sex"],
            "occupation": demo["occupation"],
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
        "_stage": stage,
    }


# ===========================================================================
# Stage A：深度池合成（每模板 N 变体）+ 逐例反事实质检
# ===========================================================================

def stage_a_synth(shard: int, n_shards: int, variants: int, smoke: int):
    client = _qwen_client()
    diseases = d48_diseases()
    outdir = Path(OUTDIR)
    outdir.mkdir(parents=True, exist_ok=True)

    # 任务 = 疾病模板 × 变体，按 shard 切
    tasks = []
    for di, (cat, anchor, d) in enumerate(diseases):
        for vi in range(variants):
            tasks.append((di, vi, cat, anchor, d))
    tasks = tasks[shard::n_shards]
    if smoke:
        tasks = tasks[:smoke]

    outfile = outdir / f"deep_s{shard}.jsonl"
    done = set()
    if outfile.exists():
        for line in open(outfile, encoding="utf-8"):
            try:
                done.add(json.loads(line)["case_id"])
            except Exception:
                pass

    print(f"Stage A 分片 {shard}: {len(tasks)} 个变体任务，已完成 {len(done)}", flush=True)

    todo = []
    for di, vi, cat, anchor, d in tasks:
        idx = di * 1000 + vi
        cid = f"X-D48-{cat[:3].upper()}-{idx:05d}"
        if cid in done:
            continue
        demo = DEMOS_POOL[(di * variants + vi) % len(DEMOS_POOL)]
        todo.append((di, vi, cat, anchor, d, demo, idx, cid))

    def _render_one(item):
        _, _, cat, anchor, d, demo, idx, cid = item
        rendered = render_variant(client, d, demo)
        if rendered is None:
            return cid, None, d["gold"]
        case = assemble_case(cat, anchor, d, rendered, demo, idx, "A")
        case["_structural_problems"] = structural_check(case)
        return cid, case, d["gold"]

    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(_render_one, item): item for item in todo}
        for fut in as_completed(futures):
            cid, case, gold = fut.result()
            if case is None:
                print(f"[warn] 渲染失败 {gold}")
                continue
            with lock:
                with open(outfile, "a", encoding="utf-8") as f:
                    f.write(json.dumps(case, ensure_ascii=False) + "\n")
                n += 1
                el = time.time() - t0
                print(f"[{n}/{len(todo)}] {cid} {case['gold']['diagnosis']} "
                      f"(problems={len(case['_structural_problems'])})", flush=True)
    print(f"Stage A 分片 {shard} 合成完成 -> {outfile}")


def stage_a_qc(shard: int, n_shards: int, smoke: int):
    client = _qwen_client()
    outdir = Path(OUTDIR)
    cases = []
    for fp in sorted(outdir.glob("deep_s*.jsonl")):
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
    print(f"Stage A 质检分片 {shard}: {len(todo)} 例待质检，已完成 {len(done)}", flush=True)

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
                   "stratum": c.get("stratum"), "qc": qc}
            with lock:
                with open(qcfile, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                n += 1
                el = time.time() - t0
                print(f"[{n}/{len(todo)}] {c['case_id']} verdict={qc.get('verdict')} "
                      f"Δ={qc.get('delta', '?')} ({el:.0f}s)", flush=True)
    print(f"Stage A 质检分片 {shard} 完成 -> {qcfile}")


# ===========================================================================
# Stage B：广度池批量渲染（不做逐例 criterion_map 深度反事实）
# ===========================================================================

def stage_b_broad(shard: int, n_shards: int, total: int, smoke: int):
    """广度池：13 模板 × ~385 变体 ≈ 5000，只渲染 + 结构校验，不做反事实。"""
    client = _qwen_client()
    diseases = d48_diseases()
    outdir = Path(OUTDIR)
    outdir.mkdir(parents=True, exist_ok=True)

    n_templates = len(diseases)
    per_template = (total + n_templates - 1) // n_templates

    # 任务 = 疾病模板 × 变体，按 shard 切
    tasks = []
    for di, (cat, anchor, d) in enumerate(diseases):
        for vi in range(per_template):
            tasks.append((di, vi, cat, anchor, d))
    tasks = tasks[shard::n_shards]

    outfile = outdir / f"broad_s{shard}.jsonl"
    done = set()
    if outfile.exists():
        for line in open(outfile, encoding="utf-8"):
            try:
                done.add(json.loads(line)["case_id"])
            except Exception:
                pass

    print(f"Stage B 分片 {shard}: {len(tasks)} 例，已完成 {len(done)}", flush=True)

    todo = []
    for di, vi, cat, anchor, d in tasks:
        idx = di * 100000 + vi
        cid = f"X-D48B-{cat[:3].upper()}-{idx:05d}"
        if cid in done:
            continue
        demo = DEMOS_POOL[(di * per_template + vi) % len(DEMOS_POOL)]
        todo.append((di, vi, cat, anchor, d, demo, idx, cid))

    def _render_one(item):
        _, _, cat, anchor, d, demo, idx, cid = item
        rendered = render_variant(client, d, demo)
        if rendered is None:
            return cid, None, d["gold"]
        case = assemble_case(cat, anchor, d, rendered, demo, idx, "B")
        case["_structural_problems"] = structural_check(case)
        return cid, case, d["gold"]

    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(_render_one, item): item for item in todo}
        for fut in as_completed(futures):
            cid, case, gold = fut.result()
            if case is None:
                print(f"[warn] 渲染失败 {gold}")
                continue
            with lock:
                with open(outfile, "a", encoding="utf-8") as f:
                    f.write(json.dumps(case, ensure_ascii=False) + "\n")
                n += 1
                if n % 20 == 0 or n == 1:
                    el = time.time() - t0
                    print(f"[{n}/{len(todo)}] {cid} {case['gold']['diagnosis']} "
                          f"(problems={len(case['_structural_problems'])})", flush=True)
    print(f"Stage B 分片 {shard} 完成 -> {outfile}")


# ===========================================================================
# 汇总
# ===========================================================================

def summarize():
    outdir = Path(OUTDIR)
    deep = []
    for fp in sorted(outdir.glob("deep_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            deep.append(json.loads(line))
    broad = []
    for fp in sorted(outdir.glob("broad_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            broad.append(json.loads(line))
    qcs = {}
    for fp in sorted(outdir.glob("qc_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            r = json.loads(line)
            qcs[r["case_id"]] = r

    verdict_counter = Counter()
    by_cat = defaultdict(Counter)
    a_cases = []
    for cid, q in qcs.items():
        v = q["qc"].get("verdict", "需人工")
        verdict_counter[v] += 1
        by_cat[q["category"]][v] += 1
        if v == "A":
            a_cases.append(q)

    n_a = verdict_counter.get("A", 0)
    n_deep = len(deep)
    n_broad = len(broad)

    summary = {
        "stage": "D-48",
        "n_deep_synthesized": n_deep,
        "n_deep_qced": len(qcs),
        "n_broad": n_broad,
        "verdict_distribution": dict(verdict_counter),
        "verdict_by_category": {k: dict(v) for k, v in by_cat.items()},
        "A_count": n_a,
        "A_pass_rate": n_a / len(qcs) if qcs else 0.0,
        "A_by_category": {k: v.get("A", 0) for k, v in by_cat.items()},
        "target_A": 200,
        "A_target_met": n_a >= 200,
    }

    out_path = outdir / "d48_focus_expansion.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print("\n" + "=" * 70)
    print("D-48 汇总")
    print("=" * 70)
    print(f"深度池合成: {n_deep}，已质检: {len(qcs)}，广度池: {n_broad}")
    print(f"\n质检 verdict 分布: {json.dumps(dict(verdict_counter), ensure_ascii=False)}")
    print(f"A 类: {n_a}（达标线 200，{'✅ 达标' if n_a >= 200 else '❌ 未达标'}）")
    print(f"A 类通过率: {summary['A_pass_rate']:.3f}")
    print(f"\n分类别 A 类数:")
    for k, v in summary["A_by_category"].items():
        print(f"  {k}: A={v} / 总质检={sum(by_cat[k].values())}")
    print(f"\n结果 JSON: {out_path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["A", "B"], default="A")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--variants", type=int, default=30, help="每模板变体数（Stage A）")
    ap.add_argument("--total", type=int, default=5000, help="广度池总数（Stage B）")
    ap.add_argument("--smoke", type=int, default=0, help="只处理前 N 个变体/例")
    ap.add_argument("--qc", action="store_true", help="Stage A 反事实质检")
    ap.add_argument("--summarize", action="store_true")
    args = ap.parse_args()

    if args.summarize:
        summarize()
    elif args.stage == "A":
        if args.qc:
            stage_a_qc(args.shard, args.n_shards, args.smoke)
        else:
            stage_a_synth(args.shard, args.n_shards, args.variants, args.smoke)
    else:
        stage_b_broad(args.shard, args.n_shards, args.total, args.smoke)
