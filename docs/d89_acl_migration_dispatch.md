# D-89 派单：ACL 2027 投稿可行性预演 + 模板迁移（先测页数，再补硬性要求）

## 背景

主控决定评估投 **ACL 2027**（ARR submission DDL 2027-01-04 AoE，北京时间 1/5 19:59，距今约 16 天）的可行性。核心风险是：**换模板后正文 8 页能否守住**。本单先做"换模板测页数"这个决定性动作，视结果再补其余硬性要求。

ACL 2027 硬性约束（来自官方 CFP）：
- Long paper：**8 页内容** + 无限参考文献/附录（录用后 9 页）；
- 官方 `acl.sty` 模板，**A4 纸**、双栏、Times（当前是 ICML 模板的 US Letter）；
- 必须有独立的 **Limitations 章节**（conclusion 后、references 前，不占页数），缺则 desk reject；
- 双盲匿名；
- **Responsible NLP checklist** 必须完成（含 AI 写作工具声明）。

---

## 任务一（先行、决定性）：换 ACL 模板并测正文页数

1. 获取官方模板：`acl-org/acl-style-files`（acl.sty + acl_natbib.bst + 示例 `acl_latex.tex`）。
2. 把 `latex/main.tex` 从 ICML 迁移到 ACL：
   - `\documentclass{article}` + `\usepackage{icml2026}` → `\documentclass[11pt]{article}` + `\usepackage[review]{acl}`（review 模式 = 匿名 + 行号 + 页码）；
   - 头部 `\icmltitle / \icmlauthor / \icmlaffiliation / \icmlkeywords / \icmltitlerunning` → ACL 对应命令（`\title / \author{} / \begin{abstract}` 等，保持匿名 `Anonymous`）；
   - `\printAffiliationsAndNotice{}` 移除；
   - `\bibliographystyle{icml2026}` → `\bibliographystyle{acl_natbib}`；
   - 正文 `\section{...}` 保持不变；`\section*{...}` 的 Ethics/Impact/Competing Interests 保持不动（它们在参考文献前，不占"内容 8 页"）。
3. **表格/图适配 ACL 双栏宽度**：ACL 双栏与 ICML 双栏宽度不同，`table*` / `figure*` 的 `width`、`\begin{tabular}` 的列宽需重排，确保无 Overfull、无超出页面。
4. **重编译**（pdflatex/xelatex + bibtex），报告：
   - 正文（§1 Introduction 到 §6 Conclusion，不含 Ethics/Impact/Competing Interests/附录/参考文献）**实际页数**；
   - 全文总页数、Overfull 数量、undefined citation 数量。

### 决策点（最关键）

- **正文 ≤8 页** → 可行，继续任务二、任务三。
- **正文 >8 页** → **停下，不硬压**；把"当前正文页数 + 哪里超了（哪一节/哪张表最占版面）"回传主控评估，由主控决定是压缩还是改投。**不要擅自删内容、删实验、改数字来压页数。**

---

## 任务二（视任务一通过）：补 Limitations 章节

1. 在 §6 Conclusion 之后、`\section*{Ethics Statement}` 之前，新增：
   ```latex
   \section*{Limitations}
   ```
2. 内容：把现有 **Appendix H 的 6 条 limitations** 提炼为一段紧凑的正文 Limitations（英文，5–8 句），只做"摘要式重述"，**不新增、不删除 limitation 条目**，与 Appendix H 保持一致、不冲突。
3. 该章节**不占 8 页内容页数**（ACL 规定参考文献前的内容才算页数？——注意：ACL 的 Limitations 在 references 之前，但官方说明它不计入 8 页；以编译后实际页数为准，若 Limitations 把正文推到第 9 页，需回传主控）。

> 注：ACL 官方明确 Limitations 章节位于 conclusion 与 references 之间、不计入页数限制，但排在它前面的正文（§1–§6）仍须 ≤8 页。任务二只做"提炼"不做"新增 limitation"。

## 任务三（视任务一通过）：匿名核对 + Responsible NLP checklist

1. **匿名核对**：grep 全文，确认无真实作者名、机构、可识别邮箱、致谢人名泄露（保留 `Anonymous`）；PDF 元数据（若 pdflatex 写入）无作者信息。
2. **Responsible NLP checklist**：按 ACL 2027 要求准备填写（AI 工具使用声明按实际情况填；不替主控编造声明内容，空位留待主控确认后填）。

---

## 红线

1. **禁改任何实验数字、结论、核心主张**（+35.93 / +1.46 / +39.00 / +28.75 / +55.78 / 0.6127 / 0.0865 / 5,325 等一律不动）。
2. **换模板是"排版迁移"，不是"内容改写"**：不得借换模板之机增删段落、改 framing、改 So what。
3. **正文 ≤8 页是硬约束**：任务一若超页，停下回传，不硬压、不擅自删内容。
4. **与 D-88 的关系**：本单以 D-88（framing 重构）合并后的最新 latex 为基础执行；若 D-88 尚未合并，先合 D-88 再动 D-89，避免两单并行改同一文件冲突。
5. Limitations 只做提炼，不新增条目；Responsible NLP checklist 不替主控编造声明。

## 验收标准

- 换模板后编译干净（无 undefined citation；Overfull 不新增或已说明）；
- 正文页数如实报告（≤8 页为达标）；若超页，回传"超在哪"而非硬压；
- Limitations 章节与 Appendix H 6 条一致、无新增；
- 匿名核对通过、checklist 空位留待主控。

## 交付

`docs/d89_acl_migration_results.md`：任务一页数结果（正文页数/总页数/Overfull/undefined）+ 决策点结论 + 任务二 Limitations 定稿 + 任务三匿名核对结果与 checklist 待填项清单。
