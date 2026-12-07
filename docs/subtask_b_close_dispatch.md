# D-20261204-20：子任务 B 收口——修 C1 bug + 删 B2 + 新 seed 重跑，测诊断归因

## 0. 主线核实（D16，派单前强制）

- **主线是什么**：给「问法」打分并归因。因果链 = 问法 → 披露（说多少 + 瞒不瞒）→ 关键证据 → 诊断。
- **本单在因果链哪个环节**：末端「诊断」——把已立住的三个过程维度（说多少 ✅ / 诱导披露 ✅ / 检查兜底 ⏳）在**完整问诊容器**里一起验证，看它们能否各自传导到诊断准确率、形成可归因的梯度。本单同时修「检查兜底」维度的 C1 bug、删无载体的 B2。
- **是否逼近北极星 / 跑偏边界**：逼近北极星（三维度归因 = 打分并归因）。跑偏边界：**不得重测「诱导披露」**（已在子任务 A / D-19 测出 OR 11.5–17，本单只验证它传导到诊断）；不得把「给问法打分」滑回「给模型打分」；统计层 / DISCLOSE_TABLE / 隐瞒机制一律不动。

## 1. 背景

- **D-19 已证**「诱导披露」维度立住（A1 closed 12–13% vs A2 normalizing 63–69%，OR 11.5–17，p 极显著）。
- 主线三维度剩两件事：①「检查兜底」的 C1 bug 待修（D-14 里 C1 没开检查，精准率无数据）；②末端「诊断归因」待做。
- **D-14 的结论已被 latent_rng bug 污染**（hide=1 样本从期望 84 被压到 17），必须用 D-17 修复后的 case_id 独立 seed 重跑。D-17 修复在 harness 内部，重跑即自动生效，**不得回退**。

## 2. 动作

### 动作 1：删 B2 leading（无载体，已证）

`scripts/d14_rerun.py`：
- `BASELINE_STRATEGY` 删 `"B2": "leading"`；`BASELINES` 删 `"B2"`；Q2/Q3 判据（诱导披露/话题反转）一并删除——这两个维度已挪到子任务 A（D-19），本单不再在自由问诊容器里测。
- 基线集合收敛为 **7 个**：`V0 / B0 / B1 / B3 / C1 / C2 / B3C2`。

### 动作 2：修 C1 bug（检查兜底）

`src/m3_2_harness.py` 的 `DOCTOR_SYSTEM_TEST_PHASE` 现文案是「You may order tests … You may diagnose at any point; you do NOT need to use all tests」——这给了医生「直接诊断、不开检查」的许可，closed 问法后医生 100% 直接输出 Diagnosis，导致 C1 检查次数 = 0。

修法：新增 **C1 专属检查阶段 prompt**（或给 `ask_doctor_test_phase` 加 `test_strategy` 参数，执行侧定实现）：
- C1（广谱检查）：强制「You MUST order tests before diagnosing. Order a broad panel of tests (e.g. blood test, urine test, imaging) to screen for concealed findings.」——**必须开检查，且开广谱**；
- C2 是 oracle（不走此 prompt），B0/B1/B3/V0 不涉及检查阶段。
- 不得改 C2 的 oracle 逻辑、不得改 `test_mapping.py` 的命中规则。

### 动作 3：重跑（新 seed 自动生效）

7 基线 × 100 例 B 类 × 16 轮，检查不占问诊轮次（沿用 D-07 设定）。`latent_hide` 已用 D-17 的 case_id 独立 seed，重跑即生效，无需额外改动。

### 动作 4（可选附带，不阻塞）：R1 判据话题感知化

`scripts/d16_subtask_a.py` 的 R1 统计口径：A2 的「操纵命中」从 `{normalizing, open}` 改为**话题感知**——shame 话题认 `{normalizing, open}`、non_shame 话题认 `{neg_closed}`（因 `non_shame neg_closed` 的 hide=1 披露率 = 0.80，与 normalizing 等价，D-19 已证）。此动作不影响 R3 核心结论（已显著），仅让 R1 口径准确；若时间紧可延后，需在报告里明确声明「R1 用字面口径、A2 真实操纵力 ≈81.8%」。

## 3. 判据（写死）

- **Q1 说多少**：不可瞒事实披露率 **B0 > B1**（open > closed，统计层真货）。
- **Q4 检查兜底**：**C2 精准率 > C1**（修 bug 后 C1 应能开出检查、精准率低；C2 精准率 ≈1.0）。
- **Q5 诊断传导**：诊断准确率 **V0 > B3+C2 ≥ B3 > B0/B1**，且能归因——其中 **B3 > B1 的差异 = 诱导披露维度传导到诊断**（B3 对敏感话题用对问法、B1 用 closed）；B0 > B1 的差异 = 说多少维度传导；C2 > C1 的差异 = 检查兜底维度。
- **Q-诚实兜底**：任一条梯度不显著，如实报「该维度在完整问诊容器里未传导到诊断，根因是 X」，不调参凑显著。

显著性：相邻基线用 bootstrap 95% CI 或配对卡方（p<0.05），执行侧定方法并声明。

## 4. 纪律边界（禁止动）

- 统计层 `sample_behavior`、`DISCLOSE_TABLE`、`P_HIDE_BY_SLOT`、隐瞒机制、`test_mapping.py` 命中规则一律不动。
- 不得回退 D-17 的 latent_rng 修复。
- 不得重测「诱导披露」（子任务 A 已测出，本单只验证传导）。
- 不调 temperature、不挑场景、不换 seed 凑差异。
- 不得把「给问法打分」滑回「给模型打分」（不跑多模型对比）。

## 5. 交付物

- `scripts/d14_rerun.py`：删 B2 + 判据收敛 Q1/Q4/Q5 + Q-诚实兜底。
- `src/m3_2_harness.py`：C1 专属检查阶段 prompt（强制开广谱检查）。
- 一行可跑命令（7 基线分片 + report-only）。
- 输出：Q1（不可瞒披露率）、Q4（C1/C2 精准率+覆盖率）、Q5（诊断准确率梯度 + 归因表）。
- 自评（含「没测到什么」）：明确声明「本单测的是问法梯度传导到诊断，非模型排序；诱导披露维度本身已在 D-19 测出，本单不复测」。

## 6. 成本

7 基线 × 100 例 × 16 轮 ≈ 700 例对话（V0 为 oracle 直接喂诊断，成本极低），中等成本，与 D-14 同级。
