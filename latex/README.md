# ICML 2026 论文 LaTeX 项目

这是 medphrasing-bench 论文的 **ICML 2026 投稿 LaTeX 项目**，可从 GitHub 直接导入 Overleaf 协作编辑。

## 如何在 Overleaf 打开

1. 登录 [Overleaf](https://www.overleaf.com)
2. `New Project` → `Import from GitHub` → 选择 `YongJieLai/medphrasing-bench` 仓库
3. 主文件设为 `latex/main.tex`（Overleaf 通常自动识别）
4. `Menu` → `Compiler` 选 **pdfLaTeX** → `Recompile`
5. 也可以把本目录打包成 zip 直接上传 Overleaf

> Overleaf 免费版支持从 GitHub 单向导入；付费版支持 GitHub 双向同步（改完可 push 回仓库）。

## 项目结构

```
latex/
├── main.tex            # 主文件（preamble + 标题 + 摘要 + \input 各节）
├── sections/
│   ├── 01_introduction.tex
│   ├── 02_related_work.tex
│   ├── 03_methods.tex
│   ├── 04_experiments.tex
│   ├── 05_discussion.tex
│   └── 06_conclusion.tex
├── references.bib      # BibTeX 文献库（60 条，D-82 已逐条核实真实性）
├── icml2026.sty        # ICML 2026 官方样式（勿改）
├── icml2026.bst        # ICML 2026 参考文献样式
├── algorithm.sty / algorithmic.sty / fancyhdr.sty  # 模板依赖
└── main.pdf            # 编译好的 PDF
```

## 编译

- **本地**：`tectonic main.tex`（推荐，自动拉取宏包）；或 `pdflatex main.tex && bibtex main && pdflatex main.tex && pdflatex main.tex`
- **Overleaf**：直接 `Recompile`（引擎选 pdfLaTeX）

## 投稿注意事项（ICML 2026）

- **匿名**：投稿版作者区为 `Anonymous Authors`，投稿前**不要**填真实姓名
- **页数**：正文 ≤ 8 页（当前 8 页），camera-ready 可加 1 页
- **影响声明**：已含 `Impact Statement`（main.tex 末尾）
- **利益冲突披露**：ICML 2026 新要求，已按官方规范在 Introduction 末尾加 `Conflict of Interest Disclosure` 段（匿名版按「无相关财务冲突」占位；具体 funding 仅 camera-ready 才加）
- **GitHub 链接**：匿名投稿版已移除，camera-ready 版加回
- **camera-ready**：把 `\usepackage{icml2026}` 改为 `\usepackage[accepted]{icml2026}`

## 与 Markdown 稿对应

| 文件 | 说明 |
|---|---|
| `docs/paper/paper_en_v14_numerical_ledger.md` | 本项目的英文 Markdown 源 |
| `docs/paper/paper_zh_v14_numerical_ledger.md` | 中文版 Markdown |
| `latex/` | 英文 LaTeX（本目录） |
