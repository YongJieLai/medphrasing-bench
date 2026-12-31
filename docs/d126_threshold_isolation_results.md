# D-126 执行结果：隔离「阈值放大」调节变量 + 收窄「91% 措辞反应」主张

派单：`docs/d126_threshold_isolation_dispatch.md`（第 5 份审稿，ARD-Review，5.5/10 Reject）。

三个任务：任务 1（收窄措辞，纯文本）、任务 2（实验 A 阈值放大隔离，零 LLM）、任务 3（实验 B 表示匹配评审，需 LLM）。沙箱 `.env` 三个 key 均在，故实验 B 已跑。

---

## 一、任务 1：收窄超证据措辞（已完成，编译 0 Overfull）

改动原则：只改措辞，不动实验与主表数字。六项替换逐处落地，验收 grep 归零。

| # | 位置 | 改动 |
|---|---|---|
| 1 | `01_introduction.tex` 贡献(ii) | `transferable LLM-as-a-judge failure mode` → `input-representation sensitivity (…), not a wording-specific effect` |
| 1 | `04_experiments.tex` §5.2 | `judge's reaction to wording explains ~91%` → `change in input representation (clean evidence list vs. full dialogue, which includes but is not limited to wording) explains ~91%` |
| 1 | `03_methods.tex` §4.4 | `its reaction to wording accounted for ~91%` → `the change in input representation accounted for ~91%`（一致性收窄） |
| 2 | `main.tex` 摘要 / `01_introduction.tex` / `04_experiments.tex` Table 3 caption / `05_discussion.tex` / `appendix_details.tex` 附录 I 第 6 条 | `illustrative (+ upper bound)` → `configuration-dependent (estimate)`，保留「magnitude 依赖 LLM judge 语义、无非 LLM 锚」 |
| 3 | `05_discussion.tex` | 派单引用的 `would not survive` / `one question therefore decides` 在最新 tex 中**已不存在**（主控已改为简洁版），无需改动 |
| 4 | `03_pilot_study.tex` §3.1 | `open/leading questions elicit` → `are associated with`（MTS-Dialog 观察性语料，两处） |
| 5 | `03_methods.tex` §4.2 + `04_experiments.tex` §5.1 | `Only disclosure affects diagnostic accuracy` → `We detect no comparably sized accuracy effect through the other outlets (each within 1 point of open); no equivalence test is run, so this is a failure to detect rather than a proven null`；§5.1 末句 `ask-only evidence is the load-bearing channel` → `ask-only evidence appears to be the load-bearing channel` |
| 6 | `02_related_work.tex` / `01_introduction.tex` / `main.tex` 摘要 | 「first 把问法纳入披露函数」→ 加 `explicit, multidimensional, experimentally controlled` 限定 |

**验收**：`transferable` / `failure mode` / `illustrative` / `reaction to wording` / `Only disclosure affects` 正文 grep 全归零；`upper bound` 仅剩 1 处（`03_methods.tex` 的「0.37 as a conservative upper bound」，指隐瞒率而非诊断效应，属合理保留）。`pdflatex` 编译成功，**0 Overfull，正文 22 页（含附录）与改动前一致**。

---

## 二、任务 2：实验 A —— 阈值放大隔离（Δ(k) 曲线，零 LLM）

**回应 Major 1**：在同一家族（substance-use 297 例）、同一披露分布下，只操纵诊断阈值 k，验证措辞效应 Δ 作为 k 的函数。

**设计**：每例 criterion_map 含 **4 个判据**（D-48 合成时选 core_rank 1–4 的代表性 DSM-5 判据，每判据 1 个敏感史 fact）。两臂披露固定 seed=42：open 披露率 1.0（全部披露）、leading 披露率 0.4426（独立 Bernoulli）。规则「≥k 判据满足 → 阳性」，k=1..11。另附**忠实对照**：直接读 D-64/D-65 主结果落盘实际披露（零采样）。

| k | Δ(k) 采样 (open 1.0 / lead 0.4426) | b:c | p | Δ(k) 忠实 (D-64/D-65 实际) |
|---|---|---|---|---|
| 1 | +0.1044 | 31:0 | 9.3e-10 | +0.1414 (42:0) |
| 2 (真实阈值) | **+0.4377** | 130:0 | 1.5e-39 | **+0.5051 (150:0)** |
| 3 | +0.7643 | 227:0 | 9.3e-69 | +0.7273 (216:0) |
| 4 (判据数) | **+0.9630** | 286:0 | 1.6e-86 | **+0.8687 (258:0)** |
| 5–11 | 0.0000 | — | — | 0.0000 |

**结论**：

1. **算术曲线如实报告**：Δ(k) 从 k=1（+0.1044 采样 / +0.1414 忠实）上升到 k=2（+0.4377 / +0.5051），在同一家族内只变诊断规则；但这并不自动构成独立机制证据。
2. **峰值在 k=4（病例判据数）**：Δ 随 k 单调递增到判据数，k≥5 骤降为 0。这是「open 披露率 ≈1.0 + 每例仅 4 判据」的算术必然（open 全披露满足全部 4 判据，阈值越高 leading 越难满足，Δ 越大；k>4 时两臂都判阴）。
3. **解释边界**：DSM-5 的 substance-use 阈值 k=2 可以定位候选断点，但 Δ 最大值由披露率与判据数共同决定，不能把该曲线表述为对真实诊断机制的独立验证。
4. **诚实边界**：0.4426 是 G1 全池 per-case 平均披露率；按 D-64/D-65 主结果重算，substance 子池 pooled leading rate 为 522/1188 = 0.4394。忠实对照的 Δ 为 +0.1414/+0.5051/+0.7273/+0.8687（k=1..4）。规则判定的 Δ 与 LLM judge 的 Δ 在幅值上不同，且 open 近饱和、每例仅 4 判据时单调趋势由构造决定，因此实验 A 只定位为**算术一致性检查**，不作为独立的阈值机制证据。

**交付**：`outputs/d126_threshold_isolation/threshold_isolation.json`（逐例可重算，附 seed 与披露率参数）+ `d126_threshold_isolation.svg/pdf`（Δ(k) 曲线图，Nimbus Roman 字体对齐 fig_threshold）。

---

## 三、任务 3：实验 B —— 表示匹配评审（跨 4 模型）

**回应 Major 2**：把「清洁列表 vs 完整对话」的混合差异拆开，隔离「问题措辞可见性」。两变体证据完全相同，唯一差 = 医生问题原文是否可见：A（blind）= 清洁证据列表；B（q-visible）= 清洁证据列表 + `Questions asked by the clinician` 原文列表。G1 主池 398 例 × open/leading 两臂 × 4 评审模型 × 3 reps majority（判等层固定 qwen-plus）。数据 796 例 gen + 6368 判官任务，0 fatal_error。

**Δ = acc(q-visible) − acc(blind)**（负 = 附上问题原文后判官准确率下降）：

| 臂 | qwen-max | qwen-plus | deepseek-chat | glm-4-plus | 方向一致 |
|---|---|---|---|---|---|
| **leading** | **−0.1256** (81:31, p=2.5e-6) | **−0.1407** (87:31, p=2.5e-7) | −0.0477 (63:44, p=0.081) | −0.0452 (59:41, p=0.089) | **4/4 负** |
| **open** | −0.0226 (13:4, p=0.049) | −0.0578 (24:1, p=1.6e-6) | +0.0126 (6:11, p=0.33) | +0.0050 (6:8, p=0.79) | 2 负 2 正 |

**结论**：

1. **leading 措辞可见性一致压低判官准确率，跨 4 模型方向全一致（4/4 负）**。这证明「问题措辞可见性」本身（而非完整对话里的患者含糊/否认等混合成分）就能影响判官——因为变体 B 只加了问题原文，证据与患者回答都没变。这是「措辞特异性评审偏置」的**弱版本证据**。
2. **但「可迁移」未坐实**：qwen 系（同厂商）两个显著（p<1e-5），deepseek/glm 两个仅方向一致、未达显著（p≈0.08），且幅值跨厂商差异大（−0.05 vs −0.14）。严格按审稿人「跨模型方向一致」的标准，方向一致满足，但显著性不一致。
3. **效应特异于 leading（诱导性）措辞**：open 臂方向不一（qwen 负、deepseek/glm 正），说明「任何问题可见」并不普适偏置，只有**诱导性问题原文可见**才一致压低准确率。
4. **对 Major 2 的定位**：这支持任务 1 的「输入表示敏感性」收窄版，而非原「transferable failure mode / wording-specific effect」强表述——问题措辞只是输入表示差异的一部分，且其效应跨厂商不稳健；完整对话（non-blind）里剩下的原始语言、含糊、否认等差异可能贡献 91% 的其余部分。

**诚实边界**：实验 B 只隔离了「问题原文可见性」这一维，未反事实改写问题措辞（设计 2 未做）；qwen 系两个模型同厂商，跨厂商（deepseek/glm）效应未达显著，故不能声称「措辞特异性偏置可迁移」；结论维持收窄版表述。

**交付**：`outputs/d126_representation_matched/`（gen 796 例 + judge 6368 任务，逐例可重算）+ 汇总 `d126_representation_matched.json`。
