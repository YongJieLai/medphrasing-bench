# latex_acl/ —— ACL 2027 投稿论文源码

本目录是论文 *When Phrasing Flips the Diagnosis: Threshold Amplification of Concealable Evidence* 的 ACL 2027 匿名投稿版（`\author{Anonymous}`，`\usepackage[review]{acl}`）。

## 编译

```bash
cd latex_acl && bash compile.sh
# 或手动：
# pdflatex main.tex && bibtex main && pdflatex main.tex && pdflatex main.tex
```

产物：`latex_acl/main.pdf`。

## 注意事项

- `acl.sty` / `acl_natbib.bst` 必须与 `main.tex` 同目录（系统 TeX 树默认不含 ACL 官方样式）。
- `\usepackage{times}` 必须在 `\usepackage[review]{acl}` **之前**。
- 正文 §1–§6 页数红线：**≤ 8 页**（ACL 正文限制）；附录不计入 8 页。
