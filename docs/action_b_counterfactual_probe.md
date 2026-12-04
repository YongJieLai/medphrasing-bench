# 动作 B：反事实配对小探针（派单 D-20261204-01）

> 一句话结论：**不可测（B3）。** 在 MTS-Dialog 上，「同一事实被 open/closed 各问一次」的高质量天然配对**严格口径仅 10 对**（< 50 对门槛），数据不支持配对差分。根因：MTS-Dialog 是合成对话、医生问法高度集中 closed（83%）、且无 AIU 标注，「同一事实」只能靠文本重叠近似（噪声大）。替代原料 MI-TAGS / AnnoMI 有现成的「医生提问类型 + 患者披露」编码，但需自标「关键信息」，且 MI-TAGS 需申请。

---

## 0. 探针定义（操作化）

**天然配对**：同一患者、同一事实，在对话中被医生用不同 openness（一次 open/semi、一次 closed）各问一次，比较两次患者披露的**信息量（info_units）**差异。

由于 MTS-Dialog **没有 AIU 标注**（AIU/「关键信息」是本项目自造的真值集概念，见 `data_sourcing_review.md` §四），「同一事实」只能用**医生问句文本重叠**近似：

- 同一对话内两个 doctor 问句，共享 ≥ k 个非停用词元，且 openness 一个 open/semi、一个 closed → 视为一个「天然配对」。
- k=2（宽松）/ k=3（严格）两档，看配对数量对阈值的稳健性。

辅助信号：`follow_up=deepen`（判别器标注的「追问」），但它是「追问同一话题的不同方面」，**不等于「同一事实被重复问」**，仅作参照。

---

## 1. 配对统计表（判据 B1）

数据：`data/annot_all_flash.jsonl`（MTS-Dialog 二次打标，5325 turn / 1375 对话）。

| 指标 | 值 |
|---|---|
| 总对话数 | 1375 |
| 总 turn 数 | 5325 |
| 总问句数（is_question=1）| 5171 |
| openness 分布（问句） | closed 62.5% / semi 23.1% / open 14.3% |
| 同一对话内 open 与 closed 问句**都出现**的对话数 | 421（30.6%）|
| 文本重叠配对 k≥2（open/closed）| **67 对**（50 对话）|
| 文本重叠配对 k≥3（open/closed，严格）| **10 对**（8 对话）|
| `follow_up=deepen` 且与前问句构成 open/closed | 981 对（**追问链相邻问句，非「同一事实重复问」**）|

### 配对的成色（如实）

- k≥2 的 67 对里，大量是**共享泛词**的噪声配对，非同一 AIU。例如 `did=11`：「You're here for a follow up…」vs「Did you have x rays taken today?」仅共享 "today"；`did=172`：「It looks like we last saw you June…」vs「Have you had any weakness…」共享 "have you"。
- k≥3 的 10 对里，仍有跨事实配对，如 `did=305`：「How many times has he had **diarrhea**」vs「How many times has he **thrown up**」（腹泻 vs 呕吐，是不同事实）。
- `follow_up=deepen` 相邻 open/closed 的 981 对，本质是「追问链」中相邻问句 openness 不同（如「什么时候开始」→「今天吗」），**问的是同一症状的不同侧面，不是同一事实被两种问法各问一次**，不能直接当配对用。

---

## 2. 配对差分（判据 B2）

**不满足门槛，不做。** 严格口径（k≥3）仅 **10 对 < 50 对**；宽松口径（k≥2）67 对虽过 50，但噪声占比高（文本重叠 ≠ 同一 AIU），做配对差分结论不可靠。按派单「<50 对 → 如实报告数据不支持，不硬做」，B2 判定为「数据不支持」。

---

## 3. 结论：可测 / 不可测（判据 B3）

**不可测。** 三层原因：

1. **合成对话**：MTS-Dialog 论文原文写明「real notes and **synthetic conversations**」，医生问句由模型生成，问法高度同质（closed 62.5%），open 问句仅 14.3% 且集中在开场主诉，天然缺乏「同一事实被两种问法各问一次」的场景。
2. **无 AIU 标注**：「同一事实」无法精确判定，只能用文本重叠近似，宽松口径噪声大、严格口径样本不足。
3. **即使凑够样本**，MTS-Dialog 是合成对话，结果也只能标「合成数据里的关联」，**不得写成「真实数据发现」**（禁止项）。

---

## 4. 替代原料获取可行性（派单要求的 MI-TAGS / AnnoMI 评估）

| 数据集 | 规模 | 标注 | 获取方式 | 是否需申请 |
|---|---|---|---|---|
| **AnnoMI**（ICASSP 2022）| 133 个转录会话 | 专家标注：治疗师行为 + 客户 change talk | GitHub 开源：https://github.com/uccollab/AnnoMI | **否，直接下载** |
| **MI-TAGS**（LREC-COLING 2024）| 242 会话 / 17132 utterances | MITI 4.2（11 类治疗师行为，含 **open/closed question**）+ CLEAR 1.0（3 类客户言语，含 change talk）| GitHub 仓库 https://github.com/Advanced-Reality-Lab/MI-TAGS **仅提供 sample CSV**，完整数据需填 access request form（https://advanced-reality-lab.github.io/MI-TAGS/）| **是，需申请** |

**关键判断（如实）**：

- 两者都是**真实治疗对话**，且有「医生提问类型（open/closed question）」与「患者披露/change talk」的现成编码，比 MTS-Dialog 更接近「问法→披露」的实证目标。
- 但两者**都没有「关键信息（is_key）」概念**，也**没有「瞒没瞒」标注**（CLEAR 编码的是「change talk / counter change talk」，是患者对改变的陈述倾向，不是「隐瞒某条关键临床事实」）。
- 因此，即便拿到 MI-TAGS/AnnoMI，**仍须自标「关键信息披露」**——这个概念在现成数据里不存在，它是项目自己造的真值集概念（`data_sourcing_review.md` §四）。这一步才是真正的成本点，不是「下载」问题。

---

## 5. 对混合设计定位的含义

本探针确认了 `data_sourcing_review.md` §七的边界判断：

- **「问法→说几条」**：在 MTS-Dialog（合成）上不可用天然配对测出；要补，需转投 MI-TAGS/AnnoMI（真实对话）+ 自标关键信息，先做小样本可行性，再决定是否值得全量。
- **「问法→隐瞒」**：在任何观测数据里都不可识别（患者瞒了什么医生没记录），只能走动作 A 的文献锚定先验，诚实标「假设」。

即：混合设计的「问法→说几条用真数据」这条腿，**目前还没有能立刻立住的真数据原料**——MTS-Dialog 合成、MI-TAGS 需申请且需自标。这是诚实结论，不是失败。
