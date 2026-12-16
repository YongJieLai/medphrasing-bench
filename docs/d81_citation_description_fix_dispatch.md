# D-81 派单：核对 deepmind / maque 原文，修正正文两处文献机制描述（纯写作，涉引用准确性）

## 背景

D-80 已把 bib 字段全部核到真实。但验收时发现：正文 §1 对两篇文献各有一处**事实性机制断言**，很可能与原文不符，构成「引用失真」——审稿人读原文会发现我们对这两篇的描述不准。必须核对原文并据实修正。

## 现状（`latex/sections/01_introduction.tex`）

- **L3**：
  > DeepMind's patient sits behind a **hardcoded binary trust gate** that ignores phrasing~\cite{deepmind}; MAQuE's patient **releases at most three facts per turn**, no matter how well it is asked~\cite{maque}.

- **L7**（相关铺垫）：
  > each writes the patient's answer into a rule (**a binary gate, a fixed release count**, an ``open-ended = verbose'' prompt)

- **Table 1（L26 附近）**：`Gated (DeepMind, MAQuE)` 行。

## 我这边预查到的疑点（供你核对，不算定论）

1. **deepmind**（arXiv:2610.40476，*Training language models in simulation for psychiatric intake*）：摘要描述的是「multi-turn RL 训练精神科接诊 agent + 评估阶段由 32 名 board-certified 精神科医生**角色扮演标准化患者**」。摘要**未出现**「binary trust gate」机制。→ 需读全文确认：其 simulation 里的 patient 到底如何决定披露，是否真有「hardcoded binary trust gate」。

2. **maque**（arXiv:2509.24958，*MAQuE*）：摘要说「**three-layer** patient simulator（disclosure control / linguistic variation / cognitive-emotional noise）+ Atomic Information Unit (AIU) framework 强制 passive disclosure」。摘要**未出现**「three facts per turn」；只有「three-layer」。→ 极可能把「three-layer」误写成「three facts per turn」。需读全文确认 AIU 框架的披露规则到底是不是「每轮最多 3 个事实」。

## 任务

### 任务一：核对 deepmind 原文，据实修正 L3/L7（及 Table 1 若需）
1. 下载 arXiv:2610.40476 全文，定位 patient/disclosure 机制的确切描述。
2. 若「hardcoded binary trust gate」不成立，改成**准确、可回溯到原文**的机制描述（如「the patient is a rule-based standardized patient whose disclosure is fixed by the script」或原文实际机制），并保证**不改动核心论点**——即「deepmind 的 patient 不响应 phrasing」这条结论必须依然成立（若核对发现它其实也部分响应 phrasing，停下回报主控，不擅改）。
3. 同步改 L7 的「a binary gate」措辞（若不再适用）。

### 任务二：核对 maque 原文，据实修正 L3/L7
1. 下载 arXiv:2509.24958 全文，定位 AIU 框架的披露规则，确认「at most three facts per turn」是否属实。
2. 若不属实，改成准确描述（如原文实际的披露控制规则），保持「maque 的 patient 不响应 phrasing 的问法」这一结论成立（否则停下回报主控）。

### 任务三：medconceal 不补引用（主控已定）
- 维持现状，不把 `medconceal` 补进正文。理由：§2 相关工作已列 12 个 simulator，覆盖充分；medconceal 主题是「部分可观测下的隐藏担忧推理」，未必含 phrasing 操纵维度，强行补入需重新论证其与论文 claim 的关系，收益低、风险高。记录在案即可，不再动。

## 红线

1. **核对必须落到原文全文**（不能只看摘要），修正后的描述必须能指出原文具体段落/机制名。
2. **禁改任何实验数字与结论**（+35.93/+1.46/+39.00/+28.75/+55.78 等一律不动）。
3. **核心论点不得动摇**：§1 的论证是「现有 simulator 都是 gated、患者不响应 how 问法」→ 我们把它做成可测维度。修正描述只能换「更准确的机制说法」，不能推翻这条论证。若核对发现某篇其实响应 phrasing，**停下回报主控**，由主控决定是换例子还是弱化表述，不擅改。
4. 中/英文 markdown 版同步；latex 是投稿主源优先保证正确。
5. 正文仍 ≤8 页；改完重编译，确认无 undefined citation、Overfull 无新增。

## 验收标准

- L3/L7 对 deepmind、maque 的机制描述与原文一致，且我能从报告指出的原文位置复核；
- 「gated / 不响应 phrasing」核心论点仍在；
- 无任何数字改动；正文 ≤8 页。

## 交付

写 `docs/d81_citation_description_fix_results.md`：逐条给出「原描述 → 核对到的原文机制（附段落/页码/arXiv 链接）→ 修正后的描述 → 论点是否保持」。
