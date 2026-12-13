# D-72 图表补全（5 表落盘 + 3 图占位）

> 一句话：把论文 v14 实验部分「散落在文字段落里的数字」提炼为表格落进论文，并预留 3 个图占位。**图由主控用户画，执行侧只落表格 + 预留 figure 环境占位。**

## 前置（执行侧先读）

- 表格内容与 latex 代码**已全部写好**在 `docs/figures_tables_plan.md`（含每张表的 markdown + latex），执行侧**照抄**，禁改任何数字、禁自编。
- 本单是**纯写作单**，不跑任何实验，不重算任何数字。
- 数字源唯一：`docs/paper/paper_en_v14_numerical_ledger.md`（论文 v14）。

## 任务一：落 5 张表

| 表 | 落点（小节） | 内容来源（figures_tables_plan.md） | 动作 |
|---|---|---|---|
| 表 A 三 outlet | §4.2 | 第二节「表 A」 | 新增，插到 §4.2 三 outlet 段落前 |
| 表 B 主结果三池 | §4.4 | 第二节「表 B」 | 新增，插到 §4.4 主结果段落前 |
| 表 C counterfactual 分类 | §4.4 | 第二节「表 C」 | 新增，替代 §4.4 里 77 例文字盘点（L160 那段） |
| 表 D 复现总表 | §4.7 | 第二节「表 D」 | 新增，插到 §4.7 开头 |
| 表 E 剂量补 drop | §4.5 | 第二节「表 E」 | **替换**现有 `tab:dose`（加 drop 列） |

**落盘要求**：
- 英文 markdown（`docs/paper/paper_en_v14_numerical_ledger.md`）+ 中文 markdown（`docs/paper/paper_zh_v14_numerical_ledger.md`）+ latex（`latex/sections/`）三处同步。
- latex 用文档里给的代码（含 `\label`、`\caption`），中文版 caption 翻译对应内容。
- 每张表落盘后，在原文字段落里保留一句引导语（如「Table~\ref{tab:main} summarizes ...」），并删掉被表格取代的重复数字堆叠（避免表格与文字双重堆叠同一数字）。

## 任务二：预留 3 个图占位（图由用户画，执行侧只留占位）

| 图 | 落点 | figure 环境占位内容 |
|---|---|---|
| Fig 1 传导链架构图 | §3 开头 | caption：`PhrSim's end-to-end chain: six question-template arms → three-layer simulator → patient disclosure → blind judge → diagnosis.` label `fig:chain` |
| Fig 2 主发现边界 | §4.4 | caption：`The disease-ontology boundary: (a) a three-arm ordered gradient on the behavior-defined pool; (b) a flat organic control; (c) a continuous dose curve.` label `fig:boundary` |
| Fig 3 阈值断裂机制 | §4.5 | caption：`Evidence-chain threshold breaking, reproduced prospectively by direct fact deletion across three judges, with DSM-5 criterion lines.` label `fig:threshold` |

**占位方式**：
- latex 里写标准 figure 环境：`\begin{figure}[t] \centering \includegraphics[width=\linewidth]{figs/fig_chain.pdf} \caption{...} \label{fig:chain} \end{figure}`，图片文件路径用 `figs/` 目录（用户画好后放入）。
- 若 latex 尚未有 `figs/` 目录，创建一个空目录并 `.gitkeep`。
- markdown 版写「（Figure 1：... 待插入，图由主控绘制）」占位注释即可。

## 红线（禁做）

1. **禁改任何数字**：+35.93 / +1.46 / +39.00 / +47.24 / +34.92 / +32.91 / +40.95 / +17.10 / +11.20 / 0.9950 / 0.9271 / 0.6357 / 0.9416 / 0.9270 / 0.065 / 0.239 / 0.507 / 1.000 等一律不动。
2. **不画图**（图由主控用户画）。
3. 不跑实验。

## 交付物

- 论文三份（英 markdown / 中 markdown / latex）落好 5 表 + 3 图占位。
- 提交说明里写清「表格照抄 figures_tables_plan.md，图占位已留，待主控绘图」。
