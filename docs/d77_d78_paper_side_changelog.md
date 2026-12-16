# D-77 + D-78（论文侧）落地 changelog

> 落地时间：2026-12-16
> 类型：D-77 纯写作（禁改数字）+ D-78 任务二证据叙事重组（§4.1；§4.2 agree outlet 待执行侧数字回填）
> 对应派单：`docs/d77_jing_style_rewrite_dispatch.md`、`docs/d78_direction_b_rewrite_dispatch.md`
> 落地范围：latex 五文件 + `latex/main.tex`（摘要/附录）+ 英文 md + 中文 md + 重编译 main.pdf

## 一、D-77 静永程风格侦探式重组（纯写作）

### 1. 模块命名（全文统一）
- **QSM = Questioning Style Meter**：八维评分框架。首现于摘要、引言 P3/P5、§3.2；命名理由（Meter = 把"怎么问"变成读数）写入 §3.2。
- **ECT = Evidence-Chain Thresholding**：证据链阈值机制。首现于摘要、引言 P4、§4.5（标题 + 正文 + So what）、§6 结论。

### 2. 侦探式重写（4 落点）
- 引言 P4：`Once the chain is measurable, a natural hypothesis is that it acts uniformly... It does not.`（先立朴素假设 → 揭晓失败 → 给数据 → 点 ECT）。
- §4 开头加「朴素假设导航段」+ 非 SOTA 目标声明（"build the instrument that measures where questioning matters"）。
- §4.4 开头侦探式过渡句：`The naive hypothesis---that phrasing moves diagnosis uniformly---fails here.`。
- §4.5 挂 ECT 命名：`evidence-chain thresholding (ECT), not selective suppression`。

### 3. 结构新增
- **Table 1 任务定位表**（引言 P3，紧跟 IQE 任务定义）：五行 √/×（Gated / Prompt-engineered / Persona-driven / Controllable-disclosure / IQE-PhrSim），内容提炼自附录 F `tab:simulators`，不新增数字。
- **teaser Figure 1**：`fig:chain` 从 §3 方法章移到引言（P3 之后），label 保持 `fig:chain`，caption 改为 IQE 闭环 teaser；方法章删占位。

### 4. 句式对齐 + Future Work
- 摘要对齐静永程 5 句模板（痛点 → In this paper, we introduce PhrSim + IQE → QSM + blind judge → 边界 + ECT → Experiments... +35.93 vs +1.46），数字不变，加 QSM/ECT 命名。
- 结论扩为「回顾 + 模块复述 + 实验结论 + Future Work」：physician re-judging subsample / 真实临床对话验证 / 非 shame 话题 reverse-direction（Callon 3.8×）。

## 二、D-78 任务二：§4.1 拉回第一代 H1–H5

- §4.1 新增「Before the simulator, the multidimensional effect is real data」段 + 一张小表：把 MTS-Dialog 真实语料 5,325 对的五条假设 H1–H5 作为**经验证据**补回正文（数字逐字对齐 `docs/step1_results_full.md`）：
  - H1 开放度→信息单元 1.32→2.48（d=−0.979, p=4.9×10⁻¹²³）
  - H2 开放度→溢出 4.9%→13.2%（2.7×, p=3.6×10⁻¹⁶）
  - H3 引导性→附和 14.2%→51.6%（p=5.4×10⁻⁴³）
  - H4 多桶性→漏答 2.8%→8.0%（p=3.7×10⁻⁶）
  - H5 追问→精确 23.2%→74.6%（3.2×, p=4.2×10⁻⁷⁶）
- 落点：措辞改变披露的**质**（四个正交属性），不是单一标量；H3 点出最临床有害的「信息污染」。
- **§4.2 补第四 outlet agree（执行侧数字已落盘后回填）**：leading 0.6127 vs open 0.0865 vs closed 0.1125（全体问句轮口径，附和不计披露 iu=0），并把「一维传导」从一句话升级为显性落点——措辞在四个出口改变披露，但只有 disclosure 把证据送进诊断，completeness / spillover / agreement 都在过程层断掉。三处同步（latex §4.2 + 附录 E + 英文 md + 中文 md）。

## 三、正文 ≤8 页达成（D-76 遗留 tab:main 跨栏问题的解决）

D-76 遗留：`tab:main` 跨栏导致正文 §1–§6 变 9 页。本轮为达成红线「正文 ≤8 页」：

1. **`tab:main` 完整移到附录**（数据零丢失，只移位置，同 fig:chain 先例）：从 §4.4 移出，正文加一句 `Table~\ref{tab:main} (appendix)` 引用；main.tex 新增 `Appendix: Main Results Table`。
2. **Related Work §2.2 压缩**：simulators 详述（已移附录 F）从 11 行压到 1 段（约 6 行）。
3. **Discussion 压缩**：§5.1–§5.4 四小节压为 1 段（「not open-ended questions are better」+ 三条 "we do not claim"），删与 §4/§6 Future Work 重复的 "Read Carefully" 小节。
4. **§4 正文 So what 句 + 详细数字段精简**（数字在图/附录均有，正文保留核心结论）。
5. **跨栏图缩小**：`fig:boundary`、`fig:threshold` 从 `\textwidth` 缩到 `0.72\textwidth`（同 `fig:replication` 先例）。

结果：正文 §1–§6 由 9 页压回 **8 页**（§6 Conclusion 含 Future Work 完整落在第 8 页），Overfull 清零。

## 四、三处同步

- latex：`01_introduction.tex` / `02_related_work.tex` / `03_methods.tex` / `04_experiments.tex` / `05_discussion.tex` / `06_conclusion.tex` / `main.tex`（摘要 + 附录 tab:main）。
- 英文 md `docs/paper/paper_en_v14_numerical_ledger.md`：命名 + 侦探式叙事 + Table 1 + H1–H5 + Future Work。
- 中文 md `docs/paper/paper_zh_v14_numerical_ledger.md`：§4.1 H1–H5。

## 五、红线遵守

- **数字零改动**：+35.93 / +1.46 / +39.00 / +28.75 / +55.78 / 0.9950 / 0.6357 / 0.9416 / 0.9270 / 0.9962 / 0.7770 / 0.4426 / 0.9002 / 0.9214 / 0.3037 / 0.0219 / 所有 p 值 / H1–H5 效应量（1.32→2.48、d=−0.979、2.7×、3.2× 等）一律未动。
- **不暴露工程 bug**：Future Work 只写科学方向。
- **不新增实验、不重跑**：Table 1 与 H1–H5 均为已有内容提炼。

## 六、待办（等执行侧）

1. 执行侧任务一落盘三臂 agree 率后，论文侧回填 §4.2 第四 outlet「agree / information contamination」，并把「一维传导」从一句话升级为显性落点。
