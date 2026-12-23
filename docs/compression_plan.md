# 正文压缩方案（目标 8 页，References 从 p9 起）

## 当前状态

- 正文主体 9 页（p1–p9），Limitations 从 p9 底部开始、Ethical 到 p10。
- References p10 起，附录 p14 起（`\clearpage \onecolumn`）。
- 需把「正文 + Limitations + Ethical」压进 8 页，让 References 从 p9 开始，即**净省约 1.3–1.5 页**。

## 一、Table 1（`tab:positioning`）→ 删

Intro 里的 Task positioning 表，4 类现有方法全 ×、ours 全 ✓，信息密度极低，与 Related Work 第二段 + Appendix G（`tab:simulators`）完全重复，且有「全 × 对称表」的稻草人风险。

**动作**：
- 删 `01_introduction.tex` 第 12–30 行的 table 环境。
- Intro 第一段 `(Table~\ref{tab:positioning}, Section~2)` → 删 table 引用。
- `02_related_work.tex` 第二段 `(Table~\ref{tab:positioning}; full side-by-side comparison in Appendix~G)` → `(full side-by-side comparison in Appendix~G)`。

节省：~0.12 页。

## 二、实验章节（§5）后移/精简（主压缩对象）

### 2.1 后移附录（删正文表格，附录保留完整版）

| 对象 | 现状 | 动作 | 节省 |
|---|---|---|---|
| Table 5 `tab:dose`（剂量分解，5 行） | §5.4 正文 | 移附录（`fig_threshold`a 已含） | ~0.2 页 |
| Table 6 `tab:rule_counter`（DSM-5 计数器，4 行） | §5.4 正文 | 移附录（正文留结论句） | ~0.15 页 |

> 注意：后移不是删内容。这两个表连同 caption 移到 `appendix_details.tex`，正文引用改为 `(Appendix~E/F)` 式。核心机制图 `fig_threshold` 三 panel 保留在正文。

### 2.2 正文段落精简

| 位置 | 现状 | 动作 | 节省 |
|---|---|---|---|
| §5.3 第 62 行 concealability 深化段（160 例 history-dependent、SLE、+28.75→+3.75、+14.38 反转、face validity t(4)=9.05） | 8 行长段 | 压成 2–3 句：「边界是 concealability 不是 disease ontology；160 例 history-dependent 疾病删除 ask-only 历史 100% 翻转，但分解后 +28.75 主要是 simulator artifact（非 shame 症状继承了 shame prior），纯结构 drop +3.75；negative framing 反转 +14.38；5 医生 face validity 佐证（全部细节见 Appendix~J/L）。」 | ~0.15 页 |
| §5.6 Multi-Judge 12 数字逐列复述 | 6 行 | 压成 2 句：「主表 Panel (b) 显示四 judge × 四 clinician × 四 patient 全复现方向；唯一异常是 clinician→gpt-4o 的 leading 崩到 0.18 拉大 gap，方向不变；patient G2 全平（Δ 0.00/−1.46/+0.73）。」 | ~0.1 页 |
| §5.5 Breadth-Pool Robustness | 独立小节 2 行 | 删小节，G3 已在主表一行；正文 §5.3 末尾一句带过「unfiltered 1,000 例 breadth sample +39.00 (398:8)」 | ~0.05 页 |
| §5.3 第 53 行 sensitive history 24/77、39/77、14 例 | 2 行 | 删（Appendix~B 已有） | ~0.04 页 |

实验章节合计：~0.6–0.7 页。

### 2.3 实验章节保留清单（核心证据，不动）

- **Table 4 主表**（Panel a 边界三池 + Panel b 角色×厂商矩阵）——全文命门。
- **fig_boundary**（3-panel 边界图）、**fig_threshold**（3-panel 机制图）。
- **§5.2 盲读必要性**（188 例 +11.7→+1.1，91% inflation，398 例 +47.24）——novelty (i) 出处。
- **§5.4 结论句**（「criterion 定 break 位置、model 定陡度」）+ selective-suppression 排除（permutation p=0.906）。

## 三、补充压缩（凑足 8 页）

| 位置 | 现状 | 动作 | 节省 |
|---|---|---|---|
| Discussion 第 5 行三段 mode 复述 | `(i) holds / (ii) breaks / (iii) reverses` 把实验结论又讲一遍 | 压成 2 句 | ~0.1 页 |
| Pilot §3.1 两张表 `tab:h1h5` + `tab:pilot_rho` | 两张独立表 | 合并成一张双 panel，或把 `tab:pilot_rho` 3 行缩成一句（ρ=+0.367→+0.163） | ~0.1 页 |
| Methods §4.1 第 13 行 literature anchoring | Software Advice/SMILE/Callon 全列 | 压成 2 句 + 指向附录 | ~0.08 页 |

## 四、总节省估算

| 来源 | 节省 |
|---|---|
| Table 1 删除 | 0.12 |
| 实验章节表格后移 | 0.35 |
| 实验章节段落精简 | 0.34 |
| Discussion 精简 | 0.10 |
| Pilot 表合并 | 0.10 |
| Methods anchoring 精简 | 0.08 |
| **合计** | **~1.1–1.4 页** |

可达标（需压 1.3–1.5 页）。

## 四·补充：实验章节「提炼版」骨架（正文只留「做了什么 + 结论」，细节全进附录）

原则：正文每个 subsection 只回答两件事——**我们测了什么、结论是什么**。逐项数字、分解、敏感性全部进附录，正文只留结论句 + 指向附录。

| 小节 | 正文保留（提炼后） | 进附录 |
|---|---|---|
| §5.1 Information Collection | 2 句：phrasing 只通过 disclosure 一个 outlet 达诊断（其余三 outlet <1 点）；CoBench 反事实证明诊断依赖 ask-only 证据（behavior −17.33 vs organic −0.95） | 四 outlet 完整数值、CoBench 分解 → Appendix B/F |
| §5.2 Read Blind | 2 句：188 例非盲 +11.7 → 盲 +1.1（wording 占 91%）；398 例非盲 +47.24 vs 盲 +35.93 | 判定细节 → Appendix D |
| §5.3 Boundary（主发现） | 主表 Panel (a) + fig_boundary + 3 句（两侧定界 / 有机平 / dose curve）；concealability 深化压 2 句 | 主表 Panel (b) 复现矩阵、160 例/SLE/+28.75→+3.75/+14.38、face validity → Appendix J/L |
| §5.4 ECT | fig_threshold + 3 句（排除选择性抑制 p=0.906 → 阈值复现 Δ → rule counter：criterion 定位、model 定陡度） | tab:dose、tab:rule_counter、前瞻删除逐档数字 → Appendix E |
| §5.5 Breadth | 删小节，G3 并进主表一句 | 全 seed → Appendix C |
| §5.6 Multi-judge | 1 句：12 种替换全复现方向，仅 clinician→gpt-4o leading 崩 0.18 拉大 gap（附录 D） | 12 数字全在主表 Panel (b)/Appendix D |
| §5.7 Summary | 2 句总结 | — |

**需要你拍板的两个取舍**：
1. **主表 Table 4 是否拆**：Panel (a) 边界三池留正文、Panel (b) 复现矩阵（12 格）进附录？（我倾向拆，正文一句「12 种替换全复现，见附录 D」）
2. **三张核心图**（fig_chain / fig_boundary / fig_threshold）是否都留正文？我倾向全留——它们是「结论」本身的可视化，不是细节。

## 五、红线（改稿时不动）

- 所有数字零改动（+35.93、+1.46、+39.00、+30.98/+48.53/+54.55、+11.7→+1.1、+47.24、91%、ρ=+0.367/+0.334/+0.163、+28.75→+3.75、+14.38、t(4)=9.05、0.37/0.24、3.8×、12 个复现 Δ 值、rule +55.78 等）。
- 后移 ≠ 删内容：表格/caption/数字整体搬到附录，正文留指向引用 + 结论句。
- 保留三张核心图（fig_chain、fig_boundary、fig_threshold）与主表 Table 4。
