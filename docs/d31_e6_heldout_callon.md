# D-31 E-6 held-out Callon 复现报告

> 执行侧 · 2026-12-08 · 解析计算 PhrSim 披露函数（`DISCLOSE_TABLE` + `P_HIDE_BY_SLOT` → `marginal_concealment`），与 Callon 两项研究原文定量数字比对。

## 0. 一句话结论

**方向完全复现（但这是「必然」——方向本就锚定 Callon）；幅度有系统性差距——PhrSim 的效应幅度比 Callon 原文更保守（尤其 leading 诱导隐瞒与 neg_closed 诱导披露强度不足）。** 裁决：PhrSim 是「方向锚定的测量工具」，**不是** Callon 幅度的精确回放器；幅度差距是保真度上限，且方向上是「保守下界」而非夸大。

## 1. 羞耻型（substance use，Callon JGIM 2016：100% / 58% / 22%）

p_hide = 0.37（substance_use 实锤锚）。

| 问法 | PhrSim 披露率 | Callon 原文 | 差 |
|---|---|---|---|
| open | 89.5% | 100% | −10.6pp |
| normalizing | 89.5% | 100% | −10.6pp |
| closed | 61.7% | 58% | +3.7pp |
| leading | 39.7% | 22% | **+17.7pp** |

- **方向**：open/normalizing > closed > leading，与 Callon 完全一致 ✅
- **幅度**：closed 几乎吻合（+3.7pp）；open/normalizing 偏低 10.6pp（PhrSim 有 0.95 上界的最小噪声设计）；**leading 显著偏高 17.7pp**（PhrSim 的 leading 诱导隐瞒强度不足，39.7% vs 22%）。

## 2. 非羞耻型（ART adherence，Callon AIDS Behav 2016：neg_closed 3.8×）

p_hide = 0.16（medication_adherence 实锤锚）。

| 问法 | PhrSim 披露率 | vs closed | vs broad_open |
|---|---|---|---|
| neg_closed | 92.6% | 1.14× | 1.81× |
| closed | 81.4% | 1.00× | — |
| broad_open | 51.2% | — | 1.00× |
| positive | 51.2% | — | 1.00× |

- **方向**：neg_closed > closed > broad_open/positive，与 Callon 一致 ✅
- **幅度**：Callon 原文 neg_closed = **3.8×** 其他问法；PhrSim 只实现 **1.14×（vs closed）到 1.81×（vs broad_open）**——neg_closed 诱导披露强度不足（3.8× 锚定被压缩到 ~1.1–1.8×）。

## 3. 裁决：方向复现 vs 幅度复现

| 维度 | 结果 | 性质 |
|---|---|---|
| 方向复现 | ✅ 完全一致（两话题都是） | **必然**——方向本就锚 Callon，不能作为外部验证 |
| 幅度复现 | ⚠️ 系统性压缩（leading +17.7pp、neg_closed 3.8×→1.1–1.8×） | **真正验证**——PhrSim 不是 Callon 的回放器 |

**核心诚实结论**：PhrSim 的披露函数**方向正确、幅度保守**。这意味着：
1. 用它测出的三维度效应是**保守下界**（真实问法效应 ≥ PhrSim 报告的效应），与 D-25 动作 3 的「保真度折扣 → 效应低估 → 结论保守」论证互相印证。
2. **不能**声称「PhrSim 精确复现了 Callon 的 100%/58%/22%/3.8×」——幅度差距必须如实写进论文。

## 4. 幅度差距的根因（为什么不是精确回放）

- **0.05/0.95 最小噪声设计**（`DISCLOSE_TABLE` 判据 T5「无 100% 确定性」）：open/normalizing 的上限被压到 0.95（hide0）与 0.80（hide1），导致 89.5% < 100%。
- **leading 的 hide0 只压到 0.60**：Callon 的 leading 22% 是「连想说的都诱导瞒」，PhrSim 只把 hide0 从 0.95 压到 0.60，诱导隐瞒强度不足。
- **neg_closed 的基线 closed 披露率已高（81.4%）**：因为 medication_adherence 的 p_hide=0.16 低，closed 基线披露率 81.4%，neg_closed 的 92.6% 相对优势被压缩到 1.14×，远小于 Callon 的 3.8×（Callon 的对照问法披露率更低）。

## 5. 给论文侧 P-5 的引用结论

- §4.2 补一段「held-out 复现」：PhrSim 披露函数方向与 Callon 两项研究完全一致；幅度为保守下界（leading 39.7% vs 22%、neg_closed 1.1–1.8× vs 3.8×），如实标注「方向锚定、幅度保守，非精确回放」。
- 这正面支撑 W1（循环性）的回应：PhrSim 不是「回放自己的参数」，而是「方向锚 Callon、幅度保守下界」，其过程层效应是保守估计。
- 不越红线：不声称「精确复现 Callon」，不把「方向锚定」冒充「幅度复现」。
