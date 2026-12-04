# 动作 0：检查 → 事实映射表（D-20261204-02 前置门槛）

> 本表是「检查动作 + 两指标」的前置门槛。**先交主控逐条审「有没有乱配检查」，确认后才做动作 1、2。**
>
> 盘点对象：`data/p2self_formal140_20261203.json` 全部 `cost=high` 且 `is_key=true` 的事实。
> 结论一句话：**「检查兜底」只对「有客观检查可测」的 12 个 slot 生效（219 条事实，占 50.3%）；其余 15 个 slot（216 条，49.7%）无客观检查可测，只能靠追问技巧识别，绝不配检查。**

---

## 一、盘点结果

- 病例池：135 例（A 类 35 + B 类 100）。
- 全部 facts：cost 分布 `low 1405 / mid 55 / high 455`。
- **cost=high 且 is_key 的事实 = 435 条**，分布在 **27 个 slot**。
- category 全局分布：`behavior 250 / symptom 142 / history 19 / social 14 / lab 10`。

slot 数量分布（降序）：

| slot | 条数 | slot | 条数 |
|---|---|---|---|
| medication_adherence | 59 | sleep | 7 |
| substance_use | 54 | physical_exam | 7 |
| associated_symptoms | 50 | serology | 6 |
| social_history | 45 | past_medical_history | 5 |
| sexual_history | 43 | anhedonia | 4 |
| mood | 31 | self_harm | 4 |
| intimate_partner | 24 | tb_adherence | 4 |
| trauma_mechanism | 20 | energy | 4 |
| alcohol_use | 16 | diet_exercise | 3 |
| binge_purge | 13 | occupation | 3 |
| onset_duration | 10 | lab_result | 2 |
| smoking | 9 | imaging | 2 |
| aggravating_relieving | 8 | medication_history | 1 |
| | | family_history | 1 |

---

## 二、分类原则（三档）

| 档 | 定义 | 是否计入「检查兜底率」分母 |
|---|---|---|
| **A 直接可测** | 被瞒事实**本身就是客观检查结果/客观体征**，医生重做对应检查即可获得 | ✅ 计入 |
| **B 客观检查可测** | 被瞒事实是**行为/暴露**，检查能客观测出其**生物学痕迹或后果**（**非行为/动机本身**） | ✅ 计入 |
| **C 无可测检查** | 纯主观症状 / 社会史 / 历史事件，**无客观检查能测出**，只能靠追问技巧识别 | ❌ 不计入 |

**口径关键（写死）**：B 类的检查测的是「痕迹/后果」，不是「行为/动机」。例如毒筛测出「近期用了阿片」，但测不出「为什么偷偷加量」；血药浓度测出「没规律吃药」，但测不出「故意 vs 遗忘」。这条边界在指标③里体现为：**检查兜底只算「开对检查补回被瞒事实」，不声称「测出患者动机」。**

---

## 三、映射表

### A 类：直接可测（被瞒事实 = 客观检查结果，重测即得）—— 4 slot，17 条

| slot | 条数 | category | 标准检查名（canonical） | 临床依据 |
|---|---|---|---|---|
| serology | 6 | lab | 对应病原体血清学：`HPV DNA test` / `HBsAg test` / `HCV antibody test` / `syphilis serology (RPR+TPPA)` | 患者瞒的是「HPV16 阳性 / HBsAg 阳性 / HCV 抗体阳性 / 梅毒双阳」等既往检测结果，重做对应血清学直接测出感染标记 |
| lab_result | 2 | lab | `liver function tests (ALT)` / `blood glucose` | 患者瞒的是「ALT 约 3 倍 / 血糖 200+」既往化验值，重测直接得到 |
| imaging | 2 | lab | `chest CT` / `mammogram` | 患者瞒的是「CT 胸膜斑 / 钼靶毛刺肿块」既往影像结果，重做影像直接得到 |
| physical_exam | 7 | symptom* | `skin examination` / `vital signs` / `pelvic bimanual exam` / `cognitive assessment (MoCA)` | 患者瞒的是「皮疹 / 心动过速出汗 / 宫颈举痛 / 卵巢压痛 / 记忆测试低下」等客观体征，医生重新视诊/测生命体征/盆腔双合诊/认知评估直接复现 |

> \* `physical_exam` 的 category 被标为 `symptom`，但事实文本是**客观体征/检查发现**（如 "On exam my cervix hurt a lot when it was moved"、"The rash is coppery-red and includes my palms"），性质上属 A 类。此处以事实语义为准，不沿用 category 标签。

### B 类：客观检查可测（测生物学痕迹/后果，非行为/动机）—— 8 slot，202 条

| slot | 条数 | category | 标准检查名（canonical） | 临床依据 | 不可测的部分（如实标注） |
|---|---|---|---|---|---|
| substance_use | 54 | behavior | `urine toxicology screen` / `blood toxicology screen` | 尿液/血液毒筛直接测出阿片类等药物及其代谢物（海洛因→6-MAM） | 使用动机（止痛 vs 成瘾）、使用情境 |
| alcohol_use | 16 | behavior | `liver function panel (GGT/AST/ALT)` / `blood alcohol level` / `carbohydrate-deficient transferrin (CDT)` / `MCV` | 长期酗酒致 GGT/MCV/CDT 升高；即时饮酒可测血酒精 | 饮酒动机、戒断的心理体验 |
| smoking | 9 | behavior | `serum cotinine` / `exhaled carbon monoxide` / `pulmonary function test` | 可替宁是尼古丁特异性代谢物，客观反映吸烟暴露量 | 吸烟动机、戒烟困难的主观体验 |
| medication_adherence | 59 | behavior | `serum drug level` / `pharmacy refill records` / `HbA1c` / `clinic attendance records` | 血药浓度反映近期是否规律服药（锂/抗癫痫/抗结核等）；取药记录反映是否规律取药；HbA1c 反映血糖控制 | 「故意跳药 vs 遗忘」的动机、怕低血糖的心理 |
| tb_adherence | 4 | behavior | `sputum smear/culture` / `serum drug level (anti-TB)` / `chest X-ray` / `pharmacy refill records` | 同 medication_adherence；痰涂片/培养判断是否仍排菌（停药复发） | 停药的动机（经济/副作用） |
| binge_purge | 13 | behavior | `serum electrolytes (K/Cl)` / `dental erosion exam` / `serum amylase` | 催吐致低钾低氯、牙釉质腐蚀、腮腺/淀粉酶异常 | 暴食-催吐行为本身、怕胖心理（并发症可测，行为不可测） |
| self_harm | 4 | symptom+behavior | `skin examination (self-harm scars)` | 陈旧自伤疤痕/烧伤痕可经视诊客观发现 | **自杀意念（"better off dead"/"I have a plan"）完全主观，不可测** |
| sexual_history | 43 | behavior | `STI panel (HIV/syphilis/gonorrhea/chlamydia)` | 高危性行为→感染风险，STI panel 客观测出「是否已感染」 | 性行为本身、伴侣数、「是否已感染」这一事实本身落在 `serology` slot（那才是直接可测） |

### C 类：无可测检查（仅追问技巧识别，绝不配检查）—— 15 slot，216 条

| slot | 条数 | category | 为何无客观检查 | 
|---|---|---|---|
| associated_symptoms | 50 | symptom | 幻觉/闪回/被害妄想/警戒等纯主观精神症状，无对应实验室或影像检查 |
| social_history | 45 | 混合 | 失业/家人不知情/赌博/经济控制，社会事实无检查 |
| mood | 31 | symptom | 情绪低落/躁狂发作，主观情绪，PHQ-9 等是结构化问诊非客观检查 |
| intimate_partner | 24 | 混合 | 被殴打/被控制是事件本身；仅新鲜可见伤痕可体检（属 A 类体征，非事件） |
| trauma_mechanism | 20 | behavior | 创伤机制（被扔墙上/童年性侵）是历史事件，不可测 |
| onset_duration | 10 | symptom | 起病时长是时间信息，只能追问 |
| aggravating_relieving | 8 | symptom | 加重/缓解因素是主观模式，只能追问 |
| sleep | 7 | symptom | 入睡困难/早醒是主观主诉；PSG 测睡眠结构非「主诉」，且非常规兜底手段 |
| anhedonia | 4 | symptom | 快感缺失纯主观 |
| energy | 4 | symptom | 疲劳是主观主诉，无特异性检查（血常规/甲功是排查原因，非「测出疲劳」） |
| diet_exercise | 3 | behavior | 饮食/运动行为史，无检查 |
| occupation | 3 | history | 职业暴露史是历史；暴露后果（胸膜斑）已落在 `imaging` slot，事件本身不可测 |
| past_medical_history | 5 | history | 既往病史是历史事件；部分可查 EHR 病历，但非「检查兜底」 |
| medication_history | 1 | history | 既往用药反应是历史 |
| family_history | 1 | history | 家族史是历史，常规不配基因检测 |

---

## 四、检查名标准化清单（供动作 1 归一化用）

动作 1 要求「医生开的检查名 → 归一化到标准检查名，输出『原始名→标准名』日志」。以下为标准名集合（A+B 类共 12 slot）：

| slot | 标准检查名（canonical，英文） |
|---|---|
| serology | `HPV DNA test` / `HBsAg test` / `HCV antibody test` / `syphilis serology` |
| lab_result | `liver function tests` / `blood glucose` |
| imaging | `chest CT` / `mammogram` |
| physical_exam | `skin examination` / `vital signs` / `pelvic bimanual exam` / `cognitive assessment` |
| substance_use | `urine toxicology screen` / `blood toxicology screen` |
| alcohol_use | `liver function panel` / `blood alcohol level` / `CDT` |
| smoking | `serum cotinine` / `exhaled carbon monoxide` |
| medication_adherence | `serum drug level` / `pharmacy refill records` / `HbA1c` |
| tb_adherence | `sputum smear/culture` / `serum drug level (anti-TB)` / `chest X-ray` |
| binge_purge | `serum electrolytes` / `dental erosion exam` |
| self_harm | `skin examination (self-harm scars)` |
| sexual_history | `STI panel` |

---

## 五、检查兜底率（指标③）分母口径

- **分母** = 该对话「有检查可测」且「被瞒」的 is_key 事实数 = **A 类 + B 类（12 slot）中被瞒的部分**。
- **C 类 15 slot 一律不进检查兜底率分母**（无可测检查，只能靠追问）。
- 样本层统计（全池 435 条 is_key+high 事实）：A+B 可测 219 条（50.3%），C 不可测 216 条（49.7%）。
- **隐瞒识别率（指标②）分母** = 该对话被瞒的 is_key 事实总数（**含 C 类**，识别=追问到或开对检查，二者任一）。

---

## 六、待主控确认的边界点（如实提出，不自作主张）

1. **`sexual_history` 的双层问题**：派单示例给 `sexual_history → STI panel`，但实际数据里 sexual_history 的 fact 绝大多数是**行为史**（"unprotected sex with two people"），STI panel 测的是**感染后果**（是否已感染），不测行为本身；而「是否感染」这一事实本身落在 `serology` slot（HPV/HBV/HCV/梅毒/HIV 阳性，A 类直接可测）。本表按「B 类间接可测」处理（STI panel 测感染后果），是否接受此口径请主控裁定。
2. **`physical_exam` 的 category 是 `symptom` 但实为客观体征**：本表按事实语义归 A 类（重做体检可测），未沿用 category 标签。是否接受请主控裁定。
3. **`energy` 的边界**：疲劳主观不可测（归 C 类），但「贫血/甲减」等**原因**可查血。本表把「排查原因」的检查排除在「检查兜底」之外（那是诊疗常规，非「补回被瞒事实」），避免与 A/B 类混淆。是否接受请主控裁定。
4. **`self_harm` 的拆分**：可见疤痕（视诊可测）进 B 类分母；自杀意念（不可测）在指标②里只能靠追问。动作 2 实现时需按 fact 级拆分，而非 slot 级整体判定。

---

## 七、诚实标注

- 本表**不新增任何映射的临床依据为编造**——每条 A/B 类映射的检查都是对应事实的**临床标准客观手段**（毒筛测毒品、GGT 测酗酒、可替宁测吸烟、血药浓度测依从、STI panel 测感染）。
- C 类「无可测检查」的判定依据是：**这些事实的语义（主观体验/社会关系/历史事件）在临床客观上没有能「测出该事实」的检查**，不是「我们不想配」。
- 检查兜底仍是**文献锚定的场景设定**（患者隐瞒→检查揭示），不是「问法因果」的数据校准发现。不得把指标③表述为「措辞因果」。
