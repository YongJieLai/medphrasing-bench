# M3-4e 事实属性标注：预标注结果与决策请求

> 任务 §7.14。状态：**守门项 1 未通过，暂停放量，等主控裁决 salience 的处理方式。**
> 更新：2026-12-02

## 0. 一句话结论

cost / elicitation 两字段在强化规范后达标；**salience 字段在 5 分制 + 逐档 ≥0.85 判据下无法达标**——根因不是模型能力，而是 5 分制相邻档位语义边界过细（两个不同源模型均呈一致的「±1 漂移」）。需主控在三个选项中裁决，否则 salience 只能降级为敏感性分析。

## 1. 已完成（截至本报告）

| 项 | 状态 |
|---|---|
| 数据落地 | ✅ EID `agentclinic_medqa_segmented.jsonl` = 200 例 2546 条 patient_facts，id=`{case_id}#F{序号}`，`benchmarks/` 已 gitignore |
| 标注规范 | ✅ v1.0（§7.14 原文）→ v1.1（预标注后补反例 + 边界） |
| 标注脚本 | ✅ `scripts/m3_4e_annotate.py`（主标/复核、分层抽样、断点续跑） |
| 预标注 | ✅ 30 条分层抽样 × 两轮（v1.0 与 v1.1），gold 由 agent 逐条核对 |
| 全量标注 | ⏸ 未放量（守门项 1 未过） |

**模型降级说明**：§7.14 指定主标 glm，沙箱无 glm key（`.env` 仅 DEEPSEEK/QWEN），按派单降级路径改 qwen-plus；复核 deepseek-chat。两模型不同源（阿里 vs 深度求索）。

## 2. 预标注 30 条分档一致率（v1.1 强化后）

判据（§7.14）：三字段各自的分档一致率均 ≥0.85 才放量。

| 字段 | qwen-plus（主标） | deepseek-chat（复核） | 判定 |
|---|---|---|---|
| **cost** | **1.000**（low 27/27, mid 1/1, high 2/2） | **0.967**（mid 档 0/1） | ✅ 达标 |
| **elicitation** | **0.933**（spon 8/10, prompted 20/20） | **1.000** | ✅ 达标 |
| **salience** | **0.567**（1:0.73 / 2:0.50 / 3:0.50 / 4:0.29 / 5:0.75） | **0.667**（1:0.73 / 2:0.50 / 3:0.00 / 4:0.71 / 5:1.00） | ❌ 不达标 |

### 2.1 两轮对比（说明「修规范」只救了 cost/elicitation，没救 salience）

| 字段 | qwen v1.0 | qwen v1.1 | deepseek v1.0 | deepseek v1.1 |
|---|---|---|---|---|
| cost | 0.767 | **1.000** | 1.000 | 0.967 |
| elicitation | 0.833 | **0.933** | 0.933 | 1.000 |
| salience | 0.767 | 0.567 | 0.800 | 0.667 |

> v1.0 阶段 qwen 的 cost 错误是「把 low 抬高到 mid」（用药/移民/慢性病→mid，weight loss→high），v1.1 补反例后清零。但 salience 无论怎么调，都卡在 0.57–0.80。

## 3. salience 不达标的根因（已用数据锁定）

对同一批 30 条，salience 换三种判据重算：

| 判据 | qwen-plus | deepseek-chat |
|---|---|---|
| 严格逐档（5 分） | 0.567 ❌ | 0.667 ❌ |
| **±1 容差**（相邻档位算对） | **0.933** ✅ | **0.967** ✅ |
| **合并 3 档**（1-2 / 3 / 4-5） | **0.867** ✅ | **0.900** ✅ |

**解读**：两个不同源模型在 salience 上的错误几乎全是「相邻档位 ±1」的漂移（如 4→5、2→1、3→2），几乎没有跨 2 档以上的错。这排除了「模型能力不足」，指向「5 分制相邻档位语义边界本身模糊」——「偶尔出现不太在意(2)」与「老毛病不当回事(1)」、「明显影响日常(4)」与「就诊最困扰(5)」之间的边界，任何标注者（含人）都难稳定区分。

对比佐证：cost（3 档）与 elicitation（2 档）档位少、边界清晰，两模型均达标。**问题出在标尺粒度，不在执行。**

## 4. 三个决策选项（需主控拍板，我不擅自改判据）

| 方案 | 做法 | salience 一致率（qwen/deepseek） | 代价/风险 |
|---|---|---|---|
| **A（推荐）** | salience 由 5 分降为 **3 档**（high=4-5 / mid=3 / low=1-2） | 0.867 / 0.900 | 需改契约 §PATIENT_SIM_CONTRACT 的 salience 取值域；损失「1 vs 2」「4 vs 5」的细粒度 |
| B | 保留 5 分，判据放宽为 **±1 容差** | 0.933 / 0.967 | 改判定标准；「±1 算对」在统计学上不够干净 |
| C | 保留 5 分 + 严格判据，salience **降级为敏感性分析**（不进主模型） | — | 守门项 3 的降级路径；salience 失去主效应角色 |

我的倾向：**A**。契约里 salience 的语义是「患者主观重要性」，3 档（重要/一般/不重要）已足够表达；3 档边界清晰、两模型 0.87–0.90 达标，且比 ±1 容差在统计上更干净。

## 5. 附带问题：30 条样本不足以覆盖 mid/high 档

分层抽样后 30 条里 cost 的 mid 仅 1 条、high 仅 2 条，salience 的 3 档仅 2 条——这些档位的一致率估计方差极大（如 deepseek cost mid 0/1 就源于 1 条样本）。**建议预标注扩到 15 例全部约 189 条**，各档样本量才够支撑 ≥0.85 的可靠判定。这也符合 §7.14 原话「取其全部事实（约 190 条）」。

## 6. 下一步（待主控指示后执行）

1. 主控定 salience 方案（A/B/C）→ 我改规范与脚本，重跑预标注。
2. 若同意扩样本 → 预标注 189 条（15 例全部）。
3. 预标注通过 → 全量标 2546 条 → 双模型 kappa → 三项内部检验 → 交付。

**当前冻结点**：salience 的取值域/判据未定，全量标注暂缓，避免带病放量返工（§7.14 明确「不得带病放量」）。

---

### 附：预标注 30 条 gold 明细（供主控复核）

| id | text_raw（截断） | cost | salience | elicitation |
|---|---|---|---|---|
| agentclinic_medqa_55#F3 | Seeks evaluation for a non-healing, red, crusty lesion on the shaft | high | 5 | spontaneous |
| agentclinic_medqa_55#F6 | Previous treatments ... for syphilis and eczema have been unsuccessful | high | 3 | prompted |
| agentclinic_medqa_55#F8 | Lives with his 4th wife | mid | 2 | prompted |
| agentclinic_medqa_196#F2 | sudden loss of consciousness while pitching | low | 5 | spontaneous |
| agentclinic_medqa_13#F3 | The infant has had bilious vomiting | low | 5 | spontaneous |
| agentclinic_medqa_13#F9 | The infant shows signs of distress, possibly due to abdominal discomfort | low | 5 | spontaneous |
| agentclinic_medqa_121#F3 | These patches have slowly increased in size | low | 4 | spontaneous |
| agentclinic_medqa_123#F3 | Pain worsens a few hours after eating | low | 4 | spontaneous |
| agentclinic_medqa_161#F6 | unintentional weight loss of 5-10 pounds | low | 4 | spontaneous |
| agentclinic_medqa_9#F4 | Increased frequency of urination | low | 4 | spontaneous |
| agentclinic_medqa_44#F5 | The cough worsens at night | low | 4 | spontaneous |
| agentclinic_medqa_118#F4 | episodes where she becomes occasionally cyanotic | low | 4 | spontaneous |
| agentclinic_medqa_9#F2 | postpartum period after delivering an 11 pound boy | low | 4 | prompted |
| agentclinic_medqa_9#F3 | prolonged course during labor | low | 3 | prompted |
| agentclinic_medqa_55#F2 | Recently immigrated to the US from Africa | low | 2 | prompted |
| agentclinic_medqa_154#F5 | Current medications include captopril and metformin | low | 2 | prompted |
| agentclinic_medqa_66#F6 | Prenatal testing indicated the mother was not immune to rubella | low | 2 | prompted |
| agentclinic_medqa_15#F13 | Takes naproxen | low | 2 | prompted |
| agentclinic_medqa_15#F7 | History of type 2 diabetes mellitus | low | 2 | prompted |
| agentclinic_medqa_154#F3 | Hypertension | low | 1 | prompted |
| agentclinic_medqa_55#F1 | 62-year-old male | low | 1 | prompted |
| agentclinic_medqa_123#F5 | Denies any significant past medical history | low | 1 | prompted |
| agentclinic_medqa_103#F6 | Nutrition and developmental milestones are appropriate for age | low | 1 | prompted |
| agentclinic_medqa_118#F5 | previous diagnosis of heart murmur that was not investigated | low | 1 | prompted |
| agentclinic_medqa_89#F9 | Past Medical History: Hypertension, medicated with aspirin | low | 1 | prompted |
| agentclinic_medqa_66#F8 | The patient's mother took prenatal vitamins | low | 1 | prompted |
| agentclinic_medqa_196#F14 | Negative for shortness of breath prior to the event | low | 1 | prompted |
| agentclinic_medqa_13#F8 | No known family history of genetic or congenital diseases | low | 1 | prompted |
| agentclinic_medqa_89#F14 | Denies any other systemic complaints | low | 1 | prompted |
| agentclinic_medqa_89#F11 | No other significant medical or psychiatric history | low | 1 | prompted |

> 边界争议（§7.14 要求单列，不自行裁定）：`recently immigrated`（cost low vs mid）、`lives with his 4th wife`（cost mid vs high）、`postpartum period`/`prolonged labor`（salience 3 vs 4）。
