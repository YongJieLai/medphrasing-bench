# D-126 派单：隔离「阈值放大」调节变量 + 收窄「91% 措辞反应」主张（第 5 份审稿 5.5 Reject）

## 一、背景（第 5 份审稿，ARD-Review 两阶段，5.5/10，Reject）

审稿意见文件：资料库《PhrSim_最终版_ARD_Review.md》，针对 `medphrasing_acl_final.pdf`。

核心结论：受控存在性演示成立、断点位置（break location）有硬证据；但两个**最强的解释主张**超证据，需收窄或补实验：

- **Major 1**：实验对「诊断标准断点」的识别**强于**对「阈值是措辞效应放大调节变量」的识别。G1（阈值家族）vs M1（非阈值家族）在**疾病家族、诊断映射、证据结构、隐瞒先验**四个维度上全不同，因此 G1 的 +35.93 与 M1 的 +3.75 之差**不能专门归因于阈值**。审稿人建议 1：在同一合成病例家族内**只操纵诊断规则**，固定其余一切，分别报告「措辞→披露」与「披露→诊断」。
- **Major 2**：所谓「91% 措辞反应」实际是**输入表示敏感性**。blind 拿到「清洁证据列表」，non-blind 看到「完整对话」，两者差别不止「问题是否可见」，还有原始语言、含糊表述、否认、无关内容、格式、信息量；且 non-blind 只在主评审上报告。审稿人建议 2：用**表示匹配**的评审实验（相同证据仅增删问题 / 仅反事实改写措辞，跨多评审模型）。

审稿人还给了 Minor（建议 3/4）：收窄幅度与因果措辞。

## 二、任务总览

| # | 任务 | 成本 | 是否依赖 API key |
|---|---|---|---|
| 1 | 收窄超证据措辞（纯文本，精确到 tex 位置，见 §三） | 零 | 否 |
| 2 | 实验 A：阈值放大隔离（Δ(k) 曲线，见 §四） | 零 LLM 可跑 | 否 |
| 3 | 实验 B：表示匹配评审（见 §五） | 需 LLM | **是（需 .env key）** |

任务 1、2 是必做（能落地、能救标题）；任务 3 若沙箱无 key 则**只写收窄**（把 91% 主张降级），实验 B 标记为「待 API key」。

## 三、任务 1：收窄（精确到位置）

改动原则：把「超出受控演示 / 观察性分析」的措辞收回到证据能支持的范围。**不动实验、不动主表数字**，只改措辞。

1. **「91% 措辞反应」→「输入表示敏感性」**（Major 2）
   - `latex_acl/sections/01_introduction.tex` 贡献 (ii)：`Blinding reveals a transferable LLM-as-a-judge failure mode (~91% of the apparent effect ...)` → 删 `transferable` 与 `failure mode`，改为 `Blinding reveals an input-representation sensitivity (~91% ...), not a wording-specific effect`。
   - `latex_acl/sections/04_experiments.tex` §5.2：`The judge's reaction to wording explains ~91% of the apparent effect` → `The change in input representation (clean evidence list vs. full dialogue, which includes but is not limited to wording) explains ~91%`。句末 `The blind protocol is a hard requirement, not a nicety.` 可保留（这是协议建议，不超证据）。

2. **「illustrative upper bound」→「configuration-dependent estimate」**（Minor 3；依据：G3 = +39.00 > +35.93，故 +35.93 不是上界）
   - `latex_acl/main.tex` 摘要、Limitations。
   - `latex_acl/sections/04_experiments.tex` §5.3、Table 3 caption（`illustrative upper bound set by the LLM judge's semantics` 处）、§5.5 末句。
   - `latex_acl/sections/appendix_details.tex` 附录 I 第 6 条。
   - 全文 grep `illustrative upper bound`，逐处替换（保留「magnitude 依赖 LLM judge 语义、无非 LLM 锚」这层含义）。

3. **Discussion 绝对化表述收窄**（Minor 3）
   - `latex_acl/sections/05_discussion.tex` 段 1：`reports an accuracy that would not survive the interview it pretends to replace` → 收窄为 `may report an accuracy that would not transfer to the interview it evaluates`（避免「endpoint accuracy would not survive」的强断言）。
   - 段 2：`One question therefore decides whether a clinician should worry about phrasing or a benchmark can ignore it.` → 收窄为 `One question therefore suggests where a clinician should worry most about phrasing and where a benchmark can most afford to ignore it.`（去掉「decides」的普遍决策规则语气）。

4. **「elicit」因果措辞→关联**（Minor 1）
   - `latex_acl/sections/03_pilot_study.tex` §3.1：open/leading questions `elicit` → `are associated with`（MTS-Dialog 是观察性语料，混合模型只控对话内相关）。

5. **「Only disclosure affects」→「未检测到」**（Minor 2）
   - `latex_acl/sections/04_experiments.tex` §5.1 末句：`Thus ask-only evidence is the load-bearing channel to diagnosis.` 前一句把「only disclosure affects accuracy」改写为 `We detect no comparably sized accuracy effect through the other outlets (each within 1 point of open); no equivalence test is run, so this is a failure to detect rather than a proven null.`

6. **新颖性「first」收窄**（Minor 4；附录 G 表 11 已列 SAPS 按有效/无效询问调披露、Liu et al. 隐式用询问质量）
   - `latex_acl/sections/02_related_work.tex` 与 `01_introduction.tex` 中「first / 首次把问法纳入披露函数」→ 收窄为「first to make question wording an **explicit, multidimensional, experimentally controlled** input to the disclosure function」。
   - `latex_acl/main.tex` 摘要 `the first patient simulator to incorporate how the question is asked into the disclosure function` → 同义收窄（加 explicit/multidimensional/controlled 限定）。

验收：上述替换后，`only where / transferable / illustrative upper bound / failure mode / endpoint accuracy would not survive / one question therefore decides` 在正文 grep 归零（内部 figure label `fig:boundary` 与 `figs/fig_boundary.pdf` 文件名**不动**，那是图内 caption 已改为「gated by concealability」、标签命名遗留，不影响读者）。

## 四、任务 2：实验 A —— 阈值放大隔离（Δ(k) 曲线，零 LLM）

### 目标

直接回应 Major 1：证明「阈值是放大器」——在**同一家族、同一披露分布**下，措辞效应 Δ 作为诊断阈值 k 的函数，在**真实阈值（substance-use ≥2/11）处最大**，远离则单调衰减。这是审稿人建议 1 的干净实现（只操纵诊断规则）。

### 核心设计

- 病例：`data/p2self_d48_deep.json` 中 substance-use 家族 **297 例**（`category == "substance_use_disorder"`），每条含 `gold.criterion_map`（判据→fact id + `source` + `core_rank`），11 个判据。
- 披露分布（固定不变，两臂）：
  - open 臂：披露率取论文已报告的 1.0000（全部关键事实披露）。
  - leading 臂：披露率取 0.4426（论文主表 leading 敏感史披露率）。
  - 若要更忠实 PhrSim 采样路径：用 `src/latent_hide.sample_latent_hide`（零 LLM，按 slot 锚定概率抽 latent_hide）+ 每事实按臂披露率独立判定是否披露；**两臂只差披露率，病例、判据、隐瞒先验完全相同**。
- 操纵（唯一变量）：诊断阈值 k = 1..11，规则「≥k 个判据满足 → 阳性」。
- 度量：对每个 k，算 Δ(k) = acc_open(k) − acc_leading(k)（open/leading 两臂判阳率之差，即诊断翻转度）。
- 判定基准：把 k=2（真实 DSM-5 ≥2/11）作为锚；预期 Δ(2) 是峰值，k 远离 2 时 Δ 单调下降（k 太小 → 措辞不足以把判据数压到 k 以下；k 太大 → open 也够不到）。同时报告 Δ 达到最大的 k 是否就是真实阈值。

### 复用与参照

- 规则计数逻辑照抄 `scripts/d63_m3_rule_counter.py` 的 `rule_positive` / `met_criteria`（substance ≥2/11；本单只针对 substance 家族，behavioral ≥3 与 bulimia 合取**不在**本实验 A 范围，避免再次混入家族差异）。
- 判据满足的定义与 D-63 一致：`criterion_map` 中该判据的全部 facts 都在披露 fact 集里才算满足。
- 与附录 E dose decomposition（Table，k concealed → marginal drop）口径对齐：本实验把「k 条被隐瞒」映射到「两臂不同披露率下的判据数分布」。

### 硬判据

- 峰值：Δ(k) 在 k=2 附近最大（或至少 k=2 显著高于 k=1 与 k≥4 的两端）。
- 单调性：Δ 随 |k−2| 增大而下降（可画 Δ(k) 曲线图，Fig 样式对齐 `latex_acl/figs/fig_threshold.pdf` 的 TNR 字体）。
- 零编造：所有数字从病例 criterion_map + 披露采样逐例重算，汇总 json 可复现。

### 交付

- `outputs/d126_threshold_isolation/threshold_isolation.json`：每个 k 的 acc_open/acc_leading/Δ(k)，附采样种子与披露率参数。
- 一张 Δ(k) 曲线图（SVG/PDF，可并入附录 E 或 §5.4）。
- `docs/d126_threshold_isolation_results.md`：结果表 + 一句话结论（阈值处 Δ 是否最大、真实阈值是否被独立定位）。

## 五、任务 3：实验 B —— 表示匹配评审（需 LLM，缺 key 则暂缓）

### 目标

回应 Major 2：把「清洁列表 vs 完整对话」的混合输入差异拆开，隔离「措辞」本身。

### 设计（二选一，优先 1）

1. **仅增删问题**：同一批证据（同一份已披露证据），两个评审变体——A 只给清洁证据列表；B 给「清洁证据列表 + 附上引导性/开放式问题的原文（不改变证据本身）」。两者证据完全相同，唯一差是问题措辞可见性。跨 4 个评审模型（qwen-max / qwen-plus / deepseek-chat / glm-4-plus）重复，报告 Δ 的模型间一致性。
2. **反事实改写**：同一完整对话，仅把问题改写成中性措辞（反事实），其余（患者原话、含糊、否认）不变。

### 硬判据

- 若 B 的 Δ 显著、且跨模型方向一致，才支持「措辞特异性评审偏置」；否则只写「输入表示敏感性」，维持任务 1 的收窄版表述。
- 跨模型重复是审稿人明确要求（否则不足以说「可迁移」）。

### 依赖

需要 `.env`（QWEN/DEEPSEEK/GLM key）。当前沙箱 `medphrasing-bench/.env` 不存在。**执行 Agent 若拿到 key 则跑；拿不到则本任务只落地任务 1 的收窄版表述，并在 results 里注明「实验 B 待 key」。**

## 六、红线（不得触碰）

1. 主表 Table 3 已填数字、摘要/正文的 headline 数字（+35.93 / +1.46 / +28.75 / +3.75 / +14.38 / +55.78 / +39.00 等）**不回改**——本单是补证据 + 收窄措辞，不是重跑主实验。
2. 病例 `criterion_map`、判据阈值（≥2/11 / ≥3 / 合取）、隐瞒先验（0.37/0.24/0.16）**零改动**。
3. 数字零编造：新数字必须从落盘 json 逐例重算。
4. 不动 `latex_acl/figs/fig_boundary.pdf` 文件名与 `fig:boundary` label（图内文字已合规）。

## 七、交付物汇总

1. `docs/d126_threshold_isolation_results.md`（实验 A 结果 + 任务 1 收窄清单 + 任务 3 状态）
2. `outputs/d126_threshold_isolation/*.json` + Δ(k) 曲线图
3. 修改后的 `latex_acl/`（任务 1 的 tex 改动，编译后正文仍 8 页、0 Overfull）
4. 若实验 B 可跑：`outputs/d126_representation_matched/*` + 对应结果段落

## 八、诚实预期

- 实验 A 是**算术演示**，最坏情况下 Δ(k) 峰值可能不在 k=2 而在相邻 k（因披露率参数化的具体形态）——若如此，如实报告「峰值偏离真实阈值」，这本身仍是「阈值位置由标准决定」的佐证，并写进 rebuttal 不粉饰。
- 实验 A 用零 LLM 采样替代 LLM 对话，属「披露分布固定 + 只变规则」的干净对照，**不声称**复制了完整对话；结果定位为「阈值作为放大器」的机制证据，与正文「断点位置」证据互补。
