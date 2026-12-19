# latex_acl/ —— ACL 2027 投稿版（与 ICML 版并存）

本目录是论文的 **ACL 2027 投稿版**，与仓库根目录的 `latex/`（ICML 2026 投稿版）**两版并存**，互不覆盖。正文内容两版一致；仅模板（文档类 / 样式 / 引用格式）与版式细节不同。

## 两版对应关系

| 维度 | `latex/`（ICML 2026） | `latex_acl/`（ACL 2027，本目录） |
|---|---|---|
| 文档类 | `\documentclass{article}` + `icml2026.sty` | `\documentclass[11pt]{article}` + `acl.sty` |
| 字体 | 默认 | `times`（A4/11pt 双栏） |
| 引用格式 | `icml2026.bst`（数字式） | `acl_natbib.bst`（author-year，acl.sty 内置） |
| 匿名 | `\icmlauthor{Anonymous Authors}` | `\author{Anonymous}` + `\usepackage[review]{acl}` |
| 主文件 | `latex/main.tex` | `latex_acl/main.tex` |
| 正文章节 | `latex/sections/*.tex`（内容相同） | `latex_acl/sections/*.tex`（内容相同） |
| 图 | `latex/figs/*.pdf` | `latex_acl/figs/*.pdf`（相同） |

> 说明：`latex_acl/sections/` 与 `latex/figs/` 是 ICML 版的**复制**，仅在 D-90 压缩任务中按派单对图宽与表格列宽做了 ACL 双栏适配；**正文文字与数字两版完全一致**。

## 编译

```bash
cd latex_acl && bash compile.sh
# 或手动：
# pdflatex main.tex && bibtex main && pdflatex main.tex && pdflatex main.tex
```

产物：`latex_acl/main.pdf`（预览版另存为 `medphrasing_acl_preview.pdf`）。

## 注意事项

- `acl.sty` / `acl_natbib.bst` 必须与本目录的 `main.tex` 同目录（系统 TeX 树默认不含 ACL 官方样式）。
- `\usepackage{times}` 必须在 `\usepackage[review]{acl}` **之前**（依赖 times 字体，用户环境未装 newtx）。
- 正文 §1–§6 页数红线：**≤ 8 页**（ACL 正文限制）；附录（Appendix A–J）不计入 8 页。
