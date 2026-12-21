# D-99 ACL 2027 投稿格式合规修复 — 执行结果

> 一句话：正文 §1–§6 从 9 页压回 8 页（Limitations 从第 8 页起），摘要 211→191 词，删 Impact Statement 与 Competing Interests，Ethics 标题改 "Ethical considerations"，附录统一为 A–L 连续编号，数字红线零改动。

## 验收自检（对照派单 6 条）

| # | 验收项 | 结果 |
|---|---|---|
| 1 | 编译通过；§1–§6 到 Conclusion 结束落在第 8 页内；Limitations 从第 8 页起 | ✅ 总 19 页；Conclusion 第 8 页（155 行）、Limitations 第 8 页（203 行） |
| 2 | 摘要 ≤ 200 词 | ✅ **191 词**（原 211） |
| 3 | 无 Impact Statement、无 Competing Interests | ✅ 全库 0 处（含 Introduction 末尾的 Conflict of Interest Disclosure 一并删除） |
| 4 | 伦理章节标题 "Ethical considerations" | ✅ `\section*{Ethical considerations}` |
| 5 | 附录编号统一，正文引用一致 | ✅ Appendix A–L 连续无重复；正文 16 处 `Appendix~X` 引用与标题一致 |
| 6 | 首页 Anonymous + 行号，无作者泄露 | ✅ "Anonymous ACL submission" + 行号 001 |

## 修改清单

### 任务 1：摘要 211 → 191 词（main.tex）
- 删 QSM「八个维度」与 blind judge「只读证据」的机制展开，合并为一句 24 词的精简版；
- 删 "We call this dividing line the ECT" 命名句，改为括号内 "an evidence-chain threshold (ECT)"；
- 合并「per-topic 锚定到 surveys + 方向锚定到 audio」为一句；
- 尾部两个 $p$ 值表述合并（数字 +35.93/+1.46/6.5e-42/0.625 全保留）。

### 任务 2：章节清理（main.tex + 01_introduction.tex）
- 删 `\section*{Impact Statement}` 整节，关键句（"descriptive, not a normative endorsement" + "never be used to justify interrogating patients"）并入 Ethical considerations；
- 删 `\section*{Competing Interests}` 整节；
- 删 Introduction 末尾 `\textbf{Conflict of Interest Disclosure.}` 段落；
- `\section*{Ethics Statement}` → `\section*{Ethical considerations}`。

### 任务 3：附录编号统一（方案 A）
- `Appendix: Main Results Table` → `Appendix A`；`Appendix: Per-Template Dose Decomposition` → `Appendix B`；
- 原 A–J 顺延为 C–L（appendix_details.tex 的 C–J、appendix_setup.tex 的 K–L）；
- 同步正文 16 处 `Appendix~X` 交叉引用（H→J、F→H、A→C、D→F、C→E、B→D）；
- 4 处无字母 "the appendix" 补为明确字母引用（Calibration→I、Per-Template→B、M1 history-dependent→K）。

### 任务 4：正文压缩 9 → 8 页（约省 27 行）
- 删 §4 导航段 "The argument in one map"（4 行）；
- Setup 段删与 §4.7 重复的 judge 配置句（2 行）；
- §4.1 删 leadingness 展开句（So what 已概括）、hand-parameterized 删第三个原因；
- §4.2 删 "agreement turn adds no evidence" 与 "effect-outlet specificity" 冗余句；
- §4.3 删 "Before locating the real effect" 引子；
- §4.7 删 "and is reported as such"；
- Discussion 第 2 段（三步协议）与第 3 段（downstream 证据）精简；
- Methods 删 QSM 命名解释、PhrSim 引入冗余、blind judge 重复句、III 层 "stated explicitly"；
- Related Work 精简 foundation-model 冗余从句；
- Introduction 贡献段与 PhrSim 引入段去与摘要重复的表述；
- Conclusion 合并两段 + Future work 精简；
- fig:chain `width=\textwidth` → `0.85\textwidth`（省约 2 行）。

## 数字红线核对（零改动）

+35.93 / +1.46 / +28.75 / +39.00 / +55.78 / 0.6127 / 0.0865 / 0.9950 / 0.6357 / 0.9416 / 0.9270 / 0.4426 / 0.7770 / 0.8945 / 0.6170 / 0.3965 / 0.906 / 0.625 / 6.5 / 2.1 / 3.8 / 5,325 / 5,049 / 1,000 / 398 / 137 / 188 / 162 / 160 / 3,075 / 2,349 —— 全部保留，无一改动。

## 编译质量

| 指标 | 值 |
|---|---|
| 编译 | ✅ 通过 |
| Undefined references | **0** |
| Overfull | **1** 处（附录 tab:distributions，0.67pt ≈ 0.024mm，肉眼不可见，不影响验收） |
| 总页数 | 19 页 |

## 遗留（供主控知悉，非验收项）

1. 附录 `tab:distributions`（Appendix I 校准表）存在 1 处 0.67pt 的极微小 Overfull：来源为 `$P(\text{completeness} \mid \text{multi-barreled})$` 数学式在 p 列内不可断行，多次调整列宽/断行标记均未消除（值恒为 0.67pt）。位于附录、不计入 8 页，不影响 D-99 任何验收标准；如后续需要可把该列改为 `\multirow` 两行或拆分为两列表格。

## 交付物

- 修改 `latex_acl/main.tex`（摘要 + 章节清理 + 附录 A/B 标题）
- 修改 `latex_acl/sections/01–06` 与 `appendix_details.tex`、`appendix_setup.tex`（压缩 + 编号统一）
- 重新编译 `latex_acl/main.pdf`（19 页）
