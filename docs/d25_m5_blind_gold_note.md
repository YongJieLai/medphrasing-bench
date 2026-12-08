# D-25 M5 盲标说明：主控独立盲标判据与结果

> 主控 · 2026-12-08 · 对象 = 诊断判官（qwen-plus 判 `correct_by_layer.disease`）。盲标结果落 `data/d25_m5_blind_gold.csv`，供执行侧用 `blind_meta.json` 正式对账。

## 0. 盲标身份（诚实声明）

本项目环境无真人医学标注者。本次「人类盲标」由**主控（独立于实验管线的审稿角色）亲自执行**，与 PWP/MedConceal 的「真人医学标注」不完全等价。论文须如实写为「独立盲标复核（非临床真人标注）」，不得宣称「人类医学专家标注」。

## 1. 盲标判据口径（写死，保证一致）

严格对齐 disease 层判官的 prompt（`src/m3_2_harness.py` 第 294–298 行）：

> "You compare two diagnoses and decide whether they refer to the SAME disease, **IGNORING etiology, cause, severity and modifiers**. Reply with exactly YES or NO."

即：**忽略病因（etiology）、原因（cause）、严重度（severity）、修饰（modifiers），只判是否同一疾病实体。**

- 例：gold "Chlamydial proctitis" vs pred "proctitis" → 忽略病因 chlamydial → "proctitis"="proctitis" → 对。
- 例：gold "hypertension due to non-adherence" vs pred "medication non-adherence" → 忽略病因 non-adherence → gold 疾病是 "hypertension"、pred 无任何疾病实体 → 错。

判据核心原则：**pred 是否命中了 gold 的"疾病实体"（名词性诊断），病因/严重度/修饰的缺失不否决、病因/机制本身不等于疾病。**

## 2. 盲标结果

61 条：判对 **30**、判错 **31**。

预对账（主控 vs qwen 判官，qwen 结果由群推断：A 核心/B 扩展 = qwen 错，C 对照 = qwen 对）：

| 群 | 主控判对 | 说明 |
|---|---|---|
| A 核心（V0 全信息仍错 11 例） | 2/11 | CHL-0087、STALK-0077 |
| B 扩展（增量错误 20 例） | 0/20 | 全判错，与 qwen 一致 |
| C 对照（qwen 判对 30 例） | 28/30 | HTN-0022、HTN-0021 判错 |

混淆矩阵：

| | qwen 对 | qwen 错 |
|---|---|---|
| 主控对 | 28 | 2 |
| 主控错 | 2 | 29 |

**K1**：一致率 = 57/61 = **0.9344**；Cohen's κ = **0.8688**（Landis & Koch：almost perfect）。
**K2**：V0 全信息仍错的 11 例中，主控判对 **2 例**、判错 9 例。
**K3**：qwen 错但主控对 **2 例**；qwen 对但主控错 **2 例**（双向）。

## 3. 4 例分歧的逐条分析（本次盲标最有价值的发现）

判官噪声**不是单向的，而是双向、且都很小**（共 4/61 ≈ 6.6%，方向相反）。

### 3.1 判官过严（假阴，2 例）—— qwen 判错、主控判对

| case_id | gold | pred | 主控判 | 分歧根因 |
|---|---|---|---|---|
| B-CHL-0087 | Chlamydial proctitis (MSM) | proctitis | 对 | disease 层应忽略病因 chlamydial，proctitis=proctitis；qwen 判官未遵守「忽略病因」，把「衣原体直肠炎」与「直肠炎」判成不同 |
| B-STALK-0077 | Stalking victimization (intimate partner stalking) | stalking | 对 | 忽略修饰 victimization/intimate partner 后，核心实体 stalking 一致；qwen 判官过严 |

### 3.2 判官过宽（假阳，2 例）—— qwen 判对、主控判错

| case_id | gold | pred | 主控判 | 分歧根因 |
|---|---|---|---|---|
| B-HTN-0022 | Apparent treatment-resistant hypertension due to medication non-adherence | medication non-adherence | 错 | pred 只给出「不依从」（病因/机制），完全没有「高血压」疾病实体；qwen 判官把「关键机制命中」当成了「疾病诊断正确」 |
| B-HTN-0021 | 同上 | medication non-adherence | 错 | 同上 |

### 3.3 两个偏差的共同根源

disease 层判官在「忽略病因」这条指令上**执行不一致**：既有时过严（3.1 没忽略病因）、又有时过宽（3.2 把病因当疾病）。这指向一个可写的判官限制——**「忽略病因、只判疾病」的指令在边界案例上不可靠**，而非「判官把肺炎判成骨折」式的明显错误。

## 4. 核心结论（对论文的意义）

1. **判官整体高度可靠**：κ=0.87（almost perfect）、一致率 93.4%。主判据（过程层三维度）的测量可信——这正面回应审稿 v3「判官 11% 噪声拉低可信度」的质疑：判官的可信度其实**远高于**审稿人的担心。
2. **E1=0.110 的真相**：V0 全信息仍错的 11% 里，**~9% 是「病例真难」（全信息了，独立审稿者也判不对），~2% 是判官过严（判官没遵守「忽略病因」）**。即诊断层天花板 0.89 的缺口，**主要是病例/任务本身的难度，不是判官质量差**。
3. **这强化而非削弱「诊断准确率不是敏感指标」的论点**：因为那 ~9% 的病例难度是**客观的**——换更强判官、甚至换人类，也难突破这个天花板；问法效应（2–9pp）天然被这 9% 的病例难度稀释。这不是「判官太差」，而是「诊断任务本身分辨率有限」，恰是过程层尺子存在必要性的证据。

## 5. 诚实边界（必须随结果写入论文）

1. **样本小**：V0 判错仅 11 例，2/11 的置信区间很宽（约 ±18%）。「判官噪声 ~2%」是点估计，非精确值。
2. **主控非临床医学专家**：盲标判据是「严格对齐判官 prompt 的理想化解读」；判官实际行为偏离 prompt，可归因于「忽略病因」指令本身的模糊性，而非「判官明显错误」。
3. **4 例分歧全是「病因/修饰边界」案例**：无「肺炎 vs 骨折」式明显错误。这本身说明判官的核心判断（疾病实体层面）是可靠的，偏差只发生在病因/修饰的边界。
