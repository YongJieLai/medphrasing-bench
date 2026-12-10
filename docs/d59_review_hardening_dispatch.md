# D-59 论文纯写作返修：overclaim 修正 + 相关工作补齐 + 内部编码清理 —— 派单（论文侧）

> 一句话结论：把两份审稿意见（v10 审稿人 A：W2/W3/W4/W5；审稿人 B：M1/M2/M5/M6/M7 + Minor）里**改论文就能解决**的真问题全部落地。核心是三条：①把「校准自真实对话」的 overclaim 改诚实（M2）；②补齐相关工作并收窄「first/only」声明（M5）；③清理内部决策编码、公开池构造协议、补统计细节（M6/M7）。**不改任何主数字，不做新实验，纯写作。**

---

## 0. 背景

- 两份审稿意见在「量级对账 / 实验设置 / 外部效度 / 多 judge」上高度重合（这些走 D-55/D-58 执行侧）；本单只收**纯写作**部分。
- 主数字（+12.56 / −0.62 / +13.50 / 0.125628 / 披露率梯度 1.0000/0.9962/0.9458/0.7929 / 四点诊断梯度 0.9849/0.9765/0.9615/0.8593）**一律不改**。

---

## 1. 任务清单

### T1（M2）：overclaim 措辞全文修正（最优先）

- 审稿人 B 指出：§1 与摘要说 disclosure function "estimated from **real dialogue** / calibrated from real dialogue"，但 MTS-Dialog 是**模拟语料**（医学标注者与医生共同撰写），真实数据只锚定了三个边际隐瞒率（0.37/0.16/0.24）和两个方向性效应，联合结构全来自合成语料。
- **修正**：全文（摘要 + §1 + §3.1 + 任何 "real dialogue" 出现处）统一改为：
  > "calibrated from a clinician-authored simulated dialogue corpus, with marginals and effect directions anchored to population surveys and audio-recorded studies"
- **禁止**：不得再出现 "estimated from real dialogue / calibrated from real dialogue" 这类把合成语料说成真实对话的措辞。
- 交叉核对：摘要第 14 行 "calibrated from real dialogue rather than asserted"、§1 第 26 行 "calibrated from real dialogue"、§2.2 第 51 行 "calibrates a continuous phrasing→disclosure function on clinician–patient dialogue"——全部过一遍。

### T2（M5）：相关工作补齐 + 新颖性声明收窄

- 补齐并讨论（审稿人 B 列出的清单，**需逐一检索核实真实标题/arXiv/内容后再写**）：
  | 工作 | 定位 | 写法要点 |
  |---|---|---|
  | **PatientSim**（KAIST, NeurIPS 2025 D&B Spotlight） | 四轴人设 + MIMIC 真实档案 | 近两年最显眼顶会患者模拟器，必须进 §2.2 |
  | **AgentClinic**（Schmidgall et al., NeurIPS 2024 D&B） | prompt 式患者 agent + 认知/社会偏扰 | 交互式诊断评测奠基，正文未引是重大遗漏 |
  | **SAPS**（arXiv 2403.08495） | inquiry-conditioned disclosure | 已在参考文献#9却无正文讨论，需进 §2.2 |
  | **Liu et al.**（arXiv 2501.09484，真实标题 *Exploring the Inquiry-Diagnosis Relationship with Advanced Patient Simulators*） | 从真实对话训练模拟器 + Liebig 定律 | **最关键**：其"Liebig 定律是全池单调"，本文恰好证明它**只在行为定义型成立**——这是把论文拔高的最佳写法，弃之可惜 |
  | **MedDialBench**（NeurIPS 2026 在审） | 分级严重度隐瞒维度 + 剂量-反应 | 直接对比"参数化隐瞒 vs 措辞诱发隐瞒" |
  | **VeriSim** | 5 级严重度 stigma-driven non-disclosure | 与 concealment 层直接可比 |
  | **MoBayes**（NeurIPS 2026） | 贝叶斯 + Distrustful 隐瞒画像 | 建议补 |
- **重写 §2.2 的断言**："the phrasing variable appears in *none* of the four" 在补上这些工作后不成立，必须重写为——**本文的 delta 不是"无人做过问法→披露"，而是"第一个把措辞维度作为连续校准变量、并用盲法协议追踪到诊断终点"**。
- **收窄 "first/only" 声明**：审稿人 B 明确指出 Liu et al. 已从真实对话训练模拟器并研究问诊-诊断关系，SAPS 有 inquiry-conditioned disclosure，PWP/VeriSim/MedDialBench 均有可控披露。所有 "the first / the only" 措辞改为此收窄后的声明。

### T3（M6）：池构造协议公开 + 亚组 CI + 多重比较声明

- **池构造协议进正文/附录**：class-A 率 98.8% 的定向合成池如何达成（14 模板 → 变体 → 反事实质检），不能只在 limitation 暗示，需明确写进附录或正文指向。
- **亚组 CI**：eating n=33 的 +23.3 报置信区间；三组（substance/eating/behavioral）方向一致但要按样本量降叙事权重，不夸大"subgroups agree"。
- **多重比较声明**：多臂×多池的大量 McNemar 检验需预声明多重性政策（headline 52:3 任何校正下稳，但 open-vs-closed 9:3 p=0.146 这类边缘结论要说明）。

### T4（M7）：内部决策编码清理

- 全文清理内部编码泄漏：`D-45/49/51/55/56/57`、`R1/R4`、`P1c`、`G1/G2` 等 → 替换为自包含描述（如 "the behavior-defined pool" 而非 "G1"）或公开附录指针。
- 重点位置：摘要脚注第 3 行 "per D-56/D-57"、§4.4 "D-45 label leftover"、§4.5 "inherits the D-51 Δ table"、§4.2 "P1c"。

### T5（M1 写作部分）：量级对账的诚实呈现

- 在 §4.2 或 §5 新增**校准误差表**：sim vs Callon 三点披露率对照——
  | 档位 | 本模拟器(单次) | 本模拟器(16轮累积) | Callon 锚点 |
  |---|---|---|---|
  | open | ~89% | 1.0000 | 100% |
  | closed | ~62% | 0.9458 | 58% |
  | leading | ~40% | 0.7929 | 22% |
- **讨论为何量级弱**（诚实，不甩锅）：①16 轮多轮累积把单次披露率抬高（这是保守设计，效应被低估）；②6/11 未锚定话题槽用 0.37 保守上界可能压平梯度；③MTS-Dialog 是模拟语料。
- **正面声明**：量级差距意味着 +12.56pp 是"偏弱的披露差 × 阈值放大器"的**下界**，真实世界的效应方向一致、量级可能更大——但**不声称**能外推具体幅度，等 D-55 Callon 复现结果（§4.1 留白处标注）。

### T6（Minor 全部）

1. 数字一致：文头 "0.125628" vs 正文 "0.1256" 统一；§4.3 "open 0.985" vs §4.4 "0.9849" 统一。
2. 四点剂量曲线每一点标注池、n、judge 协议（"~13% (+1.1)" 点来自 188 混合池盲法结果，与其它点协议不同）。
3. follow-up/question form/framing 三个纯观测维度的下游用途：给出用途（自然问诊回归归因）或删去收窄宣称。
4. 参考文献 #11 标题错误改为 *Exploring the Inquiry-Diagnosis Relationship with Advanced Patient Simulators*；"REVEAL (ICLR 2027, withdrawn)" 撤稿引用说明理由；逐一核对 arXiv 编号。
5. 摘要中 "breaking the evidence-chain threshold" 先于定义出现，摘要内加一句话定义。
6. §3.1 表格转义 "P(relevance \| openness)" 在 LaTeX 版修正。
7. 6/11 未锚定话题槽用 0.37 上界的敏感性分析（是否系统性压低 leading 臂披露率）。
8. 实践含义 + 伦理：明确"引导式提问不应用于套取敏感病史"的边界，Impact Statement 正面处理 Callon 3.8× 反向效应。

---

## 2. 判据与禁止项

- **判据**：T1–T6 全部落地，v10 → v11；主数字零改动；"real dialogue" overclaim 清零；内部编码清零；§2.2 "none of the four" 断言重写；校准误差表出现。
- **禁止**：不改主数字；不把 M1 的"量级弱"写成"所以我们效应更强"的硬声称（只能说"下界/方向一致"）；不删 Limitations 里的诚实声明来"变好看"。

---

## 3. 交付物

| 文件 | 内容 |
|---|---|
| `docs/paper/paper_en/zh_v11_review_hardening.md` | v11 全文（T1–T6 全部落地） |
| `docs/d59_review_hardening_changelog.md` | 逐条 changelog（对应 T1–T6 每一条的改动位置与理由） |
| `latex/` 同步更新 | §1/§2.2/§3/§4/§5 + references.bib 修正 |

> 依赖提示：§4.1 外部效度（Callon 复现结果）与 Methods 实验设置清单仍留白，等 D-55 完成后 D-56 分期二写入；T5 的校准误差表是写作侧先给框架，D-55 复现结果回来后补实测数。
