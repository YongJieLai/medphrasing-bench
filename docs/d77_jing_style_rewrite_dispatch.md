# D-77 静永程风格侦探式重组（写作改造）

> 一句话：按静永程老师顶会论文写作范式，把论文从「半静永程」改造成「侦探式论证弧 + 任务锚点 + 模块专名」的完整形态。**纯写作，不碰任何实验数字，正文仍 ≤8 页。**

## 背景（主控复盘 + 用户拍板）

复盘结论：论文已对齐静永程范式的「引言痛点→任务→贡献」「Related Work 主题分组+定位」「Limitations」，但缺**灵魂三件套**：① 任务定义黑体框 + Table 1 任务定位表；② 侦探式论证弧显性化；③ teaser Figure 1 + 实验章目标声明 + 结论 Future Work。

用户拍板：**重改·侦探式重组 + 起名**。

## 任务零：模块命名（全文统一）

给两个核心组件起缩写专名（静永程风格：缩写 + 望文生义的全称）：

| 组件 | 专名 | 全称 | 首现位置 |
|---|---|---|---|
| 八维评分框架 | **QSM** | Questioning Style Meter | 摘要 + 引言 P3/P5 + §3.2 |
| 证据链阈值机制 | **ECT** | Evidence-Chain Thresholding | 摘要 + 引言 P4 + §4.5 + 结论 |

规则：首次出现写全称 + 缩写（`Questioning Style Meter (QSM)`），后续一律用缩写。命名理由写进 §3.2（QSM 把「医生怎么问」变成可测量维度，Meter 呼应「测量工具」）和 §4.5（ECT 指证据链在 DSM-5 判据阈值处断裂）。**若用户后续换名，全文替换即可，本单先用 QSM/ECT。**

## 任务一：侦探式重写（4 个落点，措辞级）

**1. 引言 P4（当前 `01_introduction.tex` L11）侦探式重写**：从「直接给发现」改为「先立朴素假设 → 揭晓失败 → 悬念 → 分析方向」。新结构：

> 先立假设：`A natural hypothesis is that this chain acts uniformly: phrasing should move diagnosis regardless of the disease being diagnosed.`
> 揭晓失败（悬念）：`It does not. The chain is modulated by the disease ontology...`
> 给数据：+35.93（行为定义）vs +1.46（器质）
> 点出 ECT：`An evidence-chain threshold (ECT) explains why...`

**2. §4 开头加「朴素假设导航段」**（在 Setup 段之后、§4.1 之前）：显性写出全文论证弧，让读者知道每一节在弧线上的位置：

> `Our inquiry starts from a naive hypothesis---that phrasing moves diagnosis uniformly across diseases. Sections 4.1--4.2 calibrate the instrument and trace the chain; Section 4.3 secures the measurement against a leaky judge; Section 4.4 tests the hypothesis and finds it fails, exposing the boundary; Section 4.5 explains the failure through ECT; Sections 4.6--4.7 rule out pool and judge artifacts.`

**3. §4.4 开头侦探式过渡句**：当前「The real effect is confined by what kind of disease is being diagnosed」之前，加一句点明「朴素假设在此失败」：

> `The naive hypothesis---that phrasing moves diagnosis uniformly---fails here. The real effect is confined by...`

**4. §4.5 挂 ECT 命名 + 强化「分析为什么失败」**：当前开头「Why does a disclosure gap of only 0.56...」已是侦探式设问，保留，但把「threshold breaking」统一替换为 `ECT`，并把结尾「the mechanism is uniform suppression × a diagnostic threshold」挂上 ECT 命名。

## 任务二：结构新增（Table 1 + teaser Figure 1）

**1. 新增 Table 1 任务定位对比表（放引言 P3，紧跟 IQE 任务定义）**：静永程的「任务锚点」标配——一张三列 √/× 对比表，让评审一眼看清本文边界。设计如下：

| Approach | Phrasing enters the disclosure function | Blind judge | Boundary finding |
|---|---|---|---|
| Gated simulators (DeepMind / MAQuE) | ✗ | ✗ | ✗ |
| Prompt-engineered agents (AgentClinic / Doctor-R1) | ✗ | ✗ | ✗ |
| Persona-driven (PatientSim) | ✗ | ✗ | ✗ |
| Controllable-disclosure (SAPS / Liu / VeriSim / MedDialBench / MoBayes) | ✗（只参数化 concealment，非 phrasing 维度） | ✗ | ✗ |
| **IQE / PhrSim (Ours)** | **✓**（phrasing 作为离散操纵维度） | **✓** | **✓** |

caption 写清「哪些维度是本文独有」。**内容源自附录 F 的 `tab:simulators` 详表，做任务定位提炼，不新增任何数字。**

**2. teaser Figure 1（把 fig:chain 提升到引言）**：当前 `fig:chain`（传导链架构图）在 §3 方法章开头，应移动到引言（P3 任务定义之后 / P4 发现之前）作为门面图，label 保持 `fig:chain`，caption 改为「teaser：输入 → 方法 → 输出闭环」。方法章 §3 里的图占位删除（同一张图只在引言出现一次）。

## 任务三：句式对齐 + Future Work

**1. 摘要对齐静永程 4-5 句模板**（`main.tex` L41）：数字不变，只调句式 + 加命名：

> ① 痛点（现有模拟器 gated，措辞不进入回答）→ ② `In this paper, we introduce PhrSim ... and the interactive questioning evaluation (IQE) task` → ③ 核心思想（QSM 把 how 变成可测量 + blind judge）→ ④ 发现（边界 + ECT）→ ⑤ `Experiments on a 398-case behavior-defined pool and a 137-case organic control demonstrate ... (+35.93 vs +1.46)`。

**2. §4 实验目标声明**：在 Setup 段末尾加静永程式「非 SOTA 声明」：

> `Here we clarify that our goal is not to build a better diagnostician, but to build the instrument that measures where questioning matters.`

**3. 结论加 Future Work 段**（`06_conclusion.tex`）：从当前 1 段扩为「回顾 + 模块复述 + 实验结论 + Future Work」：

> 回顾 PhrSim + IQE + QSM + ECT → 复述实验结论（边界 + 阈值，+35.93 vs +1.46）→ Future Work 写**有科学价值的方向**：physician re-judging subsample（外推到真人判断）、真实临床对话语料验证、非 shame 话题的 reverse-direction 扩展（Callon 3.8×）。

## 红线（禁做）

1. **禁改任何数字**：+35.93 / +1.46 / +39.00 / +28.75 / +55.78 / 0.9950 / 0.6357 / 0.9416 / 0.9270 / TOST CI / 所有 p 值一律不动。本单只改「叙事 + 命名 + 结构」，不动「数字 + 结论」。
2. **正文 ≤8 页**：新增 Table 1、teaser Figure 1、Future Work 段会加版面，须从冗余处等量压缩（优先：Related Work 的 simulators 详述已移附录 F、Discussion 的重复表述、§4 的 `\emph{So what}` 句可精简）。改完必须重编译验证正文 ≤8 页。
3. **不暴露工程 bug**（延续 D-69 原则）：Future Work 只写科学方向，不写 response_rng / force_wording / category 空置等实验事故。
4. **不新增实验、不重跑**：Table 1 是已有内容的提炼，QSM/ECT 是已有组件的命名，均无新数据。
5. **不删任何表格/图片的数据内容**：fig:chain 只移动位置，Table 1 只从附录 F 提炼。

## 交付物

- 修改 `latex/main.tex`（摘要 + Table 1 位置）、`01_introduction.tex`（侦探式 P4 + Table 1 + teaser Figure 1）、`03_methods.tex`（QSM 命名 + 删 fig:chain 占位）、`04_experiments.tex`（导航段 + 目标声明 + 侦探式过渡 + ECT）、`06_conclusion.tex`（Future Work）；
- 英文 markdown `docs/paper/paper_en_v14_numerical_ledger.md` 同步（命名 + 叙事 + Table 1 + Future Work，数字不变）；
- 重编译 `latex/main.pdf`，正文 ≤8 页、无 Overfull。

## 一句话交付目标

在 8 页内把论文改造成静永程式侦探论证弧：朴素假设 → 失败 → 分析（QSM 测量 + ECT 阈值）→ 边界结论，配上任务定位 Table 1、teaser Figure 1、模块专名，数字零改动。
