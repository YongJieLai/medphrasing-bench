# D-83 派单：采纳外部审稿建议的 6 项返修（写作 + 预测矩阵补算 + 病人 backbone 复现）

## 背景

外部给出了一份论文诊断（资料库《论文诊断与新Idea清单》）。主控已逐条客观复核，结论：**6 条值得采纳**（其中 takeaway 三处为原 D-82 派单，因编号撞车未执行，本单并入）。本单把 6 条一次性做完。

采纳清单（按性质分组）：

| # | 内容 | 性质 | 归属 |
|---|---|---|---|
| A | 实验章三处补 So what takeaway | 写作 | 论文侧 |
| B | §4.5 uniform 措辞软化（p=0.906 严谨读法） | 写作 | 论文侧 |
| C | Discussion 补一段 ML so-what（benchmark 分层） | 写作 | 论文侧 |
| D | §4.4 补一句 scope 声明（只做羞耻话题） | 写作 | 论文侧 |
| E | 疾病级预测矩阵（逐疾病预测翻/平 + 命中率） | 数据整理 | 执行侧先做 → 论文侧成文 |
| F | 病人 backbone 复现（换 patient 模型重跑主对比） | 实验 | 执行侧先做 → 论文侧成文 |

---

## 任务 A：实验章三处补 So what takeaway（原 D-82 并入）

在 `latex/sections/04_experiments.tex` 三处锚点句**之后**追加定稿英文（逐字，不改写；保留原段落文字）：

### A-1 §4.2 stage one 末尾

- 锚点句：`This is \textbf{effect-outlet specificity}, not a simulator defect: only the disclosure outlet carries diagnostic weight.`
- 追加：`\emph{So what: phrasing changes disclosure along four qualities, but the diagnosis reads only the disclosure rate---the other three outlets are real effects that die at the process layer.}`

### A-2 §4.4 器质平坦段末尾

- 锚点句：`... the etiology layer is even \emph{reversed} ($-0.0169$).`
- 追加：`\emph{So what: the boundary is drawn by whether the key evidence is concealable, not by disease ontology---so it transfers as a criterion, not as a fact about the few disorders we measured.}`

### A-3 §4.5 "阈值是标准结构属性"段末尾

- 锚点句：`This shows the threshold is a property of the criterion structure, not of the LLM judge's semantics.`
- 追加：`\emph{So what: the threshold is an arithmetic property of the diagnostic criterion, not a quirk of the LLM judge---a zero-semantics rule counter breaks at the same line, so the vulnerability sits in the standard, not the model.}`

## 任务 B：§4.5 uniform 措辞软化

**只改一句**（§4.5 当前末句）：

- 原文：`The suppression is approximately uniform, not targeted.`
- 改为：`The suppression is therefore \emph{non-selective} rather than targeted; the positive case for uniformity rests on the count-dependence of the direct-deletion experiment below.`

理由：p=0.906 只能支持「无证据选择性」，不能支持「是均匀的」；「均匀」的正面证据是后续前瞻删除实验的 count-dependence（accuracy 只依赖丢失事实的**数量** $k$，不依赖**哪些**）。**全文 `uniform suppression` 术语保留**（§1、§4.5 结尾 So what、conclusion 均不动），因该术语有前瞻删除 + 规则计数器两条独立证据支撑，不单靠 p=0.906。

## 任务 C：Discussion 补一段 ML so-what

在 `latex/sections/05_discussion.tex` 现有段落之后，新增一段（要点如下，论文侧润色成英文，≤5 句）：

> 对 ML 评测实践的含义：endpoint-only 的医学 LLM 评测（只看最终诊断准确率）会**抹平措辞敏感性的结构差异**——一个模型在行为定义疾病上因措辞差而漏诊，在聚合准确率里看不出来。因此医学问诊能力的 benchmark 应**按疾病本体论（行为定义 / 器质）分层报告**，并记录提问措辞；否则会系统性高估或低估模型真实的信息收集能力。同理，对 clinical inquiry agent 的 reward shaping 若只奖励最终诊断正确，会诱导 agent 走最省事的提问（leading / closed），因为边界外（器质）措辞不影响得分——但边界内（行为定义）措辞是承重变量。

## 任务 D：§4.4 补 scope 声明

在 §4.4 开头段（`The naive hypothesis---that phrasing moves diagnosis uniformly---fails here.` 之后）加一句（英文，≤2 句）：

> 本论文 scope 限定在羞耻敏感病史（物质使用、性史、进食行为、行为成瘾）；Callon 2016b 显示非羞耻话题上措辞效应**方向反转**（3.8×），我们将其留在 future work。

（这句的目的：让审稿人知道「方向反转」是**主动划定的 scope 边界**，不是遗漏；不新增 claim。）

## 任务 E（执行侧，先做）：疾病级预测矩阵

**目标**：把「效应在我构造的地方」升级为「效应在我**预测**的地方」，回应「定义性重言」指控。产出疾病级「预测翻/平 → 观测翻/平」矩阵 + 命中率。

**算法**（数字必须从落盘 jsonl 逐例重算，报告里给出追溯脚本/片段）：

1. 从当前有效落盘数据（G1=`p2self_d48_deep.json` 或 `d64_main_rerun.tar.gz`/`d65_leading_rerun.tar.gz`；G2=`d69_g2_cleaned.tar.gz`；M1=`d63r_rework.tar.gz`）按**疾病（disorder）**分组。
2. 每疾病算 open arm 准确率 与 leading arm 准确率，得差值 $\Delta_i$。
3. 对照附录 A 本体论分类，标注**先验预测**：关键证据可隐瞒（行为定义 / 历史依赖）→ 预测「翻」；客观 findings backstop（器质）→ 预测「平」。
4. 命中判据（疾病级样本量小，**不做显著性检验**）：预测「翻」且 $\Delta_i > 0$ 计命中；预测「平」且 $|\Delta_i| \le 5$pp 计命中。输出每疾病 $\Delta_i$、预测、观测、命中与否 + 总命中率。

**诚信红线**：不得声称「事前逐疾病预注册」（我们未做）。成文只能表述为「pre-registered 的**可隐瞒性判据**逐疾病推导预测，命中率 X%」——预测依据是判据本身（先验），不是从结果反推。

## 任务 F（论文侧，依赖 E）：预测矩阵成文

1. 新增附录表格（疾病级预测矩阵：disorder / 本体论分类 / 预测 / open acc / leading acc / $\Delta$ / 命中）。
2. §4.4 主发现（三臂梯度段之后）加一句引用：`The pre-registered concealability criterion predicts, disease by disease, which disorders should flip; the observed hit rate is X/X (Appendix X).`
3. 若命中率非 100%，如实报告并解释例外（不得掩盖）。

## 任务 G（执行侧，先做）：病人 backbone 复现

**目标**：回应「只换 clinician 没换 patient」的稳健性缺口。

1. 换 **patient 语言生成层** backbone（现 qwen-flash → 建议 deepseek-chat，跨 vendor，与现有 judge 复用；若 quota 受限用 qwen-plus）。
2. 最小复现集：G1 398 例的 **open + leading 两臂**、G2 137 例的 **open + leading 两臂**（其余 arm 不跑）。
3. 报告：新 backbone 下 G1 open-vs-leading 差、G2 open-vs-leading 差，与主结果（+35.93 / +1.46）对比。
4. **复现目标是方向 + 边界（G1 翻、G2 平），不是 +35.93 精确数值**。若方向复现但数值漂移，如实报告，不改主结果。
5. 先评估 API 成本并回报；若超预算，可只跑 G1 两臂。

## 任务 H（论文侧，依赖 G）：病人 backbone 结果成文

§4.7 加一句（英文，≤3 句）：病人语言生成层换 backbone 后，G1 方向 / G2 平坦是否保持；数值如实。

---

## 红线（全部任务）

1. **禁改任何已对齐数字**（+35.93 / +1.46 / +39.00 / +28.75 / +55.78 / 0.6127 / 0.0865 等一律不动）。
2. **核心论点不得动摇**：措辞改变披露的质、只有披露量传导到诊断、边界由可隐瞒性划定、机制是 ECT。
3. **正文 ≤8 页**；新增附录表格计入附录页，不占正文页。
4. **新增数字必须能从落盘 jsonl 逐例重算**，报告给出追溯脚本；执行侧不得只报汇总数字。
5. 任务 A 三处 takeaway 用定稿英文**逐字**插入，不扩写、不增删要点。
6. 任务 B **只改那一句**，`uniform suppression` 术语全文保留。
7. 任务 E 不得声称「事前预注册」，措辞遵守诚信红线。
8. 中/英文 markdown 若有同步版本一并更新；latex 主源优先正确。改完重编译，无 undefined citation、Overfull 无新增。

## 验收标准

- 任务 A/B/C/D：四处在指定位置、措辞符合上述定稿/要点；数字与原文零改动。
- 任务 E/F：预测矩阵每疾病数据可追溯落盘 jsonl；命中率如实；措辞无「事前预注册」。
- 任务 G/H：病人 backbone 复现方向/边界保持，数值如实，不改主结果。
- 正文 ≤8 页，重编译干净。

## 交付

- 执行侧：`docs/d83_prediction_matrix_results.md`（E 的逐疾病数据 + 追溯脚本）、`docs/d83_patient_backbone_results.md`（G 的结果 + 成本）。
- 论文侧：`docs/d83_paper_side_changelog.md`（A–D、F、H 的逐处改动 + 重编译页数/Overfull 检查）。
