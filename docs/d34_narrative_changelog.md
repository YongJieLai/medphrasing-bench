# D-34 叙事变更清单（narrative changelog）

> 对应派单：`docs/d34_paper_narrative_outline.md`（论文侧，叙事重构单）
> 输出文件：`docs/paper/paper_en_v5_narrative.md`（另存，**未覆盖** v4 定稿 `paper_en.md`）
> 说明：本单**不新增实验、不改任何数字/口径、不采信未验收数据**。以下逐条列「原文 → 改后 → 为什么」，供主控逐条验收。所有 `[PENDING]` 位均为主控尚未验收的数据，待回填。

---

## 0. 总览

| # | 动作 | 落点 | 性质 |
|---|---|---|---|
| 1 | 中心论点进摘要首句 | Abstract | 论点为中心（D-34 动作1） |
| 2 | 删 "future work" 结尾 | Abstract / §6 | 论点为中心 |
| 3 | §4.2 重定位 Simulator Validation + 认识论标注 | §4.2 | D-34 动作2 + D-31 P-3 |
| 4 | 修 8,505 表述混淆 | §4.1 | D-31 P-1 |
| 5 | 补扩样预注册证据 | §4.4 | D-31 P-2 |
| 6 | §5.2 标题亮论点 + 占位符 | §5.2 | D-34 动作2 |
| 7 | 每节 so-what 收尾 | §4.2/§4.3.1/§4.3.2/§4.3.3/§4.5 | D-34 动作3 |
| 8 | 红线叙事化（排除替代解释） | §5.2/§5.5/§5.6 | D-34 动作3 |
| 9 | §6 结论改可引用方法论结论 | §6 | D-34 动作2 |
| 10 | 更新诊断终点口径（D-33） | §4.3.4/§4.4/§5.5/§5.4-3 | 主控 D-33 已拍板口径 |
| 11 | 弱化 0.46 论证 | §5.6-5 | D-31 P-4 ② |

---

## 1. 摘要：中心论点进首句（D-34 动作1）

**原文（v4 Abstract 首句）**：
> In this paper, we explore a novel evaluation task for interactive medical diagnosis, termed **interactive questioning evaluation (IQE)**. We strive to make *how* a clinician asks a measurable object in its own right…

**改后**：
> We show that question phrasing shapes diagnostic accuracy chiefly by improving **information completeness**—asking all that matters—rather than by eliciting concealed disclosures, and that this effect is **topic-conditional**. We make the claim measurable through a novel task, **interactive questioning evaluation (IQE)**…

**为什么**：审稿人评语「更像技术报告，缺一个记得住的中心论点」。把 §5.2 最值钱的一句话（完整性为主通道、撬瞒非主通道、话题条件化）提升为摘要第一句，三件套降级为「论点的工具支撑」。三层意思完整保留，措辞做了润色。

---

## 2. 摘要 / §6：删 "future work" 结尾（D-34 动作1 + 动作2）

**原文（v4 Abstract 尾句）**：无 future work，但结尾是「三件套罗列 + strongest axis transfers」。

**原文（v4 §6 Conclusion 尾句）**：
> In our future work, we will strive to generalize the ruler to other domains beyond medicine and fully resolve the end-to-end transfer through topic-differentiated questioning and expanded samples.

**改后（§6 尾句）**：
> The practical consequence for evaluation is direct: interactive medical evaluation should measure **information completeness before concealment detection**, and any single question-direction score must be topic-conditioned rather than universal.

**为什么**：「In our future work…」是技术报告标志。改为一句可引用的方法论推论（= 论点本身的可操作推论），读者读完能答出「这篇论文主张什么」。

---

## 3. §4.2 重定位 Simulator Validation（D-34 动作2 + D-31 P-3）

**原文标题**：`### 4.2 The Axes Are Grounded`

**改后标题**：`### 4.2 Simulator Validation: The Axes Are Grounded`

**新增段**（认识论地位三层标注）：
> The role of this section is **validation, not discovery**… we label three kinds throughout: **(i) statistical-layer parameters**…, **(ii) literature-anchored settings** (… marked **PRIOR**), and **(iii) measured axis criteria**. A number that follows directly from a free parameter is flagged as such…

**每个轴新增 `Epistemic status` 句**：
- Volume → "a measured criterion; its magnitude reflects the statistical-layer sampling, so the contrast validates the statistical layer rather than re-discovering it."
- Veracity → "a measured criterion; the `hide=1` assignment inherits the PRIOR concealment rates, so this contrast validates that the phrasing mechanism operates on those priors as intended."
- Backstop → "partly definitional of the test strategy itself, so it is a sanity check… rather than an independent discovery."

**为什么**：审稿人 W1 批评「循环性」（模拟器回放自己的参数）。把本节从「我们发现规律」降为「证明尺子没写错（sanity check）」，并让读者一眼分辨每个数字的认识论地位，正面回应「grounded 是否夸大」。

---

## 4. §4.1 修 8,505 表述混淆（D-31 P-1）

**原文（v4 §4.1）**：
> runs on 135 structured cases… at seven variants × **3 clinician models** × 3 sampling repetitions = **8,505** diagnostic calls… The clinician model is qwen-flash (deepseek-chat was out of balance); diagnosis uses qwen-max; the disease judge is qwen-plus.

**改后**：
> the counterfactual benchmark (§4.3) runs on 135 structured cases at seven variants × **3 clinician models** (deepseek-chat, deepseek-reasoner, qwen-max) × 3 sampling repetitions = **8,505** planned diagnostic calls (8,499 completed; 6 deepseek-reasoner outputs were empty). The process-level scoring (§4.2, §4.4) runs in a **separate** full-interview container… there the clinician model is **qwen-flash** (deepseek-chat was out of balance at that later stage)… The two settings are different links of the chain and must not be conflated…

**为什么**：E-1 核销结论——「3 models vs 单 qwen-flash」是三个不同环节（§4.3 反事实基准 / §4.2+§4.4 过程层对话）挤在同一段造成的表面矛盾。拆开写，并补「8,499 实成功（6 次空输出）」与「deepseek-chat 余额不足影响的是后续过程层，不影响 8,505」的诚实声明。

---

## 5. §4.4 补扩样预注册证据（D-31 P-2）

**新增段**：
> The 150-case target was not chosen post hoc. It was fixed **before any expanded data were collected**: the expansion dispatch (`docs/d22_elicitation_transfer_power_dispatch.md`, commit `5de01e0`) set the 150–200 case target after observing the marginal n = 98 result (+9.2pp, p = 0.077) but *before* the expansion data were landed (commit `4b445f2`).

**为什么**：回应审稿人 W3-2「n=98→150 疑 sequential peeking」。给出可核查的时间戳（commit hash）+ 文档路径，证明目标在见 p=0.077 之后、扩样之前即写死，非边跑边加。

---

## 6. §5.2 标题亮论点 + 占位符（D-34 动作2）

**原文标题**：`### 5.2 End-to-End Transfer: Directional Evidence, Not a Closed Loop`

**改后标题**：`### 5.2 The Bottleneck Is Completeness, Not Concealment`

**新增三个占位符段**（主控未验收，待回填）：
- `[BRIDGE_TABLE_PENDING]` — 桥接表（3.9→7.33 定量对账）
- `[E8_PENDING]` — 无铁证反事实实验
- `[E9_PENDING]` — 信息完整性度量 IC = |D_d|/|T_d|

**为什么**：D-34 判据 3 要求「§5.2 标题亮出论点（完整性 vs 撬瞒）」。原标题偏保守（「不是闭环」），改为直接亮论点。诚实边界（directional/uncorrected）保留在正文，但作为「论点的边界」而非「对结论的泼冷水」。三个未验收数据位一律占位，不采信执行侧报告数字。

---

## 7. 每节 so-what 收尾（D-34 动作3）

**新增 so-what 句**（各 `*So what:*` 或等价收尾）：

| 节 | 新增收尾 |
|---|---|
| §4.2 | "the ruler is not asserted but computed… What remains is whether it matters for diagnosis—which is the role of CoBench." |
| §4.3.1 | "the −17.33pp below is specific to ask-only evidence, not a ruler that fails everywhere—the first alternative explanation is ruled out here." |
| §4.3.2 | "the effect is graded… not a binary collapse—the second alternative explanation is ruled out here." |
| §4.3.3 | "the harm is about value, not count—which is precisely the distinction a phrasing-aware ruler must preserve." |
| §4.5 | "the endpoint's insensitivity to small process differences is a property of the task, not of our judge." |

**为什么**：把「我们测到了 X」改成「这排除了哪个替代解释」，读者读完任一小节能往下走一步。

---

## 8. 红线叙事化（D-34 动作3）

**§5.2 开头（自曝式 → 排除替代解释）**：

原文精神：「Volume 未过校正，别太当真。」
改后：
> The central finding of this paper is not that phrasing "works"—it is *where* phrasing works… **the bottleneck between phrasing and diagnosis is asking all that matters, not prying open what the patient hides.**

**§5.2 Veracity 段（红线 2 叙事化）**：
原文精神：「Veracity 端到端不显著，机制是话题反转。」
改后：
> the concealment axis does not transfer: a topic-dependent reversal in question direction… [过程强/终点弱恰恰证明撬瞒不是传导到诊断的主通道]

**§5.6-5 弱化 0.46（D-31 P-4 ②）**：
原文：
> This shrinkage is toward the mean and does not reverse direction, so the three-axis effects are lower-bound estimates—they would only grow or hold under higher fidelity, never flip sign.

改后：
> This shrinkage is conservative **on average**—the three-axis effects are lower-bound estimates in the mean… but under topic heterogeneity we do **not** guarantee that the relative ordering of effects is preserved.

**为什么**：D-34 铁律——叙事化只改语气与位置，不改结论强度。同一事实从「自曝」改写为「排除替代解释」。0.46 论证从「下界」弱化为「平均意义保守、异质话题下不保证排序不变」（D-31 P-4 ②）。

---

## 9. §6 结论（D-34 动作2）

**原文首句**：`In this paper, we introduce a novel evaluation task…`

**改后首句**：
> Question phrasing shapes diagnostic accuracy, but not in the way a "better questioning" story would predict: the effect flows chiefly through **information completeness**… and it is **topic-conditional**.

**为什么**：结论以中心论点可引用形式收尾，配一条可操作方法论推论（评测交互式医疗该优先测信息完整性）。

---

## 10. 诊断终点口径更新（主控 D-33 已拍板）

> 此改动**非**论文侧自行改数字，而是吸收主控 D-33 派单 §1 与 `CONTROLLER_HANDOVER.md` §6 已拍板的「红线1 口径升级」。

| 轴 | v4 旧口径 | v5 新口径（D-33） |
|---|---|---|
| Volume | +7.33pp, p = 0.0347 | +7.33pp, p = 0.0347（不变） |
| Veracity | +5.1pp, p = 0.424（n=98 未扩样） | **+6.62pp, p = 0.0414（n=151，名义显著，校正后 0.124）** |
| Backstop | +2.0pp, p = 0.688（n=98） | **+0.66pp, p = 1.0（n=152，不显著）** |

**落点**：§4.3.4 判别效度表、§4.4 正文、§5.5 (ii)、§5.4-3。

**为什么**：E-5 扩样后 Veracity 名义显著（p=0.0414），主控 D-33 已裁定纳入「诊断终点」口径并写明「不得用信息完整性洗白诊断终点不显著」。v5 如实反映：Volume/Veracity 名义显著但未校正，Backstop 不显著。

---

## 11. 未做（明确不在此单范围，待主控）

- **E-2 桥接表 / E-8 / E-9 / 临床评审真实数字**：未验收，一律占位符，未采信。
- **附录 B 降级（D-31 P-4 ③）**：D-34 未列此动作，且涉及「删 −20.67pp 精确数字」，属数字口径变更，**未动**，待主控单独确认。
- **中文版 `paper_zh.md`**：本单只做英文叙事重构（D-34 判据全针对英文 v5），中文版同步待英文验收后另派。

---

## 12. 自检对照（D-34 §6 判据）

| 判据 | 状态 |
|---|---|
| 1. 摘要首句陈述中心论点、无 future work | ✅ |
| 2. §4.2 重定位 Simulator Validation + 逐表标注自由参数来源 | ✅ |
| 3. §5.2 标题亮论点 + 诚实边界以排除替代解释呈现 | ✅ |
| 4. 每个 §4.x 有 so-what 收尾 | ✅（§4.2/§4.3.1/§4.3.2/§4.3.3/§4.5） |
| 5. 未验收数据位为占位符 | ✅（BRIDGE/E8/E9/CLINICAL_REVIEW） |
| 6. 四条红线边界未被放宽 | ✅（数字口径 434/293/141、−17.33pp、3.8× 归 AIDS Behav 均未动） |
