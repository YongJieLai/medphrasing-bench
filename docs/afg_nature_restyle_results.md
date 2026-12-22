# AgentFigureGallery Nature 风格重绘 — 结果报告（三张数据图全部换 NPG 配色）

## 1. 任务与结论速览

分两步完成：

1. **D-109 数据核对**：拉取远程 5 个新提交（D-109 执行侧 + 写回）。核对结论：三张数据图（fig_boundary / fig_threshold / fig_replication）的所有数值零变化，图数据无需重画；数字红线（+35.93 / +1.46 / 144:1）零改动。
2. **配色替换**：按用户要求把三张数据图的配色换成 Nature NPG 风格，保持单栏版式（不超 8 页红线），并修复文字重叠。

最终状态：**三张数据图全部为 NPG 配色**。

## 2. 配色方案（NPG 色板）

| 色 | 色值 | 用途 |
|---|---|---|
| 深蓝 | `#3C5488` (NPG[3]) | Open 臂 / 剂量分解柱 / qwen-max |
| 青蓝 | `#4DBBD5` (NPG[1]) | Closed 臂 |
| 红 | `#E64B35` (NPG[0]) | Leading 臂 / 规则阶梯 |
| 绿 | `#00A087` (NPG[2]) | 剂量折线 / deepseek-chat |
| 橙 | `#F39B7F` (NPG[4]) | qwen-plus |

统一：去顶右 spine、浅虚线 y 网格、面板标签、显著性括号（Nature 期刊规范）。

## 3. 各图处理

| 图 | 处理 | 版式 |
|---|---|---|
| fig_boundary（主结果三面板） | 换 NPG 配色，**保持单栏横向三面板** | `figure` 单栏 |
| fig_threshold（ECT 机制三面板） | 换 NPG 配色，**保持单栏横向三面板** | `figure` 单栏 |
| fig_replication（附录复现 8 条） | 换 NPG 配色（上一轮已替换） | `figure*` 跨栏 |

正文两张主结果图**保持原单栏横向三面板布局**，因为实测证明：横向三面板单栏缩放下文字已处于可读边缘，但这是该布局的固有物理限制（原 seaborn 版同样如此）；改为跨栏 `figure*` 会把 Conclusion/Limitations 顶出第 8 页、破坏"正文 ≤8 页"投稿红线。故只换配色、不换布局。

## 4. 修复的文字重叠（用户重点要求）

| 图·位置 | 原问题 | 修复 |
|---|---|---|
| fig_boundary (a) | +6.78*** 括号线压 0.995 柱顶值 | 括号上移、拉开三层间距 |
| fig_boundary (c) | +1.46 标注撞 x 轴刻度、+1.1/+6.17 压折线 | 底部两标注上下错开并远离曲线 |
| fig_threshold (a) | n= 标注与 x 轴刻度重叠成串 | 改为两行刻度标签（数字 / n=值），字号减小 |
| fig_threshold (b) | 图例被折线穿过 | 移到右下角空白区 + 白底 |
| fig_threshold (c) | x 轴标签 "Sensitive-history facts retained (k)" 右括号被裁 | 减小面板间距加宽面板 + 减小字号 |

## 5. 编译验证（红线自检）

| 验收项 | 结果 |
|---|---|
| 正文 §1–§6 ≤ 8 页 | ✅ Conclusion 第 8 页（150 行）、Limitations 第 8 页（196 行） |
| Overfull | ✅ 0 |
| Undefined / Multiply defined | ✅ 0 |
| 总页数 | 21（不变） |
| 数字红线 | ✅ 三张图数值与正文/附录逐一吻合，零改动 |

## 6. 产物清单

- 脚本 `scripts/afg_restyle_legacy_figs.py`（正文两张图的 NPG 单栏版，可复跑）
- 脚本 `scripts/afg_restyle_paper_figures.py`（完整 Nature 版 + 源数据 CSV，含跨栏版备选）
- `docs/afg_nature_restyle/`：三张图的 PNG/PDF/SVG/CSV 四件套 + 总览
- 论文正式图：`latex_acl/figs/fig_boundary.pdf`、`fig_threshold.pdf`、`fig_replication.pdf` 均为 NPG 配色
