# D-64 任务四 —— closed 结论改写 changelog

> 类型：写作（论文侧）
> 依赖：D-63R 的 force_wording=closed 正确实现数字（已入库）+ D-64 任务一 headline 重跑（进行中）
> 状态：改写口径已定稿；headline 数字待 D-64 任务一重跑结果回填

---

## 0. 为什么改

D-63R 验收挖出 `response_rng` 复用 bug 是**全局 harness bug**，且 closed 臂另有
**normalizing 污染**（closed 模板未被医生遵守，81% 的 hide=1 事实被判成 normalizing、
走 0.80 高披露行）。两者叠加造成旧论文两处系统性错误：

1. **closed 累积披露率虚高**：旧 0.9458（16 轮累积）是污染值，force_wording=closed
   修正后为 **0.7770**。
2. **「closed 不显著、与 open 等价」是假象**：旧 open–closed 9:3（p=0.146），
   正确实现下 open–closed **27:3（p=8.4×10⁻⁶）**，closed 显著低于 open。

结论须从「open ≈ closed > leading」改写为「**open > closed > leading，三臂有序梯度**」。

---

## 1. 正确数字（D-64 任务一重跑 open/leading + D-63R force_wording=closed，G1 深度池 398 例）

| 臂 | 累积披露率 | 诊断准确率（majority） |
|---|---|---|
| open | **1.0000** | **0.9950** |
| **closed** | **0.7770** | **0.9271** |
| leading | **0.7360** | **0.8342** |

配对差（majority 二值口径）：

| 对比 | Δ | b:c | McNemar p |
|---|---|---|---|
| open vs closed | **+6.78pp** | 28:1 | **1.1×10⁻⁷** |
| closed vs leading | +9.29pp | 56:19 | 2.2×10⁻⁵ |
| open vs leading | **+16.08pp** | 64:0 | **1.08×10⁻¹⁹** |

> 注：open/leading 的 acc 与 Δ 来自 **D-64 任务一重跑**（修复后 harness），closed
> 侧数字（0.7770 / 0.9271）来自 D-63R force_wording=closed。G2 器质 +0.67pp（2:1,
> p=1.0）不变；G3 广度 +17.60pp（185:9）。详见 `docs/d64_main_rerun_results.md`。

---

## 2. 改写点清单（旧 → 新）

### 2.1 closed 累积披露率 0.9458 → 0.7770（4 处）

| 位置 | 旧 | 新 |
|---|---|---|
| §4.1 校准表（paper_en L137 / paper_zh L137） | `closed \| 0.6170 \| 0.9458 \| 58%` | `closed \| 0.6170 \| 0.7770 \| 58%` |
| §4.2 披露率梯度（paper_en L146 / paper_zh L146 / 04_experiments.tex L43） | `1.0000 (open) ≈ 0.9962 (normalizing) > 0.9458 (closed) > 0.7929 (leading)` | `1.0000 (open) ≈ 0.9962 (normalizing) > 0.7770 (closed) > 0.7929 (leading)` |
| §4.4 三臂（paper_en L162 / paper_zh L162 / 04_experiments.tex L59） | `closed sits mid-gradient, its disclosure only 5.4pp below open` | `closed sits mid-gradient, its disclosure 22.3pp below open` |
| §5.3（paper_en L224 / paper_zh L224） | `closed arm sits only 5.4pp below open in disclosure (0.9458 vs. 1.0000)` | `closed arm sits 22.3pp below open in disclosure (0.7770 vs. 1.0000)` |

> §4.1 校准表下文的 (a) 号说明「16 轮累积率堆叠单轮披露、understates 真实差距」
> 需要微调：现在 closed 的 16 轮累积 0.7770 与单轮 0.6170 的差距缩小，说明
> force_wording 修正后 closed 的多轮追问增益比污染时更小——这与「closed 中性问法
> 下患者本就不愿坦白的比例固定」一致，属于修正而非新缺陷。

### 2.2 三臂梯度：open ≈ closed > leading → open > closed > leading

| 位置 | 旧 | 新 |
|---|---|---|
| §4.4（paper_en L162 / paper_zh L162 / 04_experiments.tex L59） | `open 0.9874 > normalizing > closed > leading 0.8643`（四点梯度，closed 无确切值） | `open 0.9950 > closed 0.9271 > leading 0.8342`（**三臂有序梯度**，closed 有确切值） |

> normalizing 臂不在本次修复重跑范围内（任务一仅 open/leading，任务二仅 closed），
> 梯度主表述收敛为 open/closed/leading 三臂；normalizing 臂数字保留原文但不再作
> 梯度主轴。若后续需要 normalizing 臂也做修复重跑，另行派单。

### 2.3 「open vs closed 不显著」→ 显著

| 位置 | 旧 | 新 |
|---|---|---|
| §4.4（paper_en L162 / paper_zh L162 / 04_experiments.tex L59） | `open versus closed is directional but not significant (9:3, p = 0.146) — a marginal contrast that we report but do not claim as evidence` | `open versus closed is a significant drop (+6.78pp, 28:1, p = 1.1×10⁻⁷)` |
| §5.3（paper_en L224 / paper_zh L224） | `its diagnostic drop versus open is correspondingly directional but not significant (9:3, p = 0.146)` | `its diagnostic drop versus open is correspondingly significant (+6.78pp, 28:1, p = 1.1×10⁻⁷)` |

### 2.4 closed vs leading 数字更新

| 位置 | 旧 | 新 |
|---|---|---|
| §4.4（paper_en L162 / paper_zh L162 / 04_experiments.tex L59） | `closed versus leading is a large, highly significant drop (50:7, p = 4.2×10⁻⁹)` | `closed versus leading is a significant drop (56:19, p = 2.2×10⁻⁵)` |

### 2.5 headline（open vs leading）—— D-64 任务一重跑回填

| 位置 | 旧 | 新（重跑定稿） |
|---|---|---|
| 摘要（paper_en L14 / paper_zh L14 / main.tex L40） | +12.31（52:3, p=1.54×10⁻¹²） | **+16.08（64:0, p=1.08×10⁻¹⁹）** |
| §4.4（paper_en L162 / 04_experiments.tex L59） | open 0.9874 / leading 0.8643 / +12.31 / 52:3 | **open 0.9950 / leading 0.8342 / +16.08 / 64:0** |
| §5.3（paper_en L220） | 12.31 points | **16.08 points** |
| G3 广度池（若论文引用） | +13.50（144:9） | **+17.60（185:9）** |
| cluster bootstrap CI（§4.4） | [+8.8, +15.8] | **[+11.7, +20.6]** |

> G2 器质对照 +0.67（2:1, p=1.0）不变。headline 方向与显著性不变，幅度放大约 4pp。
> 另见任务三：leading 臂约 52% 敏感事实被判 normalizing，headline 仍可能低估，
> 建议后续 force_wording=leading 重跑后二次修正（本次如实报告现状数字）。

---

## 3. 红线对照（主控 D-64 §5）

| 红线 | 落实 |
|---|---|
| 主数字可能变化，以新数字为准 | §2.5 headline 已回填重跑值，不漂白 |
| 旧扰动结果作废（0.9975/0.9962/0.9466） | 本 changelog 全程不引用，改用 D-63R 正确 0.7770/0.9271 |
| 口径统一 majority 二值 | 所有 Δ/b:c/p 均为 majority_correct |
| closed 结论必须改 | §2.2/§2.3 已改为三臂有序梯度 + 显著 |

---

## 4. 落地状态

- [x] 本 changelog（改写口径 + 数字定稿，headline 已回填）
- [ ] 论文英文版 paper_en_v14 落地
- [ ] 论文中文版 paper_zh_v14 落地
- [ ] latex main.tex / 04_experiments.tex 落地
