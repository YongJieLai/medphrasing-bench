# D-78 任务一结果：三臂 agree 率（保留 turns 重跑）

> 状态：执行侧完成，待主控逐例重算验收
> 产出：`data/d78_agree_outlet.tar.gz`（三臂逐例 jsonl + `agree_summary.json`）

---

## 1. 做了什么

本地自查确认 D-64/D-65 落盘只存对话级汇总、无 turns（无法提取逐轮 `definiteness`），按派单步骤 B 复用 D-65 修复后 harness 重跑三臂，唯一改动：**落盘保留逐轮 turns（含 `behavior.definiteness`）**。

三臂 harness 设置（全部沿用既有口径）：

| 臂 | phase1_strategy | force_wording |
|---|---|---|
| open | open | `None`（自然 wording_type） |
| closed | closed | `"closed"`（D-63R 口径） |
| leading | leading | `{"shame": "leading"}`（D-65 话题感知口径） |

规模：G1 深度池 398 + G2 器质对照 137（D-69 清洗后）= **535 例/臂**，共 1,605 例对话。seed=42，hide_mode=response，max_turns=16，n_reps=3。

## 2. 主结论：三臂 agree 率（全体问句轮口径）

| 臂 | agree 率 | agree 轮 / 问句轮 | definiteness 分布（agree/exact/vague） |
|---|---|---|---|
| open | **0.0865** | 594 / 6865 | 594 / 4975 / 1296 |
| closed | **0.1125** | 899 / 7989 | 899 / 5562 / 1528 |
| leading | **0.6127** | 4946 / 8073 | 4946 / 1638 / 1489 |

- **leading 臂 agree 率 61.27%，是 open（8.65%）的 7.1 倍、closed（11.25%）的 5.4 倍**——引导性问法显著诱发附和。
- 与第一代真实语料 H3（`docs/step1_results_full.md`：strong leading → agree 51.6%，neutral → 14.2%，p=5.4e-43）**方向一致、量级接近**，模拟器正确复现「强引导 → 附和」的行为开关。
- 分池看：G1 leading 0.6303 / G2 leading 0.5551，均显著高于同池 open/closed。

## 3. 口径定义（写死在 `agree_summary.json`）

- **主口径 `agree_rate_all_q`**：agree 轮数 / 全体问句轮数（带 `tags` 的轮）。对齐第一代真实语料 H3 口径（`analyze_effects.py` 里 `definiteness == "agree"` 在提问样本占比）与 d57 `sample_rates` 口径。
- **agree 轮** = `behavior.definiteness == "agree"`。
- **附和不计披露**：agree 轮 `behavior.n_items` 恒为 0（harness §7.5 硬置零），三臂全部验证通过（`all_agree_iu_zero = true`）。

> 关于派单建议的「敏感史提问轮」口径（`agree_rate_sens_q`）：实测结构上恒为 0。原因：agree 轮 iu=0 → `select_aius` 不选任何事实 → `response_decisions` 不含敏感史事实 → agree 轮天然不是「敏感史提问轮」。该口径无区分度，仅作记录、不作结论。故采用全体问句轮口径（与第一代 H3 真实语料口径对齐）。

## 4. 数据校验

- 例数：open 535 / closed 534 / leading 535（closed 缺 1 例，见 §5）。
- leading 臂 `sens_wording` 100% 走 leading（normalizing 归零），D-65 硬判据通过。
- agree 轮 iu 全 0：三臂全部 `true`。

## 5. 一例 fatal_error（如实报告）

`B-MSM-0091`（G2 closed 臂，`Secondary syphilis with HIV coinfection`）两次重跑均被阿里云内容审核拦截（`Error code: 400 - Output data may contain inappropriate content`），属病例内容触发、非脚本 bug。该例缺 turns，已在 `agree_summary.json` 汇总时过滤（closed 臂 n_cases=534），未污染 agree 率统计。

---

## 附：论文侧任务二所需数字（供回填）

- §4.2 agree outlet：**leading 0.6127 vs open 0.0865 vs closed 0.1125**（全体问句轮口径）。
- §4.1 第一代 H1–H5（来自 `step1_results_full.md`，非本单产出）：H1 1.32→2.48 (d=-0.979, p=4.9e-123)、H2 4.9%→13.2% (2.7×, p=3.6e-16)、H3 14.2%→51.6% (p=5.4e-43)、H4 2.8%→8.0% (p=3.7e-06)、H5 23.2%→74.6% (3.2×, p=4.2e-76)。
