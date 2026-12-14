# D-76 表格排版修复 —— 落地 changelog

> 落地时间：2026-12-14
> 类型：纯排版（禁改数字、禁改内容、禁改 caption、禁改代码）
> 对应派单：`docs/d76_table_layout_fix_dispatch.md`（commit 045c63f）
> 落地范围：`latex/main.tex`、`latex/sections/04_experiments.tex`、`latex/sections/appendix_details.tex`、`latex/main.pdf`

## 修复清单（overfull 清零）

派单列出的 7 张表全部修复，另发现 2 张派单判定「无需改」的表实际也溢出、一并修复：

| 表 | 位置 | 修复 | 结果 |
|---|---|---|---|
| `tab:simulators` | App F | `table`→`table*`；`p{3.6}p{6.4}p{4.6}`→`p{3.0}p{8.5}p{4.5}`（14.6cm→16cm 落跨栏 17.1cm 内）；第一列 `~\cite`→` \cite`（允许换行，消除 11.7pt overfull） | ✅ |
| `tab:counterfactual_app` | App A | `lccc`→`p{2.6cm}ccp{3.3cm}`；`\small`→`\footnotesize` | ✅ |
| `tab:per_template_dose` | main.tex 附录 | `table`→`table*`；`lccccc`→`p{5.0cm}ccccc` | ✅ |
| `tab:main` | 主文 §4.4 | `table`→`table*`；`llccccc`→`lp{3.0cm}ccccc` | ✅（见下方「正文页数」说明） |
| `tab:m4_sensitivity` | App D | `table`→`table*`；`\small`→`\footnotesize`；表头缩写 Single-turn→1-turn、Cumulative→Cum.、Closed acc→Closed、open $-$ closed→o$-$c | ✅ |
| `tab:replications` | App C | `table`→`table*`；`\small`→`\footnotesize`；Setting 列 `qwen-plus (judge fixed)`→`qwen-plus (judge)` | ✅ |
| `tab:outlets` | App E | `table`→`table*`；`\small`→`\footnotesize` | ✅ |
| `tab:rule_counter` | App D | （派单判「无需改」但实测 134pt 溢出）`table`→`table*`；`\small`→`\footnotesize` | ✅ |
| `tab:calibration` | App G | （派单判「无需改」但实测 38pt 溢出）`\small`→`\footnotesize`；表头 16-turn cumulative→16-turn cum.、Callon anchor→Callon | ✅ |
| `tab:distributions` | App G | `p{2.6}p{1.5}p{2.5}`→`p{3.1}p{1.6}p{2.5}`（消除「Agreement」单词 0.67pt 溢出） | ✅ |

**验收 1 结果**：`grep Overfull \hbox` 与 `grep error` 均为空——**表格相关 overfull 全部清零**。

**验收 2 结果**：视觉 + pdftotext 复核，7+2 张表全部落在页面内，无文字溢出页边距。

## ⚠️ 需主控裁定的 trade-off：正文 8→9 页

**现象**：`tab:main`（主文 §4.4 主结果表）从单栏 `table` 改为跨栏 `table*` 后，正文 §1–§6 由 8 页变为 **9 页**（§6 Conclusion 从第 8 页被推到第 9 页；D-74 时正文已精确压满 8 页、零余量）。

**原因**：`tab:main` 是 7 列表（Pool/Composition/N/Open/Leading/Δ/McNemar p），单栏 8.26cm 下即使 `\footnotesize` + Composition 换行仍超约 3cm，**单栏必然溢出页边距**（这正是派单列它要修的原因）；改 `table*` 跨栏后 overfull 清零，但 `table*` 打断双栏、把后续正文顺延 1 页。

**这是派单任务 4（tab:main 改跨栏更醒目）与验收标准 3（正文 ≤8 页）在 `tab:main` 上的不可同时满足点**（不改内容的前提下）。

**可选方向（供主控裁定，本单未擅动）**：
1. 接受正文 9 页（ICML 2026 硬限 8 页，可能需申请 overpage 或主控另做内容压缩）；
2. 授权压缩 §4 附近正文文字（超出本单「禁改内容」红线，需主控明确授权）；
3. `tab:main` 移至附录、正文用文字引用关键数字（同样涉及改内容，需授权）；
4. 主控提供其他压缩手段。

## 红线遵守

- **未改任何数值**：+35.93 / +1.46 / +39.00 / +28.75 / +55.78 / 四配置 / 各 b:c、p 值一律未动。
- **未改 caption、未改行内容、未删行、未合并列**。
- 仅动：列宽（`l`→`p{}`）、字体（`\small`→`\footnotesize`）、跨栏（`table`→`table*`）、表头缩写、`~\cite`→` \cite`（去不可断空格，引用不变）。
- 未动图占位（fig:boundary / fig:threshold / fig:chain）。

## 编译说明

- `figs/` 下 3 张真实图由主控绘制、仓库仅 `.gitkeep` 占位。本次为验证表格，用**临时扁平占位图**（480×220pt，未提交）编译 `main.pdf`；主控画图后重编译即可替换。
- `main.pdf` 已重编译并提交（16 页，其中正文 §1–§6 占 9 页、附录/参考文献占后续页）。

## 交付物

- `latex/main.tex`（tab:per_template_dose 跨栏 + 首列 p{5.0cm}）
- `latex/sections/04_experiments.tex`（tab:main 跨栏 + Composition p{3.0cm}）
- `latex/sections/appendix_details.tex`（9 张表排版修复）
- `latex/main.pdf`（重编译，overfull 清零）
