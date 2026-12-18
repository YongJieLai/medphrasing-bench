# D-82 派单：实验章三处补 "So what" takeaway（纯写作，不碰数字）

## 背景

按静永程老师写作范式（资料库《静永程顶会论文写作范式提炼》），每个失效分析/实验结束应有「抛结论」环节——用一句 takeaway 告诉审稿人：这个结果排除了哪个替代解释、把论证推进到哪一步。

主控已逐段盘点实验章：现有 7 条 `\emph{So what: ...}` 中，防御性（排除 artifact）已齐，但**推进主线的 3 个关键节点缺 takeaway**。本次补这 3 处，使 takeaway 锚定论文「三点一线」：传导路径 → 边界 → 机制。

## 任务：在 `latex/sections/04_experiments.tex` 三处插入 takeaway

三处 takeaway 均为**主控定稿的英文**，一字不改地插入；插入后保留原段落文字，takeaway 追加在指定锚点句之后。

### ① §4.2 stage one 末尾（方向 B 主线「分叉点」）

- **锚点句**（当前该段最后一句）：
  > `This is \textbf{effect-outlet specificity}, not a simulator defect: only the disclosure outlet carries diagnostic weight.`
- **在其后追加**：
  > `\emph{So what: phrasing changes disclosure along four qualities, but the diagnosis reads only the disclosure rate---the other three outlets are real effects that die at the process layer.}`

### ② §4.4 主发现，器质平坦段末尾（把经验发现升级为可迁移判据）

- **锚点句**（"The organic side is flat across all six arms." 段的最后一句）：
  > `... the etiology layer is even \emph{reversed} ($-0.0169$).`
- **在其后追加**：
  > `\emph{So what: the boundary is drawn by whether the key evidence is concealable, not by disease ontology---so it transfers as a criterion, not as a fact about the few disorders we measured.}`

### ③ §4.5 "阈值是标准结构属性"段末尾（阈值断裂从 LLM 现象升华为标准必然）

- **锚点句**（"The threshold is a property of the criterion structure, not of the LLM judge." 段的最后一句）：
  > `This shows the threshold is a property of the criterion structure, not of the LLM judge's semantics.`
- **在其后追加**：
  > `\emph{So what: the threshold is an arithmetic property of the diagnostic criterion, not a quirk of the LLM judge---a zero-semantics rule counter breaks at the same line, so the vulnerability sits in the standard, not the model.}`

## 红线

1. **三处 takeaway 用主控定稿英文，不得改写、扩写或增删要点**。破折号 `---`、斜体 `\emph{}`、`So what:` 前缀保持一致。
2. **禁改任何实验数字与结论**（+35.93 / +1.46 / +39.00 / +28.75 / +55.78 / 0.6127 / 0.0865 等一律不动）。
3. **禁删改原段落内容**，只在锚点句后追加 takeaway；不得新增其它 takeaway，也不得改动现有 7 条 So what 的措辞。
4. **核心论点不得动摇**：三处 takeaway 只做「提炼」，不得引入任何新 claim、新引用或新术语。
5. 正文仍 ≤8 页；改完重编译 `latex/main.tex`，确认无 undefined citation、Overfull 无新增。

## 验收标准

- 三处 takeaway 与主控定稿逐字一致，且插入在指定锚点句之后；
- 原段落文字、实验数字、现有 7 条 So what 零改动；
- 正文 ≤8 页，重编译干净。

## 交付

写 `docs/d82_takeaway_insert_results.md`：列出三处「锚点句 → 插入后的 takeaway → 位置行号」，并附重编译后的页数确认与 Overfull/undefined 检查结果。
