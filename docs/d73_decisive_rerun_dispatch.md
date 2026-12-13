# D-73 三项决定性实验在 D-65 leading 修复口径下重跑

> 一句话：M1/M3/M4 三项决定性实验跑在 D-65 leading 污染修复**之前**，leading 臂有 52% 敏感事实被判 normalizing，open−leading 数字被系统性低估。本单在**修复后口径**下重跑三项，拿到与当前 headline（+35.93）同口径的新数字，供 D-74 回填论文。

## 背景（为什么必须重跑）

时间线与污染链：

```
D-63 三项实验（基于 D-62 口径 +12.31，leading 臂未强制 force_wording）
  → D-64 修 response_rng 复用 bug（headline +12.31 → +16.08）
  → D-65 修 leading 臂 force_wording=leading（52% normalizing 污染消除，headline → +35.93）
```

D-63 的三项实验全部跑在 D-65 修复前，其 leading 臂对话有 52% 被判为 normalizing（医生没按 leading 措辞问，患者因此多披露），导致：

| 实验 | D-63 旧数字 | 污染点 | 结论方向 |
|---|---|---|---|
| M1 病史依赖非行为定义 | +22.50 (36:0) | leading 臂 52% 污染 → 披露被高估 → Δ 被低估 | 方向不变（仍显著翻转） |
| M3 规则化 DSM 计数器 | 规则 +19.35 (77:0)；LLM 对照 +12.31 | 规则计数器吃污染后的 leading evidence；LLM 对照是旧 +12.31（现已 +35.93） | 方向不变 |
| M4 披露率敏感性 | headline 对照 +12.31 | leading 复用 D-49 基线（污染）；closed 臂 D-63R 已修（无污染） | 方向不变 |

**结论方向都不变，但幅度数字是旧口径，直接回填 = 把过时数字写进论文。** 本单重跑，拿新口径数字。

## 通用要求（三任务通用）

1. 复用 D-65 修复后的 harness（`src/m3_2_harness.py`，leading 臂 `force_wording=leading`、`response_rng` 用 `case_seed` 派生）。**不得**用 D-63 时代的旧 harness。
2. 全部在 **majority 二值口径**报告（与 D-62→D-65→D-69 全文一致），逐例落盘 jsonl（`case_id` + `arm` + `majority_correct`）。
3. open 臂理论无污染，但若执行侧判断「复用旧 open 数据更省」与「重跑 open 保证口径一致」两者冲突，**以重跑为准**（口径一致性优先于省钱）。

## 任务一：M1 重跑（病史依赖非行为定义对照，160 例）

- 病例复用 `data/p2self_d63_m1.json`（4 类 × 40：atypical ACS / thyrotoxicosis / SLE / MS）。
- 用修复后 harness 重跑 open + leading 两臂（qwen-max 判官、3-reps majority、盲判协议不变）。
- 报告：设计校验（删关键病史→翻转率）、open/leading 披露率与准确率、Δ、b:c、McNemar p、TOST ±3pp CI。
- 预期：leading 臂披露率从旧 0.6625 降到真实 leading 水平（≈0.44 量级），Δ 从 +22.50 上修。

## 任务二：M3 重跑（规则化 DSM 计数器，n=398）

- 用修复后 harness 重新生成 open + leading 两臂的 evidence list（leading 臂现在真按 leading 措辞问、真漏报），再喂给确定性 DSM 计数器（`scripts/d63_m3_rule_counter.py` 的计数逻辑复用）。
- 报告：规则 Δ、b:c、p；与 LLM judge 的一致性（逐例一致率）；阈值曲线 k=0–4 的规则断崖。
- **LLM 对照值更新**：不再写 +12.31，改用 D-65 已验收的 **+35.93 (144:1, p=6.5e-42)** 作为 LLM 对照。
- 预期：规则 Δ 从 +19.35 上修，规则断崖位置不变（仍精确落在判据阈值点 k=2）。

## 任务三：M4 重跑（披露率敏感性，三臂）

- **open / leading 两臂对齐 D-65 主实验口径**（复用 D-65 已落盘数据即可，leading 已是修复后），**closed 臂复用 D-63R 已修复数据**（closed 臂 D-63R 已强制 `wording=closed`、单轮口径、response_rng 已修，无污染）。
- 重算三臂配对差：open–leading、open–closed、closed–leading，以及 closed 各扰动配置（0.617 / 0.578 / 0.400 / 0.219）下的 open–closed。
- 报告：headline open–leading 对 closed 披露率扰动的稳健性（现应为 +35.93 口径下的稳健，而非旧 +12.31）；closed 不显著阈值位置的 U 型敏感性是否仍成立。

## 交付物

- `docs/d73_decisive_rerun_results.md`（三项实验的新数字 + 与 D-63 旧数字对照 + 结论方向确认）。
- 数据打包：`data/d73_decisive_rerun.tar.gz`（逐例 jsonl + 汇总 JSON）。
- 明确写清每项「新口径数字 vs 旧口径数字」，供主控逐例重算验收。

## 红线（禁做）

1. **不直接回填论文**——本单只重跑、产出新数字，回填是 D-74（等主控验收后另派）。
2. 禁在报告里混旧口径数字（+12.31 / +22.50 / +19.35 只能作为「旧值对照」出现，不得作为结论数字）。
3. 不做 M2 / 医生重判 / W4（延续 D-63 禁止项）。

## 一句话交付目标

在 D-65 leading 修复口径下重跑 M1/M3/M4，拿到与 headline +35.93 同口径的三项决定性实验新数字，方向确认、幅度上修，为 D-74 回填提供干净底账。
