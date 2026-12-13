# D-74 三项实验回填 + 8 页正文重排（ICML 页数合规）

> 一句话：任务一把 D-73 重跑后的三项决定性实验（新口径数字）回填进论文（含 §4.4 边界叙事升级），任务二把正文压到 ICML 的 8 页上限、次要内容拆进附录。**先做任务一，再做任务二。**

## 前置

- 三项实验新口径数字已由主控逐例重算验收（`docs/d73_decisive_rerun_results.md` + 落盘 jsonl），本单数字**照抄下面的锁定值**，禁自编、禁回退到旧口径（+22.50 / +19.35 / +12.31 已作废）。
- ICML 2026 规则（已查证）：正文 ≤8 页，参考文献+附录无限页、同一 PDF；超 8 页自动拒稿。
- 现状：`latex/main.pdf` 正文约 11 页（D-72 加 5 表前），超 3 页，回填后更超，必须重排。

---

## 任务一：三项实验回填（新口径数字）

### 1.1 M1 回填 —— §4.4 边界叙事升级（核心，必须进正文）

**改什么**：§4.4 里把「边界 = 疾病类型（behavior-defined vs organic）」升级为「边界 = 诊断证据可隐瞒性（concealable history vs objective findings）」。M1 是这条升级的决定性证据。

**落点**：§4.4 在「judge counterfactual」段之后、「三臂梯度」段之前，新增一段（约 6-8 行）：

> 边界维度是「证据可隐瞒性」而非「疾病类型」。为排除「边界是行为定义疾病独有」的替代解释，我们构造 4 类**非行为定义但病史依赖**的疾病——不典型心绞痛（atypical ACS）、甲状腺毒症、系统性红斑狼疮、多发性硬化（各 40 例，共 160 例）——其诊断关键证据只能靠问诊获得（主观症状/时间线/发作模式），但判据是临床标准组合而非 DSM-5 行为计数。设计校验：删除关键病史后诊断 100% 翻转，坐实「病史依赖」。主实验 open 1.0000 vs leading 0.7125，**+28.75pp（46:0, p=2.8×10⁻¹⁴）**，四类全部显著翻转（+12.5 ~ +45.0pp）。因此边界不在「疾病本体」而在「证据是否只能靠问诊获得、可被引导式问法诱导漏报」——行为定义疾病与非行为定义疾病**都**因关键证据可隐瞒而翻转，器质疾病因客观检查兜底而平坦。这与此前 AOE/FOE 框架一致。

**同步改**：§4.2 末尾「a history-dependent-but-not-behavior-defined disease pool — left to future work」改为指向 §4.4 的 M1 对照（如「…which we supply in Section 4.4」）。

**锁定数字**：open 披露率 1.0000 / leading 0.6000；open 准确率 1.0000 / leading 0.7125；Δ +28.75pp (46:0, p=2.84e-14)；分类 atypical_acs +12.50 / thyrotoxicosis +32.50 / SLE +45.00 / MS +25.00；TOST 90% CI [−0.2285, +0.3465]（等价不成立）。

### 1.2 M3 回填 —— §4.5 规则化 DSM 计数器（防御性）

**落点**：§4.5 阈值断裂段末尾加一句（正文极简）+ 附录详细。

**正文一句**（约 2-3 行）：

> A deterministic DSM-5 rule counter (zero LLM) reproduces the headline direction, magnitude, and threshold-break shape, with the rule break landing exactly at the criterion count line (k=2 for substance-use ≥2/11) — confirming the threshold is a property of the criterion structure, not of the LLM judge's semantics.

**锁定数字（正文一句 + 附录表）**：规则 Δ **+55.78pp (222:0, p=2.97e-67)**（open 1.0000 / leading 0.4422）；LLM 对照 **+35.93pp (144:1)**；逐例一致率 open 0.9950 (396/398)、leading 0.7613 (303/398)；规则断崖 k=1→2（跳升 +0.746）。

### 1.3 M4 回填 —— §4.5 披露率敏感性（防御性，正文一句 + 附录）

**正文一句**（约 2 行）：

> The headline open-versus-leading effect (+35.93pp) is fully robust to closed-arm disclosure-rate perturbation (four configurations, invariant), while the "closed not significant" threshold is U-shaped — insignificant at the 0.578 literature anchor, significant at both extremes.

**锁定数字（附录表）**：closed 四配置 open−closed：0.617 → +6.78 (28:1, p=1.1e-7)；0.578 → +1.26 (6:1, p=0.125)；0.400 → +1.01 (4:0, p=0.125)；0.219 → +7.54 (31:1, p=1.5e-8)。

---

## 任务二：8 页正文重排（ICML 合规）

**目标**：正文（不含参考文献和附录）≤8 页。做法：把「锦上添花的鲁棒性/细节」拆进 `\appendix` 之后的附录，正文只留核心结论。

### 2.1 必留正文（critical，不拆）

- §4.4 主发现（边界 + 三臂梯度 + 器质平坦 + 剂量曲线 + M1 边界升级段）
- §4.5 机制（阈值断裂，含 M3/M4 的正文一句话）
- §4.3 盲读（精简成 3-4 行）
- §4.2 三 outlet（可精简，但「只有披露到诊断」的结论保留）

### 2.2 拆进附录（正文留一句 + 详细进 `\appendix`）

| 内容 | 正文处理 | 附录放什么 |
|---|---|---|
| §4.6 广度池鲁棒性 | 留一句「breadth pool reproduces (+39.00, see Appendix)」 | 全段 + 三种子数字 |
| §4.7 复现细节 | 留一句核心结论（多判官/backbone 复现，数值进附录） | 表 D 复现总表 + 多判官/backbone/非盲详细 |
| 表 A 三 outlet | 保留或精简（看页数，若超则进附录） | 三 outlet 完整表 |
| 表 C counterfactual 分类 | 精简成一句 + 指向附录 | 完整 77 例分类表 |
| M3/M4 详细数字 | 正文一句（任务一已写） | 完整数字 + 对照表 |
| §5 limitations 细节 | 精简每条为一句 | 长段说明 |

### 2.3 技术要点

- 用 `\appendix` 命令把拆出内容移到参考文献之前、附录区。
- 每拆一项，正文留一句「（see Appendix）」，保证正文可独立读懂核心结论。
- **编译验证**：完成后编译 `latex/main.tex`，`pdfinfo` 确认正文（References 之前）≤8 页。若本地无 LaTeX 环境则注明，并给出「按当前排版估算正文页数」。
- 中文 markdown、英文 markdown 同步改（markdown 版无页数限制，但附录拆分结构保持一致，方便对照）。

## 红线（禁做）

1. **禁改任何数字**：+35.93 / +1.46 / +39.00 / +28.75 / +55.78 / +47.24 / +34.92 / +32.91 / +40.95 / +17.10 / +11.20 等一律不动（M1/M3/M4 用任务一锁定值）。
2. **不改标题、不改摘要、不改引言**的 behavior-defined/organic 表述——边界升级只动 §4.4 内部 + §4.2 的 future work 句。
3. 不跑实验（全部复用 D-64/D-65/D-73 已落盘数据）。

## 交付物

- 论文三份（英 markdown / 中 markdown / latex）完成回填 + 附录拆分。
- 编译后的 `latex/main.pdf`（正文 ≤8 页）或页数估算说明。
- 提交说明写清「D-74：三项实验回填（M1 边界升级 + M3 + M4）+ 8 页重排」。

## 一句话交付目标

把 D-73 三项新口径实验回填进论文（含 §4.4 边界从「疾病类型」升级为「证据可隐瞒性」），并把正文压到 ICML 8 页、鲁棒性/细节拆进附录，产出可投稿的页数合规版本。
