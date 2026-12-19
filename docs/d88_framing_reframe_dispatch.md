# D-88 派单：贡献 framing 重构（工具 → 洞见，纯写作）

## 背景

主控担忧「贡献定位与主流 ML 会议（ICML）的期待不一致」。复核摘要/引言后定位到真实病灶：

> **不是缺 ML 贡献，而是贡献排序把 domain 工具（PhrSim）放在最前、把 ML 洞见（endpoint-only 盲区 + ECT 阈值机制）压在最后，定位句也落在「instrument」。**

本单做一次 framing 重构：把重心从「工具」移到「洞见」，PhrSim / IQE 降为「使洞见可测量的手段」。**纯写作：不动实验、不改数字、不动核心主张。**

---

## 改动 1（核心）：引言贡献列表重排（§1 当前 L36 的 (i)(ii)(iii)）

当前顺序：(i) PhrSim 工具 → (ii) IQE 任务 → (iii) boundary+ECT 机制。

改为**洞见当头**，顺序变为「测量洞见 → 机制 → 工具」。英文参考如下（论文侧可润色，但语义与顺序不得偏离）：

> \textbf{(i)} A \emph{measurement finding} about interactive LLM evaluation: endpoint-only scoring hides how an agent's questioning shapes what it can learn; we isolate this blind spot and quantify it as a boundary---phrasing moves the final answer only for disorders whose criteria are the behaviors themselves, not for those diagnosed from objective findings.
> \textbf{(ii)} A \emph{mechanism}: this boundary is a threshold in sequential evidence accumulation (\textbf{ECT})---an arithmetic property of count-based criteria, so the vulnerability sits in the decision standard, not the model.
> \textbf{(iii)} The \emph{instrument} that makes (i)--(ii) measurable and reproducible: \textbf{PhrSim}, whose disclosure function is estimated from a 5{,}325-pair corpus with rates and directions anchored to surveys and audio studies, and the \textbf{IQE} task, which closes the chain with a blind judge.

要点：
- (i) 落在「endpoint-only 评测盲区 + 边界量化」，与 Discussion 已有的 Implication for ML evaluation practice 段呼应但**不重复**（那段讲 practice 建议，这段讲 claim 定位）。
- (ii) 落在 ECT 阈值机制，重音见改动 3。
- (iii) 把 PhrSim 与 IQE 合并为「使 (i)(ii) 可测量/可复现的工具」，不再单独占据贡献前两位。

## 改动 2：定位句重写（§1 当前 L38）

当前：

> Our goal is not to build a model that diagnoses better, but to provide an instrument that measures where questioning matters.

改为（claim 当头，instrument 降为工具从句；保留「not a better model」的诚实）：

> Our contribution is a claim about interactive LLM decision-making, not a better model: PhrSim and IQE are the instruments that make the claim measurable.

## 改动 3：ECT 表述重音

当前 ECT 的表述重心在「behavior-defined disorders are diagnosed by counting symptom criteria」（DSM-5 医学特性）。在**保留医学事实**的前提下，把重音从「DSM-5 的医学特性」移到「计数型决策标准的通性」——DSM-5 只是「计数型标准」的一个实例，任何靠阈值计数的决策标准都有这个脆弱点。这才是 ML 普适性的来源。

落点：
- 引言贡献 (ii) 已承载（见改动 1，用「threshold in sequential evidence accumulation」+「arithmetic property of count-based criteria」）。
- 摘要：若 ICML 摘要字数放得下，可在 ECT 命名句后补半句 ``---a threshold in sequential evidence accumulation rather than a medical idiosyncrasy``；放不下则**摘要不动**，由论文侧判断。

---

## 红线

1. **禁改任何数字**（+35.93 / +1.46 / p 值 / 5{,}325 对 / +28.75 / +55.78 / +39.00 等一律不动）。
2. **核心主张不动摇**：措辞改变披露的质 → 只有披露量传导 → 边界可隐瞒性 → 机制 ECT。framing 只改「怎么排序、怎么措辞」，不改「内容真假」。
3. **不得为了贴近 ML 而新增虚假术语包装**（如「emergent ability」「phase transition」「reward hacking」等）：ECT 是计数型标准的算术属性，这是诚实内核，必须保留。
4. **正文 ≤8 页**；重编译干净，无 undefined citation、Overfull 无新增。
5. Discussion 已有的 Implication for ML evaluation practice 段**保留不动**；引言 (i) 与它呼应但不逐句重复。
6. 只改 framing 相关处，不得顺手改其他段落、其他 So what、其他表格。

## 验收标准

- (i)(ii)(iii) 顺序变为「洞见 → 机制 → 工具」，PhrSim 不再排贡献第一。
- 定位句主语是 claim/contribution，instrument 降为从句。
- ECT 表述保留「算术属性 / 计数型标准」的诚实内核，未包装成虚假 ML 术语。
- 数字零改动、核心主张未动摇、正文 ≤8 页。

## 交付

`docs/d88_framing_reframe_changelog.md`：逐处改动 + 重编译页数 + Overfull/undefined 检查结果。
