# D-76 表格排版修复（ICML 双栏溢出修复）

> 一句话：论文是 ICML 双栏格式，**单栏宽只有 8.26cm**（`\textwidth` 6.75in − `\columnsep` 0.25in = 每栏 3.25in），但多张表用单栏 `table` 且总宽超栏，其中 `tab:simulators` 固定列宽 14.6cm、超栏近 2 倍，必然溢出页面。本单逐表修复，全部落在页面内。

## 背景（主控逐表核对的溢出清单）

| 表 | 位置 | 当前列宽/列数 | 问题 | 严重度 |
|---|---|---|---|---|
| `tab:simulators` | Appendix F | `p{3.6cm}p{6.4cm}p{4.6cm}` = 14.6cm | 固定列宽超栏 2 倍，必然溢出页边距 | 🔴 最严重 |
| `tab:counterfactual_app` | Appendix A | `lccc`，第一列+Interpretation 列长文本 | `l` 列不换行，长文本撑宽表格 | 🔴 |
| `tab:per_template_dose` | main.tex 附录 | `lccccc`，第一列长模板名 | `l` 列不换行，6 列超栏 | 🔴 |
| `tab:main` | 主文 §4.4 | `llccccc` 7 列 | Composition 列 `l` 不换行，单栏偏挤 | 🟡 |
| `tab:m4_sensitivity` | Appendix D | `lccccc` 6 列 | 表头长（Single-turn/Cumulative 等）偏挤 | 🟡 |
| `tab:replications` | Appendix C | `llccc` 5 列 | Setting 列偏挤 | 🟡 |
| `tab:outlets` | Appendix E | `llcc`+`c` 5 列 + `\multirow` | 偏挤 | 🟡 |

以下表**无需改**（列宽窄、不溢出）：`tab:dose`（主文 §4.5）、`tab:rule_counter`（App D）、`tab:distributions`（App G）、`tab:calibration`（App G）。

## 修复手段（按需组合）

1. **宽表改跨栏 `table*`**：把 `\begin{table}[h]` 改为 `\begin{table*}[t]`（跨两栏，占整页宽 6.75in = 17.1cm），`\end{table}` 对应改 `\end{table*}`。适用于 🔴 级宽表。
2. **`l` 列改 `p{宽度}`**：让长文本自动换行，不再撑宽。
3. **`\small` → `\footnotesize`**：进一步压缩。
4. **表头缩写**：如 "Single-turn"→"1-turn"、"Cumulative"→"Cum."，把全称放 caption 或表注。

## 逐表修复指令

1. **`tab:simulators`（App F）**：改 `table*` 跨栏；列宽重配为 `p{3.0cm}p{8.5cm}p{4.5cm}`（合计 16cm，落在跨栏 17.1cm 内），保持 `\small`。11 行不变。
2. **`tab:counterfactual_app`（App A）**：保留单栏 `table`；第一列改 `p{3.2cm}`、Interpretation 列改 `p{4.2cm}`，`n`/`\%` 两列保持 `c`，即 `p{3.2cm}ccp{4.2cm}`。
3. **`tab:per_template_dose`（main.tex 附录）**：改 `table*` 跨栏；第一列改 `p{5.0cm}`，其余 `ccccc`，即 `p{5.0cm}ccccc`。
4. **`tab:main`（主文 §4.4）**：改 `table*` 跨栏（主结果门面表，跨栏展示更醒目）；Composition 列改 `p{3.0cm}`，其余保持 `c`，即 `lp{3.0cm}ccccc`。
5. **`tab:m4_sensitivity`（App D）**：保留单栏 `table`；改 `\footnotesize`；表头缩写 "Single-turn"→"1-turn"、"Cumulative"→"Cum."、"Closed acc"→"Closed"、"open $-$ closed"→"o$-$c"（全称在 caption 已说明）；第一列 `l` 保留（配置名较短）。
6. **`tab:replications`（App C）**：保留单栏 `table`；改 `\footnotesize`；Setting 列精简（"qwen-plus (judge fixed)"→"qwen-plus (judge)"，全称在正文 Appendix C 已有）。
7. **`tab:outlets`（App E）**：保留单栏 `table`；改 `\footnotesize`；确认 `\multirow{3}{*}{\textbf{Yes}}` 跨行正常（需 `\usepackage{multirow}` 已在 main.tex 加载）。

## 验收标准（执行侧自检 + 主控复核）

1. **重编译 `main.pdf`**，`grep "Overfull \\\\hbox"` 应无表相关的 overfull 警告（正文文本的轻微 overfull 可容忍，表格相关必须清零）。
2. **每张表落在页面内**：`pdftotext` 逐页检查，或视觉检查 PDF，确认无表格文字超出右页边距。
3. 主文正文仍 **≤8 页**（附录超宽修复不得把正文顶超）。

## 红线（禁做）

1. **禁改任何表格的数值、标签、caption 文字、行内容**——本单只动「排版」（列宽/字体/跨栏/换行/表头缩写），所有数字（+35.93/+1.46/+39.00/+28.75/+55.78/四配置等）一律不动。
2. **不改章节顺序、不删任何表**——只修宽度溢出，不合并、不拆分、不删行。
3. **不动图占位**（fig:boundary / fig:threshold / fig:chain）。

## 交付物

- 修改后的 `latex/sections/04_experiments.tex`、`latex/sections/appendix_details.tex`、`latex/main.tex`；
- 重编译的 `latex/main.pdf`（无表溢出）；
- 中文/英文 markdown 版论文若含对应表格，仅同步「表头缩写」等纯排版改动（无数字变动）。

## 一句话交付目标

把 7 张超宽/超挤表格修到 ICML 双栏页面内，不碰任何数字和内容。
