# D-28 派单：端到端叙事收缩（A）+ 概念错位转机制发现（B）

> 主控 · 2026-12-08 · 给论文写作侧。用户拍板 **A+B**。
> 只做 A+B，其余审稿条目（Q2 V3 泄漏缺失 / W3 联合结构 / W4 单模型家族 / W5 filler / W6 规模 / 参考文献诚信）另行派单，本单不碰。

## 背景

审稿 IQE 的两刀：

- **W1 概念错位**：CoBench 移除的 AOE（只能靠问的证据）里 **66.6% 是可瞒话题**（对应 Veracity 轴），但端到端唯一显著的却是 **Volume 轴**（测不隐藏事实的量），Veracity 端到端不显著（+5.1pp, p=0.424）——验证对象（隐瞒）与转移对象（说多少）错位。
- **W2 多重比较**：三个端到端检验（Volume/Veracity/Backstop）未校正；Volume 的 p=0.0347 经 Bonferroni ×3 = **0.104**，不再显著。

用户裁定：**收缩 claim（A）+ 用已有数据把"错位"重写为"可解释的机制发现"（B）**，不补实验（W1 是概念问题，扩样本压 p 救不了）。

---

## 动作 A：收缩"端到端闭环"为"方向性证据"

### A1. 全文凡出现 p=0.0347 或 "transfers significantly / significant transfer / resolved / closed" 处，一律加"未校正"限定

写死三个措辞（禁止自由发挥）：

- 原文 `p = 0.0347` → **`p = 0.0347 (uncorrected)`**，首次出现处补一句：
  > "Across the three end-to-end contrasts no multiple-comparison correction is applied; a Bonferroni correction (×3) moves the Volume contrast to p = 0.104, so we report it as nominal evidence rather than a corrected significant effect."
- 原文 "the strongest axis transfers significantly" → **"the strongest axis shows directionally consistent, nominally significant transfer (p = 0.0347, uncorrected)"**
- 原文 "resolved / closed / confirms the effect is real" → 改为 **"consistent with a real but moderate effect; does not survive multiple-comparison correction"**

### A2. 逐处定位（5 处，必须全改）

| 位置 | 现状 | 改法 |
|---|---|---|
| **Abstract** 末句 | "the strongest axis then transfers significantly to the endpoint" | 改为 "the strongest axis transfers to the endpoint with nominally significant but uncorrected evidence (p = 0.0347)" |
| **§4.3.4 表格** | Volume 行 "p = 0.0347 (resolved by expansion)" | 改 "p = 0.0347 (uncorrected)"；表注补一句 "uncorrected; see §4.4" |
| **§4.4 正文** | "Volume transfers significantly … confirms the effect is real rather than a small-sample artifact" | 加 uncorrected + W2 说明；"confirms the effect is real" 降级为 "consistent with a real effect" |
| **§5.2 标题** | "The End-to-End Loop, **Closed** on Its Strongest Axis" | 改 **"End-to-End Transfer: Directional Evidence, Not a Closed Loop"** |
| **§6 Conclusion** | "transfers significantly" + 末句 "close the end-to-end loop"（自相矛盾） | 统一为 "directionally consistent transfer (p = 0.0347, uncorrected)"；末句 "close the end-to-end loop" 保留为 future work 但去掉与前面的矛盾（改为 "fully resolve the end-to-end transfer through topic-differentiated questioning and expanded samples"） |

### A3. 修 Q1 数字矛盾（真 bug，A 重写 §4.4 时一并修）

§4.4 末尾 ordering `V0 (0.890) > B0 (0.867) > B3 (0.827) > B3C2 (0.816) > B1 = C2 (0.776) > C1 (0.755)` 里的 **B0=0.867 / B1=0.776 是 n=98 旧值**，与同段 headline 的 +7.33pp（n=150）矛盾。D-23 准确值：

- **B0 = 0.8467，B1 = 0.7733**（150 例合并）
- 但 B3 / B3C2 / C1 / C2 未扩样，仍是 98 例旧值。

**改法**（口径必须写清，不许混）：
> "accuracy ordering (n = 150 for B0/B1 after expansion; n = 98 for the unexpanded baselines B3/B3C2/C1/C2): V0 (0.890) > B0 (0.8467) > B3 (0.827) > B3C2 (0.816) > B1 = C2 (0.776) > C1 (0.755)"

---

## 动作 B：把"概念错位"重写为"话题方向反转"的机制发现

### B1. 新增一段（建议落点 §5.2，作为 Veracity 不显著的解释；客观构成数字可同时补进 §3.3 或 §4.3）

写死以下数据（全部已核验，禁止改数字）：

| 数据 | 值 | 来源 |
|---|---|---|
| CoBench 移除的 AOE 总数 | 440 条 | formal B 类 100 例，is_key 且仅靠口述 |
| 可瞒话题 AOE | **293 条（66.6%）** | CONCEALABLE_TOPICS 11 slot |
| 不可瞒话题 AOE | **147 条（33.4%）** | associated_symptoms/mood/onset 等 |
| 可瞒里最大单一类 | **medication_adherence = 59 条** | 占可瞒 20.1%、占全部 AOE 13.4% |
| 非羞耻型可瞒（方向反） | **63 条** = medication 59 + tb_adherence 4 | NON_SHAME_TOPICS |

### B2. 论证骨架（按此逻辑写，三句话）

1. **承认错位存在**（诚实，不狡辩）："CoBench's removed AOE is two-thirds concealable evidence (293/440), so the benchmark's core mechanism is about *withholding*, yet the only nominally significant endpoint transfer is the Volume axis — the object being validated (concealment) and the object being transferred (disclosure volume) are partially misaligned."

2. **机制解释（话题方向反转）**："Veracity's null endpoint transfer (p = 0.424) has a mechanistic explanation rather than indicating concealment is unimportant: the largest single concealable class is medication_adherence (59 of 293), which is *non-shame* topic. Per Callon et al. (2016), the question-direction that elicits disclosure **reverses by topic type** — shame topics (substance use, sexual history) open up to open/normalizing questions, whereas non-shame topics (medication adherence) open up to negatively-framed closed questions (3.8×). The Veracity axis operationalizes a single phrasing (normalizing), which matches the shame topics but is **misdirected** for the non-shame topics (63 AOE), diluting its endpoint transfer."

3. **转化为方法论贡献（呼应 M4 效度）**："This topic-dependent direction reversal is itself a signal that only a process-level ruler can resolve — a diagnostic-accuracy scalar cannot distinguish *which* phrasing works for *which* topic. The misalignment is therefore not a failure of the benchmark but a finding the benchmark surfaces: questioning quality is topic-conditioned, and a single axis must be topic-differentiated to transfer to the endpoint."

### B3. 措辞红线

- **不写**"concealment is unimportant"或任何暗示"隐瞒机制多余"的表述。
- **不写**"Veracity 已显著/已坐实"——如实写 p=0.424 不显著。
- Callon 2016 只锚"问法→披露**方向**"，**不冒充**隐瞒率来源（隐瞒率数字锚 Software Advice / SMILE，见 D-27，不许改）。
- medication 59 条 = **可瞒话题里**的最大类，不是"全部 AOE 的最大类"（全部 AOE 最大类是 associated_symptoms 52 条，不可瞒），措辞不许混。
- 不新增任何"重跑/扩样"的暗示——B 是纯写作层，用已有数据。

---

## 判据（验收）

| # | 判据 |
|---|---|
| C1 | 5 处强声称（A2 表）全部降级，"Closed" 标题已改 |
| C2 | 全文 p=0.0347 均带 "(uncorrected)"，且 W2 多重比较说明已写入 |
| C3 | §4.4 ordering 数字改为 0.8467/0.7733 并标注双口径（150/98），不再矛盾 |
| C4 | B1 数据表数字与派单卡一致（293/147/59/63） |
| C5 | B2 三句话逻辑完整：承认错位 → 话题方向反转机制 → 转方法论贡献 |
| C6 | B3 四条红线无一违反 |
| C7 | `git diff --stat` 仅含 `docs/paper/paper_en.md`（不碰代码、不碰数据、不碰其他文档） |
