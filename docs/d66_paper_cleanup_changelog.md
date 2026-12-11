# D-66 论文残留错误返工 —— 论文 v16 落地 changelog

> 落地时间：2026-12-11
> 类型：纯写作（论文侧，无新实验）
> 对应派单：`docs/d66_paper_cleanup_dispatch.md`（commit d3ac7bc）
> 状态：已落地（latex + paper_en/zh v14 markdown 统一改；文件命名沿用 v14，版本计数到 v16）

---

## 锁死数字（D-65 验收对齐值，本单未改）

| 量 | 确定值 |
|---|---|
| G1 主效应（行为定义池） | **+35.93**（144:1, p = 6.5×10⁻⁴²） |
| G2 器质对照（open vs leading） | **+1.33**（3:1, **p = 0.625**），TOST 90% CI [−0.86, +3.53]，上界 3.53 边际超 ±3pp |
| G3 广度池 | **+39.00**（398:8, p = 2.1×10⁻¹⁰⁶） |
| 行为定义亚组 | substance +31.0 / eating +54.5 / behavioral +48.5 |
| TOST 等价界 | 维持 **±3pp**（不放宽，红线） |

---

## 任务一：修 4 处 `p = 1.0` → `p = 0.625`

| 位置 | 修改 |
|---|---|
| 摘要 | `(p = 1.0, TOST-equivalent within ±3pp)` → `(p = 0.625, small and non-significant)` |
| 引言 | `+1.33 points (p = 1.0)` → `+1.33 points (p = 0.625)` |
| §4.4 | `no arm differs from open (all McNemar p = 1.0)` → `no arm differs significantly from open: … (McNemar p = 0.625, 3:1)` |
| §4.7 | `(+1.33, p = 1.0)` → `(+1.33, p = 0.625)` |

英文 + 中文 + latex 三处同步。全文已无任何 G2 的 `p = 1.0`。

## 任务二：摘要 TOST 表述对齐 §4.4

摘要原 `TOST-equivalent within ±3pp`（已证伪表述）改为与 §4.4 一致的诚实结论：

> `p = 0.625, small and non-significant, with the TOST 90% CI upper bound marginally exceeding the ±3pp margin`

latex 摘要同步补上 TOST 上界边际超出表述（原 latex 摘要只有 "small and non-significant"、缺 TOST 表述）。

## 任务三：删除 L166 虚构叙事，改用 CI 宽度论证

删除：
- `Of 111 non-sensitive-history cases, only one (X-MCI-0052, …)`（111 例是错的，实际 43 例）
- `Removing this … on the cleaned n = 149 gives Δ = +1.33 (3:1)`（删后实际 +0.67 2:1，非 +1.33 3:1）

替换为诚实版本（TOST 数字不动，改用 CI 宽度回应"150 例太少"）：

> **The null side is read honestly: small and non-significant, not a detected equivalence.** The objection that 150 cases were too few is answered by the width of the confidence interval, not by assertion. … The ±3pp margin is twelvefold smaller than the +35.93-point headline effect, yet ≈2.3 standard errors on the 150-case pool, so the CI is narrow enough that an effect materially larger than ±3pp would have been detected — the null is not a power artifact.

## 任务四：清理 §5.4 第 2 条 + §5.5 删例错误

- §5.4 第 2 条（`The organic-control re-report`，n = 149 / X-MCI-0052）**整条删除**，后续条目重新编号（markdown 3–10 → 2–9；latex enumerate 自动顺延 3–10 → 2–9）。
- §5.5 删除插入语 `; +1.33 after removing one label-leftover case`，保留 `+1.33 on the 150-case organic control`。

## 额外修正（D-65 残留，非派单四任务但属数字对齐硬错误）

**G3 广度池 markdown 主数字 +48.50 → +39.00。** 英文/中文 markdown §4.6 写 `+48.50 points (McNemar 398:8, p = 2.1×10⁻¹⁰⁶)`，其中 +48.50 是 behavioral 亚组数字被误填到广度池主数字（与 398:8 自相矛盾），latex 与 D-65 验收值均为 +39.00。已修正 markdown 对齐 +39.00。

## 同步软化 G2 侧"等价成立"措辞（红线）

D-65 后 G2 结论由"等价"软化为"小而非显著"，全文 G2 侧 residual "equivalent/equivalence" 结论性措辞一并清理：

| 位置 | 修改 |
|---|---|
| §4.4 so-what | `equivalent on the organic side` → `small and non-significant on the organic side` |
| §4.7 | `equivalent on the organic side` → `small and non-significant on the organic side` |
| §5.1 | `this null is now *true equivalence*, not a power failure` → `small and non-significant, not a power failure` |

保留合法的"equivalence"用法：§4 Setup 预注册的 `G2 organic equivalence test`（TOST 方法名）、§4.4 `TOST equivalence test` / `strictly equivalent at ±3pp`（诚实否定表述）、`equivalently flat`（描述性副词）。

---

## 验证

- **PDF 无残留**：编译后 grep 确认无 `p = 1.0`、`X-MCI-0052`、`n = 149`、`label-leftover`、`TOST-equivalent`、`true equivalence`、`111 non-sensitive`、`+48.50`。
- **新数字在位**：`p = 0.625`（摘要/引言/§4.4/§4.7/结论）、`+39.00`（广度池）、`small and non-significant`（多处）均正确出现。
- tectonic 编译通过（仅排版 Underfull/Overfull 警告，无错误）。

## 待核查项（本单未动，留主控判定）

1. **markdown `within 1 point` vs latex `within 1.5 points`**：§4.4 "stays within 1 point/1.5 points of open for every arm" 措辞不一致，且 leading 0.9333 vs open 0.9467 = 1.34pp，超过 "1 point" 自相矛盾。此为 D-65 遗留措辞差异，非本单派单范围，未擅自改。
2. **G2 池构成核查**：器质对照混入约 11 例行为定义疾病、`category` 字段为空 —— 单列为 D-67 待核查项，本单写作未预设其结果。
