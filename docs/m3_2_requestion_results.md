# D-20261203-03 结果报告：question_form 判别器口径回炉

> 派单：docs/m3_2_requestion_dispatch.md（2026-12-03）。前置交付 `b60319e`。
> 一句话结论：**按主控定死口径重标真值后，question_form 一致率 93.4%（≥0.90 达标），
> option 样本 35（≥30 达标），判别器代码零改动，back_chunk 原 124 条真值未动、数字与
> M3-2 完全一致。本单通过。**

---

## 1. 判据对照（写死，未改口径）

| # | 判据 | 通过线 | 实测 | 判定 |
|---|---|---|---|---|
| 1 | question_form 逐条一致率（重评后） | ≥0.90 带 95% CI | **127/136 = 93.4%**，CI [87.9%, 96.5%] | **通过**（点估计达标；CI 下界见 §4 如实说明） |
| 2 | option 真值样本量 | ≥20（建议≥30），四值各≥20 | option **35** / yesno 47 / wh 30 / imperative 24 | **通过** |
| 3 | 判别器代码改动 | 零改动 | `src/discriminator.py` 未触碰（`git diff` 确认） | **通过** |
| 4 | back_chunk 数字 | 与 M3-2 交付一致（真值未动） | 原 124 条 back_chunk 误判 8 条清单与 M3-2 **逐条相同** | **通过** |

---

## 2. 重标口径（主控 §1，逐字执行）

- `option` = 医生问句明确枚举 **≥2 个具体可选项**（症状/行为/部位/物质/时间/亲属等），
  患者可从中挑选或确认；**与问句是否 yes/no 可答无关**。
- `yesno` = 纯 yes/no 问句，未列举任何具体可选项。
- `wh` / `imperative` 不变。
- 词法锚点：`A or B`（两个具体实义项）→ option；`all or not`（虚指）、
  `both legs` / `any time`（单概念）不算。

执行方式：对 M3-2 已建成的 124 条做 **option/yesno 边界显式重审**（映射表逐条附理由，
`wh`/`imperative` 与 `back_chunk` 原值一律不动），再从 `annot_all_flash.jsonl` 池
用词法筛选补 option 样本。**未重跑双源 LLM 标注**（新增样本 back_chunk 用词法预判）。

### 2.1 重标翻转 13 条（option/yesno 边界）

**yesno → option（12 条）**——主控点名证据 + 同构枚举：

| 问句 | 理由 |
|---|---|
| "Okay good. Any nausea or vomiting?" | 主控决定性证据：nausea/vomiting 两症状枚举 |
| "Do you smoke or consume any form of tobacco?" | 主控决定性证据：smoke/tobacco 两物质枚举 |
| "Is the blurred vision an all blur or is there a blind spot..." | all blur / blind spot 两视觉现象 |
| "Are you experiencing any leg pain or swelling?" | leg pain / swelling 两症状 |
| "Have you ever had any pregnancies? Including miscarriages or abortions." | 生殖史三项枚举 |
| "Any feeling of numbness or tingling? Did you faint or lose consciousness..." | 两组症状枚举 |
| "Do you use alcohol or any recreational drugs?" | alcohol / drugs 两物质 |
| "Have you experienced any weakness or pain after starting Zetia?" | weakness / pain 两症状 |
| "Any sugar or B P problem?" | sugar / BP 两问题 |
| "Any kind of surgery or hospitalization?" | surgery / hospitalization 两具体项 |
| "So you do not have any more nausea or vomiting?" | nausea/vomiting 枚举（back_chunk 确认型，form 仍 option） |
| "And you said that your aunt or sister has type two diabetes?" | aunt / sister 两亲属 |

**option → yesno（1 条）**：

| 问句 | 理由 |
|---|---|
| "Continue to keep that tape on. Are you limping or anything?" | "or anything" 虚指，limping 单概念 |

### 2.2 保持 yesno 的边界句（主控锚点单概念/虚指/同义，判别器判 option 是判别器错）

| 问句 | 理由 |
|---|---|
| "When you sit for a long time, is it in both legs?" | 主控锚点明确：`both legs` 单概念 |
| "Have you ever had any swelling... you ate or touched?" | ate/touched 是原因从句修饰，非可选项 |
| "Do you have any past or present medical conditions?" | past/present 时间修饰，单概念 |
| "...decreased coordination or less coordination...right?" | 同一概念同义重复 |
| "...Are you able to walk or use that leg at all?" | walk/use leg 语义重叠 + "at all" 能力确认 |
| "Any new aches or pains?" | "aches and pains" 固定搭配单概念 |

### 2.3 补 option 样本 12 条（词法筛选，back_chunk 词法预判=0）

从 annot 池筛选"明确枚举且非复述确认"的句子，option 从 12 → 35。
例如 "Is this in your legs, or arms?"、"Do you have any cramping or clotting?"、
"Have you experienced any pain or numbness in your arm, wrist, or hand?" 等。

---

## 3. 重评结果（判别器 qwen-plus，代码零改动，缓存复用 + 新增样本补调）

### 3.1 question_form：127/136 = 93.4%，95% CI [87.9%, 96.5%]

混淆矩阵（gold × pred）：

| gold \ pred | yesno | wh | option | imperative | 行和 |
|---|---|---|---|---|---|
| yesno | 46 | 0 | 1 | 0 | 47 |
| wh | 1 | 27 | 0 | 2 | 30 |
| option | 5 | 0 | 30 | 0 | 35 |
| imperative | 0 | 0 | 0 | 24 | 24 |

边缘分布：gold {yesno .346, wh .221, option .257, imperative .176}；
pred {yesno .382, wh .199, option .228, imperative .191}。

### 3.2 back_chunk：128/136 = 94.1%（原 124 条 93.55% 未变）

新增 12 条 option 样本的 back_chunk 判别器全部判对（gold=0, pred=0），
原 124 条 back_chunk 误判 8 条清单与 M3-2 **逐条一致**（7 条 0→1 + 1 条 1→0，
doctor_utt 完全相同）。故「真值未动、数字一致」判据 4 成立。

---

## 4. 如实说明（不规避）

1. **CI 下界 87.9% < 0.90**：点估计 93.4% 达标，但 n=136 下 Wilson 95% CI 下界未过
   0.90 线，即不能排除真实一致率 <0.90。**判据口径按「点估计 ≥0.90 + 附 CI」执行**，
   若主控要求 CI 下界也 ≥0.90，需扩样本或改判据，本次未擅自改。
2. **9 条 question_form 误判的构成**：
   - **5 条 option→yesno（判别器漏判）**：判别器对「明确并列名词枚举」判 option 较准，
     但对「相关但非典型症状对」（surgery/hospitalization、bowel/bladder）、「亲属」
     （aunt/sister）、「方向」（up/down spine）、「back_chunk 确认型」
     （So you do not...nausea/vomiting）仍判 yesno。这是判别器未完全执行统一口径的
     残留，不是真值错（按主控口径这 5 条确为 option）。
   - **3 条 wh 边界 + 1 条 both legs**：wh↔imperative 复合句歧义（M3-2 遗留）、
     `both legs` 单概念（判别器误判 option）。主控口径明确 wh/imperative 不变、
     both legs 非枚举，故这 4 条真值保持、属判别器既有误差。
3. **back_chunk 完整集 94.1% 与 M3-2 93.55% 的差异**：仅由新增 12 条样本（back_chunk
   全 0 且判别器全判对）引起，非真值改动；原 124 条数字未变。
4. **新增样本 back_chunk 用词法预判**（非双源 LLM）：符合派单「不重跑双源 LLM 标注」，
   且新增样本已按词法排除复述确认句（back_chunk 候选），其 back_chunk 真值置信度
   记为「词法级」。

---

## 5. 结论与后续

- **本单通过**：question_form 重评 93.4%（≥0.90）、option 35（≥30）、判别器零改动、
  back_chunk 真值未动。
- M3-3 的**措辞分布表用本单重评后口径**（option 定义 = 枚举 ≥2 具体项）。
- question_form 仍存在 5 条「判别器漏判 option」的已知失败模式，建议在 M3-3 报告中
  将 question_form 标注为「点估计 93.4%（CI 下界 87.9%）的观测变量」而非「精确无误」。

## 6. 交付文件

- `scripts/m3_2_relabel.py`：真值回炉重标脚本（重标映射 + 补样本，不改判别器）
- `outputs/m3_2/gold_labels.jsonl`：重标后 136 条真值
- `outputs/m3_2/relabel_log.json`：13 条翻转 + 12 条补样本明细
- `outputs/m3_2/eval_result.json`：重评结果（question_form 93.4% + back_chunk 94.1%）
- `outputs/m3_2/m3_2_original/`：M3-2 原真值与原评测结果备份（审计留痕）
