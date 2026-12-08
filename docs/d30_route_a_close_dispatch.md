# D-30 派单：路线A收口——话题分化已被 d20 回答（阴性），无需补实验

> 主控 · 2026-12-08 · 给论文写作侧。用户拍板「派单」（即落实路线A）。
> 只改 `docs/paper/paper_en.md`（+ charter 版本日志），不碰代码、不碰数据、不跑实验。

## 0. 结论先行

路线A（话题分化 Veracity 补实验）**不需要做**——它已经被 `topic_optimal`（B3）基线在 D-20 跑过，结论是**阴性**：话题分化策略（non_shame→neg_closed、shame→normalizing/open）没有诊断增益，反而不如全 open（B0）。本单是**收口**，不是补实验：把这份已有阴性证据写进论文，作为 W1 概念错位的第三重机制解释。

## 1. 背景：主控核查推翻了 D-29 的「路线A可行」判断

D-29（`docs/d29_iqe_review_round2_execution.md`）把路线A的"过程层版本"判为"可行且有价值、待拍板"。写本派单前主控核查代码与结果文档，发现该判断**漏看了一个已存在的事实**：

1. **医生侧已实现**：`src/m3_2_harness.py` 的 `DOCTOR_SYSTEM_PHASE1_STRATEGIES["topic_optimal"]`（第 152–161 行）就是"话题分化"策略模板——对羞耻型话题用 open/normalizing、对用药依从性用 neg_closed（"How often do you miss a dose..."），即 D-29 设想的"羞耻型 normalizing + 非羞耻型 neg_closed"。
2. **判别器已就绪**：`src/concealment_response.py` 的 `wording_type()` 已能识别话题特定问法（non_shame 的 `frame=="negative"` 且 `openness∈{closed,semi}` → `neg_closed`）。
3. **患者侧已锚定**：`DISCLOSE_TABLE` 已按 Callon 2016 写死方向反转（non_shame neg_closed→诱导披露、shame normalizing→诱导披露）。
4. **且已跑过**：该策略对应基线 **B3**，在 D-20（`docs/d20_subtask_b_close_results.md`）已经跑批。

**D-20 的阴性结论（第 66 行，原文照录）**：

> B3「话题最优」未优于 B0「全 open」：B0 全 open 对每个话题开放式深挖，shame 披露率 0.996；B3 的 topic_optimal 对 non_shame 用 neg_closed（只问漏服）、对 shame 用 open/normalizing，实测 shame 披露率 0.946 < B0 的 0.996。**结论：本容器里「全 open」在说多少 + 诱导披露两个维度都占优，话题最优策略的定向优势（neg_closed 问 non_shame）没有转化为诊断增益。**

同时 D-20 第 59 行的"诱导披露传导" B3 > B1 = **+5.1pp, discord 9 vs 5, p=0.424（不显著）**——这正是论文 Veracity 轴的端到端数字。也就是说：**Veracity 轴用的 normalizing（统一）不显著，换成话题分化（B3 topic_optimal）同样不显著，且整体不如全 open。**

**因此**：D-29 设想的两条路线A补实验路径——端到端版本（D-29 已判不可行，非羞耻型 AOE 仅 21/100 病例）与过程层版本（本派单推翻）——**均不需要执行**。话题分化是否有增益，D-20 已经用真实容器回答了：没有。

## 2. 动作：把 D-20 已有结论写进论文 §5.2（零成本，纯写作）

### 2.1 落点：§5.2 现有"两半机制"之后，增补第三重证据

D-29 已在 §5.2 写了 Veracity 不显著的两半机制：
- ① 63 条非羞耻型话题方向反了（统一 normalizing 对 non_shame 错）；
- ② Volume（问全/信息完整性）先于 Veracity（问破/隐瞒破解）。

本单在其后**新增第三重证据**（方向性、诚实、不夸大）：

> A direct check of the topic-differentiated alternative supports this reading. Our baseline set includes a *topic-optimal* phrasing strategy—normalizing/open questions for shame topics, negatively-framed closed questions for medication adherence—exactly the topic-conditioned strategy the reversal predicts. Running this strategy end-to-end does **not** rescue the Veracity axis: its disclosure on shame topics (0.946) is *below* the all-open baseline (0.996), and its endpoint transfer versus the closed baseline remains non-significant (+5.1pp, p = 0.424). The topic-differentiated strategy's targeted advantage therefore does not translate into a diagnostic gain—consistent with the endpoint being insensitive to process-level differences, rather than with concealment being unimportant.

### 2.2 措辞红线（禁止自由发挥）

- 只写上述事实与结论，**不写**"concealment is unimportant"或任何暗示隐瞒机制多余的表述。
- 如实写 p=0.424 不显著、shame 0.946 < open 0.996，**不反向美化**为"话题分化有效"。
- 数字只允许用：0.946 / 0.996（D-20 第 66 行）+5.1pp / p=0.424（D-20 第 59 行，98 例口径，与论文现有 Veracity 数字一致）。
- **不新增**"重跑/扩样/定向对话补实验"的暗示——本单是收口，不是开新实验。
- 引用落点只能是 §5.2（W1 机制解释），不进 Abstract / §4.3.4 表格 / §6（那些地方 D-28/D-29 已定稿，不动）。

## 3. 判据（验收）

| # | 判据 |
|---|---|
| C1 | §5.2 新增第三重证据段，措辞符合 §2.1 模板，含 0.946/0.996/+5.1pp/p=0.424 四数字 |
| C2 | 不违反 §2.2 五条红线（尤其"不写 concealment unimportant"、"不反向美化"、"不暗示补实验"） |
| C3 | `git diff --stat` 仅含 `docs/paper/paper_en.md`（+ charter 版本日志），不碰代码/数据/其他文档 |
| C4 | 与 D-29 已写的两半机制衔接自然，无自相矛盾 |

## 4. 供主控/用户知悉（非本单动作）

- 若未来需要"话题分化"的**过程层**直接对照（定向对话 A2=normalizing vs neg_closed 对 63 条非羞耻型 AOE 的纯披露率），可作 future work；但注意患者侧方向反转是 `DISCLOSE_TABLE` 编造规则（PRIOR），该对照的披露率差异是规则必然结果、非新发现，信息增量有限——D-20 已在真实容器给出阴性方向，此项默认**不做**。
- 本单落地后，IQE 第二轮四点（W1′b / V3 / W1′c / 贡献定位）+ 路线A收口全部闭合，论文可进入下一轮审阅或定稿。
