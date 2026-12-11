# D-64 —— 主实验重跑验证 + M4 敏感性修正 + closed 结论改写

> 派单时间：2026-12-11
> 类型：实验（执行侧）+ 写作（论文侧）
> 优先级：P0（决定论文主数字能否站住）
> 依赖：D-63R 的 harness 修复（`response_rng` 用 case_seed）已入库，可直接复用

---

## 0. 背景与认知更新（必读，这是本次派单的立论基础）

D-63R 验收挖出 `response_rng` 复用 bug，主控追代码后确认它是**全局 harness bug**，不是 closed 臂独有：

1. `sample_disclose(tt, w, lh, response_rng)`（`src/m3_2_harness.py:881/907`）被 **open/closed/leading/normalizing 所有臂**共用。
2. 主实验 `d49_main_conduction.py:408` 用 `hide_mode="response"`，**恰好走**有 bug 的代码路径。
3. 修复前 `response_rng = np.random.default_rng(seed + 0xBADC0DE)`（`m3_2_harness.py:722` 旧代码）让**所有病例共用同一串随机数**，第 k 个敏感事实在所有病例面对同一随机数 → 披露率系统性偏离理论 p0/p1。

**后果**：
- closed 臂「不显著」是 normalizing 污染 + RNG bug 双重假象（D-63R 已证实）。
- **open/leading 主效应 headline +12.31 是在同一 bug harness 上跑出来的，可能被污染，必须重跑验证。**

**因此本次重跑范围 = 主实验 + M4 敏感性，不是"只重跑 M4 的 closed 臂"。**

---

## 1. 任务一（执行侧，P0，最高优先）：主实验 open vs leading 重跑验证

**目的**：用修复后的 harness（`response_rng` 用 case_seed）重跑 D-49 主效应，看 headline 是否仍成立。

**做法**：
- 复用 `d49_main_conduction.py`，`hide_mode="response"` 不变，仅确保跑在修复后的 `src/m3_2_harness.py` 上。
- 重跑 G1（深度池 398 例）/ G2（器质对照）/ G3（广度池）三个池的 open vs leading。

**判据（硬）**：
- 报告 majority 二值口径：open acc、leading acc、Δ=(b−c)/N、b:c、McNemar p、cluster bootstrap CI。
- **与旧数字对比**：旧 headline G1=+12.31（52:3）、G2=+0.67（2:1）、G3=+13.50（144:9）。
- **若重跑后数字变化 → 以新数字为准，回主控重算**；方向（open>leading）和显著性预期不变，但幅度可能变化。

**禁止**：不得在旧数字上"微调"或"漂白"——必须原样报告重跑结果，哪怕 headline 变了。

---

## 2. 任务二（执行侧，P0）：M4 敏感性正确版本

**背景**：D-63 的 CONFIGS 三档（0.578/0.400/0.219）概念错误——它同时压 p0、抬 p1，把 closed 改造成了 leading，还污染了方向。作废。

**正确做法**：
- 保持 **p0=0.95 不动**（本想坦白者在 closed 中性问法下几乎都说）。
- 只把 **p1 从 0.05 单调降到 0**（`DISCLOSE_TABLE["shame"]["closed"]` 第二元）。
- 单轮边际披露率从 0.617 单调降到 **0.5985**（下界 = 0.63×0.95 + 0.37×0 = 0.5985，由"63% 本想坦白"结构决定，closed 语义下不可再降，再降就得压 p0 那已经是 leading）。

**硬判据**：
- 每组报**实测累积披露率**，确认真单调下降（0.777 → 递减），不再抖回 0.95。
- 报每组 open−closed 的 Δ 与 p 值。
- **预期结论**：披露越低 → open−closed 越显著（单调）。这正面化解审稿人"closed 披露率差 37pp 是参数设错"的质疑——真相是"累积 vs 单轮口径错配 + closed 语义下界 0.5985，降到 0.58 在 closed 语义下不可实现"。

**废弃**：D-63 三组 0.9975/0.9962/0.9466 作废，禁止再引用。

---

## 3. 任务三（执行侧，P1）：leading 臂污染诊断

**目的**：closed 臂有 normalizing 污染，leading 臂是否也有同类问题（leading 提问被判成 closed/normalizing，导致 leading 真实披露率名不副实）？

**做法**：重跑 leading 臂时，落盘判别器标签分布（openness/leadingness/normalizing），统计 leading 臂敏感事实的 `wording_type` 分布。

**判据**：若 leading 臂大部分敏感事实被判成 "leading"，则无污染；若大量被判成 closed/normalizing，则 leading 数字也名不副实，需一并修正（回主控重算）。

---

## 4. 任务四（论文侧，P0，可与执行侧并行）：closed 结论改写

**背景**：正确实现下 closed 显著（open−closed +6.03pp, p=8.4e-06, 27:3），旧「closed 不显著、与 open 等价」结论作废。

**改写口径**：
- 三臂梯度从「open ≈ closed > leading」改为「**open > closed > leading，三臂有序梯度**」。
- 用正确数字：closed 累积披露率 0.7770、准确率 0.9271、open−closed +6.03pp。
- 注意：**主效应 headline（open vs leading）数字要等任务一重跑结果**，不得在任务一完成前定稿 headline 数字。

---

## 5. 红线（全体）

1. **主数字可能变化**：任务一重跑后 headline 若变化，以新数字为准，回主控重算，执行侧不得隐瞒或"修正回旧值"。
2. **旧扰动结果作废**：D-63 三组 0.9975/0.9962/0.9466 是随机抖动，禁止再当敏感性证据。
3. **口径统一**：所有 Δ 与 McNemar 一律 majority 二值口径，禁止再混 p_correct 均值。
4. **closed 结论必须改**：不得保留「closed 不显著」的旧表述。

---

## 6. 交付

- `docs/d64_main_rerun_results.md`（任务一/二/三结果 + 逐例落盘 + 口径声明）
- `data/d64_main_rerun.tar.gz`（含逐例 jsonl，**必须**提交逐例落盘，供主控重算）
- `docs/d64_closed_conclusion_changelog.md`（任务四论文改写，或并入后续论文 v15 单）
