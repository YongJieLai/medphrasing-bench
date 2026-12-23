# 全文 Novelty Claim 整改意见（Abstract · Introduction · Related Work）

## 一句话诊断

语气克制是**系统性的**，不止 Related Work 一处：

- **Abstract**：全文只有一处弱形容词 "a novel patient simulator"，没有 "first"、没有 "受控探针/不排名" 的定位。审稿人读完摘要，不知道我们"首次"做了什么。
- **Introduction**：第一段的缺口陈述（"none allows ..."）其实已经是全文最强的 novelty 暗示，但引入 PhrSim 时没有接 "first"；contributions 三点是"发现导向"（"exposes a boundary"），缺"首次"的声明。
- **Related Work**：三段收尾全是"对比式/反转式"（"Unlike these works"、"turn on its head"），无一处 "To our knowledge ... first"。

不是缺贡献，是缺**声明**——三处入口（摘要、正文开头、相关工作）都没有把 novelty 说出口。

---

## 统一口径：同一个 claim 在三处怎么分配

核心原则：**全文 "first" 集中用 2–3 次，全部压在同一个最硬 claim（C1：PhrSim 是第一个让 wording 进 disclosure function 的 simulator）上**；其余 novelty 用 novel / controlled probe / we are the first to 分散，避免 "first" 用滥显得心虚。

| Claim | Abstract | Intro | Related Work |
|---|---|---|---|
| **C1** PhrSim 首个 phrasing→disclosure | "to our knowledge, the first" | "the first"（引入时） | "To our knowledge, PhrSim is the first" |
| **C3** 首个端到端追踪到诊断 | （字数允许时） | contributions (i) 加 "first wording-aware" | 第一段收尾 |
| **C4** confound→signal 反转 | — | 第五段定位句 | 第三段收尾 |
| 受控探针 / 不排名定位 | 加一句短定位 | 第五段已有，保留 | — |

---

## Abstract 整改

现状信息链完整（缺口→工具→机制→结果），但 novelty 声明几乎为零。

**改动 1（最核心）**：`a novel patient simulator` → `to our knowledge, the first patient simulator`

> We introduce PhrSim, to our knowledge the first patient simulator that incorporates \emph{how the question is asked} into the disclosure function.

**改动 2（补受控探针定位，一句短句，插在盲判官句后）**：

> ... A blind judge reads only the disclosed evidence. We use it as a controlled probe, not to rank models, but to isolate when and why wording changes the diagnosis.

（把"我们不排名模型、而是受控探针"的定位补进摘要——这也是我们区别于"提方法"工作的关键。）

**改动 3（可选，结尾收 C3）**：结果句后加半句：

> ... but organic accuracy by only $+1.46$ points ($p=0.625$), the first evaluation protocol to trace question wording end-to-end to the diagnostic endpoint.

（字数压力大就砍改动 3，保留 1+2 即可。）

---

## Introduction 整改

**改动 1（第二段引入 PhrSim 时接 "first"）**：

> We therefore introduce PhrSim, which makes \emph{how the question is asked} a controllable, multidimensional input to the disclosure function.

→

> We therefore introduce PhrSim, to our knowledge the first patient simulator in which \emph{how the question is asked} enters the disclosure function as a controllable, multidimensional input.

（与 Abstract 的 C1 措辞对齐。）

**改动 2（contributions (i) 点明 "first wording-aware"）**：

> (i) We present an \emph{evaluation protocol and a parameterized demonstration} for interactive LLMs.

→

> (i) We present the first \emph{wording-aware evaluation protocol} and a parameterized demonstration for interactive LLMs.

**改动 3（第五段定位句）**：现状已经很好——"We use PhrSim and IQE as a controlled probe ... We neither rank models nor claim a better one"——这是全文定位最清楚的一句，**建议保留不动**，避免和 Abstract 改动 2 重复。若要强化，可把 "a controlled probe" 改成 "a controlled probe, the first to quantify when and why wording changes interactive LLM decisions"，但非必需。

---

## Related Work 整改（承接上轮，只列结论）

- **第一段收尾**（加 C3）：
  > ... making this the first evaluation protocol that traces question wording end-to-end to the diagnostic endpoint rather than to a post-hoc communication score.
- **第二段收尾**（加 C1，全文最强、唯一一次大写强调）：
  > To our knowledge, PhrSim is the **first** patient simulator in which the question's wording enters the disclosure function as an explicit, discretely manipulated variable; we trace it, under a blind judge that never sees the wording, to the diagnostic endpoint.
- **第三段收尾**（加 C4）：
  > We are the first, in LLM evaluation, to treat phrasing not as a bias to correct but as the **signal** itself: the confound becomes the variable under study.

---

## 自称词纪律（我们不是 benchmark）

已确认：我们**没有**做成一个完整的 benchmark。全文自称一律用 **evaluation protocol / controlled probe / parameterized demonstration / study**，**禁止**自称 "a benchmark"（我们没有发布固定数据集 + 排行榜 + 基线供社区排名，且明确 "neither rank models nor claim a better one"）。

- 例外一：内部组件 **CoBench**（counterfactual diagnostic benchmark）是组件名，可保留。
- 例外二：§3.3 "A benchmark that ignores ..." 泛指他人评测，可保留。

因此 C3 的 claim 措辞用 "evaluation protocol"，不用 "benchmark"。

---

## Claim 纪律（红线，全文一致）

1. ❌ 不能说"第一个研究提问措辞影响披露/诊断"——Beckman 1984、Callon 2016 早做了，Intro 里我们自己就引了。
2. ❌ 不能绝对化 "We are the first" 不加 "To our knowledge"。
3. ❌ ECT 机制用 "first"——机制是我们的**发现**（"we identify"），不是 "first"。
4. ✅ 工具/协议层（PhrSim、blind judge、end-to-end evaluation protocol）→ "To our knowledge ... first"。
5. ✅ 视角层（confound→signal）→ "the first, in LLM evaluation, to treat"。
6. ✅ 发现层（ECT、boundary、91% inflation）→ "we identify / quantify"。

---

## 落地顺序

1. 改 Abstract（改动 1+2，可选 3）。
2. 改 Introduction（改动 1+2，改动 3 视情况）。
3. 改 Related Work 三处收尾。
4. 三处 C1 措辞对齐（Abstract "to our knowledge the first patient simulator" / Intro "the first patient simulator in which" / RW "To our knowledge, PhrSim is the first patient simulator in which"）。
5. 编译校验 0 error / 0 overfull。
