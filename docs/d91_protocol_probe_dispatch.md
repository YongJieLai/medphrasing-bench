# D-91 派单：受控探针定位 + 评测协议落文 + 正文压缩 9→8 页（ACL 版主线）

## 背景

论文已迁移 ACL 版（`latex_acl/`，D-89/D-90），framing 重构（D-88）已把贡献重心从「工具」移到「洞见」。但仍有两条线未收口：

1. **定位未显式化**：论文实质是「受控探针（controlled probe）」，但全文没有一句 CheckList/Benchmark-Profiling 式的定位声明，审稿人会误以为这是能力评估 benchmark。
2. **协议未落文**：Discussion 里的「Implication for ML evaluation practice」只有定性描述，没有命名、没有可执行步骤，也缺一个定量的「聚合 vs 分层」信息增益证据。
3. **正文仍 9 页**（D-90 停下回传），需授权文字精简压回 8 页。

本单把这三件事一次性收口，全部为**纯写作 + 一个数据整理**，零新实验。

---

## 任务 A：受控探针定位声明（一句话，纯写作）

在引言贡献段或 Discussion 首段，加一句定位声明（要点固定，论文侧润色成英文，≤2 句）：

> PhrSim / IQE 是一个**受控探针（controlled probe）**，不是能力评估 benchmark：它隔离「提问措辞」这一个变量，用来定位一个边界和一个机制，**不用于给模型排名**。

写作要求：
- 必须出现 `controlled probe` 与 `not ... rank`（或 `not intended to rank models`）两个关键信息。
- 落点建议：Discussion 首段（D-88 重构后已有 "instrument measures where questioning matters" 的位置附近），或引言贡献 (i) 处。
- 不新增引用、不新增 claim，只是把已有的「instrument」定位说得更明确。

## 任务 B：评测协议落文（命名 + 三步，纯写作）

把 Discussion 的 "Implication for ML evaluation practice" 段，从「implication」升级为「protocol」。

**协议命名**（主控定稿，务实不造缩写）：
- 首选：**ontology-stratified, wording-aware evaluation protocol**（本体论分层 + 措辞感知评测协议）
- 全文首次出现时给全名，之后可简称 "the protocol"。

**三步**（可执行步骤，每条 1 句）：

| 步骤 | 要求 | 对应 IQE 组件 |
|---|---|---|
| Step 1 分层（stratify） | 不报单一聚合准确率，按「行为定义 vs 器质」分两层分别报告 | G1/G2 分池 |
| Step 2 固定措辞（control wording） | 提问措辞（open/closed/leading）作为受控变量记录，因为它在行为定义层是承重变量 | QSM 记录 how |
| Step 3 盲评（blind judge） | 最终诊断由「只看披露证据、不看措辞」的法官判定 | blind judge |

**证据挂靠**（协议为什么必须存在的论据，写在协议段内或紧邻）：
- 边界 +35.93 vs +1.46 → Step 1 分层必要性的证据；
- 机制 ECT + 零语义规则计数器 +55.78 → Step 2 固定措辞必要性的证据；
- endpoint-only 盲区 → 协议总动机。

## 任务 C：聚合 vs 分层定量对比（数据整理，执行侧先算）

**目标**：给 Step 1（分层）一个定量铁证——证明「只看聚合准确率会抹平措辞翻转的结构」。

**算法**（执行侧从落盘 jsonl 合并重算，不要直接采信本单给的参考值）：

1. G1 取 `data/d64_main_rerun.tar.gz`（open 臂）与 `data/d65_leading_rerun.tar.gz`（leading 臂）的 G1 对话，逐 case_id 重算 open/leading 正确数。
2. G2 取 `data/d69_g2_cleaned.tar.gz` 的 137 例，重算 open/leading 正确数。
3. 合并 G1+G2 得「聚合」口径：聚合 open 正确数 / leading 正确数 / 总数 / Δ。
4. 输出一张三行对比：分层 G1 的 Δ、分层 G2 的 Δ、聚合的 Δ。

**主控参考值（供执行侧核对，不代表采信）**：
- G1：open 396/398，leading 253/398，Δ +35.93
- G2：open 129/137，leading 127/137，Δ +1.46
- 聚合：open 525/535，leading 380/535，Δ +27.10

**诚信红线**：这 535 例的 G1/G2 分池数字此前已逐例验证，聚合只是合并口径，**不是新实验、不是新 claim**。执行侧报告里必须给出追溯脚本，并明确「聚合 = 分层两池的并集，非独立样本」。

## 任务 D：downstream 重要性证据升格（纯写作）

把两条真实临床引用从「动机背景」升格为「这个诊断为什么在真实世界重要」的证据，接到协议段之后或 Discussion 的 so-what 处：

- **Beckman & Frankel**（真实录音 74 例，医生 69% 打断患者致信息丢失）；
- **Callon 2016**（真实 HIV 患者录音 162 例，open vs leading 的披露差 100% vs 22%）。

写作要求：
- **不新增引用**，只把已有的这两条（引言已有引用）重新组织到「downstream importance」落点。
- 作用是回答审稿人必问的「你诊断出的失败模式在下游重不重要」——这两条证明「措辞→披露→诊断」是真实临床现象，不是模拟器造出来的。

## 任务 E：正文压缩 9→8 页（授权文字精简）

**授权**：在「不删实验、不删数字、不删承重结论」前提下，对 §4（必要时含 §5）的**重复性表述**做文字瘦身。

**方向**（论文侧判断具体删点，主控只给方向）：
- §4 多处重复重申「effect-outlet specificity」「concealability not disease ontology」「ECT 阈值」等结论性表述，可合并同类项；
- 承重内容（图 2/图 3、tab:dose、ECT 三段、§4.4 主发现、G1/G2/G3 全部数字、三处 So what takeaway）**一律不动**。

**目标**：正文 §1–§6 ≤ 8 页。D-90 实测仍超约 33 行，本单任务 A–D 还会新增约 8–12 行，故需净压缩约 40+ 行。

**优先级**：先做任务 A–D（内容），再统一压缩到 8 页；若压缩到红线边界仍差几行，**停下回传**「卡在哪、还差几行」，不擅自删承重内容。

---

## 红线（全部任务）

1. **禁改任何数字与结论**（+35.93 / +1.46 / +39.00 / +28.75 / +55.78 / 0.6127 / 0.0865 / p 值等一律不动）。
2. **核心主张不得动摇**：措辞改变披露的质 → 只有披露量传导到诊断 → 边界由可隐瞒性划定 → 机制 ECT。
3. **协议只做「收编」**：把已躺在论文里的盲区 + 分层/措辞/盲评 + 边界机制，拧成一个有名字、有三步的协议；**不引入新 claim、新实验、新术语品牌**。
4. **本轮只改 `latex_acl/`**，ICML 版 `latex/` 冻结不动（作为保底）。
5. 正文 ≤8 页；重编译 Overfull 无新增、undefined citation 归零。
6. 任务 A 定位声明、任务 B 协议命名与三步，用主控定稿的英文关键词（`controlled probe` / `not ... rank` / `ontology-stratified, wording-aware` / 三步），不得改写语义、不得新增缩写品牌。

## 验收标准

- 任务 A：定位声明出现 `controlled probe` + `not ... rank`，位置合理。
- 任务 B：协议有命名 + 三步，每步 1 句，证据挂靠正确。
- 任务 C：聚合 Δ 从落盘 jsonl 可重算，与参考值 +27.10 一致（或给出精确值并说明差异）；报告带追溯脚本。
- 任务 D：Beckman/Callon 两条升格到 downstream 落点，无新增引用。
- 任务 E：正文 §1–§6 ≤ 8 页，承重内容零移动，数字零改动。
- 全篇 grep：无 `held-out` / `hit rate` / `17/17` / `prediction matrix` / `100%命中` 等已废弃字样（D-86 红线延续）。

## 交付

- 执行侧：`docs/d91_aggregate_vs_stratified_results.md`（任务 C 的逐 case_id 重算 + 追溯脚本 + 聚合三行表）。
- 论文侧：`docs/d91_protocol_probe_changelog.md`（任务 A/B/D/E 逐处改动 + 重编译页数 + Overfull/undefined 检查）。
