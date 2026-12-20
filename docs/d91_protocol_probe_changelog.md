# D-91 结果：受控探针定位 + 评测协议落文 + 正文压缩（任务 A/B/D/E）—— ⚠️ 正文仍 9 页，停下回传

## 一句话结论

任务 A（controlled probe 定位）、任务 B（ontology-stratified, wording-aware 协议三步）、任务 D（Beckman/Callon downstream 升格）已全部落文，任务 C（聚合 +27.10）已重算入册；任务 E 按红线做了约 30 行文字瘦身，但**正文（§1–§6）仍落在第 9 页**——红线内文字压缩已到边界，剩余缺口需主控授权更大动作（缩图 / 精简 ECT 三段 / 删部分 So what），此处停下回传。

## 任务 A：受控探针定位声明 —— ✅ 完成

**落点**：引言贡献定位句（`sections/01_introduction.tex`，原「Our contribution is a claim...」句）。

**改动前**：

> Our contribution is a claim about interactive LLM decision-making, not a better model: PhrSim and IQE are the instruments that make the claim measurable.

**改动后**：

> Our contribution is a claim about interactive LLM decision-making, not a better model: PhrSim and IQE are a **controlled probe**---they isolate questioning wording to locate a boundary and a mechanism, and are **not intended to rank models**. They are the instruments that make the claim measurable.

- 出现 `controlled probe` ✓ 与 `not ... rank`（`not intended to rank models`）✓
- 不新增引用、不新增 claim，只把已有「instrument」定位显式化。

## 任务 B：评测协议落文 —— ✅ 完成

**落点**：Discussion 原「Implication for ML evaluation practice」段，升级为协议段（`sections/05_discussion.tex`）。

- **命名**：`ontology-stratified, wording-aware evaluation protocol`（首次全名，之后简称 the protocol）。
- **三步**（每步 1 句，对应 IQE 组件）：

| 步骤 | 英文关键词 | 证据挂靠 |
|---|---|---|
| Step 1 分层 | stratify | 边界 +35.93 vs +1.46 → 聚合会抹平翻转 |
| Step 2 固定措辞 | control wording | ECT 机制（零语义计数器 +55.78）→ 措辞在边界内承重 |
| Step 3 盲评 | blind judge | endpoint-only 盲区 → 协议总动机 |

- 协议只做「收编」：把已躺在论文里的盲区 + 分层/措辞/盲评 + 边界机制拧成有名字、有三步的协议，**无新 claim、无新实验、无新术语品牌**。

## 任务 D：downstream 证据升格 —— ✅ 完成

**落点**：协议段之后新增「Why the boundary matters downstream」段（`sections/05_discussion.tex`）。

- Beckman & Frankel（74 例，69% 打断）与 Callon 2016（162 例，open 100% vs leading 22%）从「动机背景」升格为「这个诊断为什么在真实世界重要」的证据。
- **不新增引用**（复用引言已有的 `beckman1984`、`callon2016jgim`）。

## 任务 E：正文压缩 —— ⚠️ 已到红线边界，仍差约 38 行

### 已做压缩（全部为「重复性表述瘦身」，数字与承重内容零改动）

| 位置 | 改动 | 性质 |
|---|---|---|
| §4 开头 Setup | 合并重复的 judge 配置（qwen-max/qwen-plus/deepseek-chat 去重） | 合并同类项 |
| §4 开头 argument map | 删「goal 澄清」句（与引言/Discussion 重复） | 去重 |
| §4.1 disclosure function | 「literature-pinned model」改为「hand-parameterized, not estimated」，删与 §3.1 重复的三约束外修饰 | 去重 |
| §4.1 calibration | 「per-turn + 16-turn」两段合并为一段 | 合并同类项 |
| §4.1 anchored direction | 「Two counterfactual replays test whether...」精简为「rule out a spillover artifact」 | 去重 |
| §4.2 four outlets | 删「matching the Callon anchor（与引言重复）」；合并「The key point...」重复句 | 去重 |
| §4.2 CoBench premise | 删「The AOE/FOE split supplies...」绕句 | 去重 |
| §4.3 blind judge | 删「a documented failure mode of LLM judges」引用（§3.4 已述） | 去重 |
| §4.4 scope 段 | 删 3.8× reverse 细节（引言/Methods/Conclusion 已三处出现） | 去重 |
| §4.4 concealability | 删段尾「behavior-defined...backstop the diagnosis」总结（与 So what 重复） | 去重 |
| §4.4 organic+null | 「organic flat」与「null honestly」两段合并为一段 | 合并同类项 |
| §4.4 分类段 | 删「The full main-results breakdown...」冗余指引句 | 去重 |
| §4.5 dose 段 | 删「The curve is sharply non-linear...」句（与 tab:dose caption 逐字重复） | 去重 |
| §4.5 rule counter | 删「This shows the threshold is a property...」句（与段首标题重复） | 去重 |
| §4.7 multi-judge | 删「a non-blind judge inflates +47.24」（§4.3 已述）、「organic stays flat +1.46」（§4.4 已述） | 去重 |
| §5 Discussion 首段 | 删「closed,」与「the chain is trustworthy only because...judge」句、删「(the instrument measures where questioning matters)」 | 去重 |
| §5 protocol 段 | 删结尾「outside the boundary...load-bearing variable」句（与 §4.2 So what 重复） | 去重 |
| §5 downstream 段 | 删「The chain the probe measures is the same one...」总结句 | 去重 |
| §6 Conclusion | 删「Uniform suppression × threshold breaking turns 0.56...35.93-point gap」句（与 abstract 重复） | 去重 |

### 红线核对

- **数字零改动**：`+35.93`(29 处)、`+1.46`(10 处)、`+39.00`(5 处)、`+28.75`、`+55.78`(3 处)、`0.6127`、`0.0865`、`6.5×10^-42` 全保留。
- **图 2/图 3 未动**（宽度保持 0.55\textwidth，D-90 状态）。
- **tab:dose、ECT 三段、§4.4 主发现、G1/G2/G3 数字、So what 句** 均未删。
- **废弃字样零出现**：`held-out` / `hit rate` / `17/17` / `prediction matrix` / `100%命中` 全篇 grep 为空。

### 重编译检查

| 指标 | 值 |
|---|---|
| 正文 §1–§6 | **9 页（超 1 页）** |
| 总页数 | 20 页 |
| Overfull | 0 |
| undefined citation/reference | 0 |
| bib 条目 | 60 |

## ⚠️ 决策点：红线内压不到 8 页，卡在哪

D-91 任务 A–D 净新增约 10 行，加上 D-90 遗留溢出，压缩前正文到第 10 页；按红线做完约 30 行文字瘦身后，正文回到第 9 页（Conclusion + Future work 完整落在 p9，**p9 仍有约 38 行正文**）。Figure 3（fig_threshold）现浮动到 p8 顶部，但 p8 已满，无法再容纳 p9 的 38 行。

**卡点**：红线明确「图 2/图 3、ECT 三段、§4.4 主发现、三处 So what 一律不动」，而这些正是剩余的约 38 行主体。纯「重复表述瘦身」已榨干，再压只能动承重内容。

**下一步选项**（等主控拍板，不擅自删承重）：

1. **授权缩图**：图 2/图 3 从 0.55 缩到约 0.40（可读性下降，约省 10 行高度 + 可能引发浮动连锁）；
2. **授权精简 ECT 三段**：§4.5 measured-not-fitted 段（约 8 行）与 rule-counter 段（约 6 行）各可瘦身约 3–4 行；
3. **授权删部分 So what**：约 11 处 So what 中非承重的 3–4 处可删（约 4 行）；
4. **改投**：ICML 版 `latex/` 已 ≤8 页、camera-ready 质量（本轮零改动，作保底）。

## 交付文件

- `docs/d91_aggregate_vs_stratified_results.md`（任务 C 重算 + 追溯脚本 + 三行表）
- `docs/d91_protocol_probe_changelog.md`（本文件，任务 A/B/D/E 改动 + 页数 + 检查）
- `scripts/d91_aggregate_vs_stratified.py`（追溯脚本，可复现）
- 改动文件：`latex_acl/sections/{01_introduction,04_experiments,05_discussion,06_conclusion}.tex`
