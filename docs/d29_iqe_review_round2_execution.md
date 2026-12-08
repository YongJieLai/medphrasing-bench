# D-29 执行记录：IQE 第二轮审稿「两步走」落地（零成本步）

> 主控 · 2026-12-08 · 用户拍板「两步走」。本单执行**第一步（零成本）**，并产出**第二步（路线A可行性）**的离线结论。
> 只改 `docs/paper/paper_en.md`，不碰代码、不碰数据、不碰其他文档。

---

## 0. 一句话结论

把 IQE 第二轮审稿的四个核验点全部落进论文正文：

1. **W1′b 真引用错误已修**：3.8× 从 Callon 2016 JGIM（羞耻型）改归 AIDS Behav 2016（非羞耻型），变"两独立研究、双向证据"。
2. **V3 泄漏检查补数字**：§4.3.1 补 A 类 V3 疾病层 0.257（门 0.40）、B 类 0.637。
3. **W1′c「Volume 为何转移」已答**：机制 = "问全（信息完整性）先于问破（隐瞒破解）"，写进 §5.2。
4. **贡献定位已锚定**：评估基础设施 + 概念框架，端到端降级为方向性证据 + future work。

另**修正一处核验误差**：AOE 构成由上轮记录的 440/147 修正为 **434/141**（serology 血清学 6 条是客观检查 FOE，上轮误算入 AOE）。

---

## 1. 数字修正：AOE 构成（上轮 440/147 → 准确 434/141）

用 `criterion_map` 与 `error_paths.missing` 两个独立口径重算 formal B 类 100 例，两者一致：

| 指标 | 上轮记录 | 准确值 | 说明 |
|---|---|---|---|
| AOE 总数 | 440 | **434** | is_key 且非客观检查（`lab_result/imaging/serology/physical_exam`） |
| 可瞒 AOE | 293 | **293** ✅ | CONCEALABLE_TOPICS 11 slot，不变 |
| 不可瞒 AOE | 147 | **141** | 上轮把 serology 6 条误算入 |
| 可瞒占比 | 66.6% | **67.5%**（293/434） | |
| 不可瞒占比 | 33.4% | **32.5%**（141/434） | |

- **误差根因**：上轮核验的 OBJECTIVE_SLOTS 漏了 `serology`（血清学），6 条血清学 key facts 被误判为"不可瞒 AOE"。serology 属客观检查 FOE，不是 AOE。
- **不变的**：可瞒 293、medication_adherence 59、tb_adherence 4、非羞耻型 63（59+4）全部对上。核心叙事数字未受影响。
- 论文 §5.2 已用准确值 293/434（67.5%）/ 141（32.5%）。

---

## 2. W1′b 引用修正：3.8× 的真来源

**错误**：§3.1 / 旧 §5.2 把"非羞耻型（用药依从性）负向封闭问法诱导披露 3.8×"归到 Callon et al. 2016 JGIM——但 JGIM 那篇是**羞耻型（物质滥用）**，其数字是 open/normalizing 100% vs closed 58% vs leading 22%。

**真相（两篇独立研究，双向证据）**：

| 研究 | 话题 | 关键数字 | 方向 |
|---|---|---|---|
| Callon et al. 2016 *JGIM* 31(10):1141–1147 | 物质滥用（羞耻型） | open/normalizing 100% vs closed 58% vs leading 22% | 开放式/正常化诱导披露 |
| Callon et al. 2016 *AIDS Behav* 20(5):1108–1115（PMID 26499336，DOI 10.1007/s10461-015-1231-7） | ARV 依从性（非羞耻型） | 负向封闭问法 **3.8×** 更易诱导准确披露（p<0.0001，34 医生×58 患者） | 负向封闭诱导披露 |

修正后**反而更硬**：话题方向反转不再靠单篇的语义延伸，而是两篇独立录音研究的双向锚定。论文 §3.1、§5.2、References（新增第 16 条）均已改。

---

## 3. V3 泄漏检查补报（§4.3.1）

§3.3 定义了 V3（Chief complaint only / Leakage check），§4 此前未报。现补进 §4.3.1（阴性对照的成立前提）：

- **A 类 V3 疾病层 = 0.257**（门 0.40）：只看主诉，A 类诊断几乎猜不出来 → 主诉未泄露答案，阴性对照不被污染。
- **B 类 V3 疾病层 = 0.637**：B 类主诉本身含诊断线索，属预期（B 类是口述证据病例，非阴性对照）。

数据源：`m3_1e_results.md` 十判据第 6 条（A 类 V3 0.257，v32 修单后）。

---

## 4. W1′c Volume 机制：问全 vs 问破（§5.2 核心）

**审稿质疑**：CoBench 移除的 AOE 里 67.5% 是可瞒话题（Veracity 管），但端到端唯一显著的是 Volume（测不可瞒事实）——把"错位"从 Veracity 转移到 Volume，未消除。

**回答（两半机制，写进 §5.2）**：

1. **Veracity 为何不转移**：可瞒 AOE 里最大类是 medication_adherence（59 条，非羞耻型），加上 tb 共 **63 条非羞耻型**，其诱导方向相反（要 neg_closed 而非 normalizing）。Veracity 轴只用单一 normalizing，对这 63 条用反了，稀释了端到端效应。
2. **Volume 为何转移**：Volume 的过程判据（open 0.989 vs closed 0.950）作用于**所有**事实——"不可瞒"不等于"不用问"，封闭式"还有别的症状吗"常只答"没有"，开放式"还有什么不舒服"才 surface 出来。434 条 AOE 里 141 条不可瞒 + 293 条可瞒中大部分（未抽中隐瞒倾向）只要"问全"就说，所以**问全的边际收益 >> 问破的边际收益**。诊断第一瓶颈是信息完整性（问全），不是隐瞒破解（问破）。

**转化为方法论贡献**（呼应 §4.3.4 discriminant validity）：单一诊断准确率标量无法区分"问不全"（Volume 失败）和"问错方向"（Veracity 失败）两种失败模式，只有过程层尺子能分开。因此错位不是 benchmark 失败，而是 benchmark 揭示的结构。

---

## 5. 贡献定位锚定（§5.2 末段 + §6）

- 贡献锚定为**评估基础设施 + 概念框架**（PhrSim + 三轴尺子 + CoBench），不再押注"闭环"。
- 端到端 Volume 转移降级为**方向性证据**（p=0.0347 未校正，Bonferroni ×3 → 0.104），指向未来"话题分化问法"。
- future work 改写为 "fully resolve the end-to-end transfer through topic-differentiated questioning and expanded samples"。

---

## 6. 动作 A（d28 收缩 claim）落点清单（5 处 + 补充）

| 位置 | 改法 | 状态 |
|---|---|---|
| Abstract 末句 | "transfers significantly" → "with nominally significant but uncorrected evidence (p = 0.0347)" | ✅ |
| §1 末段（两处） | 同上降级 | ✅ |
| §4.3.4 表格 + 表注 | Volume 行 "p = 0.0347 (uncorrected)" + 表注 Bonferroni ×3 | ✅ |
| §4.4 正文 | 加 uncorrected + W2 说明；"confirms real" → "consistent with a real but moderate effect"；ordering 改 0.8467/0.7733 + 双口径标注 | ✅ |
| §5.2 标题 | "Loop, Closed" → "Directional Evidence, Not a Closed Loop" | ✅ |
| §5.4 第3条 | "significant" → "nominally significant only" + Bonferroni | ✅ |
| §5.5 (ii) | "transfers significantly" → "nominally significant, uncorrected" | ✅ |
| §6 Conclusion | 降级 + future work 改写 | ✅ |

Q1 数字矛盾一并修：ordering 的 B0=0.8467 / B1=0.7733（150 例），B3/B3C2/C1/C2 仍 98 例，口径标注清楚；B1 与 C2 不再伪相等（0.7733 ≈ 0.776）。

---

## 7. 第二步：路线A（话题分化 Veracity 补实验）可行性结论

**路线A 定义**：对羞耻型用 normalizing、非羞耻型用 neg_closed，检验"话题分化 Veracity"能否显著转移。

### 7.1 端到端版本：**不可行**

| 判据 | 实测 | 结论 |
|---|---|---|
| 非羞耻型 AOE 病例数 | formal **21/100**；合并 expand 后 **35/154** | 样本量极小 |
| 端到端功效 | d22：n=98 对 5.1pp 功效仅 0.076，需 652 例才 80% 功效 | 21–35 例下功效 ≈ 0 |
| 增量效应量 | Veracity 端到端 +5.1pp 本身小，话题分化的"增量"只作用于 21–35 例中"非羞耻型被问破"部分 | 增量必然 < 5.1pp |

话题分化的受益病例只有 21/100（formal），端到端诊断准确率检验几乎必然不显著，补实验救不了——这正是"W1 是概念问题、扩样本压 p 救不了"的同构判断。

### 7.2 过程层版本：**可行且有价值，但非零成本**

若把"话题分化"做在**过程层**（A→B 问法→披露，不依赖诊断判官）：
- 样本量 = 63 条非羞耻型 AOE（或 hide=1 子集），足够做披露率对比。
- 直接检验 neg_closed vs normalizing vs closed 对非羞耻型 hide=1 事实的披露率，把 §5.2 的"话题反转"从文献锚定升级为 benchmark 实测。
- **障碍**：① 需 LLM 生成 neg_closed 问法（D-15 显示 B2 落盘 neg_closed 占 10.6%，能生成但需专门策略 prompt）；② leading+normalizing 语义重叠（tag question 误判）需在 `wording_type` 层处理；③ 需重跑 directed container 对话（中等 API 成本）。

### 7.3 建议

- **当前零成本步已完成**，不阻塞投稿。
- 过程层"话题分化 Veracity"列为**可选 future work / 后续补实验**，是否执行（需 API 成本）留给用户拍板。
- 论文 §5.2 已把机制解释与"future topic-differentiated questioning"挂钩，为后续补实验预留了接口。

---

## 8. 判据对照（验收）

| # | 判据 | 状态 |
|---|---|---|
| C1 | 5 处强声称全部降级，§5.2 标题已改 | ✅ |
| C2 | 全文 p=0.0347 均带 "(uncorrected)"，W2 Bonferroni ×3 → 0.104 已写入（Abstract/§1/§4.3.4/§4.4/§5.2/§5.4/§5.5/§6） | ✅ |
| C3 | §4.4 ordering 改 0.8467/0.7733 + 双口径（150/98）标注 | ✅ |
| C4 | §5.2 构成数字用准确值 293/434（67.5%）/141（32.5%）/59/63 | ✅ |
| C5 | 两半机制逻辑完整：承认错位 → Veracity 话题反转 → Volume 问全先于问破 → 转方法论贡献 | ✅ |
| C6 | 红线零违反（不写"隐瞒不重要"、Veracity 如实 p=0.424、Callon 只锚方向不冒充当隐瞒率来源、medication 59=可瞒最大类非全部 AOE 最大类、无重跑暗示） | ✅ |
| C7 | `git diff --stat` 仅含 `docs/paper/paper_en.md`（+ 本文档） | 见下 |

---

## 9. 交付物

- `docs/paper/paper_en.md`（v4，IQE 第二轮四点全部落地）
- 本文档 `docs/d29_iqe_review_round2_execution.md`
- 章程追加 v85 记录
