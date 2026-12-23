# 预分析（Pilot Study）章节：中文对照与叙事结构诊断

> 目标：把我们 §3 Pilot Study 与两篇范文（静永程 ACL 2026《Erasing Without Remembering》§3、MAES ICLR 2027 §3）并排成中文，找出我们叙事结构的问题；随后给出正文实验"去留"与主实验"加模型"的方案。
> 约定：三篇的英文原文均已逐字核读；中文为忠实转写，方括号内标注该句在叙事里的**功能角色**。

---

## 一、三篇 Pilot 章节的中文对照

### 1. 我们 §3《Pilot Study》

**开头段**
> 上面那个缺失的变量（"怎么问"）是行为性的、在任何模拟器出现之前就可检验。我们在**真实**临床对话上确立两个断言，它们共同引出第 4 节的工具。其一，提问措辞可测量地改变患者披露什么；其二，这正是现有模拟器系统性遗漏的那个变量。
> `[目的句：预告两个断言 → 引出方法]`

**§3.1 Observation: Phrasing Moves Disclosure in Real Dialogue**
> 在 MTS-Dialog 的 5,325 个"医生提问—患者回答"对上，措辞影响四个正交的披露属性，支持全部五个假设（表 h1h5）。开放性改变披露量（$d=-0.979$）和会话溢出（$2.7\times$）；诱导性改变答案是否携带新信息；多问题叠加影响完整性；追问深度影响精确度（$3.2\times$）。
> `[观测证据：引用 MTS-Dialog 语料的重分析]`
>
> *how-asked 效应是真实的，不是噪声。* 在相互独立的披露属性上，临床医生的措辞改变了采集到的内容。
> `[斜体结论句]`

**§3.2 Diagnosis: The Variable Is Absent Where It Matters**
> 同样的证据系统性缺席于用于评估医学 LLM 的那些模拟器。门控式、提示工程式、人格式、可控披露式模拟器把披露固定在门、人设或"扣留事实"参数之后，没有一个接纳"问题是怎么问的"（表 positioning；附录 G 并排对比）。这个遗漏之所以要紧，是因为承重的证据是可隐瞒的病史。调查显示物质使用隐瞒率 0.37、用药不依从 0.16、性史 0.24；录音研究表明开放问题引出披露、诱导问题抑制披露。
> `[第一层：文献缺口（Related Work 性质）] [第二层：变量为何重要（concealment 率 + Callon 锚）]`
>
> phrasing 信号在我们自己的语料里存活。在 188 例自然提问下，开放性与信息完整性正相关，$\rho=+0.367$（$p<0.0001$），中等效应。两个反事实重放排除了溢出伪影：移除患者自发的溢出后相关性仍为 $+0.334$，进一步把可隐瞒史披露压到最保守下界后仍显著（$+0.163$, $p=0.026$）。*phrasing→disclosure 信号因此在保守重放下存活，排除了"尺子在量自己的机器"。*
> `[第三层：我们自己的原创观测（188 例 ρ + 反事实重放）]`

**§3.3 Motivation**
> 一个看不见这个变量的 benchmark，也就看不见它所产生的失败。因此我们构建 PhrSim（披露函数以问题措辞为键）、一个给"怎么问"打分的提问风格计量器（QSM）、验证诊断依赖"只能靠问"的证据的 CoBench、以及闭合整条链的盲判官（第 4 节）。论文其余部分端到端测量：这条 phrasing 信号在何处到达诊断、何处没有。
> `[组件清单式引出]`

---

### 2. 范文一：静永程 ACL 2026《Erasing Without Remembering》§3《Pilot Study》

**开头段**
> 本节评估现有的隐式知识遗忘方法，并详细分析它们的泛化能力。
> `[目的句：一句话，评估现有方法 + 分析泛化]`

**§3.1 Experimental Setup**
> **Unlearning Scope Construction.** 评估跨三个数据域 TOFU、Harry Potter、ZsRE，两个模型 Phi-1.3B 与 LLaMA2-7B。TOFU 含虚构个人信息、三个设置 Forget01/05/10；HP 是问答对；ZsRE 测逻辑相关事实，含主语替换/关系反转/单跳推理三个维度。另用 Real Authors 与 World Facts 作 retain 数据评估效用。
> `[实验材料：范围]`
>
> **Proposed Metric.** 沿用 ROUGE、Probability、Truth Ratio、F1，并新引入 Forget-Retain Trade-off（FRT）指标。
> `[实验材料：指标]`
>
> **Fifteen Evaluated Algorithms.** 评估 15 个高效遗忘方法，配两种效用正则化，Retain 为上界。
> `[实验材料：对象]`

**§3.2 From Data to Insights: Analysis**
> **Existing Unlearning Methods Lack Generalisation Ability.** 在 HP 上所有方法都无法遗忘改写样本，Probability 与 retain 模型差距高达 43.48%，Forget ROUGE 都超 90%（几乎没忘）；ZsRE 趋势相同。ICL 在主语替换上最好，其余方法 ROUGE/Probability 常超 90%。
> `[黑体主发现：缺泛化]`
>
> **Furthermore**，识别出两个原因：
> (i) 遗忘模型中间层仍回忆 target facts（图 2，正确答案 token 在中间层重现）；(ii) 遗忘模型仍能回忆改写答案（表 1，$P_r$ 概率甚至更高）。
> `[归因：两个原因，各配一图/表]`
>
> **Discussion.** 发现问题不等于解决它，仍有两个挑战：① 枚举所有改写/逻辑变体不切实际；② LLM 知识高度纠缠，难以划清遗忘边界。这些挑战引出我们的 PERMU，它无需额外标注。
> `[困难 → 引出方法：因果桥]`

---

### 3. 范文二：MAES ICLR 2027 §3《Pilot Observations on Modality》

**开头段**
> 为识别 expert 是否偏好某一模态、并理解两种模态如何激活通道，我们以 Kimi-VL 为例，逐层、逐 expert、逐通道测量路由行为与激活强度（图 2）。
> `[目的句：一句话，观测什么 + 在哪观测]`

**Observation 1: Experts exhibit clear modality affinity**
> 为量化每个 expert 的模态专一性，定义 EMA 分数（公式）。$\eta\to+1$ 表示更偏视觉 token，$\eta\to-1$ 更偏文本，$\eta\approx0$ 表示相当。
> `[定义指标]`
>
> 图 2(a)：不同 MoE 的 EMA 呈现强烈极化。Qwen3-VL-MoE 中 79.3% 的 expert 有清晰模态倾向（$|\eta|>0.3$）；跨三个模型与校准源，85.3%–98.7% 的 expert 主导模态一致（$r=0.65$–$0.72$）。
> `[证据]`
>
> **Takeaway 1:** (1) Expert 表现出明显模态偏好；(2) 这些模式跨校准源一致、但跨架构不同。
> `[可引用黑体结论句]`

**Observation 2: Modalities induce scale heterogeneity in channel-level responses**
> 视觉与文本 token 在同一 expert 内产生显著不同的激活幅值。图 2(b–d) 在通道/专家/层三个粒度测量：通道级各模态激活不同通道不同幅值、专家级分布错位、层级尺度失配贯穿深度。
> `[证据]`
>
> **Takeaway 2:** 视觉与文本 token 在通道/专家/层产生不同激活分布，因此朴素模态无关的通道评分会偏向大响应模态。
> `[可引用黑体结论句]`

**结尾段**
> 基于这些观察，先前的模态无关方法会失败：当一个 expert 主要路由视觉 token、而文本 token 却更强地激活它时，单一池化评分会先排文本通道，于是 expert 被按其不专长的模态瘦身。因此我们需要一个考虑每个 expert 专长、按其路由行为保留最相关通道的剪枝框架。
> `[观察 → 方法：因果桥]`

---

## 二、叙事结构对比表

| 维度 | 我们 §3 | Erasing §3 | MAES §3 |
|---|---|---|---|
| 开篇目的句 | 有（两个断言） | 有（一句话） | 有（一句话） |
| 主体内容 | ① 别人的语料重分析 ② 文献缺口 ③ 自己 188 例观测 ④ 组件清单 | Setup + 主发现 + 归因 + 挑战 | Observation 1 → Takeaway → Observation 2 → Takeaway |
| 观测的原创性 | 弱（§3.1 是引用别人语料，真正的原创观测被埋在 §3.2 第三段） | 强（亲自评 15 方法） | 强（亲自测 EMA/激活） |
| 结论句形式 | 两句斜体，风格不统一 | 黑体小标题 + 段首点题 | **Takeaway N: (1)(2)** 编号黑体 |
| 引出方法 | 组件清单（PhrSim/QSM/CoBench/blind judge） | 因果桥（挑战→PERMU 无需标注） | 因果桥（观察→MAES 模态感知） |
| 子节数 | 3 节 | 2 节 | 无子节（2 个 Observation） |
| 命名 | Observation / Diagnosis / Motivation | Setup / Analysis | Observation 1/2 |

---

## 三、我们叙事结构的问题诊断（核心）

**结论一句话：我们的 Pilot 不是一篇"预分析"，而是"文献证据 + 文献缺口 + 方法预告"的拼盘；它缺少范文最核心的东西——一个作者亲自做的、新鲜的、聚焦的、可引用的观测。**

具体六条：

1. **"Observation" 名不副实。** 范文的 Observation 是作者自己新做的测量（MAES 测 EMA、Erasing 评 15 方法）。我们的 §3.1 是**重分析别人的 MTS-Dialog 语料**，严格说这是"文献证据的再加工"，不是"pilot 观测"。真正属于"我们自己的新观测"——188 例 $\rho=+0.367$ + 两个反事实重放——被埋在 §3.2 的第三段里，反而没拿到 "Observation" 的标题。

2. **三节逻辑链断裂，中间混入了非 Pilot 内容。** Observation（别人的数据）→ Diagnosis（文献缺口 + 我们的小观测混合）→ Motivation（组件清单）。其中 §3.2 的第一、二层（"现有模拟器缺这个变量" + "concealment 率 0.37/0.16/0.24 + Callon 锚"）本质是 **Related Work / Methods 的内容**——§2 第二段已经讲过模拟器缺 phrasing，§4.1 已经讲过 concealment 率和 Callon 锚。Pilot 里把它们再讲一遍，是重复，也把"预分析"稀释成了"文献综述"。

3. **§3.2 一段塞了 5 个主张，信息过载。** 一段里装了：模拟器缺变量 + 三组 concealment 率 + Callon 锚 + 188 例 $\rho$ + 两个反事实重放。范文一个 Observation 只讲一个主张。

4. **"Diagnosis" 命名与全文核心结果撞车。** 本文的核心结果是"诊断准确率"（diagnostic accuracy），Pilot 里又用 "Diagnosis" 表示"诊断这个变量为什么缺席"，读者会误以为这一节讲诊断结果。

5. **Motivation 是"组件清单"，不是"因果桥"。** 范文引出方法是"因为观测揭示了 X 问题，所以方法 Y 针对性解决 X"（Erasing：枚举变体 impractical + 知识纠缠 → PERMU 无需标注；MAES：模态异质性 → MAES 模态感知选择）。我们只是罗列 PhrSim/QSM/CoBench/blind judge 四个组件，读者看不出"哪个观测对应哪个组件"。

6. **缺可引用的 Takeaway 句。** MAES 每个 Observation 有编号黑体 Takeaway，Erasing 用黑体小标题 + 段首点题。我们只有两句斜体，且一句是断言（"效应是真的"）、一句是排除替代解释（"不是尺子量自己"），风格不统一，也不能被单独引用。

---

## 四、重构方向（供拍板，未改稿）

把 Pilot 从"三节拼盘"收窄为**"一个我们自己的观测 + 一条因果桥"**，与范文对齐：

- **Observation（唯一）：** 188 例自然提问下 openness↔披露完整性 $\rho=+0.367$，两个反事实重放下存活（$+0.334\to+0.163$）。这是"我们新做、别人没做"的观测。
- **配一个 Takeaway 句：** phrasing→disclosure 信号在真实对话中真实存在，且不是"尺子量自己"。
- **MTS-Dialog 5,325 对重分析 → 降级为 PhrSim 的校准来源**，移回 §4.1（它本来就是校准数据）。
- **"现有模拟器缺变量" → 移回 Related Work §2**（已存在，去重复）。
- **concealment 率 + Callon 锚 → 移回 Methods §4.1**（已存在，去重复）。
- **Motivation → 因果桥：** "因为 [观测] 显示这个信号真实存在且被现有模拟器遗漏，所以 PhrSim 的披露函数必须以 phrasing 为键（组件 1）、QSM 打'怎么问'分（组件 2）、CoBench 验证诊断依赖 ask-only 证据（组件 3）、盲判官闭合链条（组件 4）。"

**收益：** Pilot 从 3 节缩到 1–2 节，聚焦、有 Takeaway、有因果桥；同时正文约腾出 0.3–0.5 页（正好缓解当前的 9 页溢出压力）。

---

## 五、正文实验"去留"建议

当前 §5《Experiments》有 **6 表 + 2 图（6 面板）**，偏重。按"留 / 移回附录 / 重构"三档：

| 元素 | 现状 | 建议 | 理由 |
|---|---|---|---|
| `tab:main` 主表 | §5.3 | **留 + 增强** | 核心结果，见第六节 |
| `tab:outlets` 四出口表 | §5.1（曾从附录搬入） | **移回附录** | 防御性论证（证明只有 disclosure 出口到诊断、其余 <1pt）；主结果不依赖它，正文留一句结论即可。约省 0.3 页 |
| `tab:per_template_dose` 12 模板分解 | §5.3（你主动要拆细的） | **可移回附录** | 正文 §5.3 第五段文字已完整总结（最大损失在 sedative/gambling/gaming/bulimia/prescription-stimulant，最小在 benzo/cannabis/opioid）；表信息密度低（12 行重复 34/34）。约省 0.4 页。**需你确认** |
| `tab:dose` k=0–4 剂量分解 | §5.4 | **留** | ECT 机制核心证据（图 threshold(a) 数据源），仅 5 行很小 |
| `tab:rule_counter` 规则计数器 | §5.4 | **留** | 机制的"机械可核对"证明，Conclusion 与 Appendix L 都引用 |
| `tab:replications` 复现表 | §5.6（曾从附录搬入） | **重构** | 见第六节，升级为"主效应多模型矩阵" |
| `fig:boundary` / `fig:threshold` | §5.3 / §5.4 | **留** | 核心视觉证据 |

---

## 六、主实验增强方案（"加几个模型列成一排"）

**现状：** 主实验是单一模型配置（患者/医生 = qwen-flash，判官 = qwen-max），主表 `tab:main` 只呈现这一组。但落盘数据 `d68_replication_rerun` 已经跑了**多判官 + 多 backbone** 的复现，结果分散在 `tab:replications` 里（且该表只有 Δ/b:c/p 三列，缺 open/leading 两列）。

**现成可用的模型维度（D-68 已落盘）：**
- 判官维度：qwen-max（主，+35.93）/ qwen-plus（+34.92）/ deepseek-chat（+32.91）
- 医生 backbone：qwen-flash（主）/ qwen-plus（+40.95）
- 患者渲染：qwen-flash（主）/ deepseek-chat（§5.6 已提方向保持）

**方案 A（推荐，零成本）：重构一张"主效应 × 模型"矩阵。**
把 `tab:replications` 的模型维度拆出，紧跟主表，补齐 open/leading 两列（需从 D-68 逐例重算，铁律：数字从落盘 jsonl 重算）：

| 角色 | 模型 | Open | Leading | Δ | b:c | p |
|---|---|---|---|---|---|---|
| judge | qwen-max（主） | 0.9950 | 0.6357 | +35.93 | 144:1 | 6.5e-42 |
| judge | qwen-plus | ? | ? | +34.92 | 141:2 | 1.8e-39 |
| judge | deepseek-chat | ? | ? | +32.91 | 133:2 | 4.2e-37 |
| clinician | qwen-plus | ? | ? | +40.95 | 165:2 | 1.5e-46 |

视觉冲击：换了 3 个判官、2 个 backbone，open 臂稳定在 0.99 附近、leading 臂在 0.51–0.69，Δ 稳定在 +30~+41——效应不是某个模型的 idiosyncrasy。

**方案 B（更震撼，有成本）：加真正的新模型。**
在现成 3 判官 + 2 backbone 之外，再跑 2–3 个新模型（如 GPT-4o、Claude、Gemini）作判官或医生，把 5–6 个模型的 Δ 排成一排。说服力最强，但需 API 预算 + 几小时跑数 + 逐例重算。

**方案 C：并入主表。** 在 `tab:main` 的 G1 行下方加一个"multi-judge"汇总行（+35.93 / +34.92 / +32.91 三列并排），最小改动。

---

## 七、需要你拍板的三个点

1. **Pilot 是否按第四节重构**（收窄为"一个原创观测 + Takeaway + 因果桥"，把 MTS-Dialog/文献缺口/concealment 率移回各自归属章节）？
2. **正文移表**：`tab:outlets` 移回附录（我建议移）；`tab:per_template_dose` 是否也移回附录（你之前要拆细，现建议移回）？
3. **主实验加模型**：走方案 A（用 D-68 现成数据重排，零成本）/ 方案 B（真跑新模型，有成本）/ 方案 C（最小改动）？
