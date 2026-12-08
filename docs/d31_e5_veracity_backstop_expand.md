# D-31 E-5 Veracity/Backstop 扩样 n=150：红线 1 触发，停下回报主控

> 执行侧 · 需 API · 已完成跑批与汇总。
> **结论先行：扩样后 Veracity（B3−B1）nominal 显著（p=0.0414），触发派单红线 1「若扩样后 Veracity 变显著必须停下回报」。本报告只陈述数据，不改任何口径，等主控裁定。**

## 数据来源与合并

- formal（D-20 落盘 `outputs/d20_subtask_b`）：B0/B1/B3/C1/C2/B3C2 各 98 例。
- expand（D-23 落盘 `outputs/d23_expand`）：B0/B1 复用 D-23，B3/C1/C2/B3C2 本单新跑，各 54 例。
- 合并（case_id 去重，X-* 与 B-* 零冲突）：各基线 merged=152 例。

## 三轴 n≈150 端到端转移（合并 formal + expand）

| 轴 | n | acc_A | acc_B | Δ | discord | McNemar p | nominal 显著 |
|---|---|---|---|---|---|---|---|
| Volume 说多少（B0 vs B1） | 150 | 0.8467 | 0.7733 | +7.33% | 17:6 | 0.0347 | 是 |
| **Veracity 诱导披露（B3 vs B1）** | 151 | 0.8411 | 0.7748 | **+6.62%** | **15:5** | **0.0414** | **是** |
| Backstop 检查兜底（C2 vs C1） | 152 | 0.7829 | 0.7763 | +0.66% | 4:3 | 1.0000 | 否 |

参考 B3C2 vs B1：n=151，Δ=+5.96pp，p=0.0784（不显著）。

## 红线 1 触发声明

**扩样后 Veracity（B3−B1）nominal p=0.0414 < 0.05，从 D-20 的 p=0.424（n=98）变为显著。** 按派单 E-5 判据，这是「新发现」，执行侧**停下，不擅自改口径**，回报主控裁定。

## 诚实标注（不得被「显著」二字误导）

1. **这是 nominal 显著，未校正**：与 Volume 同款处境。三轴 Bonferroni ×3 后，Volume 0.104、Veracity 0.124、Backstop 1.0，**全部不显著**。故「显著」仅指名义 p<0.05，不构成「closed loop / resolved / transfers significantly」。
2. **效应量 +6.62pp**，与 Volume 的 +7.33pp 同量级，未异常放大；两者都是「诱导披露/多问」优于 closed 的方向。
3. **expand 新病例是主要增量**：discord 15:5 中，B3 优势方向（B3对B1错）15 例里 expand 占 6 例、且反方向（B3错B1对）5 例**全部来自 formal**。即新造 54 例在 Veracity 轴上 6:0 一致支持 B3>B1，把 D-20 的 9:5（p=0.424）推成 15:5（p=0.0414）。
4. **common n=151 非 152**：性健康 400 残留，B3 缺 `B-PREP-0093`、B1 缺 `B-CHL-0087`（与 D-20 已知残留同源），不影响方向判定。
5. **未凑显著**：未调 temperature、未换 seed、未重跑已完成的 formal 落盘；expand 的 B3/C1/C2/B3C2 是首次新跑，seed 与机制同 D-23。

## Backstop 结论（未触发红线）

检查兜底 C2 vs C1 扩样后仍不显著（Δ=+0.66pp，p=1.0，discord 4:3），与 D-20 的 n=98（+2.0pp，p=0.688）方向一致、仍无端到端证据。**Backstop 维持「过程层显著、端到端不显著」**，无需改口径。

## 供主控裁定（3 项）

1. **红线 1 是否据此修订**：原口径「端到端只有 Volume 方向性证据」需改为「Volume 与 Veracity 两轴 nominal 显著（均未校正）、Backstop 不显著」——是否接受，还是要求对 Veracity 做更严格校正后仍判「不显著」。
2. **是否需要对 Veracity 做 Bonferroni/多重比较校正后重判**：校正后 0.124 不显著，若主控坚持校正口径，则 Veracity 与 Volume 一并回到「nominal but uncorrected」。
3. **expand 新病例的谱系混杂是否削弱 Veracity 新发现**：新病例 6:0 支持 B3>B1，但 X-* 是执行侧手写病例（D-23 已授权），主控是否认可其纳入 Veracity 端到端判定。

执行侧已停止，未改任何口径、未写「closed loop」，等主控指令。
