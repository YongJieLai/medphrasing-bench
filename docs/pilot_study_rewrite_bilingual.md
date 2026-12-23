# Pilot Study 中英双版（重写稿 v3）

> 英文 = 拟写进 `03_pilot_study.tex`；中文 = 同内容直白对照。
> 表格 `tab:h1h5` 数字零改动。

---

## 英文版

\section{Pilot Study}

This section establishes two premises the rest of the paper builds on. First, how a clinician asks changes what a patient discloses. Second, it does so only where the evidence can be concealed.

\subsection{Phrasing Moves Disclosure}

\noindent\textbf{Question wording changes what a patient discloses, and the change is measurable in real clinician--patient dialogue.}

We annotated 5{,}325 doctor-question/patient-answer pairs drawn from 1{,}501 clinician-authored conversations (MTS-Dialog). For each pair we labeled the doctor's wording along four dimensions, openness, leadingness, multi-barreledness, and follow-up depth, and the patient's answer along four response properties, how much information it carries, its relevance, its definiteness, and its completeness (encoder agreement $\mathrm{AC1} \ge 0.77$, Appendix~H). The wording labels predict the response properties (Table~\ref{tab:h1h5}): open questions carry more information than closed ones ($1.32 \to 2.48$ units), spill over more often ($4.9\% \to 13.2\%$), leading questions pull more bare agreement ($14.2\% \to 51.6\%$), multi-barreled questions leave more sub-questions unanswered ($2.8\% \to 8.0\%$), and deeper follow-up gets more exact answers ($23.2\% \to 74.6\%$). All five contrasts are significant under a mixed-effects model that accounts for within-dialogue correlation.

\noindent\textbf{Takeaway 1.} Question wording drives disclosure along several dimensions at once, measurable in real dialogue.

\subsection{But Only Where Evidence Is Concealable}

\noindent\textbf{The effect does not travel through language in general: it travels through evidence a patient can withhold.}

Evidence splits into two kinds. Some a patient can withhold, because only asking can obtain it; other evidence, a lab result or an image, the patient cannot hide. The withholding is common: population surveys put concealment at 0.37 for substance use and 0.24 for sexual history (Section~4.1), and five clinicians, blind to the hypothesis, agreed across 30 vignettes that evidence is withheld whenever only asking can obtain it, even when the topic is not shame-sensitive (paired $t(4) = 9.05$, $p = 0.0008$; Appendix~L).

Wording acts on the first kind and not the second. Callon's audio recordings show the two directions directly: on shame topics, open and normalizing questions elicit disclosure while leading questions suppress it, whereas on non-shame topics the direction reverses, with negatively-framed questions $3.8\times$ more likely to elicit accurate disclosure (Section~4.1). The same wording dimension flips its effect as the evidence changes, so what wording moves is concealability, not language itself.

This is why the variable is easy to miss. Where the decisive evidence is objective, wording has nothing to move, so an evaluation that ignores wording looks harmless. Wording becomes decisive only where the diagnosis rests on what asking alone can obtain.

\noindent\textbf{Takeaway 2.} Wording moves disclosure through concealable evidence, so it is invisible in objective cases and decisive in ask-only cases.

\subsection{The Evaluation Gap}

These two premises leave a gap. An evaluation that ignores wording will be right where the evidence is objective and wrong where it is ask-only. No existing patient simulator lets wording enter the function that decides what to disclose (Section~2). We therefore build PhrSim, whose disclosure function keys on wording, and read the chain with a blind judge that sees only the disclosed evidence, never the wording. The rest of the paper measures where wording changes the diagnosis and where it does not.

---

## 中文版

**第三章　预研究（Pilot Study）**

这一章确立全文依赖的两个前提。第一，医生怎么问，会改变病人披露什么。第二，这种改变只发生在证据能被隐瞒的地方。

**3.1　提问推动披露**

**提问措辞会改变病人披露什么，而且这个改变在真实医患对话里可测量。**

我们标注了 5,325 对"医生提问—病人回答"（取自 1,501 段医生撰写的对话，MTS-Dialog）。对每一对，我们给医生的问话沿四个维度打措辞标签——开放度、引导性、复合性、追问深度，给病人的回答沿四个属性打反映标签——信息量、相关性、确切性、完整性（编码一致性 AC1≥0.77，附录 H）。措辞标签能预测反映属性（表 1）：开放问题比封闭问题携带更多信息（1.32→2.48 个信息单元）、更常外溢（4.9%→13.2%）；引导问题引出更多纯附和（14.2%→51.6%）；复合问题留下更多漏答（2.8%→8.0%）；更深的追问得到更确切的回答（23.2%→74.6%）。五个对比在控制对话内相关的混合效应模型下全部显著。

**Takeaway 1.** 提问措辞同时沿多个维度推动披露，且在真实对话里可测量。

**3.2　但只在证据可被隐瞒的地方**

**这个效应走的不是语言本身，而是"病人能隐瞒的证据"。**

证据分两类。一类病人能隐瞒——因为只有问才能拿到；另一类病人藏不住——化验结果、影像。这种隐瞒很普遍：人口调查给出物质使用隐瞒率 0.37、性史隐瞒率 0.24（§4.1）；五位对假设不知情的医生评了 30 个病例，一致同意：只要证据只能靠问获得、就会被扣留，即使话题并不羞耻敏感（配对 t(4)=9.05，p=0.0008；附录 L）。

措辞作用于第一类，不作用于第二类。Callon 的录音研究直接展示了这两个方向：在羞耻话题上，开放和正常化提问引出披露、引导提问压制披露；而在非羞耻话题上，方向反转——否定框架的提问有 3.8 倍概率引出准确披露（§4.1）。同一个措辞维度，随证据类型改变而翻转效果——所以措辞推动的是**可隐瞒性**，不是语言本身。

这也解释了为什么这个变量容易被忽视。在关键证据是客观检查的地方，措辞没东西可推，所以忽略措辞的评测看起来无害。措辞只在"诊断要靠问才能拿到"的地方才变得致命。

**Takeaway 2.** 措辞通过可隐瞒的证据推动披露，所以它在客观病例上不可见、在只能靠问的病例上决定性。

**3.3　评测缺口**

这两个前提留下一个缺口。一个忽略措辞的评测，在证据客观的地方会测对，在证据只能靠问的地方会测错。现有的病人模拟器没有一个让措辞进入"决定披露什么"的函数（§2）。所以我们造 PhrSim——一个披露函数以措辞为键的模拟器，再用一个只读披露证据、从不看措辞的盲判官来读这条链。本文剩下的部分测量：措辞在哪里改变了诊断、在哪里没有。
