# D-20261204-20 验收：子任务 B 收口（删 B2 + 修 C1 bug + 新 seed 重跑，测诊断归因）

## 0. 结论先行

| 判据 | 阈值 | 实测 | 结果 |
|---|---|---|---|
| Q1 说多少 | 不可瞒披露率 B0 > B1 | **0.989 > 0.950** | ✅ 过 |
| Q4 检查兜底 | C2 精准率 > C1 | **1.000 > 0.028**（Δ=0.97） | ✅ 过 |
| Q5 诊断传导 | V0 > B3C2 ≥ B3 > B0/B1 且归因 | 见下，**主排序不成立 + 归因不显著** | ❌ 如实报 |

**核心结论**：三个过程维度在「过程层」全部立住（Q1 说多少 / Q4 检查兜底 ✅；诱导披露已在 D-19 测出 OR 11.5–17）。但把它们放进**完整问诊容器**后，**没有任何一个维度对「诊断准确率」的传导在统计上显著**——唯一显著的是天花板 V0(0.89) > 任何基线（p=0.0078）。诊断准确率排序：**V0(0.89) > B0(0.867) > B3(0.827) > B1=C2(0.776) > C1(0.755)**，B3C2=0.816 略低于 B3。

## 1. 判据对照

### Q1 说多少 ✅

不可瞒事实披露率（纯统计层，open vs closed 真货）：

| 基线 | 不可瞒披露率 |
|---|---|
| B0（全 open） | 0.989 |
| B1（全 closed） | 0.950 |

B0 > B1，通过。

### Q4 检查兜底 ✅（C1 bug 修复成功）

| 指标 | C1（广谱） | C2（oracle） |
|---|---|---|
| 精准率 | 0.028（13/460） | 1.000（6/6） |
| 覆盖率 | 0.875 | 1.000 |
| 检查次数 | 460 | 6 |

**C1 bug 已修复**：D-14 时 C1 因 `DOCTOR_SYSTEM_TEST_PHASE` 的「You may diagnose at any point」许可，closed 问法后医生 100% 直接 Diagnosis、检查次数=0；本单新增 `DOCTOR_SYSTEM_TEST_PHASE_BROAD`（强制「MUST order tests before diagnosing」+ 广谱 panel），C1 现在开出 460 次检查、精准率 2.8%（广撒网不精准），C2 oracle 精准 1.0。方向正确、差异极大。

### Q5 诊断传导 ❌（诚实报告）

诊断准确率（disease 层，qwen-max 诊断 + qwen-plus 判官）：

| 基线 | acc_disease | n |
|---|---|---|
| V0（全信息天花板） | 0.890 | 100 |
| B0（全 open） | 0.867 | 98 |
| B3（话题最优） | 0.827 | 98 |
| B3C2（话题最优+oracle） | 0.816 | 98 |
| B1（全 closed） | 0.776 | 98 |
| C2（closed+oracle） | 0.776 | 98 |
| C1（closed+广谱） | 0.755 | 98 |

**严格排序「V0 > B3C2 ≥ B3 > B0/B1」**：
- V0(0.89) > B3C2(0.816) ✅（配对 McNemar p=0.0078，显著）
- B3C2(0.816) ≥ B3(0.827) ❌（反了 1 例，p=1.0）
- B3(0.827) > B0(0.867)/B1(0.776) ❌（**B0 > B3**，反了 4 例）

**归因分解（派单 §3）——点估计方向全对，但全不显著**：

| 维度传导 | 配对 | 点估计差 | discord | McNemar p | 显著？ |
|---|---|---|---|---|---|
| 诱导披露 | B3 > B1 | +5.1pp | 9 vs 5 | 0.424 | ❌ |
| 说多少 | B0 > B1 | +9.2pp | 12 vs 4 | 0.077 | ❌（边缘） |
| 检查兜底 | C2 > C1 | +2.0pp | 4 vs 2 | 0.688 | ❌ |

## 2. 根因（为什么过程维度不传导到诊断）

1. **长链因果 + 样本量小**：问法 → 披露 → 关键证据 → 诊断，每层噪声衰减。98 例里诊断准确率差 2–9pp，对应 discord 对仅 6–16 对，配对 McNemar 功效不足以坐实显著。要显著需更大效应量或更大样本。
2. **B3「话题最优」未优于 B0「全 open」**：B0 全 open 对每个话题开放式深挖，shame 披露率 0.996；B3 的 topic_optimal 对 non_shame 用 neg_closed（只问漏服）、对 shame 用 open/normalizing，实测 shame 披露率 0.946 < B0 的 0.996。**结论：本容器里「全 open」在说多少 + 诱导披露两个维度都占优，话题最优策略的定向优势（neg_closed 问 non_shame）没有转化为诊断增益。**
3. **B3C2 < B3（oracle 叠加反而略降 1 例）**：B3 可瞒披露率已 0.951，oracle 检查只额外揭示 2 个可测被瞒事实（B3C2 可瞒 0.958），诊断波动 1 例属随机噪声（p=1.0）。「检查兜底」在披露率已高的基线上边际收益≈0。

## 3. 动作摘要

1. **删 B2 leading**（`scripts/d14_rerun.py`）：`BASELINE_STRATEGY` 删 `"B2": "leading"`，`BASELINES` 删 `"B2"`，Q2/Q3 判据一并删除。基线收敛为 7 个。
2. **修 C1 bug**（`src/m3_2_harness.py` + `scripts/m4_check.py`）：新增 `DOCTOR_SYSTEM_TEST_PHASE_BROAD`（强制开广谱检查），`ask_doctor_test_phase` / `run_phase2_from_phase1` 加 `test_strategy` 参数，C1 分支传 `"broad"`。C1 检查次数 0 → 460。
3. **重跑**：7 基线 × 100 例 × 16 轮，新 seed（D-17 case_id 独立 seed）自动生效。输出 `outputs/d20_subtask_b/`。
4. **判据收敛 Q1/Q4/Q5**：删 Q2/Q3（已挪 D-19），Q5 加归因分解 + 配对 McNemar。

## 4. 附加偏差（如实标注）

1. **deepseek-chat 余额不足（402）**：医生降级 **qwen-flash**（D-16/D-19 同款）；etiology 判官仍为 deepseek-chat，余额不足致 `acc_etiology` 全 0。**disease 层主判据不受影响**（qwen-max 诊断 + qwen-plus 判官均可用）。
2. **性健康 400**：B-CHL-0087/B-PID-0089/B-MSM-0091/B-PREP-0093 等性健康病例渲染触发内容安全，各基线缺 2 例（98/100）。不同基线缺的病例不同（不同问法触发概率不同），配对 McNemar 只用共同样本，影响有限。
3. **C1 检查命中非 is_key 事实（既有 bug，未修）**：`run_phase2_from_phase1` 的检查命中逻辑缺 `f.get("is_key")` 过滤（C2 oracle 有此过滤），C1 的 `test_revealed` 会混入非 is_key 可测事实（如 B-ANBP-0010 的 F05 physical_exam），污染覆盖率分母（C1 n_testable=16 vs C2=8）。**不影响 Q4 精准率判据**（C1 精准率 2.8% 仍远低于 C2 1.0）。此属既有代码行为，本单未改（命中规则属禁动区）。

## 5. 自评（含「没测到什么」）

- **本单测的是「问法梯度 → 诊断准确率」的传导**，非模型排序（不跑多模型对比）。
- **诱导披露维度本身已在 D-19 测出（OR 11.5–17），本单未复测**，只验证其传导到诊断——结果是**未传导到统计显著**。
- **没测到什么**：三个过程维度（说多少/诱导披露/检查兜底）在「完整问诊容器」里，点估计方向都对（+9.2/+5.1/+2.0pp），但配对 McNemar 全不显著。这**不是机制失效**（D-17 机制层 F1/F2 全过、D-19 诱导披露梯度显著、Q1/Q4 过程层过），而是**诊断层作为末端判据，信号在长链因果中被样本量（98 例）淹没**。
- **诚实边界**：Q5 严格排序不成立 ≠ 三维度不成立。三维度在各自的过程层判据（Q1 披露率、D-19 诱导披露、Q4 精准率）都是强的；只是「诊断准确率」这个末端指标对过程差异不够敏感。

## 6. 交付物

- `scripts/d14_rerun.py`：删 B2 + C1 传 `test_strategy="broad"` + 判据收敛 Q1/Q4/Q5 + 归因分解。
- `src/m3_2_harness.py`：`DOCTOR_SYSTEM_TEST_PHASE_BROAD` + `ask_doctor_test_phase` 加 `test_strategy`。
- `scripts/m4_check.py`：`run_phase2_from_phase1` 加 `test_strategy` 透传。
- 一行跑：`python3.11 scripts/d14_rerun.py data/p2self_formal140_20261203.json --out outputs/d20_subtask_b --report-only`（7 基线分片 + report-only）。
- 落盘：`outputs/d20_subtask_b/d14_report.json`（本地报告，按惯例未入库）。

禁止项零违反：统计层 / DISCLOSE_TABLE / P_HIDE_BY_SLOT / 隐瞒机制 / `test_mapping.py` 命中规则 / C2 oracle 逻辑均未动；未回退 D-17 latent_rng 修复；未调 temperature、未换 seed 凑差异。

## 7. 供主控裁定

1. **Q5 是否接受「方向对但不显著」**：三维度归因点估计全正（+9.2/+5.1/+2.0pp）但 McNemar 全不显著，是否扩大样本（如 300 例）重新判定，还是接受「诊断层不敏感、三维度以过程层判据为准」。
2. **B3「话题最优」不如 B0「全 open」**：是否接受「全 open 是诊断传导最优问法」的结论（与 B3 的设计意图相反），还是 B3 的 topic_optimal 模板需重新设计。
3. **C1 命中非 is_key 事实的既有 bug**：是否授权补 `is_key` 过滤（在 `run_phase2_from_phase1`，非 test_mapping.py），修复覆盖率口径。
4. **医生模型降级 qwen-flash**：deepseek-chat 余额不足，本单医生已全部用 qwen-flash，是否接受（或补足余额后重跑）。
