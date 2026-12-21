# D-98 fig1 替换用户手绘流程图 + 全篇图表排版收口 — 执行结果

> 一句话：引言 teaser 图（fig:chain）替换为用户手绘流程图（裁切右侧 46% 留白、单栏改双栏、caption 重写去 QSM/blind judge），
> 附录两个小表并排省半页，引言定位表缩短，其余表格经检查无需改动。正文仍 9 页。

## 任务 1：fig:chain 替换新图（最高优先级）✅

| 步骤 | 结果 |
|---|---|
| 裁切留白 | 新图 `fig_iqe_user.pdf`（960×540pt）内容区域 443×148pt，右侧约 46% 空白；用 PyMuPDF 检测非白像素边界 + 8pt margin 裁切 → `figs/fig_iqe_user_crop.pdf`（459×164pt，宽高比 2.8），矢量不变 |
| 栏位调整 | 单栏 `figure[t]` → 双栏 `figure*[t]` + `includegraphics[width=0.85\textwidth]`（气泡内完整英文句子，单栏会太小看不清） |
| 替换 | `includegraphics` 指向 `figs/fig_iqe_user_crop.pdf` |
| caption 重写 | `The IQE loop: how a question is asked (e.g., open vs.\ leading) enters the patient simulator's disclosure function; the disclosed evidence is collected and read out as a diagnosis. The same question in two phrasings routes to different disclosures and different outcomes (\checkmark{} vs.\ $\times$).` —— **无 QSM、无 blind judge 指涉**，无「器质型 vs 行为型」边界 |
| 补引用 | 原 fig:chain 是孤儿图（全文无 `\ref`），补加 `Figure~\ref{fig:chain}` 于引言「measurable object」处 |

裁剪脚本 `scripts/d98_crop_fig_iqe.py`（自动检测边界，可复现）。

## 任务 2：图/表并排省空间（逐项评估）

| 对象 | 处理 | 结果 |
|---|---|---|
| `tab:distributions` + `tab:calibration`（附录 G） | 并排：两个 `table[h]` 改 `figure*` + 两个 `minipage`（各 0.47\textwidth）+ `\captionof{table}` | ✅ 并排成功（Table 12/13 同页同行），省约半页 |
| `fig:boundary` + `fig:threshold`（§4.4/§4.5） | **保持现状** | 两者均为三面板 (a)(b)(c) 横排图（各 518×209pt，宽高比 2.48），并排到 0.48\textwidth 后单面板从 ~1.2in 缩到 ~1.04in（-13%），图内数值/图例小字可读性下降；且并排仅省约 4–5 行，距正文 8 页还差约 38 行，收益不足以抵消代价 |
| `tab:main` + `tab:per_template_dose`（main.tex 附录） | **保持现状** | tab:main 4 行数据表需跨栏宽度（`table*` 合理）；per_template_dose 13 行长表不宜并排 |

## 任务 3：表格跨行/不美观检查

| 位置 | 处理 | 结果 |
|---|---|---|
| `tab:positioning`（引言） | 缩短 `Controllable-disclosure (SAPS, Liu, VeriSim, MedDialBench, MoBayes)` → `(SAPS, Liu, et al.)`（完整列表已在正文 §1 第 3 段） | ✅ 行高从 ~4–5 行收敛到 ≤2 行 |
| `tab:outlets`（附录 E） | 检查 `\multirow{3}{*}{\textbf{Yes}}` 垂直居中 | ✅ 居中正确、无错位、无断裂（无需改） |
| `tab:simulators`（附录 F） | 检查 `p{8.0cm}` 长文字换行 | ✅ 换行自然、行高一致（无需改） |
| `tab:dose`（§4.5 中段，`[h]`） | 检查浮动位置 | ✅ 正常落在左栏中段，无卡位、无跨页断裂（仅与上方 Figure 3 图注间距略紧，轻微，可接受） |

## 编译验收

| 指标 | 值 |
|---|---|
| 编译 | ✅ 通过 |
| Overfull / undefined | **0 / 0** |
| 总页数 | 20 页 |
| 正文 §1–§6 | **9 页（未变，与现状一致）** |
| 数字红线 | ✅ 零改动（+35.93/+1.46/+28.75/+39.00/+55.78/0.6127/0.0865/0.9950/0.6357/0.9416/0.9270/0.4426/0.7770/1.0000/0.8945/0.6170/0.3965 全保留） |

页数说明：fig:chain 单栏→双栏 `figure*` 使引言 teaser 图占据页顶通栏（约 0.19\textwidth 高度），抵消了 tab:distributions+calibration 在附录省下的半页，故正文净页数不变（仍 9 页）。并排 fig:boundary/threshold 仅能再省 4–5 行，不足以压到 8 页，且三面板可读性下降，故按派单「影响可读性则保持现状」保持。

## 观察项（未改，建议主控后续决定）

1. **全文图表引用缺失**：除 `fig:chain`（本次补加）与 `tab:h1h5` 外，其余 13 个图/表 label（fig:boundary/fig:threshold/fig:replication、tab:dose/tab:main/tab:positioning/tab:outlets/tab:simulators/tab:distributions/tab:calibration/tab:counterfactual_app/tab:replications/tab:rule_counter/tab:per_template_dose/tab:m4_sensitivity）均无正文 `\ref`。这是既有状态，超出本单范围，未擅自大范围加引用。
2. **§1 第 25 段正文仍提 QSM/blind judge**：这是描述整体框架的正常文字，与图（流程示意）不冲突；caption 已按硬性约束去除 QSM/blind judge 指涉。

## 交付物

- 修改 `sections/01_introduction.tex`（fig:chain 替换 + caption + 引用 + tab:positioning 缩短）
- 修改 `sections/appendix_details.tex`（tab:distributions + tab:calibration 并排）
- 新增 `figs/fig_iqe_user_crop.pdf`（裁切后新图）、`scripts/d98_crop_fig_iqe.py`
- 保留 `latex_acl/figs/fig_iqe_user.pdf`（用户原图，未动）
