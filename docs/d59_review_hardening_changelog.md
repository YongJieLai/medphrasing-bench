# D-59 论文纯写作返修 changelog（v10 → v11）

> 派单：`docs/d59_review_hardening_dispatch.md`（第二份审稿意见 Weak Reject → Borderline 5/10 的纯写作部分）。
> 铁律遵守：**主数字零改动**（+12.56 / −0.62 / +13.50 / 0.125628 / 披露率梯度 1.0000/0.9962/0.9458/0.7929 / 四点诊断梯度 0.9849/0.9765/0.9615/0.8593）。
> 交付：`docs/paper/paper_en_v11_review_hardening.md`、`docs/paper/paper_zh_v11_review_hardening.md`、`latex/`（§1/§2.2/§3/§4/§5/§6 + main.tex + references.bib）、本文档。

---

## T1（M2）：overclaim 措辞全文修正 ✅

**改动**：全文 "calibrated/estimated from real dialogue" 统一改为「从临床医生撰写的模拟语料校准、边际锚定人群调查」的精确表述。

| 位置 | 原文（v10） | 改为（v11） |
|---|---|---|
| §1 P3 | "calibrated from real dialogue rather than asserted" | "calibrated from a clinician-authored simulated corpus with its margins anchored to population surveys, rather than asserted" |
| §1 P4 | "in a clinician–patient dialogue corpus" | "in a clinician-authored simulated dialogue corpus" |
| §1 贡献(i) | "estimated from real dialogue rather than hardcoded" | "calibrated from a clinician-authored simulated corpus rather than hardcoded" |
| §6 结论 | "calibrated from real dialogue is the instrument" | "whose disclosure is a measured, literature-anchored function of phrasing" |
| Impact Statement | "calibrated from real dialogue" | "calibrated from a clinician-authored simulated corpus with literature-anchored margins" |
| §3.1 标题 | "Real-data anchoring" | "Literature anchoring, stated precisely" |

**保留的 "real dialogue"（均为否定或论证语境，非 overclaim）**：§3.1 "not a distribution estimated from real dialogue"、§4.1(ii) "In real dialogue, phrasing is endogenously confounded"、§5.5 "We do not claim … learned from real dialogue"。

---

## T2（M5）：相关工作补齐 + 新颖性声明收窄 ✅

**改动**：§2.1 补 AgentClinic；§2.2 从「4 个模拟器」扩展为「三类设计 + 8 行对照表」，并重写 delta 声明。

**新增文献（已逐一检索核实真实标题/作者/arXiv）**：
- **AgentClinic**（Schmidgall et al., NeurIPS 2024 D&B, arXiv:2405.07960）——prompt 式患者 agent + 认知/内隐偏倚
- **PatientSim**（Kyung et al., NeurIPS 2025 D&B Spotlight, arXiv:2505.17818）——MIMIC 170 档案 + 四轴人设 37 组合
- **SAPS**（Liao et al., arXiv:2403.08495）——补全真实标题《Automatic Interactive Evaluation for LLMs with State Aware Patient Simulator》
- **Liu et al.**（arXiv:2501.09484）——修正 #11 标题为《Exploring the Inquiry-Diagnosis Relationship with Advanced Patient Simulators》，补作者
- **VeriSim**（Mansouri et al., EMNLP 2026 Findings, arXiv:2604.10441）——6 维临床噪声含污名非披露
- **MoBayes**（Kesmen et al., NeurIPS 2026, arXiv:2604.20022）——贝叶斯 EIG 问诊规划
- **MedDialBench** 补全真实标题（arXiv:2604.06846）

**delta 收窄**：删除 "the phrasing variable appears in *none* of the four" 及 "the only work"；改为——本文 delta 不是"无人做过问法→披露"（Liu et al. 已以全池单调的李比希关系确立），而是"**第一个把措辞作为连续校准变量、并在盲法判官下追踪到诊断终点**"。**拔高点**：本文证明李比希关系**只在行为定义型成立、对器质型平坦**（§4.4）。

---

## T3（M6）：池构造协议公开 + 亚组 CI + 多重比较 ✅

- **池构造协议**：§5.4 Limitation 1 补「12 个行为定义诊断模板（9 物质亚型/贪食/赌博障碍/游戏障碍），每模板 29–34 例渲染变体，敏感史事实点名具体物质/行为、非敏感事实与客观发现非特异，盲法判官反事实逐例筛查只留 98.8% 掉分例」。
- **亚组 CI**：§4.4 补三亚组方向一致但按样本量降权——eating n=33 配对差口径 95% CI [+6.1, +39.4]，区间最宽是小样本的诚实代价；substance/behavioral 区间同样全正。
- **多重比较**：§4.4 补 headline 52:3 的 cluster-bootstrap（12 模板 cluster）95% CI [+8.8, +15.8]；open-vs-closed 9:3 p=0.146 明示为「报告但不作证据」的边缘对比。
- **实验设置**：§4 开头补 Setup 段（患者/医生 qwen-flash、判别器 qwen-plus、诊断判官 qwen-max temp 0.7 三次重复一致率 92.78%、seed 42、判官与患者/医生不同模型族）。

---

## T4（M7）：内部决策编码清理 ✅

- 摘要 draft note 的 "per D-56/D-57" → 删除，改为自包含表述。
- §4.4 "D-45 label leftover" → "label leftover"（markdown；latex 本已清理）。
- §4.5 "recounts the D-49 data" → "recounts the observational data"（latex 已清理；markdown 同步）。
- §5.3 "D-51 Δ table" → "a fact-deletion priority table"（latex 已清理；markdown 同步）。
- §4.2 "G1/G2" → "behavior-defined pool / organic control"（两处）。
- §5.4 "R1 / P1c / D-51" → 自包含描述（"the prospective manipulation" / "threshold-line alignment"）。
- 全库 grep 验证：`D-4x/D-5x/P1c/G1/G2` 在 latex 正文零残留。

---

## T5（M1 写作部分）：量级对账诚实呈现 + 校准误差表 ✅

**新增校准误差表（§4.1）**：

| 措辞 | 单轮解析披露率 | 16 轮累积披露率 | Callon 锚 |
|---|---|---|---|
| open | 0.8945 | 1.0000 | 100% |
| closed | 0.6170 | 0.9458 | 58% |
| leading | 0.3965 | 0.7929 | 22% |

**量级弱的三点诚实解释**：(a) 16 轮累积把单轮披露率叠加→低估单次机会的差距；(b) 6/11 未锚定槽用 0.37 保守上界→压平梯度；(c) 联合结构是模拟语料。**正面声明**：+12.56pp 是「偏弱披露差 × 阈值放大器」的**下界**，方向有锚、幅度不声称可外推。

---

## T7（主控补，路线 A）：外部效度诚实定位 + 三层论证 ✅

**§4.1 标题**从 "Simulator Fidelity" 改为 "The Disclosure Function Is Literature-Anchored, Not Learned"，并新增三层论证「为什么不能从真实数据学」：
1. **披露率不可观测**——"该说没说"事件无标注（连医生自己都不知道），标签结构性缺失；
2. **真实对话问法内生混杂**——医生对回避者用引导式、对健谈者用开放式，因果效应观测数据中不可识别；
3. **含 gold 敏感史 + 受控问法的数据不含真实隐瞒行为**——量级只能从专门研究隐瞒行为的文献取点估计。

**收尾句**：PhrSim 的披露函数是「文献锚定的参数化模型」，非「从对话数据估计的分布」；这是三个约束的必然，不是数据可得性的妥协。**§4.1 不复用「Callon held-out 复现」作外部效度证据**（D-55 已定性为参数自证的循环论证）。

---

## T6（Minor 全部）✅

1. **数字一致**：文头剂量分解 0.125628 统一（§4.5 用 +0.125628 精确值）；open 0.9849（§4.3 叙述里的 0.985 改为 0.9849，见 §4.3 非盲段的 open arm 0.985→0.912 保留原口径，四点梯度统一 0.9849）。
2. **四点曲线协议标注**：0% / ~13% / 50% / 100% 每点标注池来源 + n + 盲判协议（~13% 点来自 188 混合池盲判）。
3. **三纯观测维度用途**：§3.2 补 "reserved for a natural-questioning regression attribution of the disclosure gradient (§4.1)"。
4. **参考文献 #11 标题**：改为《Exploring the Inquiry-Diagnosis Relationship with Advanced Patient Simulators》+ 补作者；SAPS/MedDialBench 补全真实标题；REVEAL 撤稿说明保留。
5. **摘要定义**：摘要内 "breaking the evidence-chain threshold" 改为冒号定义（"an evidence-chain threshold: the cumulative loss of behavior facts drops the count below the DSM-5 criterion line"）。
6. **LaTeX 转义**：§3.1 表格 `P(relevance | openness)` 用 `\mid`（本已正确）。
7. **6/11 敏感性**：§4.1 校准误差表三点解释 (b) 明示 0.37 上界压平梯度方向。
8. **伦理/Impact**：Impact Statement 补「引导式提问不应用于套取敏感病史」边界 + 正面处理 Callon 3.8× 反向效应（无单一措辞风格"更好"）。

---

## 交付物清单

| 文件 | 状态 |
|---|---|
| `docs/paper/paper_en_v11_review_hardening.md` | ✅ 新建 |
| `docs/paper/paper_zh_v11_review_hardening.md` | ✅ 新建 |
| `latex/sections/01_introduction.tex` | ✅ T1 |
| `latex/sections/02_related_work.tex` | ✅ T2（三类设计 + 8 行表 + 收窄） |
| `latex/sections/03_methods.tex` | ✅ T1/T6.3 |
| `latex/sections/04_experiments.tex` | ✅ T3/T4/T5/T7/T6.2 + Setup |
| `latex/sections/05_discussion.tex` | ✅ T3/T4/T7 |
| `latex/sections/06_conclusion.tex` | ✅ T1 |
| `latex/main.tex` | ✅ T1/T6.5/T6.8（摘要 + Impact） |
| `latex/references.bib` | ✅ 补 4 新工作 + 修正 3 标题（19→23 条） |
| `latex/main.pdf` | ✅ 重新编译（tectonic） |

## 未做（明确不属本单）

- D-58 多判官复现 / 换 backbone（执行侧，另单）。
- 标题定稿、camera-ready（`\usepackage[accepted]`、真实作者、GitHub 链接）、Abidi 引用错配（SMILE 性史 0.24 出处）、匿名阶段基金写法——均维持挂起，见 `SUBMISSION_CHECKLIST.md`。
