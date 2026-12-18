# D-86 论文侧返修 changelog

## 任务完成总览

| 任务 | 状态 | 位置 |
|---|---|---|
| 任务 1：三处 So what takeaway | ✅ 逐字插入 | `04_experiments.tex` L40 / L65 / L107 |
| 任务 2：§4.5 uniform 软化 | ✅ 只改一句 | `04_experiments.tex` L75 |
| 任务 3：Discussion ML so-what | ✅ 新增一段（3 句） | `05_discussion.tex` L5 |
| 任务 4：scope 声明 + Callon 提正文 | ✅ | `04_experiments.tex` L50 |
| 任务 5：病人 backbone 成文 | ✅ | `04_experiments.tex` L119 |
| 任务 6：撤 held-out 与预测矩阵痕迹 | ✅ 确认干净 | 全文 grep 见下 |

---

## 任务 1：三处 So what takeaway（逐字插入，不扩写）

### 1-1 §4.2 stage one 末尾（`04_experiments.tex` L40 行尾）
- **锚点句**：`This is \textbf{effect-outlet specificity}, not a simulator defect: only the disclosure outlet carries diagnostic weight.`
- **追加（逐字）**：`\emph{So what: phrasing changes disclosure along four qualities, but the diagnosis reads only the disclosure rate---the other three outlets are real effects that die at the process layer.}`

### 1-2 §4.4 器质平坦段末尾（`04_experiments.tex` L65 行尾）
- **锚点句**：`the etiology layer is even \emph{reversed} ($-0.0169$).`
- **追加（逐字）**：`\emph{So what: the boundary is drawn by whether the key evidence is concealable, not by disease ontology---so it transfers as a criterion, not as a fact about the few disorders we measured.}`

### 1-3 §4.5「阈值是标准结构属性」段末尾（`04_experiments.tex` L107 行尾）
- **锚点句**：`This shows the threshold is a property of the criterion structure, not of the LLM judge's semantics.`
- **追加（逐字）**：`\emph{So what: the threshold is an arithmetic property of the diagnostic criterion, not a quirk of the LLM judge---a zero-semantics rule counter breaks at the same line, so the vulnerability sits in the standard, not the model.}`

---

## 任务 2：§4.5 uniform 措辞软化（`04_experiments.tex` L75）

- **改动前**：`The suppression is approximately uniform, not targeted.`
- **改动后**：`The suppression is therefore \emph{non-selective} rather than targeted; the positive case for uniformity rests on the count-dependence of the direct-deletion experiment below.`
- **术语保留**：`uniform suppression` 在 §1 贡献、§4.5 结尾 So what（`the mechanism is uniform suppression $\times$ ECT`）、Conclusion（`Uniform suppression $\times$ threshold breaking`）均未动。

---

## 任务 3：Discussion 补 ML so-what 段（`05_discussion.tex` L5，新增）

在现有段落之后新增一段（3 句，≤5 句要求）：

> **Implication for ML evaluation practice.** Endpoint-only evaluation erases wording-sensitivity structure: a model that misses behavior-defined diagnoses through its questioning looks no worse in aggregate. Benchmarks should therefore report *stratified by disease ontology* and record questioning wording, or they will mis-estimate true information-gathering ability. Rewarding only the final correct diagnosis likewise drives inquiry agents toward the cheapest questioning (leading or closed): outside the boundary wording does not move the score, but inside it wording is the load-bearing variable.

---

## 任务 4：scope 声明 + Callon 方向反转提正文（`04_experiments.tex` L50）

在 §4.4 开头段 `The naive hypothesis---that phrasing moves diagnosis uniformly---fails here.` 之后插入一句（≤2 句），融合 scope 限定 + Callon 2016b 方向反转 3.8×（外部证据）留 future work：

> Our scope is shame-sensitive history (substance use, sexual history, eating, behavioral addiction); on non-shame topics the phrasing effect *reverses*---negatively-framed questions 3.8× more likely elicit accurate disclosure of antiretroviral non-adherence~\cite{callon2016aids}---which we leave to future work.

- §3.1 Methods 的 Callon 文献锚定原句**保留不动**（`for non-shame topics the direction reverses, with negatively-framed questions 3.8$\times$ more likely to elicit accurate disclosure of antiretroviral non-adherence~\cite{callon2016aids}`），Callon 在 Methods 与 Experiments 各出现一次，符合「提到正文」要求。
- 未新增「证据链统领段」、未写自我辩护措辞，反重言仅此一处 Callon 提正文动作。

---

## 任务 5：病人 backbone 结果成文（`04_experiments.tex` L119）

新增一句（≤3 句），数值如实（+34.92 / 0.00，未改主结果）：

> Switching the *patient* rendering backbone from qwen-flash to deepseek-chat (cross-vendor), holding clinician, discriminator, and judge fixed, keeps the direction and boundary intact---the behavior-defined side still flips (+34.92, 141:2) and the organic side stays flat (0.00, 1:1)---so the effect is not a patient-model artifact.

---

## 任务 6：撤 held-out 与预测矩阵全部痕迹（确认干净，无需删除）

latex 全文（`main.tex` + `sections/`）grep 结果：

| 违禁词 | 命中 |
|---|---|
| held-out / held out / heldout | 0 |
| hit rate / hit-rate | 0 |
| 17/17 | 0 |
| prediction / prediction matrix | 0 |
| pre-registered | **2**（均为 G1/G2 主对比的合法预注册，非 held-out 预注册） |
| 100%（命中率语境） | 0（现有 `100%` 均为 Callon 临床锚定披露率、dose-curve 池组成、CoBench 样本量，合法） |

- 无「可瞒证据与器质疾病本体互斥」类 Discussion；无逐疾病方向一致性分解表格。
- 病人 backbone（任务 5）保留——它是换 patient 渲染模型的稳健性检查，非 held-out，不受本清理影响。

---

## 守页压缩说明（正文 ≤8 页）

新增内容（约 21 行）使 §6 Conclusion 一度溢出到第 9 页。为守红线，做了若干「删重复修饰、保留全部数字与论点」的措辞精简：

| 位置 | 压缩动作 |
|---|---|
| §4.7 L119 | 删 judge 复现的 b:c/p 值细节（与 Appendix C 表格重复），保留 headline 数字 |
| §4.5 M4 L109 | 删 p 值/b:c 细节（与 Appendix D 表格重复），保留 +1.26/+6.78/+7.54 |
| §4.5 L96 | 括号缩短 `(per-template drop × cases counts are provided...)` → `(per-template counts in the appendix)` |
| §4.4 L61/L50/L69、§4.2 L38/L42 | 删冗余修饰从句（`whether the evidence is obtainable only by asking and`、`rather than two points`、`since the intermediate points are constructed pools` 等） |
| Discussion L3 | `through a threshold mechanism that is quantitative...` → `through a quantitative, closed, independently-reproduced threshold mechanism`；Liu 文献定语缩短 |
| Conclusion L3 | `sharply bounded disease ontology` → `sharp disease-ontology boundary`；`how questioning shapes diagnosis` → `questioning and diagnosis` |

**所有 headline 数字经 grep 确认零改动**：+35.93（26 处）、+1.46（9 处）、+39.00（4 处）、+28.75（1 处）、+55.78（2 处）、0.6127（1 处）、0.0865（1 处）、6.5×10⁻⁴²（6 处）、0.625（8 处）均保留。

---

## 编译验证

- 正文 §1–§6（含 Conclusion + Future work）**完整落第 8 页**；附录自第 9 页起（Competing Interests / Ethics / Impact / Appendix 在第 9 页）。
- 无 undefined citation；`Overfull = 0`；`bibitem = 60`（60 条参考文献全保留）。
- 总页数 19 页。

---

## ⚠️ 疑点 flag（请主控核实）

任务 5 的病人 backbone G1 数值 **+34.92（141:2, p=1.8×10⁻³⁹）** 与 §4.7 已有的 **qwen-plus judge 复现 +34.92（141:2, p=1.8×10⁻³⁹）**、以及 Appendix C 表格「Judge qwen-plus」行三者**完全一致（效应量、b:c、p 值均同）**。

这可能暗示执行侧 `docs/d83_patient_backbone_results.md` 的 G1 数值与 judge 复现数据存在串味（同一数字被复用于 patient backbone）。论文侧已按派单要求**如实写 +34.92 / 0.00、未擅自改动**，但提请主控核对 `scripts/d83_patient_backbone.py` 的产出，确认 patient backbone 的 G1 真实数值是否为独立测得的 +34.92。
