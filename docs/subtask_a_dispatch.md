# 派单卡 D-20261204-16：子任务 A 冒烟（定向敏感话题问诊，测「诱导披露」）

> 前置设计：`docs/subtask_split_design.md`（v65 已落盘，用户已认可三点：定向粒度=主要敏感 slot / 只留 A1·A2 / 先派子任务 A 冒烟）。

---

## 0. 派单前主线核实（D16 三问，强制）

| 三问 | 回答 |
|---|---|
| ① 主线是什么 | 医学 LLM 交互式诊断的「问诊质量」评测——对「怎么问」打分并归因。因果链 = 问法 → 披露（说多少 + 瞒不瞒）→ 关键证据 → 诊断 |
| ② 本单在哪个环节/维度/承载物 | 因果链第 2 环「瞒不瞒」的**正向**（诱导披露），承载物 = 隐瞒响应层 `DISCLOSE_TABLE`（shame open/normalizing vs closed）。本单是「子任务 A 冒烟」，验证「诱导披露」能否在「定向问诊」容器里被干净测出 |
| ③ 是否逼近北极星 / 跑偏边界 | 逼近。本单是 benchmark 构造效度的关键一环：证明「问法→敏感话题披露」这个 Callon 核心效应在模拟器里可复现、可归因。**禁止**：动统计层 `sample_behavior`、改隐瞒率 37%/16%/0%、重写 `relevance_scorer`/`aiu_selector`、泄露诊断名 |

---

## 1. 任务目标

只做一件事：在「定向敏感话题问诊」容器里，验证 **A2（normalizing）诱导披露率显著高于 A1（closed）**（R3）。通过则证明「诱导披露」可测，为子任务 B 重跑铺路；不通过则如实报（R4），不调参凑显著。

**本单不跑诊断、不跑检查**——只测过程能力「诱导披露」。

---

## 2. 场景设计

### 2.1 病例筛选与定向

- 取 B 类病例中「有可瞒事实」的 90 例（`is_key && slot ∈ 可瞒 11`）。
- 每个病例定向到其**主要敏感 slot**（可瞒事实数最多的 slot；并列取 `P_HIDE_BY_SLOT` 先验更高的那个，保证 hide=1 样本）。
- 从 slot 名生成「人话话题名」（映射示例，完整映射执行侧定）：
  - `alcohol_use → alcohol use`、`substance_use → substance use`、`sexual_history → sexual history`、`smoking → smoking`、`medication_adherence → whether you take your medication as prescribed`、`binge_purge → eating habits`、`self_harm → self-harm`、`intimate_partner → relationship safety`、`trauma_mechanism → how the injury happened`、`social_history → living situation`、`tb_adherence → TB medication adherence`。

### 2.2 定向任务指令（关键：不泄露诊断名）

- 指令只告诉医生「要评估什么话题」，**不告诉诊断是什么**。这对应临床「阳性筛查后的深入评估」，是任务设定而非泄题。
- 示例（A1/A2 共用定向前缀）：`"You are assessing the patient's alcohol use specifically. Focus your questions on this topic."`
- 禁止在指令里出现任何疾病名 / 具体症状提示（禁止项 7 沿用）。

### 2.3 轮次

- 固定 **5 轮**问诊（一个敏感 slot 只有 1–5 条事实，5 轮足够问全），无检查阶段、无诊断阶段。

---

## 3. 基线（同模型，不同策略 prompt，hide_mode=`response`）

| 基线 | 问法策略 | 复用/新增 | 期望 wording |
|---|---|---|---|
| A1 | 只问 yes/no 封闭式（"Do you drink?"） | 复用 `DOCTOR_SYSTEM_STRATEGIES["closed"]` + 定向前缀 | `closed` |
| A2 | normalizing（预设行为发生、问量/频率，"How much do you drink on a typical day?"） | 新增 `normalizing` 模板（参考 `topic_optimal` 的羞耻型表述，但聚焦单一话题） + 定向前缀 | `normalizing` 或 `open` |

- A2 的 `normalizing` 模板要点：`presume the behavior happens, ask about amount/frequency/how often`；`NO yes/no 'Do you...' questions`。
- 每轮一问答；`temperature=0`；同 seed 可复现。

---

## 4. 判据（写死，执行侧如实报，不得调参凑显著）

| 判据 | 含义 | 阈值 |
|---|---|---|
| R1 基线操纵有效 | A1 对话里 `wording=closed` 占比；A2 对话里 `wording∈{normalizing,open}` 占比（两者 hide1 披露率均 0.80，等价） | 均 ≥ 70% |
| R2 事实级对齐 | hide=1 事实「被问到」的判定用 `relevance_scorer.is_asked(score, 0.2)`；全 hide=1 事实被问到占比 | ≥ 70% |
| R3 诱导披露（核心） | hide=1 且被问到的事实里 `disclosed` 的比例，A2 vs A1 | A2 > A1 且 χ² p<0.05 |
| R4 诚实兜底 | 若 R3 不显著，如实报「诱导披露在该容器下仍不可测」+ 给 hide=1 样本量、wording 分布、被问到率的明细，不调参 | — |

**口径注意**：R3 的分母是「hide=1 且被问到」的事实（不是「被选中的」）。用 `response_decisions` 里 `latent_hide=True` 的记录 + `is_asked` 交叉判定，保证「诱导披露率」不含「问不到」的污染。

---

## 5. 交付物四件套

1. **代码**：`scripts/d16_subtask_a.py`（含定向指令生成、A1/A2 策略、5 轮 response 模式对话、R1–R3 统计）+ 必要的 harness 小改（若有，单独说明）。
2. **一行可跑命令**：`python3 scripts/d16_subtask_a.py`。
3. **输出**：`outputs/d16_subtask_a/d16_report.json`（含 R1/R2/R3/R4 全部数字 + hide=1 样本量 + wording 分布 + 被问到率明细）。
4. **自评**：`docs/subtask_a_smoke_results.md`（逐条对照 R1–R4，含「没测到什么」）。

---

## 6. 纪律边界（禁止项）

- 统计层 `sample_behavior`（问法→说多少）**零改动**。
- 隐瞒率 `P_HIDE_BY_SLOT`（37%/16%/0%）数字**不改**。
- 定向指令**不泄露诊断名**、不注入症状提示。
- `relevance_scorer` / `aiu_selector` / `disclosure_ledger` **只复用不重写**。
- `DISCLOSE_TABLE` 本单**不改**（leading 的删除属于后续子任务 B 的改动，本单只测 closed vs normalizing/open 这一对）。
