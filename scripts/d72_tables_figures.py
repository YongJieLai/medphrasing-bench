"""D-72：把 figures_tables_plan.md 的 5 张表 + 3 个图占位落进论文三份文档。

照抄 figures_tables_plan.md 的表格内容，禁改任何数字。落点：
  表 A（§4.2 三 outlet，新增）、表 B（§4.4 主结果三池，新增）、
  表 C（§4.4 77 例 counterfactual 分类，替代文字盘点）、
  表 D（§4.7 复现总表，新增）、表 E（§4.5 剂量补 drop，替换 tab:dose）。
  图占位：Fig1（§3 开头）、Fig2（§4.4）、Fig3（§4.5），latex 用 figure 环境，
  markdown 用占位注释。图由主控绘制。
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EN = ROOT / "docs/paper/paper_en_v14_numerical_ledger.md"
ZH = ROOT / "docs/paper/paper_zh_v14_numerical_ledger.md"
EXP = ROOT / "latex/sections/04_experiments.tex"
METH = ROOT / "latex/sections/03_methods.tex"


def apply(path: Path, repls: list[tuple[str, str]]):
    text = path.read_text(encoding="utf-8")
    for i, (old, new) in enumerate(repls):
        cnt = text.count(old)
        if cnt != 1:
            print(f"  [WARN] {path.name} 替换#{i}: old 命中 {cnt} 次（应 1），跳过")
            print(f"         old[:80] = {old[:80]!r}")
            continue
        text = text.replace(old, new)
        print(f"  [OK] {path.name} 替换#{i}")
    path.write_text(text, encoding="utf-8")
    print(f"  已写回 {path.name}")


# ===========================================================================
# 英文 markdown
# ===========================================================================
TAB_A_EN = """**Table: three information-collection outlets and whether each reaches the diagnosis.** All rates are blind-judged; completeness and spillover differ from open by under 1 point on diagnosis (§4.4).

| Outlet | Manipulated arm | Behavior-defined pool | Organic control | Reaches diagnosis? |
|---|---|---|---|---|
| Disclosure rate | leading | 0.4426 (open 1.0000) | — | **Yes** |
| Disclosure rate | closed | 0.7770 (open 1.0000) | — | **Yes** |
| Disclosure rate | normalizing | 0.9962 (open 1.0000) | — | **Yes** |
| Completeness | multi-barreled | 0.9002 (open 0.9214) | 0.9017 (open 0.9172) | No (<1 pt) |
| Spillover | back-chunking | 0.3037 (open 0.0219) | 0.3983 (open 0.0966) | No (<1 pt) |

"""

TAB_B_EN = """**Table: main results — the disease-ontology boundary set from both sides.** G1 (behavior-defined) and G2 (organic) are the two pre-registered primary analyses; G3 is the unfiltered breadth-pool reproduction. Δ is the open-vs-leading difference in disease-level accuracy (majority-vote convention).

| Pool | Composition | N | Open acc. | Leading acc. | Δ | b:c | McNemar p |
|---|---|---|---|---|---|---|---|
| G1 Depth | 100% behavior-defined | 398 | 0.9950 | 0.6357 | **+35.93** | 144:1 | 6.5×10⁻⁴² |
| G2 Organic | 100% organic | 137 | 0.9416 | 0.9270 | **+1.46** | 3:1 | 0.625 |
| G3 Breadth | 5,049-pool sample (seed 42) | 1,000 | 0.9670 | 0.5770 | **+39.00** | 398:8 | 2.1×10⁻¹⁰⁶ |

"""

TAB_C_EN = """**The boundary, established by judge counterfactual.** On 77 sensitive-history cases, we counterfactually delete the sensitive-history facts and re-judge:

| Category | n | % | Interpretation |
|---|---|---|---|
| Behavior-defined (lose accuracy without sensitive history) | 24 | 31% | sensitive history = disease evidence (mean loss 0.83) |
| Organic (diagnose correctly from objective findings) | 39 | 51% | sensitive history = etiology only |
| Floor (never diagnosed even in full) | 7 | 9% | — |
| Anomalous (better without the history) | 4 | 5% | — |
| Structurally non-concealable | 3 | 4% | — |
| **Total** | **77** | **100%** | — |

The sensitive history is disease evidence only for the behavior-defined group; in the organic group it is etiology only."""

TAB_D_EN = """**Table: replications and robustness checks.** The open-vs-leading effect (Δ) survives switching the judge across models/vendors, switching the clinician backbone, and re-sampling the breadth pool, and is inflated by a non-blind judge.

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

"""

TAB_E_EN = """| k concealed | Cases | Marginal diagnostic drop |
|---|---|---|
| 0 | 59 | 0.000 |
| 1 | 62 | 0.065 |
| 2 | 88 | 0.239 |
| 3 | 142 | 0.507 |
| 4 | 47 | 1.000 |
"""

en_repls = [
    # 表 A 插到 Stage one 段前
    ("**Stage one: phrasing moves information collection at three distinct outlets.** Three of the manipulated dimensions",
     TAB_A_EN + "**Stage one: phrasing moves information collection at three distinct outlets.** Three of the manipulated dimensions"),
    # 表 B 插到 three-arm 主结果段前
    ("**The boundary, measured end-to-end as a three-arm ordered gradient.** On a 398-case",
     TAB_B_EN + "**The boundary, measured end-to-end as a three-arm ordered gradient.** On a 398-case"),
    # 表 C 替代 77 例 counterfactual 段
    ("**The boundary, established by judge counterfactual.** On 77 sensitive-history cases, we counterfactually delete the sensitive-history facts and re-judge. Only **24 cases (31%)** lose accuracy when the sensitive history is removed---these are precisely the **behavior-defined disorders** (substance use, bulimia, behavioral addictions, and related), whose diagnostic criteria *are* the behaviors; the 24 lose on average **0.83** accuracy. In **39 cases (51%)** the judge still diagnoses correctly from objective findings---these are **organic disorders** (STIs, hepatitis, pancreatitis, COPD), whose criteria are pathophysiological; the remaining cases are floor cases (7, never diagnosed even in full), anomalous (4, better without the history), or structurally non-concealable (3). The sensitive history is disease evidence in the first group and only etiology in the second.",
     TAB_C_EN),
    # 表 D 插到 §4.7 开头（主效应复现段前）
    ("**The main effect replicates across judges, models, and vendors.** Re-scoring",
     TAB_D_EN + "**The main effect replicates across judges, models, and vendors.** Re-scoring"),
    # 表 E 替换 dose 表
    ("| Concealed facts (k) | Cases |\n|---|---|\n| 0 | 59 |\n| 1 | 62 |\n| 2 | 88 |\n| 3 | 142 |\n| 4 | 47 |",
     "| k concealed | Cases | Marginal diagnostic drop |\n|---|---|---|\n| 0 | 59 | 0.000 |\n| 1 | 62 | 0.065 |\n| 2 | 88 | 0.239 |\n| 3 | 142 | 0.507 |\n| 4 | 47 | 1.000 |"),
    # Fig 2 占位（§4.4 主结果段前）
    ("**The boundary, measured end-to-end as a three-arm ordered gradient.** On a 398-case",
     "<!-- Figure 2 (fig:boundary): The disease-ontology boundary — (a) a three-arm ordered gradient on the behavior-defined pool; (b) a flat organic control; (c) a continuous dose curve. To be inserted, drawn by controller. -->\n\n" + "**The boundary, measured end-to-end as a three-arm ordered gradient.** On a 398-case"),
    # Fig 3 占位（§4.5 阈值段前）
    ("**The mechanism is measured, not just fitted.** The dose decomposition recounts",
     "<!-- Figure 3 (fig:threshold): Evidence-chain threshold breaking, reproduced prospectively by direct fact deletion across three judges, with DSM-5 criterion lines. To be inserted, drawn by controller. -->\n\n" + "**The mechanism is measured, not just fitted.** The dose decomposition recounts"),
    # Fig 1 占位（§3 开头）
    ("## 3. Methods\n\n",
     "## 3. Methods\n\n<!-- Figure 1 (fig:chain): PhrSim's end-to-end chain — six question-template arms → three-layer simulator → patient disclosure → blind judge → diagnosis. To be inserted, drawn by controller. -->\n\n"),
]

# ===========================================================================
# 中文 markdown
# ===========================================================================
TAB_A_ZH = """**表：三个信息收集出口及其是否触及诊断。** 全部为盲判口径；完整性与溢出在诊断上与开放相差不足 1 个百分点（§4.4）。

| 出口 | 被操纵臂 | 行为定义池 | 器质对照 | 触及诊断？ |
|---|---|---|---|---|
| 披露率 | leading | 0.4426（开放 1.0000） | — | **是** |
| 披露率 | closed | 0.7770（开放 1.0000） | — | **是** |
| 披露率 | normalizing | 0.9962（开放 1.0000） | — | **是** |
| 完整性 | multi-barreled | 0.9002（开放 0.9214） | 0.9017（开放 0.9172） | 否（<1pt） |
| 溢出 | back-chunking | 0.3037（开放 0.0219） | 0.3983（开放 0.0966） | 否（<1pt） |

"""

TAB_B_ZH = """**表：主结果——疾病本体论边界从两侧确立。** G1（行为定义）与 G2（器质）是两项预注册主分析；G3 是未筛选的广度池复现。Δ 为疾病层准确率的开放对引导差异（majority-vote 口径）。

| 池 | 构成 | N | 开放准确率 | 引导准确率 | Δ | b:c | McNemar p |
|---|---|---|---|---|---|---|---|
| G1 深度 | 100% 行为定义 | 398 | 0.9950 | 0.6357 | **+35.93** | 144:1 | 6.5×10⁻⁴² |
| G2 器质 | 100% 器质 | 137 | 0.9416 | 0.9270 | **+1.46** | 3:1 | 0.625 |
| G3 广度 | 5,049 池样本（seed 42） | 1,000 | 0.9670 | 0.5770 | **+39.00** | 398:8 | 2.1×10⁻¹⁰⁶ |

"""

TAB_C_ZH = """**边界，由判官反事实确立。** 在 77 例敏感史病例上，我们反事实删除敏感史事实并重判：

| 类别 | n | % | 解读 |
|---|---|---|---|
| 行为定义（删敏感史后掉准确率） | 24 | 31% | 敏感史 = 疾病证据（平均损失 0.83） |
| 器质（从客观发现正确诊断） | 39 | 51% | 敏感史 = 仅病因 |
| 地板（即便全证据也诊断不出） | 7 | 9% | — |
| 异常（无病史反而更好） | 4 | 5% | — |
| 结构上不可隐瞒 | 3 | 4% | — |
| **合计** | **77** | **100%** | — |

敏感史仅在行为定义组是疾病证据；在器质组只是病因。"""

TAB_D_ZH = """**表：复现与稳健性检验。** 开放对引导效应（Δ）在跨模型/跨厂商换判官、换医生 backbone、重采样广度池后都存活，且被非盲判官夸大。

| 复现 | 设置 | Δ | b:c | p |
|---|---|---|---|---|
| 主 | qwen-max 判官 | +35.93 | 144:1 | 6.5×10⁻⁴² |
| 判官 | qwen-plus | +34.92 | 141:2 | 1.8×10⁻³⁹ |
| 判官 | deepseek-chat | +32.91 | 133:2 | 4.2×10⁻³⁷ |
| 医生 backbone | qwen-plus（判官固定） | +40.95 | 165:2 | 1.5×10⁻⁴⁶ |
| 广度池 | seed 42（n=1,000） | +39.00 | 398:8 | 2.1×10⁻¹⁰⁶ |
| 广度池 | seed 123 | +17.10 | 180:9 | 1.9×10⁻⁴² |
| 广度池 | seed 2024 | +11.20 | 118:6 | 4.4×10⁻²⁸ |
| 非盲判官 | qwen-max（看措辞） | +47.24 | 189:1 | — |

"""

zh_repls = [
    ("**第一段：问法在三个不同出口移动信息收集。** 被操纵维度中有三个",
     TAB_A_ZH + "**第一段：问法在三个不同出口移动信息收集。** 被操纵维度中有三个"),
    ("**边界，端到端测为三臂有序梯度。** 在一个 398 例",
     TAB_B_ZH + "**边界，端到端测为三臂有序梯度。** 在一个 398 例"),
    ("**边界，由判官反事实确立。** 在 77 例敏感史病例上，我们反事实删除敏感史事实并重判。只有 **24 例（31%）**在敏感史移除后掉准确率——恰是**行为定义型疾病**（物质使用、贪食、行为成瘾及相关），其诊断标准*就是*那些行为；这 24 例平均掉 **0.83** 准确率。在 **39 例（51%）**中判官仍从客观发现正确诊断——这些是**器质型疾病**（性传播感染、肝炎、胰腺炎、COPD），其标准是病理生理性的；其余病例是地板例（7，即便有全证据也诊断不出）、异常例（4，无病史反而更好）、或结构上不可隐瞒（3）。敏感史在第一组是疾病证据，在第二组只是病因。",
     TAB_C_ZH),
    ("**主效应跨判官、跨模型、跨厂商复现。** 用主判官",
     TAB_D_ZH + "**主效应跨判官、跨模型、跨厂商复现。** 用主判官"),
    ("| 隐瞒事实数 (k) | 病例数 |\n|---|---|\n| 0 | 59 |\n| 1 | 62 |\n| 2 | 88 |\n| 3 | 142 |\n| 4 | 47 |",
     "| 隐瞒事实数 k | 病例数 | 边际诊断降幅 |\n|---|---|---|\n| 0 | 59 | 0.000 |\n| 1 | 62 | 0.065 |\n| 2 | 88 | 0.239 |\n| 3 | 142 | 0.507 |\n| 4 | 47 | 1.000 |"),
    ("**边界，端到端测为三臂有序梯度。** 在一个 398 例",
     "<!-- 图 2（fig:boundary）：疾病本体论边界——(a) 行为定义池三臂有序梯度；(b) 平坦器质对照；(c) 连续剂量曲线。待插入，图由主控绘制。 -->\n\n" + "**边界，端到端测为三臂有序梯度。** 在一个 398 例"),
    ("**机制是被测量的，而非仅拟合。** 剂量分解复述观测数据",
     "<!-- 图 3（fig:threshold）：证据链阈值断裂，经直接删事实在三个判官上前瞻复现，含 DSM-5 判据线。待插入，图由主控绘制。 -->\n\n" + "**机制是被测量的，而非仅拟合。** 剂量分解复述观测数据"),
    ("## 3. 方法\n\n",
     "## 3. 方法\n\n<!-- 图 1（fig:chain）：PhrSim 端到端链条——六问法模板臂 → 三层模拟器 → 患者披露 → 盲判官 → 诊断。待插入，图由主控绘制。 -->\n\n"),
]

# ===========================================================================
# latex（04_experiments.tex + 03_methods.tex）
# ===========================================================================
TAB_A_LATEX = r"""\begin{table}[h]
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

"""

TAB_B_LATEX = r"""\begin{table}[h]
\caption{Main results: the disease-ontology boundary set from both sides. G1 (behavior-defined) and G2 (organic) are the two pre-registered primary analyses; G3 is the unfiltered breadth-pool reproduction. $\Delta$ is the open-vs-leading difference in disease-level accuracy (majority-vote convention).}
\label{tab:main}
\centering\small
\begin{tabular}{@{}llccccc@{}}
\toprule
\textbf{Pool} & \textbf{Composition} & \textbf{N} & \textbf{Open} & \textbf{Leading} & $\boldsymbol{\Delta}$ & \textbf{McNemar $p$} \\
\midrule
G1 Depth   & 100\% behavior-defined & 398 & 0.9950 & 0.6357 & \textbf{$+35.93$} (144:1) & $6.5\times10^{-42}$ \\
G2 Organic & 100\% organic         & 137 & 0.9416 & 0.9270 & \textbf{$+1.46$}  (3:1)   & $0.625$ \\
G3 Breadth & 5{,}049-pool sample   & 1{,}000 & 0.9670 & 0.5770 & \textbf{$+39.00$} (398:8) & $2.1\times10^{-106}$ \\
\bottomrule
\end{tabular}
\end{table}

"""

TAB_C_LATEX = r"""\begin{table}[h]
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

The sensitive history is disease evidence only for the behavior-defined group; in the organic group it is etiology only.

"""

TAB_D_LATEX = r"""\begin{table}[h]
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

"""

exp_repls = [
    # 表 A
    ("\\textbf{Stage one: phrasing moves information collection at three distinct outlets.} Three of the manipulated dimensions",
     TAB_A_LATEX + "\\textbf{Stage one: phrasing moves information collection at three distinct outlets.} Three of the manipulated dimensions"),
    # 表 B
    ("\\textbf{The boundary, measured end-to-end as a three-arm ordered gradient.} On a 398-case",
     TAB_B_LATEX + "\\textbf{The boundary, measured end-to-end as a three-arm ordered gradient.} On a 398-case"),
    # 表 C 替代 counterfactual 段
    ("\\textbf{The boundary, established by judge counterfactual.} On 77 sensitive-history cases, we counterfactually delete the sensitive-history facts and re-judge. Only \\textbf{24 cases (31\\%)} lose accuracy when the sensitive history is removed---these are precisely the \\textbf{behavior-defined disorders} (substance use, bulimia, behavioral addictions, and related), whose diagnostic criteria \\emph{are} the behaviors; the 24 lose on average \\textbf{0.83} accuracy. In \\textbf{39 cases (51\\%)} the judge still diagnoses correctly from objective findings---these are \\textbf{organic disorders} (STIs, hepatitis, pancreatitis, COPD), whose criteria are pathophysiological; the remaining cases are floor cases (7, never diagnosed even in full), anomalous (4, better without the history), or structurally non-concealable (3). The sensitive history is disease evidence in the first group and only etiology in the second.",
     TAB_C_LATEX),
    # 表 D 插到 §4.7 开头
    ("\\textbf{The main effect replicates across judges, models, and vendors.} Re-scoring",
     TAB_D_LATEX + "\\textbf{The main effect replicates across judges, models, and vendors.} Re-scoring"),
    # 表 E 替换 tab:dose
    (r"""\begin{table}[h]
\caption{Dose decomposition: case counts at each number of concealed behavior facts.}
\label{tab:dose}
\centering
\small
\begin{tabular}{@{}cc@{}}
\toprule
\textbf{$k$ concealed} & \textbf{Cases} \\
\midrule
0 & 59 \\
1 & 62 \\
2 & 88 \\
3 & 142 \\
4 & 47 \\
\bottomrule
\end{tabular}
\end{table}""",
     r"""\begin{table}[h]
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
\end{table}"""),
    # Fig 2（§4.4）
    ("\\textbf{The boundary, measured end-to-end as a three-arm ordered gradient.} On a 398-case",
     r"""\begin{figure}[t]
\centering
\includegraphics[width=\linewidth]{figs/fig_boundary.pdf}
\caption{The disease-ontology boundary: (a) a three-arm ordered gradient on the behavior-defined pool; (b) a flat organic control; (c) a continuous dose curve.}
\label{fig:boundary}
\end{figure}

""" + "\\textbf{The boundary, measured end-to-end as a three-arm ordered gradient.} On a 398-case"),
    # Fig 3（§4.5）
    ("\\textbf{The mechanism is measured, not just fitted.} The dose decomposition recounts",
     r"""\begin{figure}[t]
\centering
\includegraphics[width=\linewidth]{figs/fig_threshold.pdf}
\caption{Evidence-chain threshold breaking, reproduced prospectively by direct fact deletion across three judges, with DSM-5 criterion lines.}
\label{fig:threshold}
\end{figure}

""" + "\\textbf{The mechanism is measured, not just fitted.} The dose decomposition recounts"),
]

# Fig 1（§3 开头，03_methods.tex）
meth_repls = [
    ("\\section{Methods}\n\nWe instantiate",
     "\\section{Methods}\n\n" + r"""\begin{figure}[t]
\centering
\includegraphics[width=\linewidth]{figs/fig_chain.pdf}
\caption{PhrSim's end-to-end chain: six question-template arms $\rightarrow$ three-layer simulator $\rightarrow$ patient disclosure $\rightarrow$ blind judge $\rightarrow$ diagnosis.}
\label{fig:chain}
\end{figure}

""" + "We instantiate"),
]


def main():
    print("== 英文 markdown ==")
    apply(EN, en_repls)
    print("== 中文 markdown ==")
    apply(ZH, zh_repls)
    print("== latex 04_experiments.tex ==")
    apply(EXP, exp_repls)
    print("== latex 03_methods.tex ==")
    apply(METH, meth_repls)
    # 建 figs 目录 + .gitkeep
    figs = ROOT / "latex/figs"
    figs.mkdir(parents=True, exist_ok=True)
    (figs / ".gitkeep").touch()
    print(f"== 已创建 {figs}/.gitkeep ==")


if __name__ == "__main__":
    main()
