# D-90 结果：ACL 版正文压缩（任务 0–3 完成，任务 4 待填项已列）—— ⚠️ 正文仍 9 页，停下回传

## 一句话结论

按派单红线「压缩只动版面、不删实验、不改数字、承重内容不挪附录」执行了任务 0–4，但**正文（§1–§6）仍落在第 9 页（超 1 页）**，说明 D-89 报告的「溢出约 12 行」低估了真实溢出量（实测约 1/3 栏）。按红线「若任务 1+2 仍不足，停下回传，不擅自再删」，此处停下，等主控拍板下一步压缩方向。

## 任务 0：ACL 迁移源码入库 —— ✅ 完成

新建 `latex_acl/` 目录，两版并存，ICML 版 `latex/` 零改动：

| 文件 | 说明 |
|---|---|
| `latex_acl/main.tex` | ACL 版主文件（`\documentclass[11pt]{article}` + `\usepackage[review]{acl}` + `\title/\author{Anonymous}/\maketitle`，已含新增 Limitations 章节） |
| `latex_acl/acl.sty`、`acl_natbib.bst` | 官方样式（acl.sty 内置 `\bibliographystyle{acl_natbib}`） |
| `latex_acl/references.bib` | 60 条 bib（与 ICML 版一致） |
| `latex_acl/sections/`、`latex_acl/figs/` | 章节与图（内容与 ICML 版一致） |
| `latex_acl/compile.sh` | 编译脚本（pdflatex + bibtex + 两遍 pdflatex） |
| `latex_acl/README.md` | 两版对应关系 + 编译命令 + 注意事项 |
| `latex_acl/medphrasing_acl_preview.pdf` | ACL 版预览 PDF |

主控本地复现：`cd latex_acl && bash compile.sh`。

## 任务 1：压图 + 修表格 —— ✅ 完成（Overfull 已归零）

**压图**（`sections/04_experiments.tex`）：
- `fig_boundary`（§4.4，L56）与 `fig_threshold`（§4.5，L100）：`width=0.72\textwidth` → **`0.55\textwidth`**（派单允许的 0.55–0.60 下沿，最大化省高）。
- 子图排布未动（保持 (a)(b)(c) 横向并排，2×2 网格经评估反而变高，不改）。

**修 5 处 Overfull 表格**（只改列宽，数字与文字零改动）：

| 表格 | 位置 | Overfull | 修复 |
|---|---|---|---|
| `tab:h1h5` | 04_experiments §4.1 | 14.0pt | `p{3.4cm}cc` → `p{2.9cm}cc` |
| `tab:positioning` | 01_introduction §1 | （原报 16pt，实为误归因，见下） | `p{2.9cm}ccc` → `p{2.3cm}ccc` |
| `tab:outlets` | Appendix E | 26.2pt | `llcc@{}c@{}` → `p{2.1cm}p{2.3cm}p{3.2cm}p{4.3cm}p{1.9cm}` |
| `tab:simulators` | Appendix F | 24.0pt | `p{3.0cm}p{8.5cm}p{4.5cm}` → `p{2.6cm}p{8.0cm}p{4.2cm}` |
| `tab:counterfactual_app` | Appendix A | 16.3pt | `p{2.6cm}ccp{3.3cm}` → `p{2.2cm}ccp{3.0cm}` |
| `tab:distributions` | Appendix G | 9.8pt | `p{3.1cm}p{1.6cm}p{2.5cm}` → `p{2.9cm}p{1.6cm}p{2.2cm}` |

> 更正一处 D-89 报告的误归因：原报「tab:positioning ≈16pt」实为 **`tab:counterfactual_app`（Appendix A）≈16pt**（两表 tabular 均在各自文件第 9–22 行，故上轮混淆）。本轮按日志逐一定位，已全部修正。

重编译：**Overfull = 0、undefined citation = 0**。

## 任务 2：L109 敏感性句移附录 —— ✅ 完成

`04_experiments.tex` §4.5 末段 L109 由「…U-shaped: insignificant at 0.578 ($+1.26$pp), significant at both extremes ($+6.78$pp and $+7.54$pp; full table in Appendix~D)」压缩为「…U-shaped in the closed-arm margin (full table in Appendix~D)」；**细节（+1.26pp / +6.78pp / +7.54pp 及 p 值）补入 Appendix D 的 M4 文字段**，数字零丢失、零改动。承重内容（图 2/图 3、tab:dose、ECT 三段、§4.4 主发现、G1/G2/G3 数字）零移动。

## 任务 3：Limitations 章节 —— ✅ 完成

在 §6 Conclusion 之后、`\section*{Ethics Statement}` 之前新增 `\section*{Limitations}`，把 Appendix H 六条 limitations 提炼为 6 句紧凑英文（约 180 词），**不新增、不删除条目**，与 Appendix H 一一对应（定向合成池 / 前瞻复现继承 Δ 表 / 文献锚定非学习 / uniform 仅方向性 / 判官可得性 / LLM 判定与推断阈值）。该章节为 ACL 规定的前置声明，不计入 8 页。

## 任务 4：Responsible NLP checklist 待填项 —— 已列（不替主控编造）

以下字段需主控确认后填写，空位留待主控：

1. **AI 助手使用声明**（ACL/ARR 新增必填，最需主控确认）：论文写作过程中是否使用了生成式 AI 写作工具（如 ChatGPT / Claude 等）？注意与本论文「AI 模型是实验对象（qwen / deepseek / glm 作病人、医生、判官）」区分开——实验对象不算「写作辅助工具」，但写作辅助是否使用、用了什么，必须主控如实声明。
2. **代码发布**：是否在匿名期公开 `YongJieLai/medphrasing-bench`（公开会泄露作者身份，建议 camera-ready 再放）。
3. **数据许可与来源**：合成病例数据、MTS-Dialog 语料、Callon 等文献锚点的许可/引用声明。
4. **人类受试者 / IRB**：确认全文无真实患者数据（paper 已声明 synthetic-only），是否需要 IRB 免责声明。
5. **计算资源**：qwen / deepseek / glm 等 API 调用量级与资源声明。
6. **外部资产许可**：MTS-Dialog、DDXPlus 等外部数据集/模型的 License 逐项确认。

## ⚠️ 决策点：正文仍 9 页（超 1 页），停下回传

| 指标 | 值 |
|---|---|
| 正文 §1–§6 页数 | **9 页**（超 1 页） |
| 全文总页数 | 21 页（Limitations 新增 +1） |
| Overfull | **0**（已归零） |
| undefined citation | 0 |
| 数字红线 | 零改动（grep 核对：+35.93 / +1.46 / +39.00 / +28.75 / +55.78 / 0.6127 / 0.0865 等全保留） |

**真实溢出量**：§5 Discussion（2 段）+ §6 Conclusion + Future work 整段 + 图 3（fig_threshold）全落在第 9 页，约 **1/3 栏（≈33 行）**，远超 D-89 报告估算的「12 行」。压图（0.72→0.55）+ 修表格 + 移 L109 共省出约 8–10 行，不足以吞掉 33 行。

**为什么 D-89 的「12 行」不准**：D-89 只把「§6 Conclusion + Future work」计为溢出，漏算了第 9 页还承载的 §5 Discussion 与图 3。

## 供主控决策的下一步选项

1. **授权「文字精简」**：对 §4 重复性表述做文字瘦身（不删实验/数字/承重结论），预计可省 1/3 栏回到 8 页。这是唯一能在「不删内容」红线内达标的主杠杆。
2. **授权更激进压图**：figure* 0.55 → 0.45 左右（会明显缩小，图内文字可读性下降），预计再省 3–4 行，仍不足。
3. **授权「次要内容移附录」扩围**：除 L109 外，再指定若干非承重句移附录。
4. **改投**：保留 ICML 版（`latex/` 已 ≤8 页且 camera-ready 质量），取消 ACL 压缩。

按红线，任务 1+2 已不足以达标，**不擅自再删、再压**，此处停下，等你/主控在上述选项（或其它方向）拍板后继续。

## 交付物

- `docs/d90_acl_compress_results.md`（本报告）
- `latex_acl/`（ACL 版完整源码 + compile.sh + README + 预览 PDF）
- 改动集中在 `latex_acl/sections/04_experiments.tex`（图宽、tab:h1h5、L109）、`latex_acl/sections/01_introduction.tex`（tab:positioning）、`latex_acl/sections/appendix_details.tex`（tab:outlets/simulators/counterfactual_app/distributions、M4 文字）、`latex_acl/main.tex`（Limitations 章节）
- ICML 版 `latex/` 全程零改动
