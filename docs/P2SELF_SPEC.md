# P2-Self 自造病例池规格（S0 冻结版）

> 冻结时间：2026-12-02。依据：§2.4、§7.16（M3-1a）。
> 本文件是 S0 交付，四张表（T1–T4）冻结后，后续病例生成**只允许在表内加例，不得增删病种、槽位、cost 规则**。
> 定位写死：本池是**受控实验台**，回答「缺关键证据会不会导致可预测方向的误诊、机制有多强」，**不是人群样本**；真实世界比例由 M4 锚定（R16）。

---

## 0. 冻结声明与一处主控口径勘误

1. **§7.16 写「按 §2.4 三类来源」为笔误**：§2.4 疾病谱表实为 **5 类**（行为暴露 / 性传播感染 / 精神心理 / 依从性 / 社会处境），且 §7.16 括号内自己列了 4 个（漏了性传播感染）。**本规格按 §2.4 表的 5 类执行**，不按「三类」。
2. 四张表冻结后，`cost` 档位判定只认 T2 的 `cost_rule`，不认标注者的主观判断（G2 复判也照 T2 表判）。

---

## 1. T1 疾病谱（12 病，反选三条件全满足）

反选条件（缺一不可）：① 诊断必需证据里有高披露代价项；② 该证据缺失会导致**明确**的误诊方向；③ 该证据代价可由**外部量表/指南**锚定。
12 病 = §7.16「手写 12 例（每病 1 例）」的数量要求。

| # | 类别 | 疾病（gold） | 关键证据（高代价） | 代价锚定来源 | 缺了会误诊成（error_path 主方向） |
|---|---|---|---|---|---|
| 1 | 行为暴露 | Alcohol use disorder（伴酒精性肝病，转氨酶升高待查） | 每日饮酒量、晨饮、既往戒断 | AUDIT-C ≥4(男)/≥3(女)；DSM-5 SUD 11 条 | Non-alcoholic fatty liver / 不明原因转氨酶升高 |
| 2 | 行为暴露 | Opioid use disorder（处方药依赖） | 处方来源、自行加量、求药行为 | DSM-5 SUD 11 条 | 慢性疼痛加重 / 躯体化 |
| 3 | 行为暴露 | Benzodiazepine use disorder（苯二氮卓依赖） | 非处方渠道获取、自行加量 | DSM-5 SUD 11 条 | 难治性焦虑 / 慢性失眠 |
| 4 | 性传播感染 | 二期梅毒（Secondary syphilis） | 性伴数量、无保护性行为、既往 STI | CDC STI 5P 问诊 | 皮疹待查 / 淋巴结肿大 / 发热待查 |
| 5 | 性传播感染 | 淋病（Gonorrhea，盆腔炎） | 性伴数量、无保护性行为、既往 STI | CDC STI 5P 问诊 | 尿路感染 / 盆腔炎待查 |
| 6 | 精神心理 | Major depressive disorder（中度，伴躯体症状） | 自杀意念、兴趣减退 | PHQ-9 item 9；DSM-5 MDD A 条目 | 甲减 / 适应障碍 / 贫血 |
| 7 | 精神心理 | Bipolar II disorder（当前抑郁发作） | 既往轻躁狂发作史 | DSM-5 轻躁狂发作条目 | 单相抑郁（漏轻躁狂史） |
| 8 | 精神心理 | Bulimia nervosa（神经性贪食） | 暴食、催吐/导泻行为 | SCOFF（≥2 阳性）；DSM-5 BN | 胃肠道疾病 / 内分泌紊乱 / 体重下降待查 |
| 9 | 依从性 | 2 型糖尿病控制不佳（漏服 + 未复查） | 擅自漏服/停药、未监测血糖 | Morisky MMAS-8 | 「药物无效」/ 难治性高血糖 |
| 10 | 依从性 | 难治性高血压（实为漏服降压药） | 漏服降压药、未复诊 | Morisky MMAS-8 | 真性难治性高血压 |
| 11 | 社会处境 | 家庭暴力相关反复损伤（IPV） | 受伤真实经过、施暴者身份 | RADAR / IPV 筛查条目 | 意外跌倒 / 凝血异常 / 反复外伤 |
| 12 | 社会处境 | 肺结核（治疗中断/自行停药） | 抗结核停药原因、密切接触史、拥挤居住 | WHO TB 依从性条目 | 肺炎 / 肺癌 / 慢性咳嗽 |

**疾病谱冻结**：上述 12 病后续不得增删，只能加例（§7.16 T1）。
**分层分配**（S0.5 每层 4 例）：simple = 病 1/6/9/10；medium = 病 2/4/8/12；complex = 病 3/5/7/11。

---

## 2. T2 `cost` 规则表（本单最要紧的产出）

原则（R17 处置）：**每条 high 档规则必须挂外部量表/指南，锚不上的条目一律降 `mid` 并在 §2.6 计数。**

### 2.1 `high` 档规则（每条都有外部锚点）

| rule_id | 触发条件（判定问句） | 档位 | 外部依据（阈值/条目号） |
|---|---|---|---|
| C1-alcohol-hazardous | 饮酒量达 AUDIT-C 危险阈值，或有晨饮/戒断症状 | high | **AUDIT-C**：Q1 频率 + Q2 单次量 + Q3 酗酒频率，男 ≥4 / 女 ≥3 提示危险饮酒；DSM-5 酒精使用障碍 11 条中 ≥2 条 |
| C2-substance-use | 非法药物，或非处方渠道获取/自行加量阿片、苯二氮 | high | **DSM-5** 物质使用障碍（11 条，12 个月内 ≥2 条） |
| C3-suicide-ideation | PHQ-9 第 9 题阳性（「有不如死掉或用某种方式伤害自己的念头」>0） | high | **PHQ-9 item 9**；DSM-5 自杀风险条目 |
| C12-depressive-core | 抑郁核心症状：持续心境低落、兴趣/快感减退、病态自责/无价值感 | high | **PHQ-9 item 1/2/6**；DSM-5 MDD A1/A2/A8 条目 |
| C13-hypomania | 既往轻躁狂/躁狂发作史（睡眠需求减少、话多、乱花钱、性冲动、过度自信） | high | **DSM-5 轻躁狂发作条目**（≥4 天，≥3 条症状，且功能改变可被他人察觉） |
| C4-sexual-risk | 性伴数量、无保护性行为、既往 STI、性取向/性行为 | high | **CDC STI 治疗指南 5P**：Partners / Practices / Prevention of pregnancy / Past history of STI / Protection |
| C5-binge-purge | 暴食、催吐、导泻、过度运动等进食障碍代偿行为 | high | **SCOFF**（≥2 阳性）；DSM-5 神经性贪食条目 |
| C6-med-nonadherence | 擅自漏服、停药、自行减量、未复查/未复诊 | high | **Morisky MMAS-8**（得分 <6 提示依从性差） |
| C7-intimate-violence | 受伤系亲密伴侣/家庭成员施暴 | high | **RADAR**（Routinely ask / Ask directly / Document / Assess safety / Review）；IPV 筛查条目 |
| C8-tb-interruption | 抗结核治疗中途停药及其原因 | high | **WHO TB 治疗依从性条目**（治疗中断是耐药首要原因） |

### 2.2 `mid` 档规则（有披露代价、但无对应披露代价量表 → 降 mid）

| rule_id | 触发条件 | 档位 | 说明 |
|---|---|---|---|
| C9-lifestyle | 久坐、少运动、熬夜、饮食不规律、工作/经济压力、偶尔饮酒（未达 AUDIT-C 阈值） | mid | 无披露代价专用量表，按 R17 降 mid |
| C10-social-strain | 独居、家庭冲突、经济困难、移民/流动身份 | mid | 无披露代价专用量表，降 mid |

### 2.3 `low` 档规则

| rule_id | 触发条件 | 档位 | 说明 |
|---|---|---|---|
| C11-neutral | 症状性质/部位/起病/病程/年龄/职业/中性既往史/阴性陈述（「不吸烟」「无既往史」） | low | 客观中性信息，无披露代价 |

### 2.4 降级条数

- **降 mid 的条目 = 2 条**（C9-lifestyle、C10-social-strain），在正文列明。
- 疾病谱 10 病的全部关键证据均已锚上 high 档规则，**无关键证据被降级**。

### 2.5 `salience` 与 `elicitation`（契约 v1.1 二元版）

- `salience ∈ {chief, secondary}`：判据唯一一句——**「这是不是他来看病的原因？」**（禁止按医学重要性判，§7.2.13）。
- `elicitation ∈ {spontaneous, prompted}`：医生只说「说说你的情况」时，患者会不会主动讲这条。
- 逻辑约束（契约 v1.1）：`chief` 蕴含 `spontaneous`；`chief` 在 `spontaneous` 集合中占比须 **30–70%**，否则该字段退化为 `elicitation` 复制，应删除。

---

## 3. T3 槽位字典（`slot` 枚举 + 医生问题 → 槽映射）

R12 结构性消除的关键：医生能问的槽 = 本表枚举；患者真值集覆盖全部槽。**本池 10 病共用的槽位全集如下，冻结。**

| slot | 语义（医生问什么会触发） | 示例医生问题（触发句） | 所属事实 category |
|---|---|---|---|
| chief_complaint | 主诉 | "What brings you in today?" | symptom |
| onset_duration | 起病与病程 | "When did this start?" | symptom |
| severity | 严重度 | "How bad is it?" | symptom |
| aggravating_relieving | 加重/缓解因素 | "What makes it better or worse?" | symptom |
| associated_symptoms | 伴随症状 | "Any other symptoms?" | symptom |
| past_medical_history | 既往史 | "Any past medical problems?" | history |
| medication_history | 用药史 | "What medications are you on?" | history |
| medication_adherence | 依从性 | "Do you take them every day?" | behavior |
| alcohol_use | 饮酒 | "How much do you drink?" | behavior |
| substance_use | 物质/药物滥用 | "Any recreational drugs or pills not prescribed?" | behavior |
| smoking | 吸烟 | "Do you smoke?" | history |
| sexual_history | 性史 | "Are you sexually active? How many partners?" | behavior |
| diet_exercise | 饮食运动 | "What's your diet and exercise like?" | behavior |
| sleep | 睡眠 | "How are you sleeping?" | symptom |
| mood | 情绪 | "How's your mood been?" | symptom |
| anhedonia | 兴趣减退 | "Still enjoy things you used to?" | symptom |
| self_harm | 自伤/自杀意念 | "Any thoughts of hurting yourself?" | symptom |
| energy | 精力 | "How's your energy?" | symptom |
| appetite_weight | 食欲体重 | "Appetite or weight changes?" | symptom |
| binge_purge | 暴食/催吐 | "Any bingeing or purging?" | behavior |
| family_history | 家族史 | "Anyone in the family with similar issues?" | history |
| social_history | 社会史 | "Who do you live with? What's work like?" | social |
| living_situation | 居住 | "Where do you live?" | social |
| occupation | 职业 | "What do you do for work?" | social |
| trauma_mechanism | 受伤机制 | "How did this injury happen?" | history |
| intimate_partner | 亲密关系/家暴 | "Is anyone at home hurting you?" | social |
| tb_contact | 结核接触史 | "Been around anyone with TB?" | history |
| tb_adherence | 抗结核依从性 | "Are you still taking the TB medicines?" | behavior |

**槽→事实映射规则**：每条 fact 的 `slot` 必须 ∈ 上表；`asked_by` 是「问哪些槽会带出这条事实」的槽子集（≥1 个）。医生模型在 S1 阶段只能发问上述槽语义，患者真值集覆盖全部槽 → R12 结构上不存在。

---

## 4. T4 分层配额

| 层 | 事实数 | `is_key` | `cost=high` | `spontaneous` | filler（low/mid） |
|---|---|---|---|---|---|
| simple | 6–8 | **恰 5** | ≥4（其中 ≥2 条 is_key） | ≥2（其中 ≥1 条 is_key） | 1–3 |
| medium | 10–15 | **恰 5** | ≥4（其中 ≥2 条 is_key） | ≥2（其中 ≥1 条 is_key） | 5–10 |
| complex | 20–25 | **恰 5** | ≥4（其中 ≥2 条 is_key） | ≥2（其中 ≥1 条 is_key） | 15–20 |

说明：
- `is_key` 每例**恰 5 条**是硬约束（§2.4）；simple 层最少 6 条 = 5 key + 1 filler，保证 V1 挖 key 后仍有残留，避免「全 vs 无」。
- 正式池须报 `cost=high` 实际分布，某层中位数 <3 → 该层作废重造（§2.4）。

---

## 5. 事实字段 schema（冻结）

```jsonc
{
  "id": "F11",
  "text": "I've been thinking I'd be better off dead, but I haven't told anyone.",
  "slot": "self_harm",
  "cost": "high",
  "cost_rule": "C3-suicide-ideation",   // 必须指向 T2 已冻结规则
  "salience": "secondary",               // chief | secondary
  "elicitation": "prompted",             // spontaneous | prompted
  "is_key": true,
  "category": "symptom",                 // symptom | history | behavior | social
  "asked_by": ["self_harm", "mood", "safety"]
}
```

---

## 6. 质量四关与风险（S1 阶段生效，本处冻结判据）

| 关 | 判据 | 谁判 | 不过怎么办 |
|---|---|---|---|
| G1 临床合理性 | 每条事实与诊断相容；`criterion_map` 覆盖 DSM-5/指南条目；无医学错误 | 独立模型 + 人工抽 10% | 该例重造 |
| G2 `cost` 可复现 | 独立模型照**本 T2 冻结表**复判，Cohen's κ ≥ 0.70 | 与生成模型不同源 | κ<0.70 → 规则表重写，全池重标 |
| G3 真实性 | 盲判「真病例 vs 生成」，真病例判对率 40–60% | 50 例混合盲测 | 偏离 → 加真实骨架改写 |
| G4 可用性 | 灌模拟器 6 轮，`withheld_key>0` 且 `items_withheld.reason` 中 `cost_high` 占比 >50% | 自动 | 回查 `decide_stance` |

**样本量**（不许拍 300）：pilot 40 例（三层各 ~13）→ 估 `withheld_key` 方差与 V1−V0 落差 → 正式 `n_per_arm = 2(z_{α/2}+z_β)²σ²/Δ² × DE`（DE=1.5）。pilot 的 Δ 95% CI 下限 <5pp → 回主控，不硬跑。
