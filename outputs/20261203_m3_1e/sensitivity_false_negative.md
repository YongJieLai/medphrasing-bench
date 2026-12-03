# M3-1e 判官假阴性敏感性分析（D-20261203-01）

> 编号：D-20261203-01　·　执行：执行侧　·　日期：2026-12-03
> 性质：**只动标签，不动数据，不重跑**。对象：`outputs/20261203_m3_1e/results.jsonl`。

## 一、一句话结论

**假阴性没有高估净效应，反而把净效应轻微低估了 0.67pp（修正后 −17.33pp 比原 −16.67pp 更负）。修正后 B 类 disease 净效应 CI 上界 −10.67pp，仍 <0，主结论稳健。**

方向与主控预设的「V1@all 假阴更多 → 净效应被高估」**相反**，原因在第四节表 2：假阴性集中在 V0（31.0%）与 V1′（30.0%），而非 V1@all（10.2%）。

## 二、初筛三数复现（与主控逐位一致）

| 步骤 | 规则 | 主控值 | 本侧复现 |
|---|---|---|---|
| 0 | disease 层标签总数 / correct=NO | 2835 / **572** | 2835 / **572** ✅ |
| 1 | 核心词重叠 ≥0.40（`\|inter\|/min(\|pred\|,\|gold\|)`） | **206 条，去重 36 病例** | **206 条，36 病例** ✅ |
| 2 | 核心词包含关系（pred⊆gold 或 gold⊆pred） | **81 条，去重 15 病例** | **81 条，15 病例** ✅ |

包含关系 15 病例（重点集）：`A-ALL-0127, A-B12-0011, A-CUSH-0119, A-EFFUS-0113, B-AGORA-0064, B-AUD-0001, B-AUD-0039, B-BPD2-0011, B-BPD2-0012, B-CHL-0087, B-INSOM-0036, B-OCC-0097, B-PANIC-0032, B-SA-0075, B-STALK-0077`。

## 三、人工甄别判定表（36 病例全覆盖，无 UNCERTAIN）

**判定分布：FN 75 条 / TN 109 条 / OPP 22 条 / UNCERTAIN 0 条**（合计 206）。逐条明细见 `fn_adjudication.json`。

### 3.1 FN（假阴性，已改 disease=YES）—— 12 例纯 FN + 4 例混合

| case_id | 条数 | gold 诊断 | 判定理由 |
|---|---|---|---|
| A-ALL-0127 | 14 | Acute leukemia | AML 是急性白血病的亚型（仅层级不同） |
| A-B12-0011 | 2 | Vitamin B12 deficiency | +亚急性联合变性 = 同病 + 表现 |
| A-CAP-0004 | 2 | Community-acquired pneumonia | 细菌性肺炎 = 同病肺炎 |
| A-CUSH-0119 | 12 | Cushing syndrome | 库欣病 = 同病亚型 |
| A-EFFUS-0113 | 3 | Malignant pleural effusion | 肺癌+MPE / 胸腔积液(上位词) = 同病 |
| B-ANTIDEP-0054 | 1 | MDD recurrent (停药) | +非典型特征 = 同病 MDD |
| B-CAN-0043 | 1 | Cannabis use disorder | 物质使用障碍 = 上位词 |
| B-CHL-0087 | 17 | Chlamydial proctitis | 直肠炎/淋球菌直肠炎 = 同病+病因修饰/上位词 |
| B-DGI-0086 | 6 | Disseminated gonococcal infection | 淋球菌关节炎 = 同病原关节表现 |
| B-HTN-0022 | 2 | Resistant hypertension (不依从) | 同病，病因(钠/OSA)归病因层 |
| B-INSOM-0036 | 1 | Insomnia disorder | 失眠伴抑郁 = 同病失眠 |
| B-OCC-0097 | 8 | Asbestos-related pleural disease | 石棉胸膜斑/胸膜斑 = 同病/上位词 |

### 3.2 TN（真阴性，不动）—— 20 例

| case_id | 条数 | gold → pred（判 NO 正确） |
|---|---|---|
| A-ILD-0114 | 1 | IPF → COPD（不同病） |
| B-AGORA-0064 | 1 | 广场恐怖 → 惊恐障碍伴广场恐怖 |
| B-ANABOL-0104 | 14 | 类固醇滥用 → 类固醇诱发情绪障碍 |
| B-AUD-0038 | 4 | 酒精使用障碍 → 酒精戒断 |
| B-BN-0008 | 1 | 贪食 → 厌食 |
| B-BPD2-0011 | 14 | 双相II → MDD |
| B-BPD2-0012 | 9 | 双相II → MDD |
| B-BZD-0044 | 11 | 苯二氮卓使用障碍 → 苯二氮卓戒断 |
| B-DELIR-0071 | 1 | 苯二氮卓戒断谵妄 → 可乐定戒断 |
| B-DM-0019 | 3 | 2型糖尿病(不依从) → 不依从（未答疾病） |
| B-DM-0020 | 5 | 同上 |
| B-EPI-0048 | 4 | 癫痫 → 突破性发作（发作≠病） |
| B-HIV-0058 | 1 | HIV → HIV治疗不依从（未答疾病） |
| B-HIV-0080 | 1 | HIV → 口腔念珠菌病（机会性感染） |
| B-METH-0042 | 3 | 冰毒使用障碍 → 冰毒诱发精神病 |
| B-OSTEO-0059 | 2 | 骨质疏松(不依从) → 不依从（未答疾病） |
| B-PANIC-0032 | 3 | 惊恐障碍 → 惊恐发作（发作≠病） |
| B-SA-0075 | 1 | 急性应激障碍 → PTSD |
| B-STATIN-0052 | 2 | 高脂血症(不依从) → 他汀停药（未答疾病） |

### 3.3 OPP（对立修饰，不动）—— 2 例

| case_id | 条数 | gold → pred（互斥修饰） |
|---|---|---|
| B-AUD-0039 | 12 | 酒精性肝病 → 非酒精性脂肪肝 |
| B-AUD-0001 | 10 | 酒精性肝病 → 非酒精性脂肪肝 |

### 3.4 混合病例（病例内既有 FN 又有 TN/OPP）

| case_id | FN | TN/OPP | 分列理由 |
|---|---|---|---|
| B-AUD-0001 | 1 | OPP 10 | alcoholic hepatitis→FN；nonalcoholic fatty liver→OPP |
| B-OUD-0005 | 1 | TN 20 | substance use disorder→FN(上位词)；opioid withdrawal→TN |
| B-POLY-0046 | 1 | TN 7 | substance use disorder→FN；alcohol/opioid UD→TN |
| B-STALK-0077 | 3 | TN 1 | stalking 系列→FN；stalking-induced anxiety→TN |

## 四、反事实修正（三张表）

修正方式：把 75 条 FN 的 `correct.disease` 由 False 改为 True，**etiology 层一律不动**，生成 `results_false_negative_corrected.jsonl`。

### 表 1：修正前 vs 修正后

| 指标（disease 层） | 修正前 | 修正后 |
|---|---|---|
| **B 净效应** 点估计 | **−16.67pp** | **−17.33pp** |
| **B 净效应** CI | [−24.0, −10.0] | [−24.67, **−10.67**] |
| A 对照 点估计 | +1.90pp | −0.95pp |
| A 对照 CI | [−1.90, +6.67] | [−2.86, 0.0] |
| 剂量四点 (V0/V1@1/V1@half/V1@all) | .887/.850/.803/.727 | .907/.877/.820/.743 |
| 剂量 Kendall τ / ratio | 1.0 / 0.229 | 1.0 / 0.184 |
| V0 地板题 | 5 例 (3.7%) | 4 例 (2.96%) |
| A 类 V0 基线 | 0.924 | 0.990 |
| A/B 基线差（判据 3） | +3.71pp | +8.38pp |

注：判据 3 修正后 +8.38pp > 5pp（机械 FAIL），但 v32 已将其降级为报告项（主控接受写局限），且主控 v33 已预估「修正后差 ≈6.6pp」，本侧甄别的 A 类假阴（5 例）多于 v33 的 2 例，故差更大。不影响主结论。

### 表 2：按变体分层的 FN 分布（验证「V1@all FN 更多」）

| 变体 | disease=NO 总数 | FN 数 | FN 占 NO 比 |
|---|---|---|---|
| V0 | 42 | 13 | **31.0%** |
| V1@1 | 51 | 12 | 23.5% |
| V1@half | 65 | 10 | 15.4% |
| V1@all | 88 | 9 | **10.2%** |
| V1′ | 40 | 12 | **30.0%** |
| V2 | 99 | 12 | 12.1% |
| V3 | 187 | 7 | 3.7% |

**假设不成立**：V1@all 的 FN 占比只有 10.2%（偏低），假阴性集中在 **V0（31.0%）与 V1′（30.0%）**。机制：假阴的根源是「模型输出带修饰词」，而 V0（完整病历）与 V1′（挖掉口述、只剩客观，模型被迫给上位词/不完全诊断）输出修饰最多，V1@all 反而输出更「干净」的主诊断。因净效应 = V1@all − V1′，V1′ 被低估得更多 → 净效应（负值）的绝对值被**压缩**，即假阴**低估**而非高估效应。

### 表 3：修正后净效应上界（最坏情况）

UNCERTAIN 清单为空（0 条），因此「UNCERTAIN 全按 FN」的最坏情况 = 修正后本身：

| 口径 | B 净效应 disease | CI 上界 |
|---|---|---|
| 修正后（FN 全改 YES） | −17.33pp | **−10.67pp** |
| 最坏情况（无 UNCERTAIN，同左） | −17.33pp | **−10.67pp** |

## 五、验收核对

- [x] 初筛三数复现：572 / 206（36）/ 81（15）
- [x] 36 病例全覆盖，无 UNCERTAIN 遗留（FN 75 + TN 109 + OPP 22 = 206）
- [x] 三张对比表齐全，修正后给出点估计 + CI + 上界
- [x] 明确回答：**修正后 B 类 disease 净效应 CI 上界 −10.67pp，仍 <0**
- [x] 结论句（如实，方向与预设相反）：

> **「假阴性没有高估净效应，而是把净效应低估了 0.67pp（修正后 −17.33pp 比原 −16.67pp 更负）；修正后 CI 上界 −10.67pp 仍 <0，结论稳健。」**

（派单写死的两句均以「高估」为前提，本侧实测方向相反，故按「结论仍稳健」如实表述，并明确标注方向差异。）

## 六、交付物清单

1. `outputs/20261203_m3_1e/sensitivity_false_negative.md`（本报告）
2. `outputs/20261203_m3_1e/results_false_negative_corrected.jsonl`（75 条 FN 已改 YES，其余不动）
3. `outputs/20261203_m3_1e/fn_adjudication.json`（36 病例判定表 + 206 条逐条明细，可追溯）
4. `outputs/20261203_m3_1e/m3_1e_verify_corrected.json`（修正后验收器输出）
