# D-90 派单：ACL 版正文压缩 9→8 页（压图 + 修表格 + 必要时移附录，先补交源码入库）

## 背景

D-89 任务一结论：换 ACL 模板后正文（§1–§6）落在第 9 页，**超 1 页（溢出约 12 行）**，迁移技术项已完成、数字零改动、匿名通过。主控已定压缩方向：**压图 / 图并排 / 次要内容移附录**。

本单按该方向把正文压回 ≤8 页。**红线：不删实验、不改数字、不挪承重内容（边界/ECT/主结果），只压缩版面。**

---

## 前置任务 0（必须，否则无法验收）：补交 ACL 迁移源码入库

把论文侧本地的 ACL 迁移产物提交进 git 仓库（当前仓库只有 ICML 版 `latex/`）：

- `acl.sty`、`acl_natbib.bst`（或引用的官方样式文件）；
- 改造后的 `main.tex`（ACL 版：`\documentclass[11pt]{article}` + `\usepackage[review]{acl}` + `\title{...}` + `\author{Anonymous}` + `\maketitle`）；
- 编译脚本与 ACL 版预览 PDF（`medphrasing_acl_preview.pdf`）。

提交建议：新建 `latex_acl/` 目录存放 ACL 版，**不动**现有 ICML 版 `latex/`（两版并存，ICML 版继续可编译）。交付物里注明两版对应关系与编译命令。

---

## 任务 1（必做，预计足够省出 12 行）：压图 + 修表格

1. **压两张跨栏图**（当前各占约半页）：
   - `latex/sections/04_experiments.tex` 中 `figs/fig_boundary.pdf`（§4.4，L56）与 `figs/fig_threshold.pdf`（§4.5，L100），`width=0.72\textwidth` → 调至 **0.55–0.60**，以「正文恰好 ≤8 页」为准，不追求过度压缩、不把图压到看不清。
   - 这两张是含 (a)(b)(c) 子图的宽图（`figure*`），本身已横向并排子图，**不改子图排布**（除非论文侧判断改成 2×2 网格能明显省高且不损可读性，否则保持现状）。
2. **修 5 处 Overfull 表格**（均为列宽需适配 ACL 双栏）：
   - `tab:positioning`（01_introduction，约 16pt）、`tab:h1h5`（04_experiments，约 14pt）、`tab:simulators`（Appendix F，约 24pt）、`tab:outlets`（Appendix E，约 26pt）、附录另一表格（约 10pt）。
   - 调整 `p{...}` 列宽或 `\small/\footnotesize` 字号，消除 Overfull；**只改列宽/字号，不改表内数字与文字**。
3. 重编译，确认：正文 ≤8 页、Overfull 归零或仅剩可忽略值、undefined citation = 0。

## 任务 2（若任务 1 后仍差数行）：把次要敏感性内容移附录

- 候选（**只此一处，非承重、且 Appendix D 已有完整表格**）：§4.5 末段 L109「The headline effect is robust to closed-arm disclosure-rate perturbation…」整句，压缩为一句引用式陈述（保留 +35.93 invariant 的结论，删去 U 型细节），细节移 Appendix D。
- **不得**移动以下承重内容：图 2（fig_boundary）、图 3（fig_threshold）、tab:dose、ECT 三段论证、§4.4 主发现、G1/G2/G3 数字。

## 任务 3（顺带，D-89 任务二）：补 Limitations 章节

压缩通过后，在 §6 Conclusion 之后、`\section*{Ethics Statement}` 之前新增 `\section*{Limitations}`，把 Appendix H 的 6 条 limitations 提炼为紧凑英文段落（5–8 句），**不新增、不删除条目**，与 Appendix H 一致。该章节不占 8 页内容（ACL 规定）。

## 任务 4（顺带，D-89 任务三）：Responsible NLP checklist 待填项清单

列出 checklist 需主控确认的字段（尤其 AI 工具使用声明），**不替主控编造**，空位留待主控。

---

## 红线

1. **禁改任何数字、结论、核心主张**（+35.93 / +1.46 / +39.00 / +28.75 / +55.78 / 0.6127 / 0.0865 / 5,325 等）。
2. **压缩只动版面**：压图、调列宽、移次要内容；**不删实验、不删正文段落、不删 So what**。
3. 承重内容（边界、ECT、主结果、剂量分解）不得移附录、不得删。
4. 正文 ≤8 页为硬约束；若任务 1+2 仍不足，**停下回传主控**，不擅自再删。
5. 两版并存：ACL 版入 `latex_acl/`，ICML 版 `latex/` 保持可编译，不互相覆盖。

## 验收标准

- ACL 源码入库，主控能本地复现编译；
- 正文 ≤8 页、Overfull 归零、undefined = 0；
- 图 2/图 3 压小但可读，表格 Overfull 消除且数字文字未动；
- 若移附录，只移了指定的 L109 敏感性句，承重内容零移动；
- Limitations 章节与 Appendix H 6 条一致；
- 数字零改动。

## 交付

`docs/d90_acl_compress_results.md`：源码入库位置 + 压缩逐项改动（图宽、表格列宽、移附录）+ 重编译页数/Overfull/undefined + Limitations 定稿 + checklist 待填项清单。
