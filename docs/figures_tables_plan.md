# 图表补全方案（主线梳理 + 表格 + 绘图规格）

> 目标：把论文 v14 实验部分「散落在文字段落里的数据」提炼为表格（主控 AI 写）与图（主控用户画）。
> 数字一律从 `docs/paper/paper_en_v14_numerical_ledger.md` 逐字提取，本文档不新增任何数字。
> 分工：**表格内容由 AI 写全（含 latex），绘图规格由 AI 给、图由用户画。**

---

## 一、主线梳理：实验部分的论证链 + 数据落点

论文实验部分（§4）是一条**六步论证链**，每一步都有一个「核心数字」，但落点参差——有的已有表、有的挤在文字里：

| 步 | 小节 | 论证什么 | 核心数字 | 现状 |
|---|---|---|---|---|
| 1 | §4.1 | 披露函数是文献锚定的（可信） | 披露率 vs Callon 100/58/22；rho +0.367→+0.334→+0.163 | ⚠️ 锚定已有 `tab:calibration`，但 rho 三值挤在文字 |
| 2 | §4.2 | 措辞改变信息收集，且**只有披露 outlet 到达诊断** | 三 outlet：披露 1.000/0.996/0.777/0.443；完整度 0.9002/0.9214；溢出 0.3037/0.0219 | ❌ **全挤文字，最散的一处** |
| 3 | §4.3 | 链路必须盲读（方法学红线） | 非盲 +47.24 vs 盲 +35.93；9%/91% 分解 | ⚠️ 全挤文字 |
| 4 | §4.4 | **主发现：疾病本体论边界** | 三臂 0.9950/0.9271/0.6357；器质 0.9416/0.9270；剂量 0/13/50/100% | ❌ **核心结果零图表** |
| 5 | §4.5 | 机制：证据链阈值断裂 | 前瞻 150 例 k→准确率曲线；病种 DSM 对齐 | ⚠️ 剂量表 `tab:dose` 缺 drop 值；曲线挤文字 |
| 6 | §4.6/4.7 | 鲁棒性（广度池 + 多判官/backbone） | 复现 +39.00/+34.92/+32.91/+40.95；种子 +17.10/+11.20 | ❌ **全挤文字，无整合表** |

**判断结论**：
- **该表格化的**（离散数字、需精确比对）：§4.2 三 outlet、§4.4 主结果三池、§4.4 judge counterfactual 分类、§4.7 复现整合、§4.5 剂量补 drop 值 → **5 张表（4 新增 + 1 修正）**。
- **该图形化的**（连续趋势、机制、架构）：传导链架构、三臂梯度 vs 器质平坦、剂量稀释曲线、阈值断裂曲线 → **3 张图**。

---

## 二、表格（AI 写全，含 latex）

### 表 A（§4.2）：三 outlet 信息收集表 —— 新增，替代最散的一段

把 §4.2 挤在文字里的三个 outlet 数字收敛成一张，一眼看出「只有披露率 outlet 到达诊断」。

| Outlet | Manipulated arm | Behavior-defined pool | Organic control | Reaches diagnosis? |
|---|---|---|---|---|
| Disclosure rate | leading | 0.4426 (open 1.0000) | — | **Yes** |
| Disclosure rate | closed | 0.7770 (open 1.0000) | — | **Yes** |
| Disclosure rate | normalizing | 0.9962 (open 1.0000) | — | **Yes** |
| Completeness | multi-barreled | 0.9002 (open 0.9214) | 0.9017 (open 0.9172) | No (<1pt) |
| Spillover | back-chunking | 0.3037 (open 0.0219) | 0.3983 (open 0.0966) | No (<1pt) |

latex：

```latex
\begin{table}[h]
\caption{Phrasing moves information collection at three distinct outlets; only the disclosure outlet reaches the diagnosis. All rates are blind-judged; completeness and spillover differ from open by under 1 point on diagnosis (\S4.4).}
\label{tab:outlets}
\centering\small
\begin{tabular}{@{}llcc@{}c@{}}
\toprule
\textbf{Outlet} & \textbf{Arm} & \textbf{Behavior-defined} & \textbf{Organic control} & \textbf{Reaches diagnosis?} \\
\midrule
Disclosure rate & leading   & 0.4426 (open 1.0000) & --- & \multirow{3}{*}{\textbf{Yes}} \\
Disclosure rate & closed    & 0.7770 (open 1.0000) & --- & \\
Disclosure rate & normalizing & 0.9962 (open 1.0000) & --- & \\
Completeness & multi-barreled & 0.9002 (open 0.9214) & 0.9017 (open 0.9172) & No ($<$1 pt) \\
Spillover     & back-chunking & 0.3037 (open 0.0219) & 0.3983 (open 0.0966) & No ($<$1 pt) \\
\bottomrule
\end{tabular}
\end{table}
```

---

### 表 B（§4.4）：主结果三池总表 —— 新增，核心门面表

| Pool | Composition | N | Open acc. | Leading acc. | Δ | b:c | McNemar p |
|---|---|---|---|---|---|---|---|
| G1 Depth | 100% behavior-defined | 398 | 0.9950 | 0.6357 | **+35.93** | 144:1 | 6.5×10⁻⁴² |
| G2 Organic | 100% organic | 137 | 0.9416 | 0.9270 | **+1.46** | 3:1 | 0.625 |
| G3 Breadth | 5,049-pool sample (seed 42) | 1,000 | — | — | **+39.00** | 398:8 | 2.1×10⁻¹⁰⁶ |

latex：

```latex
\begin{table}[h]
\caption{Main results: the disease-ontology boundary set from both sides. G1 (behavior-defined) and G2 (organic) are the two pre-registered primary analyses; G3 is the unfiltered breadth-pool reproduction. $\Delta$ is the open-vs-leading difference in disease-level accuracy (majority-vote convention).}
\label{tab:main}
\centering\small
\begin{tabular}{@{}llccccc@{}}
\toprule
\textbf{Pool} & \textbf{Composition} & \textbf{N} & \textbf{Open} & \textbf{Leading} & $\boldsymbol{\Delta}$ & \textbf{McNemar $p$} \\
\midrule
G1 Depth   & 100\% behavior-defined & 398 & 0.9950 & 0.6357 & \textbf{$+35.93$} (144:1) & $6.5\times10^{-42}$ \\
G2 Organic & 100\% organic         & 137 & 0.9416 & 0.9270 & \textbf{$+1.46$}  (3:1)   & $0.625$ \\
G3 Breadth & 5{,}049-pool sample   & 1{,}000 & --- & --- & \textbf{$+39.00$} (398:8) & $2.1\times10^{-106}$ \\
\bottomrule
\end{tabular}
\end{table}
```

---

### 表 C（§4.4）：judge counterfactual 边界分类 —— 新增，替代 77 例文字盘点

| Category | n | % | Interpretation |
|---|---|---|---|
| Behavior-defined (lose accuracy without sensitive history) | 24 | 31% | sensitive history = disease evidence (mean loss 0.83) |
| Organic (diagnose correctly from objective findings) | 39 | 51% | sensitive history = etiology only |
| Floor (never diagnosed even in full) | 7 | 9% | — |
| Anomalous (better without the history) | 4 | 5% | — |
| Structurally non-concealable | 3 | 4% | — |
| **Total** | **77** | **100%** | — |

latex：

```latex
\begin{table}[h]
\caption{Judge counterfactual on 77 sensitive-history cases: the sensitive history is disease evidence only for behavior-defined disorders.}
\label{tab:counterfactual}
\centering\small
\begin{tabular}{@{}lccc@{}}
\toprule
\textbf{Category} & \textbf{n} & \textbf{\%} & \textbf{Interpretation} \\
\midrule
Behavior-defined (lose accuracy w/o history) & 24 & 31\% & history = disease evidence (mean loss 0.83) \\
Organic (diagnose from objective findings)   & 39 & 51\% & history = etiology only \\
Floor (never diagnosed even in full)         & 7  & 9\%  & --- \\
Anomalous (better without the history)       & 4  & 5\%  & --- \\
Structurally non-concealable                 & 3  & 4\%  & --- \\
\midrule
\textbf{Total} & \textbf{77} & \textbf{100\%} & \\
\bottomrule
\end{tabular}
\end{table}
```

---

### 表 D（§4.6/4.7 + §4.3）：复现与鲁棒性总表 —— 新增，整合所有复现

| Replication | Setting | Δ | b:c | p |
|---|---|---|---|---|
| Primary | qwen-max judge | +35.93 | 144:1 | 6.5×10⁻⁴² |
| Judge | qwen-plus | +34.92 | 141:2 | 1.8×10⁻³⁹ |
| Judge | deepseek-chat | +32.91 | 133:2 | 4.2×10⁻³⁷ |
| Clinician backbone | qwen-plus (judge fixed) | +40.95 | 165:2 | 1.5×10⁻⁴⁶ |
| Breadth pool | seed 42 (n=1,000) | +39.00 | 398:8 | 2.1×10⁻¹⁰⁶ |
| Breadth pool | seed 123 | +17.10 | 180:9 | 1.9×10⁻⁴² |
| Breadth pool | seed 2024 | +11.20 | 118:6 | 4.4×10⁻²⁸ |
| Non-blind judge | qwen-max (sees wording) | +47.24 | 189:1 | — |

latex：

```latex
\begin{table}[h]
\caption{Replications and robustness checks. The open-vs-leading effect ($\Delta$) survives switching the judge across models/vendors, switching the clinician backbone, re-sampling the breadth pool, and is inflated by a non-blind judge.}
\label{tab:replications}
\centering\small
\begin{tabular}{@{}llccc@{}}
\toprule
\textbf{Replication} & \textbf{Setting} & $\boldsymbol{\Delta}$ & \textbf{b:c} & \textbf{$p$} \\
\midrule
Primary           & qwen-max judge              & $+35.93$ & 144:1 & $6.5\times10^{-42}$ \\
Judge             & qwen-plus                  & $+34.92$ & 141:2 & $1.8\times10^{-39}$ \\
Judge             & deepseek-chat              & $+32.91$ & 133:2 & $4.2\times10^{-37}$ \\
Clinician backbone & qwen-plus (judge fixed)   & $+40.95$ & 165:2 & $1.5\times10^{-46}$ \\
Breadth pool      & seed 42 ($n{=}1{,}000$)    & $+39.00$ & 398:8 & $2.1\times10^{-106}$ \\
Breadth pool      & seed 123                   & $+17.10$ & 180:9 & $1.9\times10^{-42}$ \\
Breadth pool      & seed 2024                  & $+11.20$ & 118:6 & $4.4\times10^{-28}$ \\
Non-blind judge   & qwen-max (sees wording)   & $+47.24$ & 189:1 & --- \\
\bottomrule
\end{tabular}
\end{table}
```

---

### 表 E（§4.5）：剂量分解补 drop 值 —— 修正现有 `tab:dose`

现有表只有病例数，缺「边际诊断降幅」，导致「非线性断裂」看不出来。补上 drop 列（值来自 latex 版 §4.5，markdown 版漏写）：

| k concealed | Cases | Marginal diagnostic drop |
|---|---|---|
| 0 | 59 | 0.000 |
| 1 | 62 | 0.065 |
| 2 | 88 | 0.239 |
| 3 | 142 | 0.507 |
| 4 | 47 | 1.000 |

latex（替换现有 `tab:dose`）：

```latex
\begin{table}[h]
\caption{Dose decomposition: case counts and marginal diagnostic drop at each number of concealed behavior facts. The curve is sharply non-linear---a single lost fact is nearly redundant, but losing 3--4 facts breaks the diagnosis.}
\label{tab:dose}
\centering\small
\begin{tabular}{@{}ccc@{}}
\toprule
\textbf{$k$ concealed} & \textbf{Cases} & \textbf{Marginal drop} \\
\midrule
0 & 59 & 0.000 \\
1 & 62 & 0.065 \\
2 & 88 & 0.239 \\
3 & 142 & 0.507 \\
4 & 47 & 1.000 \\
\bottomrule
\end{tabular}
\end{table}
```

---

## 三、图（AI 给规格，用户画）

### Figure 1：PhrSim 传导链架构图（流程图）—— 放 §3 开头

**必画要素（从左到右流水线）**：

1. **输入**：医生问法（六臂模板）`open / leading / normalizing / closed / multi-barreled / back-chunking`
2. **PhrSim 三层**（嵌套框，标每层职责）：
   - 统计层 statistical layer → 决定「披露多少 / 多确定 / 多完整」，采样自 MTS-Dialog 校准表
   - 规则层 rule layer → 患者立场（披露成本 + 措辞先验）
   - 选择层 selection layer → 选「哪些」事实说，**红线标注：禁读 `is_key`**
3. **输出**：患者披露 = clean evidence list（年龄 / 性别 / 职业 / 主诉 / 已披露事实）
4. **盲判官 blind judge**：只读证据，**红线标注：永远不看措辞**
5. **终点**：诊断（疾病层 + 病因层两层）

**侧边虚线箭头（校准来源，指向统计层）**：
- MTS-Dialog 5,325 对（联合结构）
- 人群调查：Software Advice 0.37 / 0.16、SMILE 0.24（边际隐瞒率）
- Callon 方向锚点 100% / 58% / 22%、3.8×

**底部虚线标注（八维框架）**：八维评分 = 事后归因，**单向箭头、不回馈采样**（标方向）

---

### Figure 2：主发现——疾病本体论边界（三面板）—— 放 §4.4

**面板 (a) 行为定义池三臂梯度（柱状图）**：
- x：open / closed / leading；y：disease-level accuracy（0–1）
- 柱高：**0.9950 / 0.9271 / 0.6357**
- 标注：open vs leading **+35.93 (p=6.5×10⁻⁴²)**；closed vs leading **119:3**；open vs closed **+6.78 (28:1)**

**面板 (b) 器质对照池（柱状图，y 轴放大到 0.85–1.00 以显示平坦）**：
- x：open / leading；y：accuracy
- 柱高：**0.9416 / 0.9270**
- 标注：**+1.46 (p=0.625, n.s.)**；TOST CI **[−0.94, +3.87]** 边际超 ±3pp

**面板 (c) 连续剂量稀释（折线图）**：
- x：behavior-defined share = 0% / ~13% / 50% / 100%；y：open vs leading Δ（pp，0–40）
- 点：**0%→+1.46；13%→+1.1；50%→+6.17；100%→+35.93**
- 趋势：单调上升（标注「方向是 claim，中间点是构造池」）

---

### Figure 3：阈值断裂机制（§4.5 + §4.7）—— 放 §4.5

**主图：前瞻复现 k→准确率曲线（三条判官曲线叠加）**：
- x：retained sensitive-history facts k = 0–4；y：accuracy（0–1）
- 三条曲线：
  - qwen-max（主判官，实线）：**0.000 → 0.400 → 0.631 → 0.938 → 0.967**
  - qwen-plus（虚线）：**0.000 → 0.362 → 0.747 → 0.956 → 0.996**
  - deepseek-chat（虚线）：**0.007 → 0.533 → 0.876 → 0.953 → 0.952**
- 标注断裂点：k=2→3 的陡升（「非线断裂，非平滑梯度」）

**子面板（病种 DSM 对齐，竖线标注标准线）**：
- substance-use（count ≥2/11）：≥2 事实 **0.817**、1 事实 **0.506** → 竖线标在 k=2
- behavioral addiction（count ≥3）：≥3 事实 **0.994**、2 事实 **0.789** → 竖线标在 k=3
- bulimia（合取 binge∧compensatory）：2 事实 **0.020**、3 事实 **0.960** → 竖线标在 k=3

---

## 四、一个待你拍板的顺带项（不属于本图表方案）

三项决定性实验（D-63 产出）的数字——**M1 病史依赖非行为定义对照 +22.50 (36:0)、M3 规则化 DSM 计数器复现 +19.35 (77:0)、M4 披露率参数敏感性**——至今**没有回填论文正文**（只在 D-63 报告里），且论文 §4.2 末尾仍写「a history-dependent-but-not-behavior-defined disease pool — left to future work」。这与「补图表」是两回事：若这三项要进论文，需另派单回填（含一张「决定性实验表」）。是否回填，请你单独拍板。
