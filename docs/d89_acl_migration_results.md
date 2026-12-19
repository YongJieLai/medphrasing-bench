# D-89 结果：ACL 2027 可行性预演（任务一：换模板测页数）

## 决策点结论：正文 9 页 > 8 页 —— **停下，回传主控，不硬压**

换 ACL 官方模板（`acl.sty`，A4 / 双栏 / 11pt Times / review 匿名 + 行号）后，正文（§1 Introduction 到 §6 Conclusion）落在**第 9 页**，超出 ACL 的 8 页内容限制 **1 页**。按 D-89 决策点，此处停止，不擅自删内容/删实验/改数字来压页数。

## 任务一完整结果

| 指标 | 值 |
|---|---|
| 正文页数（§1–§6） | **9 页**（超 1 页） |
| 全文总页数 | 20 页 |
| undefined citation | 0 |
| 参考文献条数 | 60（全部保留） |
| Overfull | 5 处（表格宽度需适配 ACL 双栏，见下） |
| 数字红线 | 零改动（sections/ 与 references.bib 与 ICML 版逐字节一致，见下） |

### 正文各节落页

| 章节 | 页码 |
|---|---|
| §1 Introduction | 第 1 页 |
| §2 Related Work | 第 2 页 |
| §3 Methods | 第 3 页 |
| §4 Experiments | 第 5–8 页（最长，含 3 张跨栏图 + 多表格） |
| §5 Discussion | 第 9 页 |
| §6 Conclusion + Future work | 第 9 页（**溢出约 12 行，即约 1/4 栏**） |

Ethics / Impact / Competing Interests 在第 10 页，References 在第 18 页，附录夹在第 10–18 页之间。

### 哪里超了 / 哪里最占版面（供主控压缩决策）

1. **溢出点**：§6 Conclusion + Future work 溢出到第 9 页底部约 12 行。第 9 页同时承载了 §4.7 尾 + §5 Discussion + 图 3（fig_threshold）。
2. **最占版面的元素**：
   - 图 2（`fig_boundary`，figure*，第 7–8 页）与图 3（`fig_threshold`，figure*，第 9 页）各占约半页，当前 `width=0.72\textwidth`，有压缩空间（如降到 0.6）。
   - §4 Experiments 从第 5 页延伸到第 8 页，是正文最长章节。
3. **5 处 Overfull**（表格列宽需按 ACL 双栏重排，均为表格，非正文文字）：
   - `tab:h1h5`（04_experiments，约 14pt）
   - `tab:positioning`（01_introduction，约 16pt）
   - `tab:simulators`（Appendix F，约 24pt）
   - `tab:outlets`（Appendix E，约 26pt）
   - 附录另一表格（约 10pt）

### 迁移技术项（已完成，非阻塞）

- `\documentclass[11pt]{article}` + `\usepackage[review]{acl}`（review = 匿名 + 行号 + 页码）
- 头部 `\icmltitle/\icmlauthor/...` → `\title{...}\author{Anonymous}\maketitle`
- `\printAffiliationsAndNotice{}` 移除
- `\usepackage{times}` + `\usepackage[T1]{fontenc}` 补齐（ACL 官方字体；修复 microtype font-expansion 报错）
- `\bibliographystyle{icml2026}` 移除（`acl.sty` 已内置 `\bibliographystyle{acl_natbib}`，重复写入会致 bibtex "Illegal another \bibstyle" 报错，已删）
- 引用从数字 `[1]` 自动切换为 natbib author-year `(Beckman and Frankel, 1984)`——正文所有 `\cite{}` 无需改动即正常渲染

### 匿名核对（顺带完成，只读）

- 无真实邮箱（无 `@domain` 真邮箱；无致谢、机构、大学名）
- `\author{Anonymous}`，review 模式渲染为 "Anonymous ACL submission"
- PDF 元数据 Title / Author / Keywords 均为空（ACL 匿名模式不写入）

## 任务二 / 任务三：暂缓（视任务一通过，当前未通过）

- **任务二（Limitations 章节）**：等主控决定压缩方向后再随压缩一起落地（ACL 硬性要求，必做）。
- **任务三（Responsible NLP checklist）**：空位留待主控确认 AI 工具使用声明，不替主控编造。

## 待主控决策

1. **压缩还是改投**：正文 9→8 页，最小改动是缩小 2 张 figure*（0.72→约 0.6）+ 重排 5 处表格列宽，预计可省出约 1 栏；若主控选择改投（保留 ICML），则本单任务二/三取消。
2. 若压缩，请确认：压缩方向以「缩图 + 修表格宽度」为主（不删正文、不删实验、不改数字），还是允许对 §4 重复性表述做文字精简。

## 交付物

- `docs/d89_acl_migration_results.md`（本报告）
- `/workspace/medphrasing_acl_preview.pdf`（ACL 版 20 页预览，供直接查看排版）
- `/workspace/acl_migration_preview/`（main.tex + acl.sty + acl_natbib.bst，供主控复现/继续）
