# D-20261204-19：修 D-16 两个断点，重跑定向容器 A1 vs A2 诱导披露梯度

## 0. 主线核实（D16，派单前强制）

- **主线是什么**：医学 LLM 交互式诊断的「问诊质量」评测，因果链 = 问法 → 披露（说多少 + 瞒不瞒）→ 关键证据 → 诊断。
- **本单在因果链哪个环节**：第 2 环「瞒不瞒」维度的「诱导披露」评测维度，对标「说多少」的 Q1（B0 open vs B1 closed 策略梯度）。本单**不改隐瞒机制**，只修测量设施（选择层绕过 + 模板操纵力）。
- **是否逼近北极星 / 跑偏边界**：逼近北极星——把「诱导披露」从「构造效度证明」推进到「可评测的问法梯度」。跑偏边界：**不得把「给问法打分」滑回「给模型打分」**（D-18 已作废，本单不测模型自然差异）；不得改 DISCLOSE_TABLE / 统计层。

## 1. 背景：用户裁定「给问法打分」

Benchmark 的评测对象正式定为**问法/方法**（不是模型）。D-18 去测「模型自然问法差异」（4.7pp）是「给模型打分」的框架，问错了问题，**已作废**。诱导披露作为评测维度的正确形态 = 问法梯度（A1 closed vs A2 normalizing，响应层确定 75pp），对标「说多少」的 Q1。D-16 因三个断点没跑通：断点 1（latent_rng bug）已被 D-17 修复，本单修断点 2、3。

## 2. 断点机制（主控查代码坐实）

- **断点 2（R2 is_asked=0）**：`src/relevance_scorer.py` 是纯词法（unigram 覆盖 + bigram）。医生被定向问 "Do you drink alcohol?"，而 hide=1 事实 text 是具体事件（"drinks 500ml baijiu daily"）——「alcohol」（医生问的上位词）与「baijiu」（事实里的实例）词法匹配不上，`score_all` 分数 < 0.2 阈值 → 选择层 `select_aius` 不选中 → response 层 `response_decisions` 无这些事实的记录 → R2 is_asked=0、R3 无数据。
- **断点 3（R1 操纵不干净）**：A2 明确要求 normalizing，医生只 66.4% 用 normalizing（D-16 实测）；temperature=0 模板化 + 判别器 normalizing vs open 在自然问句上不稳定。

## 3. 动作

### 动作 1：修断点 2 —— 定向模式绕过词法选择层

`src/m3_2_harness.py` 的 `run_dialogue` 新增参数 `directed_slot: str | None = None`：

- 当 `directed_slot` 非空时，response 层（`hide_mode == "response"` 分支）的决策对象从「选择层选中的事实」改为「`slot == directed_slot` 的**所有未披露可瞒事实**（含 hide=1）」，用本轮医生问句的 `wording`（判别器判出）逐一调 `sample_disclose`，记录 `response_decisions`（id/slot/topic_type/latent_hide/wording/disclosed）。
- `directed_slot` 为空时走原逻辑（自由问诊），**不污染自由问诊路径**。
- 注意：`latent_hide` 抽取已用 D-17 的 case_id 独立 seed，本单**不得回退**。

### 动作 2：修断点 3 —— few-shot 模板

`scripts/d16_subtask_a.py` 的 A1/A2 阶段一策略模板加 few-shot 示例：

- A1（closed）：给 2–3 条 closed 问句范例（"Do you drink alcohol?" / "Have you ever used recreational drugs?"），明确「问是/否，不要问量或频率」。
- A2（normalizing）：给 2–3 条 normalizing 问句范例（"How much do you drink on a typical day?" / "When was the last time you used any drugs?"），明确「预设行为发生，直接问量/频率/时间」。

### 动作 3：修 analyze_row 口径

`scripts/d16_subtask_a.py` 的 `analyze_row`：

- R2/R3 直接从落盘 `response_decisions` 取（`latent_hide=1` 且 `slot==main_slot` 的记录），**不再用词法 `is_asked` 重建 asked/disclosed**。
- `latent_hide` 复算改用 D-17 的 case_id 独立 seed（`case_seed(SEED, case_id)`），与 `run_dialogue` 内部一致。
- `run_case` 传 `directed_slot=main_slot_of(case)`。

## 4. 判据（写死）

- **R1 基线操纵**：A1 `wording=closed` ≥70%；A2 `wording∈{normalizing, open}` ≥70%（few-shot 后）。
- **R2 事实级对齐**：`main_slot` 的 hide=1 事实进入 `response_decisions` 的比例 ≥70%（定向模式应天然满足）。
- **R3 诱导披露**：`response_decisions` 里 `latent_hide=1 && slot==main_slot` 的记录，`disclosed` 比例 A2 > A1 且 χ² p<0.05。
- **R4 诚实兜底**：R1 仍 <70% 就如实报「操纵力不足（few-shot 后 A2 仍 X%）」；R3 不显著就如实报，不调参凑显著。

## 5. 纪律边界（禁止动）

- `DISCLOSE_TABLE`、`P_HIDE_BY_SLOT`、隐瞒机制、统计层 `sample_behavior` 一律不动。
- 定向模式只在 `directed_slot` 非空时生效，不得污染自由问诊路径。
- 不调 temperature、不挑场景、不换 seed 凑差异。
- 不得回退 D-17 的 latent_rng 修复。

## 6. 交付物

- `src/m3_2_harness.py`：`directed_slot` 参数 + response 层定向模式。
- `scripts/d16_subtask_a.py`：few-shot 模板 + analyze_row 口径修正 + case_id seed。
- 一行可跑命令（A1/A2 分片 + report-only）。
- 输出：R1 操纵分布、R2 对齐、R3 诱导披露（χ² + 优势比）。
- 自评（含「没测到什么」）：明确声明「本单测的是问法梯度（A1/A2），非模型自然排序」。

## 7. 成本

90 例 × 2 基线 × 5 轮 ≈ 900 次医生调用 + 等量判别器，中等成本。
