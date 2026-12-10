# v10 审稿意见（第二份，Weak Reject → Borderline 5/10）

> 审稿人 B，ICML 主会标准，结合 2024–2026 顶会/主流工作对比。审实质内容，不审图片/格式。
> 落盘日期：2026-12-10。配合 `d58_multijudge_replication_dispatch.md`（执行侧）+ `d59_review_hardening_dispatch.md`（论文侧）返修。

## 一、Summary

PhrSim（MTS-Dialog 5,325 对问答统计校准的披露函数）+ IQE + CoBench + blind judge 闭合「提问→披露→诊断」链。核心发现：链条被疾病本体论 sharply bounded——行为定义型 open vs leading +12.56pp（p=1.5e-10⁻¹²），器质型 −0.62pp（TOST ±2pp 等价）；机制=证据链阈值断裂，剂量分解精确闭合并经前瞻事实删除复现。

## 二、领域定位表（近两年工作对比，关键缺员）

| 工作 | 出处 | 状态 |
|---|---|---|
| AgentClinic | NeurIPS 2024 D&B | 正文未引用——重大遗漏 |
| SAPS | arXiv 2403.08495 | 参考文献#9却未进 §2.2 |
| Liu et al. (Liebig) | arXiv 2501.09484 | 仅列#11且标题被改写，正文零讨论——**对新颖性最直接威胁** |
| PatientSim (KAIST) | NeurIPS 2025 D&B Spotlight | 完全未引用 |
| MedDialBench | NeurIPS 2026 在审 | 隐瞒维度需对比 |
| VeriSim / MoBayes | — | 未引用，建议补 |

**总评**：核心 delta（连续校准措辞→披露 + blind 闭合 + 本体论边界三组合）真实清晰，但 "first/only" 超出证据。新颖性需收窄为「**第一个把措辞维度作为连续校准变量、并用盲法协议追踪到诊断终点**」。

## 三、Strengths（6 条，略）

§4.3 盲法发现（~91% 措辞污染）对全领域有警示价值，单凭此节即可独立成篇；两段式叙事干净；边界双侧+连续剂量曲线；TOST 等效检验罕见且值得提倡；前瞻复现阈值断裂；Limitations 异常坦率。

## 四、Major Concerns（按严重度）

1. **M1（最实质）**：校准效应量级与 Callon 锚点严重不符——sim 披露率 open 1.0000/closed 0.9458/leading 0.7929 vs Callon 100/58/22%。closed 漏 5.4pp vs 真实 42%、leading 漏 20.7pp vs 真实 78%。论文只说"方向一致"，量级差只字未提。后果：+12.56pp = 偏弱披露差(0.21)×阈值放大器，读者不知道哪部分能外推。**§4.1 外部效度不能 defer**。建议：校准误差表 + 讨论原因 + held-out 复现。
2. **M2**：摘要/§1 "estimated from real dialogue" 与 §3.1/Limitation5 "MTS-Dialog 是 simulated" 自相矛盾。真实数据只锚定三个边际(0.37/0.16/0.24)+两个方向效应，联合结构全来自合成语料。→ 统一改为 clinician-authored simulated corpus。
3. **M3**：Judge 即真理——阈值机制有"同义反复"风险。删行为事实至 DSM-5 标准数以下→诊断翻转，对知道 DSM-5 的 LLM judge 是定义性事实。建议：多 judge 复现 + 临床医生子样本重判 + 讨论明确"测的是证据→LLM 判读下的诊断"。
4. **M4**：单一 backbone 依赖不明——通篇未说明医生 agent 与 judge 是哪个模型。领域现状 MAQuE 测 12 个、MedDialBench 5 个、PWP 3 个。headline 都可能是单 judge 特性。最低要求：主结果 ≥2 judge 复现 + 医生侧说明模型。
5. **M5**：相关工作缺员（见上表）。§2.2 "phrasing variable appears in none of the four" 补上后必须重写。
6. **M6**：池构造与统计——eating n=33 报 CI；class-A 98.8% 构造协议进正文/附录；McNemar 多重比较政策；剂量分解是恒等式重述、重心移向前瞻实验。
7. **M7**：内部决策编码（D-45/49/51/R1/G1/G2 等）泄漏进正文，读者无从查证，必须替换为自包含描述。

## 五、Minor（8 条，略，见 d59 T6）

数字不一致（0.125628 vs 0.1256；open 0.985 vs 0.9849）、四点曲线协议标注、三纯观测维度用途、参考文献#11标题错误、摘要定义顺序、LaTeX 转义、6/11 未锚定话题槽敏感性、伦理/Impact Statement。

## 六、给作者的问题

1. 医生 agent 与 judge 各是什么模型？换 judge 后边界是否成立？
2. 披露率梯度 vs Callon 的量级差如何解释？D-55 预期闭合多少？
3. 剂量分解 k 是配对差还是边际计数？
4. eating n=33 的 +23.3 CI？
5. 定向合成池构造协议能否公开？

## 七、结论

| 维度 | 评价 |
|---|---|
| 新颖性 | 组合新颖，但 first/only 需收窄 |
| 方法学贡献 | **高**（blind judge 一节 + TOST + 逐案 adjudication） |
| 实证充分性 | 不足：外部效度(M1)+单 backbone(M4)+judge 同义反复(M3)三硬短板 |
| 诚实度 | 高 |
| 写作 | 清晰，但内部编码泄漏必须清理 |

**结论：Weak Reject → Borderline（5/10）**。升 Accept 条件：(1) 多 judge(≥2)复现边界与阈值曲线；(2) Callon 锚点定量复现或正面解释量级差；(3) 医生/judge 模型身份公开 + 至少一个额外 backbone 复核主结果；(4) 重写新颖性声明并补齐相关工作。若 rebuttal 交付 (1)(2) 愿上调分数。

## 主控派单映射

| 审稿意见 | 派单 |
|---|---|
| M1 量级对账写作部分 + M2 + M5 + M6 + M7 + Minor | **D-59（论文侧纯写作）** |
| M1 Callon 复现（已在 D-55）+ M3/M4 多 judge + 换 backbone | **D-58（执行侧，升级 D-50）** + D-55（进行中） |
| M4 实验设置清单 | D-55 Task B（进行中） |
