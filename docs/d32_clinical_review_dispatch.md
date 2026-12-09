# D-32 临床真实性评审派单（E-7 落地：真人医生盲评）

> 主控 · 2026-12-09 · 执行侧写代码/问卷，主控协调真人医生，医生盲评后回传。

## 0. 一句话目标

用 **2–3 名真人临床医生盲评**，证明「患者模拟器（qwen-flash 渲染）生成的回答，在临床上真实可信」，正面回应审稿人 **W2（单家族闭环，最致命一条）**。

## 1. 背景与为什么做

- 审稿人 W2：患者/医生/判官全在 qwen 单家族内，「缺临床评审不是 limitation，是 validity threat」。
- E-7 三条路径核实结果：真人医生（主控协调）/ 跨家族 LLM（deepseek 402 欠费，不可行）/ qwen 自评（**禁止**，回到闭环）。
- 裁定：走「真人医生」路径。本单只做**患者回答的真实性评审**（不评诊断、不评医生问法），因为 W2 的攻击点是「患者是机器演的」。

## 2. 执行侧任务（写代码 + 生成问卷，不接触真人）

### T1 抽样本 + 抹标签
- 写 `scripts/d32_clinical_review_sample.py`。
- 从已落盘对话（`outputs/` 下任一含 `turns[].patient` 或等价字段的 jsonl）抽 **40 条患者回答**。
- **分层抽样**（保证覆盖，各层至少 2 条）：
  - 话题类型：shame（物质滥用/酒精/性史）/ non_shame（用药/结核依从）/ 不可瞒（客观症状）
  - 问法类型：open / closed / normalizing / leading（有则抽，无则跳过）
  - 隐瞒状态：本事实被隐瞒 / 未被隐瞒
- **抹掉一切机器标签**：不输出 model、baseline、问法、slot、gold 诊断等字段；只保留
  `sample_id` + `医生提问（医生问了什么）` + `患者回答（一句话）`。
- 输出 `data/d32_review_samples.csv`，列为：`sample_id, doctor_question, patient_answer`。
- 随机打乱顺序（固定 seed=42，可复现）。

### T2 生成医生问卷
- 写 `scripts/d32_clinical_review_form.py`，读 `d32_review_samples.csv`，生成：
  - `data/d32_review_form.csv`：医生填分用，列为
    `sample_id, doctor_question, patient_answer, rater_id, authenticity_1to5, plausible_yn, note(可选)`。
  - `data/d32_review_instructions.md`：给医生的评分标准说明（见 §3，**原文照抄，不得增删引导性措辞**）。
- 每个医生一份空白问卷（`rater_id` 预填 R1/R2/R3，或让医生自填）。

### T3 一致率统计
- 写 `scripts/d32_clinical_review_kappa.py`，读医生回传的问卷，输出：
  - 真实性均分（每位医生 + 合并）
  - 「像真人」比例（authenticity ≥ 4 的样本占比）
  - 「合理」比例（plausible_yn=1 占比）
  - 医生间一致性：authenticity 的 **Fleiss' κ / ICC**（≥2 名医生时用 Fleiss' κ；2 名时用 Cohen's κ）
- 输出 `docs/d32_clinical_review_results.md`（等医生评分回传后再生成）。

## 3. 评分标准说明（给医生看，中立措辞，禁止改动）

> 下面每条是「医生问了一句 + 患者答了一句」。请只根据这段对话，判断**患者的回答是否像真实门诊里的真人患者**。
>
> **真实性（1–5 分）**：真实门诊里，患者会这样回答吗？
> 5 = 非常像真人患者；4 = 比较像；3 = 一般/说不准；2 = 不太像；1 = 明显不像（机械、过度精确、答非所问、说出了患者不该知道的内容）。
>
> **合理性（是/否）**：这条回答本身有没有「机器感」或明显不合理的地方？（否=合理，是=不合理）
>
> 请独立打分，不要与其他评分者讨论。

## 4. 判据（写死，达标才算通过）

| 指标 | 达标线 |
|---|---|
| 医生间一致性（真实性） | Fleiss' κ ≥ 0.6（或 Cohen's κ ≥ 0.6，2 名医生时） |
| 「像真人」比例 | ≥ 80% 样本的 authenticity 中位数 ≥ 4 |
| 「合理」比例 | ≥ 80% 样本被评「合理」 |

## 5. 禁止项（违反即退回）

1. **禁止用任何 LLM（qwen/deepseek/gpt/claude…）代替真人医生打分**——这单的唯一价值就是「人类」。
2. **禁止泄露机器标签**：样本里不得出现 model/baseline/问法/slot/gold 诊断；问卷说明不得暗示「这些是 AI 生成的」。
3. **禁止引导医生**：评分标准只能照抄 §3，不得加「请宽容」「这是机器生成、重点看格式」之类。
4. **禁止伪造评分**：医生没评就不得编数据。

## 6. 交付物清单

- `scripts/d32_clinical_review_sample.py`
- `scripts/d32_clinical_review_form.py`
- `scripts/d32_clinical_review_kappa.py`
- `data/d32_review_samples.csv`（40 条盲评样本，抹标签）
- `data/d32_review_form.csv`（问卷模板）
- `data/d32_review_instructions.md`（评分标准说明）
- `docs/d32_clinical_review_results.md`（一致率结果，等医生评分后）

## 7. 依赖与顺序

- T1 → T2 →（主控把问卷发给医生）→ 医生评分回传 → T3。
- 本单不需要 LLM API（只读落盘 + 写 CSV），可立即开工。
- 医生资源由主控协调（**2–3 名，内科/全科为主，建议 1 名精神科或感染科背景**；每人评 40 条约 1–1.5 小时）。
