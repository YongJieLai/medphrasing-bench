# D-66 —— 论文残留错误返工（纯写作）+ TOST 等价界确认

> 派单时间：2026-12-11
> 类型：写作（论文侧，无新实验）
> 优先级：P0（修掉会被真审稿人当场抓的硬错误：p 值残留 + 摘要/正文自相矛盾 + 虚构叙事）
> 依赖：D-65 已完成，数字底账全部对齐（主控逐例重算）

---

## 0. 背景（D-65 验收结论）

D-65 leading 臂重跑后数字全部对齐，但主控逐例重算发现论文（v14）仍有 **3 类残留错误**，全部集中在「G2 有机对照」这个 null 侧。这三类都是真审稿人一眼就能抓的硬伤：

1. **p 值残留 4 处**：摘要/引言/§4.4/§4.7 仍写 G2 的 `p = 1.0`，但 D-65 重跑后 G2 open vs leading 是 **p = 0.625**（3:1）。
2. **摘要 TOST 表述自相矛盾**：摘要写「TOST-equivalent within ±3pp」，但 §4.4 已诚实写「marginally exceeds ±3pp (3.53 vs 3.0)」。
3. **L166「逐例审查」虚构叙事**：写「111 例无敏感史实」（实际 **43 例**）、「删 X-MCI-0052 后 n=149 得 +1.33(3:1)」（实际 **+0.67(2:1)**）。

p 值写错是数字硬伤；摘要与正文相反是前后不一致；逐例审查数字错是虚构叙事。三者叠加会直接毁掉审稿人对全文数字的信任，必须返工。

---

## 1. 任务一：修 4 处 `p = 1.0` → `p = 0.625`

| 位置 | 现状（错） | 应改为 |
|---|---|---|
| 摘要 L14 | `(p = 1.0, TOST-equivalent within ±3pp)` | `(p = 0.625, small and non-significant)` |
| 引言 L28 | `moves it by **+1.33 points** (p = 1.0)` | `(p = 0.625)` |
| §4.4 L164 | `no arm differs from open (all McNemar **p = 1.0**)` | `no arm differs significantly from open: open 0.9467 versus leading 0.9333 (McNemar **p = 0.625**, 3:1)` |
| §4.7 L200 | `(**+1.33, p = 1.0**)` | `(**+1.33, p = 0.625**)` |

**红线**：全文不得再出现任何 G2 的 `p = 1.0`。G2 open vs leading 的确定值只有 **+1.33pp / 3:1 / p = 0.625**。

---

## 2. 任务二：摘要 TOST 表述对齐 §4.4

摘要 L14 的 `TOST-equivalent within ±3pp` 是与正文相反的**已证伪表述**，改为与 §4.4 一致的诚实结论：

> `small and non-significant (p = 0.625), with the TOST 90% CI upper bound marginally exceeding the ±3pp margin`

**红线**：摘要的 TOST 结论必须与 §4.4 L166 完全一致，不得再出现「within ±3pp」或任何「等价成立」的措辞。

---

## 3. 任务三：删除 L166 虚构叙事，用诚实数字回应「150 例太少」

### 3.1 要删的（虚构 / 错误）

L166 的「case-by-case adjudication」叙事整段删除：

- `Of 111 non-sensitive-history cases, only one (X-MCI-0052, ...)` —— **111 例是错的，实际 43 例**。
- `Removing this non-behavior-defined case and re-reporting on the cleaned n = 149 gives Δ = +1.33 points (3:1)` —— **删后实际是 +0.67 (2:1)，不是 +1.33 (3:1)**。

### 3.2 要保留的（诚实，数字不动）

TOST 等价测试部分：90% CI [−0.86, +3.53]、+1.33pp、p = 0.625、marginally exceeds ±3pp。

### 3.3 回应「150 例太少」的正确方式

**不靠「逐例审查」叙事**（数字已证伪、且依赖有问题的池构成），而是靠 **TOST CI 的宽度**：CI [−0.86, +3.53] 宽度约 4.4pp、等价界 ≈2.3 SE，说明 150 例的检测力足以把效应量约束在 ±3pp 附近——若真实效应远超 ±3pp，150 例应当检出。因此 null 是「效应确实小」，不是「检测力不足」。

**建议改写**（论文侧可润色，但数字必须逐字如下）：

> The null side is read honestly: small and non-significant, not a detected equivalence. The objection that 150 cases were too few is answered by the width of the confidence interval, not by assertion. A TOST equivalence test on the majority-vote difference gives a 90% CI of [−0.86, +3.53]: the organic effect is small (+1.33pp, 3:1) and not significant (McNemar p = 0.625), but the upper bound marginally exceeds the ±3pp margin (3.53 vs. 3.0), so the organic side is best read as small and non-significant rather than strictly equivalent at ±3pp. The ±3pp margin is twelvefold smaller than the +35.93-point headline effect, yet ≈2.3 standard errors on the 150-case pool, so the CI is narrow enough that an effect materially larger than ±3pp would have been detected — the null is not a power artifact.

---

## 4. 任务四：同步清掉 §5.4 第 2 条、§5.5 的「删例 +1.33」错误

| 位置 | 现状（错） | 处理 |
|---|---|---|
| §5.4 第 2 条（L231） | `The cleaned organic control (n = 149, Δ = +1.33) ... removing one label-leftover case (X-MCI-0052)` | **整条删除**（删例叙事已废），后续条目重新编号（原 3–10 → 2–9） |
| §5.5（L243） | `+1.33 on the original 150 cases; +1.33 after removing one label-leftover case` | 删掉 `; +1.33 after removing one label-leftover case` 插入语，保留 `(+1.33 on the 150-case organic control)` |

---

## 5. TOST 等价界：维持 ±3pp，不放宽（红线）

主控已拍板：G2 效应是「**小而非显著**」——+1.33 与主效应 +35.93 相差 **27 倍**，CI 上界只是 marginally 超过 ±3pp（3.53 vs 3.0）。结论读作 **「small and non-significant」**，等价界维持 **±3pp**。

**禁止**：
- 不得把 ±3pp 改成 ±4pp 或任何更宽的界去强行凑等价。
- 不得把「marginally exceeds」改成「within」。
- 不得再出现 `p = 1.0`、`TOST-equivalent within ±3pp`、`all McNemar p = 1.0`、`n = 149, Δ = +1.33`、`+1.33 after removing one label-leftover case` 中的任何一条。

---

## 6. 明确不做（防范围蔓延）

- **G2 池构成核查**（器质对照混入约 11 例行为定义疾病、`category` 字段为空）**不在本单**，单列为 **D-67 待核查项**。本单写作**不预设** G2 池核查结果，只修确定要修的硬错误。
- **不动任何实验数字**：G1 +35.93 (144:1)、G2 +1.33 (3:1, p = 0.625)、G3 +39.00 (398:8) 均以 D-65 验收对齐值为准。本单是纯写作，不重跑任何实验。
- **不重排正文结构**：除 §5.4 删一条 limitation 导致编号顺延外，不改其他章节结构。

---

## 7. 交付

- 论文 v16 落地（任务一 ~ 四全部完成）。
- 修改 diff 需逐处对照本文档；主控将逐处复核 p 值、TOST 表述、删例表述是否清干净。
