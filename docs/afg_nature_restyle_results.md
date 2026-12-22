# AgentFigureGallery Nature 风格重绘 — 结果报告（D-109 数据核对 + 替换决策）

## 1. 背景与结论速览

主控于 2026-12-22 拉取到远程 5 个新提交（D-109 执行侧 + D-109 写回 + 同步预览 PDF）。核心变化是 **D-109 补实验三任务写回论文**：

- §4.4 M1 段诚实重写：承认原设计把非羞耻症状误套羞耻率 0.37，`+28.75` 主要是动机性伪影；纯结构性仅 `+3.75`（6:0，p=0.031，集中 SLE）。
- T2 负框架对照：方向反转 `+14.38`（23:0，p=2.4e-7），接管非羞耻验证。
- 附录 K 第 9 条补 T1/T2 分解；附录 F 补 T3 披露率扰动（open 下探 +35.93→+35.18，leading 上探 +7.04 但 6 档方向全显著）。

**核心结论：D-109 的更新对三张数据图（fig_boundary / fig_threshold / fig_replication）零影响，图的数据无需重画。**

## 2. 数据核对（逐图逐数）

三张数据图的所有数值在 D-109 写回后与最新正文/附录**完全一致**：

| 图 | 关键数值 | D-109 后是否变化 |
|---|---|---|
| fig_boundary (a) 三臂 | 0.9950 / 0.9271 / 0.6357 | 否（正文 L59 未动） |
| fig_boundary (b) 有机 | 0.9416 / 0.9270（+1.46 n.s.） | 否（L61 未动） |
| fig_boundary (c) 剂量 | +1.46 → +1.1 → +6.17 → +35.93 | 否（L63 未动） |
| fig_threshold (a) 剂量分解 | 0.000/0.065/0.239/0.507/1.000（n=59/62/88/142/47） | 否（L82-84 未动） |
| fig_threshold (b) 三条 judge | qwen-max 0→.400→.631→.938→.967 等 | 否（附录 L61 未动） |
| fig_threshold (c) 规则 | +0.746 jump（k=1→2） | 否（附录 L87 未动） |
| fig_replication 8 条 | +35.93/+34.92/+32.91/+40.95/+39.00/+17.10/+11.20/+47.24 | 否（附录 L41-47 未动） |

D-109 改动的 M1（+28.75→+3.75）、T2（+14.38）、T3（披露率扰动）都是**文字/表格层面的描述**，没有对应到任何一张数据图；三条数字红线（+35.93 / +1.46 / 144:1）零改动。

## 3. 替换决策（"按建议做"的落地结果）

上一轮的建议是"把 Nature 风格重绘图替换进 `latex_acl/figs/` 并编译验证"。实测后发现 ACL 双栏版式下的物理约束：

| 方案 | 结果 |
|---|---|
| 横向三面板单栏（原图布局） | Nature 重绘图文字过密，缩到单栏后不可读 |
| 横向三面板跨栏 `figure*` | 可读，但 Conclusion/Limitations 被顶出第 8 页，**破坏"正文 ≤8 页"红线** |
| 竖排三面板单栏 | 图过高，同样挤占正文、超红线风险高 |

因此采取**稳妥方案**：

- **正文两张主结果图（fig_boundary / fig_threshold）保留原图**——原图已是适配双栏版式的最优形态（单栏横向三面板极简风），数字正确、排版已收口。
- **附录复现图（fig_replication）替换为 Nature 风格跨栏版**——8 条横柱图跨栏 `figure*` 后清晰可读，且附录图不占正文页数，不触碰 8 页红线。
- 同步修正 fig_replication caption：原 "white in-bar labels"（柱内白字）表述与新图"柱外标注 Δ 与 b:c"失配，已改为 "the labels beside each bar give the Δ and the McNemar discordant-pair ratio (b:c)"。

## 4. 编译验证（红线自检）

替换 fig_replication 并跨栏后编译 `latex_acl/main.pdf`：

| 验收项 | 结果 |
|---|---|
| 正文 §1–§6 ≤ 8 页 | ✅ Conclusion 第 8 页（150 行）、Limitations 第 8 页（196 行） |
| Overfull | ✅ 0 |
| Undefined / Multiply defined | ✅ 0 |
| 总页数 | 21（与 D-110 一致） |
| fig_replication 数据 | ✅ 8 条与附录 E 逐一吻合 |

## 5. 产物清单

`docs/afg_nature_restyle/`（每张图 PNG 320dpi + PDF 矢量 + SVG + CSV 源数据四件套）：

- `fig2_boundary.png/pdf/svg/csv` — 主结果三面板（备选，未替换进论文）
- `fig3_threshold.png/pdf/svg/csv` — ECT 机制三面板（备选，未替换进论文）
- `fig4_replication.png/pdf/svg/csv` — 复现 8 条（**已替换为论文 fig_replication.pdf**）
- `afg_restyle_preview.png` — 三图总览

脚本：`scripts/afg_restyle_paper_figures.py`（可复跑，数据与最新正文/附录一致）。
