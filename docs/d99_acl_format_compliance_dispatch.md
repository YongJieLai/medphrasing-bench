# D-99：ACL 2027 投稿格式合规修复派单

> 主控审核 ACL 2027 / ARR 投稿格式后下发的修复单。目标：让 `latex_acl/` 达到 ACL 2027（经 ARR 提交）的**不 desk-reject** 标准。
>
> 依据：ACL 2027 主会 CFP（https://2027.aclweb.org/calls/main/）与 ARR CFP（https://aclrollingreview.org/cfp）。

---

## 规则基线（ACL 2027 长文）

| 项 | 要求 | 是否计入 8 页 |
|---|---|---|
| 正文 content（标题/摘要/§1–§6/图表） | **≤ 8 页**，超了 desk reject | 计入 |
| Limitations 章节 | **必需**，标题须为 "Limitations"，位于 conclusion 之后、references 之前 | **不计入** |
| Ethical considerations 章节 | 可选，ARR 推荐标题 "Ethical considerations" | **不计入** |
| References | 无限页 | 不计入 |
| Appendices | 无限页（审稿人不强制读） | 不计入 |
| 匿名 | 双向匿名，无作者/机构/身份泄露链接 | — |
| 纸型 | A4 双栏，行号（review 模式） | — |

---

## 审核结论（按严重度排序）

### 🔴 硬违规 1：正文 content 9 页 > 8 页（会被 desk reject）

- 实测：§1–§6 正文从第 1 页排到第 9 页（`Conclusion` 标题落在第 9 页），**超 1 页**。
- 分节占比：Experiments 最重（约 4 页，PDF 行 863→1710），Introduction 含 fig1 占满两栏 + Table1，Discussion 约 1 页。
- **修复目标：把 §1–§6（到 Conclusion 最后一句）压回第 8 页内结束**，即 `Limitations` 标题须从第 8 页起出现（Limitations 本身不计页）。
- 压缩方向（论文侧自行取舍，但必须达标）：
  1. Experiments（最大头）——fig2/fig3 已单栏，检查是否有大块留白、可合并的段落、可挪去附录的冗余分析；
  2. Introduction 的 fig1 占满两栏高度较大，确认是否为必要高度（若可再缩 5–10% 宽度即省半栏）；
  3. 长表格/重复数字改精简（例如正文里已在表里出现、又用文字重复一遍的数字）；
  4. 任何"一句一段"的过渡句可合并。

### 🔴 硬违规 2：摘要 211 词 > 200 词

- ARR 摘要上限 200 词，当前 211 词，超 11 词。
- **修复：精简到 ≤ 200 词**。建议从这几处删：① 摘要里对 QSM/盲判官的机制展开（正文 §3 已详述）；② "we call this dividing line the ECT" 的命名句；③ 尾部两个 $p$ 值可合并表述。

### 🟡 软违规 3：Impact Statement 是 NeurIPS 风格，ACL/ARR 无此章节

- ARR 只允许 conclusion 之后放 **Limitations（必需）+ Ethical considerations（可选）** 两项额外空间。
- `\section*{Impact Statement}` 是 NeurIPS 的要求，ACL 没有；放在正文尾部既多余又占版面。
- **修复：删除整节**；其中"该工具是 cautionary / 不授权任何问话策略"的关键句，并入 Ethical considerations 或 Limitations。

### 🟡 软违规 4：Competing Interests 不应出现在匿名投稿版

- "Competing Interests / the authors declare no competing interests" 是 camera-ready 阶段才需要的内容，ACL 投稿模板无此节。
- **修复：投稿版删除**，camera-ready 再加回。

### 🟡 软违规 5：Ethics Statement 标题建议对齐 ARR 推荐名

- ARR 推荐可选章节标题为 "Ethical considerations"；当前 `\section*{Ethics Statement}` 不违规但不对齐。
- **修复：改标题为 `\section*{Ethical considerations}`**（内容可保留）。

### 🟡 软违规 6：附录编号不统一

- `main.tex` 里两个 `\section*{Appendix: Main Results Table}`、`\section*{Appendix: Per-Template Dose Decomposition}` **没有字母编号**；
- 而 `appendix_details.tex` / `appendix_setup.tex` 用 "Appendix A…J" 连续编号，两者风格冲突，reviewer 引用时会困惑。
- **修复（二选一）**：
  - 方案 A（推荐）：把这两个表并入编号体系——`Appendix A: Main Results Table`、`Appendix B: Per-Template Dose Decomposition`，原 A–J 顺延为 C–L（需同步改正文里所有 `Appendix~A` 类交叉引用，若正文引用了字母编号则必须一起改）；
  - 方案 B：这两个表是主结果表，直接挪进正文 §4 末尾（`table*`），不进附录。

---

## 已合规项（确认无误，勿动）

- ✅ 匿名：`\usepackage[review]{acl}` + `\author{Anonymous}`，首页已渲染 "Anonymous ACL submission" + 左侧行号（001/002…）。
- ✅ 无 self-reference 身份泄露、无仓库/GitHub/Dropbox 链接（全库仅 `references.bib` 一条正常的软件咨询站 url，无身份信息）。
- ✅ Limitations 章节存在、标题正确、位置正确。
- ✅ A4 双栏、`times` 字体、author-year 引用（`acl_natbib.bst`）。

---

## 验收标准（全部满足才算完工）

1. 编译通过，`§1–§6` 正文（到 Conclusion 结束）落在**第 8 页内**，`Limitations` 从第 8 页或更早开始；总正文 content ≤ 8 页。
2. 摘要 ≤ 200 词。
3. 无 `Impact Statement`、无 `Competing Interests` 章节。
4. 伦理章节标题为 "Ethical considerations"。
5. 附录编号统一（无 "Appendix:" 无字母编号的孤例），正文交叉引用与编号一致。
6. 首页仍为 "Anonymous ACL submission" + 行号，无作者信息泄露。

---

## 交付

- 修改 `latex_acl/` 下相关 `main.tex` / `sections/*.tex`；
- 重新编译 `latex_acl/main.pdf`，提交并推送；
- 在提交信息里附「D-99 验收自检」：正文页数、摘要词数、附录编号是否统一。
