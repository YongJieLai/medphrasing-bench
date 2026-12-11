# MedPhrasingBench

> **本仓库在论文中称为 CoBench。**（MedPhrasingBench 是仓库名，CoBench 是 benchmark 名，同一物。）

> **同一个信息点，换一种问法，患者说出来的东西会不会不一样？**
> 本仓库测量这件事、复现它，并把它做成可评测的场景。

> 📌 名字三部分各对应一件事：`Med` 领域 · `Phrasing` 研究对象（怎么问，不是问什么）· `Bench` 交付形态。
> 措辞是一个多维空间，开放性只是其中一维，且不是最有信息量的那一维。见 §2。

> **📍 想快速知道「在造什么、到哪一步了、卡在哪」？** 看 [STATUS.md](STATUS.md)（一页纸，白话版）。

---

## 1. 问题

交互式诊断的评测只看终点：诊断对不对。问诊过程被当作获取信息的通道，而不是被评价的行为。于是「穷举所有症状」和「五个问题确诊」同分。

而在真实诊室里，问法是有代价的——它不只改变患者**说多少**，还改变患者**说得准不准**、**有没有答全**。这个代价目前无法被测量，因为主流患者模拟器是门控的：回答只由「问了什么」决定，措辞不进入输出函数。

本仓库要做的，是把「怎么问」变成一个可测量、可复现、可归因的量。

---

## 2. 措辞的维度体系

评价医生提问，不止「开放 / 封闭」。下面四层是可操作化的完整清单，标注了本仓库的覆盖状态。

### L1 形式层：问句长什么样（可规则 + LLM 判定）

| # | 维度 | 取值 | 状态 | 主要作用于 |
|---|---|---|---|---|
| F1 | 开放度 | open / semi / closed / choice | ✅ 已标注 | 披露量 |
| F2 | 问句类型 | wh- / polar / tag / declarative / imperative | 🔶 混在 F1 里 | 披露量、附和 |
| F3 | 复合性 | single / multi | ✅ | 完整性 |
| F4 | 预设负载 | none / weak / strong | ⬜ 待补 | 准确性 |
| F5 | 引导性 | neutral / mild / strong | ✅ | 准确性 |
| F6 | 否定形式 | affirmative / negative / double | ⬜ 待补 | 准确性（答反方向） |
| F7 | 术语密度 | lay / mixed / jargon | ⬜ 待补 | 完整性（听不懂） |

### L2 语用层：问句落在对话的什么位置

| # | 维度 | 取值 | 状态 | 主要作用于 |
|---|---|---|---|---|
| P1 | 追问深度 | surface / deepen / new / revisit | ✅ | 准确性 |
| P2 | 话题管理 | continue / switch / revisit | 🔶 混在 P1 里 | 覆盖度 |
| P3 | 冗余度 | new ask / repeat / re-ask answered | ⬜ | 效率 |
| P4 | 节奏 | 一问一答 / 连珠炮 | 🔶 与 F3 重叠 | 完整性 |
| **P5** | **时机** | **opening / body / closing** | ⛔ **必须补** | **混杂变量，M1 核心** |

### L3 关系层：患者愿不愿意说（已实现）

L3 的实现走的是**文献锚定的统计层**，不是 prompt 规则：`src/latent_hide.py`（P_HIDE_BY_SLOT：substance/alcohol 0.37、sexual 0.24、medication 0.16，状态性一次性隐瞒）+ `src/concealment_response.py`（DISCLOSE_TABLE，Callon 2016 锚定：羞耻话题 open/normalizing 诱导披露、非羞耻话题 neg_closed 诱导披露）。

| # | 维度 | 取值 | 状态 | 主要作用于 |
|---|---|---|---|---|
| R1 | 共情标记 | none / weak / strong | 🔶 已由 latent_hide + concealment_response 覆盖（非四维逐一实现） | 披露意愿、披露量 |
| R2 | 面子威胁 | low / mid / high | 🔶 已由 latent_hide + concealment_response 覆盖（非四维逐一实现） | 敏感信息（性史、用药、心理） |
| R3 | 正常化 | yes / no | 🔶 已由 latent_hide + concealment_response 覆盖（非四维逐一实现） | 披露意愿 |
| R4 | 安抚 / 保证 | yes / no | 🔶 已由 latent_hide + concealment_response 覆盖（非四维逐一实现） | 披露意愿 |

### L4 内容层：问什么（**控制变量，不是自变量**）

| # | 维度 | 作用 |
|---|---|---|
| C1 | 信息增益 | 必须控制，否则「问得好」与「问得准」混淆 |
| C2 | 鉴别诊断覆盖 | 同上 |
| C3 | 漏斗顺序 | 与 P5 高度共线 |

### 现有覆盖的问题

原 step1 阶段只做了 L1/L2，L3 曾空白。M2 起已补上 L3（文献锚定隐瞒率 + 问法诱导披露），并据此测出诱导披露效应 OR 11.5–17（p=6.4e-23，见 `docs/d19_elicitation_gradient_results.md`）。L3 是「问法→披露」评测的核心承重层。

---

## 3. 核心假设（按证据强度重排）

| # | 假设 | 类型 | 是否定义性的 |
|---|---|---|---|
| **H1** | 开放度 ↑ → 回答长度 ↑ | **操纵检查** | ⚠️ **是**。是非问只能答「是」，必然短。这条不能当发现，只能证明标注有效 |
| **H2** | 引导性 ↑ → 附和率 ↑（信息被污染） | **核心发现** | 否。附和不等于短，是「说了但没信息」 |
| **H3** | 复合性 ↑ → 漏答率 ↑（信息丢失） | **核心发现** | 否 |
| **H4** | 追问深度 ↑ → 回答精确度 ↑ | **核心发现** | 部分（deepen 本就要求具体化） |
| **H5** | 开放度 ↑ → 溢出率 ↑（说了没被问的） | **核心发现** | 否，但需控制回答长度 |

> 说明：H1 是 **step1 真实语料测量的操纵检查**（证明标注有效），不是论文的核心发现。CoBench 的「说多少」轴是**问法→披露→诊断的传导设计**（配对、每例自为对照），与 H1 不是一回事，见 `docs/BENCHMARK_FINAL_CONCLUSION.md`。

> 关键区别：H1 说「问得开放，答得长」，这是同义反复；H2/H3 说的是「问得歪，信息被改写了 / 被丢掉了」，这才是临床上有代价的事。**项目的重量应该压在 H2、H3 上，而不是 H1。**

### 因变量：披露的四属性

| 属性 | 度量 | 操作化 |
|---|---|---|
| 量 quantity | 连续 | AIU 数、词数 |
| 准确性 definiteness | 序数 | exact / vague / agree（附和） |
| 完整性 completeness | 0/1 | 是否答全所有子问题 |
| 相关性 relevance | 序数 | on-topic / spillover / off-topic |

---

## 4. 证据（按强度排序，弱证据在后）

### 4.1 真实语料测量（E1，主力证据）

MTS-Dialog（EACL 2023，1501 段由医学注释员与临床医生合作撰写的模拟医患对话，逐轮对齐）→ 5425 个「医生提问 → 患者回答」对，规则过滤后 **5325 条**。qwen-flash 主标，8 维 AC1 ≥ 0.77。

| 假设 | 结果 | 显著性 | 定性 |
|---|---|---|---|
| H1 开放度 → 披露量 | 1.32 → 1.93 → 2.48 AIU（closed/semi/open） | p=4.9e-123 | 操纵检查 |
| **H2 开放度 → 溢出率** | 4.9% → 8.1% → **13.2%**（2.7×） | p=3.6e-16 | 核心 |
| **H3 引导性 → 附和率** | 14.2% → 36.1% → **51.6%**（neutral/mild/strong） | p=5.4e-43 | 核心 |
| **H4 复合性 → 漏答率** | 2.8% → **8.0%**（2.9×） | p=3.7e-06 | 核心 |
| **H5 追问 → 精确率** | 23.2% → 69.6% → **74.6%**（surface/new/deepen） | p=4.2e-76 | 核心 |

详见 `docs/step1_results_full.md`。

> ⚠️ **这批结果目前没有控制对话阶段（P5）。** 开场问题天然更开放，开场时患者本来也说得多——「措辞效应」里有多少是「时机效应」，尚未分离。这是 M1 的任务，在它完成前，对外只能写「观测到关联」。

> 注意：此限制仅针对 **step1 的真实语料测量**。CoBench（M3/M4，D-14→D-23）用的是**配对设计**（同一病例自为对照），时机天然控制，不适用本条限制。

### 4.2 模拟器对照（E3，管线自检）

DDxPlus 50 例 × 6 信息点 × 2 措辞，n=289 配对：开放式溢出 6.997 vs 封闭式 3.630，t=12.02。

> 说明：该对照是 M2 改造**之前**的管线自检（system prompt 硬编码规则）。M2 起 `src/patient.py` 已改为从 `ConditionalSimulator`（3 维条件概率表 + Laplace 平滑）采样行为，system prompt 只留中立约束，循环规则已删除。此表仅作历史记录保留。

### 4.3 CoBench 主结果（论文 v14）

- **行为定义病（398 例深度池）**：open vs leading 使疾病级准确率移动 **+35.93pp**（McNemar 144:1，p=6.5×10⁻⁴²）；三臂单调 open 0.9950 > closed 0.9271 > leading 0.6357。
- **器质对照（137 例）**：同一对比移动 **+1.46pp**（3:1，p=0.625，small and non-significant）——效应被疾病本体边界锋利地调制。
- **广度池（5049 池抽 1000，seed 42）**：方向复现 **+39.00pp**（398:8，p=2.1×10⁻¹⁰⁶）。
- 机制：0.56 的披露差经「均匀压制 × 阈值断裂」放大为 35.93pp 诊断差；三项决定性实验（M1 病史依赖 +22.50、M3 规则化 DSM +19.35、M4 披露率单调）+ 四组复现（非盲/多种子/多判官/backbone）全部闭环。

---

## 5. 与现有工作的分野

| 维度 | 现有工作 | 本项目 |
|---|---|---|
| 研究问题 | 问**什么**（DOCTOR-R1、ProMed、MedClarify） | 怎么**问**（措辞的多维空间） |
| 患者模型 | 门控：问 A 只答 A | 措辞敏感的响应函数 |
| 信息量来源 | 问题数量的函数 | 提问质量的函数 |
| 措辞维度 | 无（或只有 open/closed 二分） | L1–L3 分层体系 |
| 关系维度 | 无（门控） | L3 文献锚定隐瞒率 + 问法诱导披露（已实现） |
| 隐瞒建模 | 开关（说 / 不说），或按患者行为 severity 分档 | **由措辞驱动的连续函数**，带代价分档与误诊路径 |
| 自变量方向 | 操纵患者行为，医生是被测对象（MedDialBench / REVEAL） | **操纵医生措辞，患者反应是被测对象** |

**2026 年这条线上已经有正面竞争者，必须点名**：

- **MedConceal**（arXiv 2604.08788，COLM 2026）：300 例隐藏关切 + 过程感知评估，最接近。但它的自变量是整体对话策略，不拆措辞；**结构化字段只有 Reddit URL + 3–4 条关切，没有病史、没有诊断 gold、没有关键事实**；关切四类是误解/恐惧/沟通障碍/费用，**不含「羞耻/披露代价」**；模拟器源码未公开。
- **MedDialBench**（NeurIPS 2026 D&B 投稿）：操纵患者 withholding 的严重度，测 5 个医生模型。**它给了一个对我不利的数字——fabrication 造成的跌幅是 withholding 的 1.7–3.4 倍**。这说明 withholding 的本效应量就偏小，我们必须靠剂量-反应和误诊集中度补分辨率，不能只报准确率。**但它的 85 例带 `correct_diagnosis` 与 `key_information`，可直接当 P2 骨架。**
- **REVEAL**（ICLR 2027 撤稿）：risk-hiding 模拟器披露率仅 3.60%，等于「全不说」，是二态开关，无梯度。
- **Agent Hospital**（arXiv 2405.02957，清华 AIR）：名气最大，但它的患者**永远配合**，医生输入是结构化 prompt + 候选选项而非多轮问诊，完全不涉及措辞。**它是「最强的虚拟医院也没建模披露」这条论据的最佳引用靶子，不是竞争者。**

- 2501.09484（百川 + 人大）：患者模拟器有 `[Provide Information]`，但溢出由**外生随机策略流**决定，与提问质量无关
- MAQuE：Disclosure Control 方向相反，管的是**上限**
- PWP：问句二分 polar/open/statement + β 对齐，但 β 是**真实感旋钮**，不是研究变量
- SAPS：把「反复问模糊问题能套出更多信息」当作**漏洞**去压制

---

## 6. 快速开始

```bash
pip install -r requirements.txt
cp .env.example .env        # 填入 API key

# 真实语料：全量标注 + 效应量
python3 scripts/annotate_mtsdialog.py --role annotator --out data/annot_all_flash.jsonl
python3 scripts/analyze_effects.py data/annot_all_flash.jsonl

# 模拟器对照（step1 管线自检；M2 前为 prompt 硬编码循环版，现 Patient 已走 ConditionalSimulator 采样）
python experiments/phaseA_phrasing.py --data data/ddxplus_50.json --repeat 1
```

### CoBench 复现（论文数字）

```bash
# 主实验：398 例深度池，三臂 open/closed/leading（盲判，response_rng 已修复）
bash scripts/run_d64_main_rerun.sh
bash scripts/run_d65_leading_rerun.sh      # leading 臂 force_wording 重跑（修复 normalizing 污染）
# 复现四组：非盲判官 / 多种子 / 多判官 / backbone
bash scripts/run_d68_replication_rerun.sh
# G2 器质池清洗（150→137，剔 13 例行为定义）
# 见 docs/d69_g2_cleanup_backfill_dispatch.md
```

> 完整复现说明与声明↔文件映射见 `docs/REPO_PAPER_MAPPING.md`。

## 7. 目录

```
docs/motivation.md              # 研究动机（论文版 / 压缩版 / 内部版）
docs/PROJECT_CHARTER.md         # 项目章程：角色、里程碑、纪律
docs/step1_measurement_design.md # 四维标注设计
docs/step1_results_full.md      # 真实语料全量结果
scripts/annotate_mtsdialog.py   # 八字段标注
scripts/analyze_effects.py      # 混合效应 + 卡方
src/patient.py                  # 患者模拟器（M2 起由 ConditionalSimulator 采样行为）
src/metrics.py                  # AIU 抽取与溢出测量
experiments/phaseA_phrasing.py  # 模拟器对照（自检用）

# CoBench（M3/M4，D-14→D-23）
scripts/d14_rerun.py            # 7 基线 harness + Q1/Q4/Q5 判据
scripts/d23_expand_cases.py     # 新造病例扩样（+54 例）
scripts/d23_summarize.py        # 扩样汇总 + McNemar
scripts/d21_error_attribution.py # 诊断错误归因（E1/E2/E3）
scripts/d22_power_analysis.py   # 功效分析
scripts/m4_check.py             # 检查兜底（Q4）
data/p2self_formal140_20261203.json   # 正式池 140（B 100 / A 40）
data/p2self_expand_20261208.json      # 扩样池 +54
docs/BENCHMARK_FINAL_CONCLUSION.md    # benchmark 最终结论
docs/REPO_PAPER_MAPPING.md            # 论文声明 ↔ 仓库文件映射

# CoBench 主实验（论文 v14，D-64→D-69）
scripts/d64_main_rerun.py        # 主实验重跑（response_rng 修复后）
scripts/d65_leading_rerun.py     # leading 臂重跑（normalizing 污染修复）
scripts/d68_replication_rerun.py # 复现四组（非盲/多种子/多判官/backbone）
scripts/d67_g2_audit.py          # G2 器质池构成核查
data/p2self_d48_deep.json        # G1 深度池（398 例行为定义）
data/p2self_d48_broad.json       # G3 广度池（5049 例）
docs/paper/paper_en_v14_numerical_ledger.md  # 论文当前主稿
```

## 8. 下一步

主实验已收口（论文 v14：G1 深度池 +35.93 / G2 器质对照 +1.46 / G3 广度池 +39.00），当前待办只剩 camera-ready：

- [x] 主实验三池边界传导（D-64→D-69）→ 已闭环
- [x] 三项决定性实验（M1 病史依赖 / M3 规则化 DSM / M4 披露率敏感性）→ 已闭环
- [x] 四组复现（非盲 / 多种子 / 多判官 / backbone，D-68）→ 已闭环
- [ ] ICML 双盲匿名化（去作者/单位占位）
- [ ] Conflict-of-Interest Disclosure
- [ ] icml2026.sty 排版适配

## 9. 参考

- 2501.09484 — 问诊与诊断的关系（李比希定律）
- MAQuE (2509.24958) — AIU 表示 + Disclosure Control
- SAPS (2403.08495) — effective/ineffective/ambiguous 三分
- PWP (2606.17441) — 问句形式 β 对齐 + 人格参数
- MAI-DxO / SDBench (2506.22405) — Gatekeeper oracle
- DOCTOR-R1 (ICLR'26)、ProMed (ACL'26) — 医生侧信息增益
