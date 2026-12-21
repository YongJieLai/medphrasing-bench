# D-98 派单：fig1 替换为用户手绘流程图 + 全篇图表排版收口

## 背景

用户已定稿 fig1 新图（患者模拟器流程图初稿），决定**只画流程、不画器质型/行为型对比**（边界留给正文/后续图讲）。新图已放入 `latex_acl/figs/fig_iqe_user.pdf`。本单任务：把新图放进论文并替换现有引言 teaser 图，同时收口全篇图/表的排版美观问题。

## 新图内容（已按 `fig_iqe_user.pdf` 实际内容逐字核对）

**是一个可卡因使用障碍病例贯穿的双分支示意，不是抽象流程图。** 4 模块 + 上下两条分支：

- **Clinician Question**：上分支 Phrasing A（open）真实问句 *"Can you tell me about any substance use, anything at all, even occasionally?"*；下分支 Phrasing B（leading）*"You haven't been using any drugs, have you?"*
- **Patient Simulator**：上分支患者如实披露 *"I get these overwhelming urges to use cocaine... problems with my husband and at work."*；下分支患者否认 *"No... Nothing like that."*
- **Evidence Collection**：上下两张 "Evidence The Patient Disclosed" 病历卡 + "Tests → Findings"。符号约定：每条症状前有 **★（key）= 对诊断重要的证据**；条目尾的 **✓/⭕ = 有没有通过问话或检查得到这条信息**（✓ 得到，⭕ 没得到）。检查项（Blood Tests / Physical Exam）**不标 ★**，因为结果不重要。
  - 上分支（open）：4 条症状全 ✓（4/4，通过问话全部披露）
  - 下分支（leading）：Craving ✓ / Use Despite Harm ✓ / Failed Quit ⭕ / Time Spent ⭕（2/4，后两条被压掉）
  - 两条分支 Tests 相同且都 ✓（通过检查得到了结果，但 Mostly Normal / Heart Rate Fast 不重要，补不回被隐瞒的用药史）
- **Diagnosis**：上分支绿色 ✓（正确），下分支红色 ✗（误诊），无诊断结果文字。
- 新图**没有** QSM 图标、**没有** blind judge 图标（用户有意省略）。

---

## 任务 1（最高优先级）：替换引言 fig:chain 为新图

**目标文件**：`sections/01_introduction.tex` 第 27–32 行的 `fig:chain`。

**处理步骤**：
1. **裁切留白**：原图四周留白大（右侧约 46% 画布是空的）。裁切到内容边界（内容区域约 676×225 px，宽高比约 3.0:1）。可用 `pdfcrop --margins 8` 或重新从 PPT 导出。
2. **栏位调整**：现有 fig_chain 是单栏 `\begin{figure}[t]` + `\includegraphics[width=\linewidth]`（约 3.3in 宽）。新图含**双分支 + 气泡内完整英文句子**，单栏会太小、气泡文字看不清。**建议改为双栏 `\begin{figure*}[t]` + `\includegraphics[width=0.85\textwidth]`**（若坚持单栏，需在结果里说明并接受文字偏小）。
3. **替换**：`includegraphics` 指向新文件（或裁切后覆盖 `figs/fig_chain.pdf`）。
4. **caption 重写**：现有 caption 提到 "scored by the QSM" 和 "read by a blind judge that never sees the wording"，但新图里**没有这两个元素**，caption 与图不一致，必须改。**caption 的职责是"描述图上讲的故事、向读者解释符号"，而不是复述图上的字**（问句原文、症状英文名、检查结果这些图中已印出的文字一律不再抄进 caption）。定稿 caption：

   > Figure 1: How phrasing routes a disclosure. One case (cocaine use disorder) is shown twice—the same question asked in an open and then a leading way. In each branch, the panel lists the evidence that matters for the diagnosis (★) and marks each item ✓ or ⭕ according to whether it was actually obtained, through the patient's words or through tests. Asked openly, the patient reports all four key symptoms and is diagnosed correctly (✓); asked in a leading way, the patient denies, two key symptoms are never obtained, and the normal test results—unmarked because they carry no diagnostic weight—cannot recover them, so the diagnosis flips (✗).

   符号语义（caption 必须照此解释，措辞可微调但语义不得变）：
   - **★（图中每条症状前的 key 标记）= 对诊断来说重要的证据**；检查得到的东西（Blood Tests / Physical Exam）不重要，所以**没标 ★**。
   - **✓ / ⭕ = 有没有通过问话或检查得到这条信息**：✓ 得到了，⭕ 没得到（被 leading 问法压掉）。
   - 硬性约束：**不得**写 QSM、blind judge、disclosure function 等图中没有的抽象机制词；**不得**写"器质型 vs 行为型"边界（正文 §1 已有 ECT 引入）；**不得**把图中已印出的问句原文/症状名/检查结果抄进 caption。

---

## 任务 2：图/表「放到一排」省空间

逐一评估，能并排就并排，不能就说明理由：

| 对象 | 现状 | 处理建议 |
|---|---|---|
| `fig:boundary`（§4.4）+ `fig:threshold`（§4.5） | 两个 `figure*[t]`，各 `0.55\textwidth`，各占一行 | 评估能否各缩到 `0.48\textwidth` 并排成一行。注意两者都是三面板 (a)(b)(c) 横排图，并排后单面板会很小，**若影响可读性则保持现状并在结果里说明**。 |
| `tab:distributions` + `tab:calibration`（附录 G） | 两个单栏 `table[h]` 小表（3–4 行） | **强烈建议并排**：用 `minipage`（各 0.48\textwidth）放进一个 `figure*`，省约半页。 |
| `tab:main` + `tab:per_template_dose`（main.tex 附录） | tab:main 4 行小表 + per_template_dose 13 行长表 | tab:main 很小可考虑与文字并排，per_template_dose 过长，**不建议并排**，仅确认位置。 |

目标：**页数不增加，最好能减少**（当前正文仍 9 页超限）。

---

## 任务 3：表格跨行 / 不美观检查与修复

| 位置 | 问题 | 处理 |
|---|---|---|
| `tab:positioning`（引言，第 9 行） | "Controllable-disclosure (SAPS, Liu, VeriSim, MedDialBench, MoBayes)" 在 `p{2.3cm}` 列里换行约 4–5 行，行高突兀 | 缩短该行文字（如 "Controllable-disclosure (SAPS, Liu, et al.)"）或调列宽，让整行 ≤ 2 行。 |
| `tab:outlets`（附录 E，第 117–126 行） | `\multirow{3}{*}{\textbf{Yes}}` 与 Disclosure rate 3 行内容对齐；"Reaches diagnosis?" 列出现 multirow 跨行 | 检查 multirow 垂直居中是否对齐，必要时改为每行重复写或加 `booktabs` 行距。 |
| `tab:simulators`（附录 F，第 140 行） | 中间列 `p{8.0cm}` 长文字换行密集，行高不齐 | 检查换行密度，必要时缩列宽或精简文字。 |
| 全局 | 各 `table[t]` / `table[h]` 浮动位置 | 编译后检查有无表格跨页断裂、与正文错位、`[h]` 表卡在奇怪位置（尤其 `tab:dose` 用 `[h]` 在 §4.5 中段）。 |

---

## 验收标准

1. `latex_acl/compile.sh` 编译通过，无 overfull/underfull 明显错误。
2. fig:chain 换成新图，**caption 与图一致**（无 QSM / blind judge 指涉）。
3. 页数 ≤ 现状（9 页），若并排成功则更少。
4. 无表格跨行突兀、multirow 错位、浮动卡位。
5. 回传：修改 diff + 编译后的 PDF 页数说明 + 每张图/表改动的「改前→改后」一句话。

## 交付

- 修改 `sections/01_introduction.tex`（fig:chain 替换 + caption）
- 新图裁切后文件（`figs/fig_chain.pdf` 或新文件名）
- 按任务 2/3 调整的 `sections/04_experiments.tex`、`sections/appendix_details.tex`、`main.tex`
- 结果文档 `docs/d98_fig1_placement_results.md`
