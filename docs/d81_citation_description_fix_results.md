# D-81 执行结果：deepmind / maque 正文机制描述核对与修正

## 结论速览

| 文献 | 原描述 | 核对结论 | 修正后描述 | 论点是否保持 |
|---|---|---|---|---|
| deepmind | hardcoded binary trust gate that ignores phrasing | **不成立**：非 binary、非 hardcoded，是「rapport/clinical inquiry 门控 + empathy 调制」 | discloses only behind rapport and clinical inquiry, not the wording | ✅ 保持 |
| maque | releases at most three facts per turn, no matter how well it is asked | **「three facts per turn」属实**（k=3 AIU 上限），非 three-layer 误写；但「how well it is asked」有歧义，改「regardless of wording」更准 | is a gatekeeper that releases at most three atomic facts per turn, regardless of wording | ✅ 保持 |

红线全守：**核对落到原文全文**（arXiv HTML 全文 + 章节/公式定位）；**禁改任何实验数字**（+35.93/+1.46/+39.00/+28.75/+55.78 均未动；L3 的 "three" 属文献机制描述，修正前后均为 three，且 k=3 为原文真实值）；**核心论点未动摇**（gated / 不响应 phrasing 均保持）；**中英文 markdown 同步**；**正文 ≤8 页、无 undefined citation、Overfull 无新增**。

---

## 任务一：deepmind（arXiv:2610.40476, *Training language models in simulation for psychiatric intake*）

### 原描述（L3 / L7）
- L3：`DeepMind's patient sits behind a hardcoded binary trust gate that ignores phrasing`
- L7：`(a binary gate, …)`

### 核对到的原文机制
原文全文：https://arxiv.org/html/2610.40476

1. **评估阶段是真人角色扮演，不是模拟器**（Abstract）："32 board-certified psychiatrists role-played standardized patients while a separate panel of 15 independent, board-certified psychiatrists scored the de-identified transcripts."
2. **模拟阶段患者的真实机制**（Figure 6 caption / §4 模拟工作流）：
   - "Patient communicative behavior is parameterized along **three dimensions (health literacy, disclosure propensity, and conversation effort)**"——三维参数，非 binary。
   - 每个 scenario 带四条行为规范，其中一条是 "**therapeutic responsiveness rules linking clinician empathy to patient disclosure**"——披露由 empathy 调制，非 hardcoded。
   - "turn-level state manager tracking two hidden variables at each turn: current mood (neutral, anxious, frustrated, apathetic, optimistic, pessimistic, or confused) and communicative reliability (truthful, withholds, downplays, exaggerates, forgetful, or talkative)"——7 态 mood × 6 态 reliability 的动态状态机，非二元门。
   - 关键句："the same clinical question can produce different responses **depending on the rapport established in preceding turns**"——同一问题因 rapport 不同而不同，披露不随措辞变。
3. **「gate」的准确落点**（§1 / 场景构建）："covering eight diagnostic domains and four difficulty tiers that **gate diagnostically critical information behind rapport and clinical inquiry**"。

### 修正后描述
- L3：`DeepMind's patient discloses only behind rapport and clinical inquiry, not the wording of the question`
- L7：`(a rapport gate, …)`

### 论点是否保持：✅ 保持
原表述「不响应 phrasing」的**结论成立**——deepmind 的披露由 rapport/empathy 调制，而非由问题的措辞方式调制（原文明确"同一临床问题因 rapport 不同而给出不同回答"）。改的是**机制说法的准确性**（binary trust gate → rapport/clinical inquiry 门控），未推翻「gated / 不响应措辞」这条论证链。

---

## 任务二：maque（arXiv:2509.24958, *MAQuE*）

### 原描述（L3）
`MAQuE's patient releases at most three facts per turn, no matter how well it is asked`

### 核对到的原文机制
原文全文：https://arxiv.org/html/2509.24958

1. **摘要**："a **three-layer** patient simulator that integrates disclosure control, linguistic variation, and cognitive/emotional noise. MAQuE utilizes an **Atomic Information Unit (AIU) framework to enforce passive disclosure**."
2. **Layer 1: Disclosure Control**（§ 模拟器机制，公式 (2) 前）：
   - "The simulator acts as a **gatekeeper**, selecting a **maximum of k (typically k=3) relevant AIUs** from the pool in response to the doctor's query."
   - 公式 `F_t = D(F_gold, q_t; k_t)`，其中 "**k_t is the maximum number of AIUs disclosed in that turn**".
   - AIU 定义："encapsulates a specific clinical fact (e.g., a symptom or demographic detail)"。
3. **被动披露原则**（§1）："enforces passive disclosure by requiring agents to withhold information until it is specifically addressed through **precise inquiry**".

### 关键判断：主控预查的「three-layer 误写成 three facts」**不成立**
- 「three-layer」是**三层结构**（disclosure control / linguistic variation / cognitive-emotional noise）。
- 「three facts per turn」对应的是 **Layer 1 的 k=3 AIU 披露上限**（"maximum of k, typically k=3"）。
- 两者**并存**：maque 是三层模拟器，且其第一层（Disclosure Control）每轮最多披露 3 个 AIU。因此 L3 的 "at most three facts per turn" **数字属实**，不是误写。

### 修正后描述
`MAQuE's patient is a gatekeeper that releases at most three atomic facts per turn, regardless of wording`

改动两处（均属措辞精度，不改数字）：
1. 补上原文原词 **"gatekeeper"**（gatekeeper 是 maque 自己用的词），并补 **"atomic facts"**（对应 AIU = Atomic Information Unit = 原子临床事实）。
2. `no matter how well it is asked` → `regardless of wording`。原因：原文披露函数 `D(F_gold, q_t; k_t)` 是 query 的**内容**函数（披露与问题相关的 AIU），maque 确实响应"是否精准命中相关 AIU"；"how well it is asked" 容易被读成"问得精准与否"，与"不响应 phrasing"论点产生歧义。改为 "regardless of wording" 明确落在**措辞维度**上，与论文「phrasing」定义精确对齐。

### 论点是否保持：✅ 保持
maque 的披露函数不含 phrasing（措辞）维度——它响应 query 的语义内容（哪些 AIU 相关）并受 k=3 数量上限约束，但不因 open/leading/closed 等措辞形式改变。故「gated / 不响应 phrasing」结论成立。

---

## 任务三：medconceal 不补引用（主控已定）

维持现状，不把 `medconceal` 补进正文。理由（记录在案）：§2 相关工作已列 12 个 simulator，覆盖充分；medconceal 主题是「部分可观测下的隐藏担忧推理」，未必含 phrasing 操纵维度，强行补入需重新论证其与论文 claim 的关系，收益低、风险高。**不再动。**

---

## 红线遵守记录

| 红线 | 状态 |
|---|---|
| 核对落到原文全文（非仅摘要） | ✅ arXiv HTML 全文 + 章节/公式级定位（见上） |
| 禁改任何实验数字与结论 | ✅ +35.93/+1.46/+39.00/+28.75/+55.78 未动；L3 "three" 属文献机制描述且修正前后均为 three |
| 核心论点不动摇 | ✅ gated / 不响应 phrasing 论证链保持 |
| 中英文 markdown 同步 | ✅ paper_en L15/L19、paper_zh L15/L19 同步 |
| 正文 ≤8 页、无 undefined、Overfull 无新增 | ✅ 重编译：undefined=0、Overfull=0、Future work+non-shame topics 落第 8 页、附录自第 9 页起 |

## 改动文件清单

- `latex/sections/01_introduction.tex`（L3、L7）
- `docs/paper/paper_en_v14_numerical_ledger.md`（L15、L19）
- `docs/paper/paper_zh_v14_numerical_ledger.md`（L15、L19）
- `latex/main.pdf`（重编译产物）
