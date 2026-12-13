# D-71 —— camera-ready 收尾（标题定稿 + COI 声明 + 匿名化核对 + README 残句清理）

> 派单时间：2026-12-13
> 类型：纯文档 / 格式收尾，**禁改代码、禁重跑实验、禁改任何数字**
> 优先级：P0（投稿前最后一块）
> 依赖：D-69 / D-70 均已验收通过

---

## 0. 背景与拍板

论文数字与门面文档已全部收口（D-69 数字逐例重算对齐、D-70 门面同步完成）。论文 v14 顶部注记里还挂着三条 camera-ready TODO：ICML 双盲匿名、COI 声明、icml2026.sty。

主控盘查现状：

| TODO | 现状 |
|---|---|
| icml2026.sty | ✅ 已就位（官方 2025-10-29 版，`latex/icml2026.sty`，`\usepackage{icml2026}` 已引用） |
| 双盲匿名 | ✅ latex 已是 `Anonymous Authors / Anonymous Institution / anon.email@domain.com` |
| COI 声明 | ❌ 缺失，需补 |
| 标题 | ❌ 未定稿，主控已拍板：**候选 2** |

**主控拍板**：标题采用候选 2 —— **「When Phrasing Flips the Diagnosis: A Disease-Ontology Boundary」**。

---

## 1. 任务一：标题定稿为候选 2（三处同步，写死原文）

### 1.1 英文 markdown（`docs/paper/paper_en_v14_numerical_ledger.md`）

- 标题行 `# Where Questioning Changes the Diagnosis: A Patient-Simulator Study of a Disease-Ontology Boundary`
  → `# When Phrasing Flips the Diagnosis: A Disease-Ontology Boundary`
- 删除顶部「Title candidates (for controller decision)」整块（3 个候选列表），标题已定稿不再保留候选。

### 1.2 中文 markdown（`docs/paper/paper_zh_v14_numerical_ledger.md`）

- 标题行 `# 问法何时改变诊断：一项关于疾病本体论边界的患者模拟器研究`
  → `# 当措辞翻转诊断：疾病本体论边界`
- 删除顶部「标题候选（待主控定稿）」整块。

### 1.3 latex（`latex/main.tex`）

- `\icmltitle{Where Questioning Changes the Diagnosis: \\ A Patient-Simulator Study of a Disease-Ontology Boundary}`
  → `\icmltitle{When Phrasing Flips the Diagnosis: \\ A Disease-Ontology Boundary}`
- `\icmltitlerunning{Questioning Changes the Diagnosis Only Where the Criteria Count Behaviors}`
  → `\icmltitlerunning{When Phrasing Flips the Diagnosis}`
- 同步改摘要/正文里若还有对旧标题的自指（grep 确认；通常正文不引自己的标题，若无则不动）。

### 1.4 版本注记（英/中 L3 各追加 D-71 一行）

在 D-69 那行之后、`TODO for camera-ready` 之前，追加：
> **D-71: camera-ready — title finalized to "When Phrasing Flips the Diagnosis: A Disease-Ontology Boundary"; COI statement added; anonymization verified.**

中文对应翻译追加。并把注记里的 `TODO for camera-ready: ICML double-blind anonymization, Conflict-of-Interest Disclosure, icml2026.sty.` 改为已完成状态（如 `camera-ready: anonymized, COI added, icml2026.sty applied.`）。

---

## 2. 任务二：补 COI 声明（latex + 英文 markdown）

ICML 2026 要求利益冲突声明。在 `latex/main.tex` 的 `\section*{Impact Statement}` 之后、`\section*{Appendix}` 之前，新增：

```latex
\section*{Competing Interests}

The authors declare no competing interests.
```

英文 markdown 在对应位置（Impact/伦理段之后）加同款一句；中文 markdown 译「作者声明无利益冲突。」

> 措辞写死，禁自由发挥为「no conflicts of interest」以外的变体——用 ICML 通用的 `The authors declare no competing interests.`。

---

## 3. 任务三：匿名化核对（只查不改，发现问题停下回报）

1. `latex/references.bib` 排查自引泄漏：grep 作者名 / 仓库名 / 项目名（`Lai`、`YongJie`、`medphrasing`、`CoBench` 等），确认无「作者自引自曝」条目。
2. 确认 `latex/` 各 section 无作者真实姓名、机构、致谢、GitHub 链接、`\thanks` 等非匿名线索（`main.tex` 的 Anonymous 占位除外）。
3. 确认 `main.pdf` 需重编译（标题改了必须重出 PDF），提交 `latex/main.pdf`。

> 匿名化已基本就位，本任务是**核对**。若查到真实泄漏点（如 bib 里引了自己的工作暴露身份），**不要自行删改**，列出位置回报主控决定。

---

## 4. 任务四：README 残句清理（D-70 遗留 1 处）

`README.md` L72 现有：

> 原 step1 阶段只做了 L1/L2，L3 曾空白。M2 起已补上 L3（文献锚定隐瞒率 + 问法诱导披露），并据此测出诱导披露效应 OR 11.5–17（p=6.4e-23，见 `docs/d19_elicitation_gradient_results.md`）。L3 是「问法→披露」评测的核心承重层。

**改**：删掉过时的「并据此测出诱导披露效应 OR 11.5–17（p=6.4e-23，见 d19）」半句，改为指向论文 v14 主结果：

> 原 step1 阶段只做了 L1/L2，L3 曾空白。M2 起已补上 L3（文献锚定隐瞒率 + 问法诱导披露），问法→披露的效应已并入论文 v14 主结果（leading 披露 0.4426 vs open 0.9950，经阈值放大为诊断差 +35.93pp）。L3 是「问法→披露」评测的核心承重层。

> 数字 `0.4426 / 0.9950 / +35.93` 以论文 v14 为准（§4.4 三臂 open 0.9950 > closed 0.9271 > leading 0.6357，leading 披露 0.4426）。

---

## 5. 禁动区（写死）

1. **禁改任何数字**（+35.93 / +1.46 / +39.00 / +47.24 等一律不动，本单只动标题、COI、README 一句、版本注记）。
2. **禁重跑实验、禁改代码**（src/ scripts/ data/ 不动）。
3. **禁改 `\section*{Ethics Statement}` 与 `\section*{Impact Statement}` 正文**（已有内容不动，COI 是新加一节，不是改这两节）。
4. 匿名化核对发现问题**停下回报**，不自行删改。

---

## 6. 验收判据

| # | 判据 | 通过标准 |
|---|---|---|
| A | 标题 | 英/中/latex 三处均为候选 2；「Title candidates / 标题候选」块已删 |
| B | running title | `\icmltitlerunning` = When Phrasing Flips the Diagnosis |
| C | COI | latex + 英文 markdown 出现 `The authors declare no competing interests.`，中文有对应翻译 |
| D | 匿名化 | bib 无自引泄漏、sections 无作者/机构/链接/致谢（Anonymous 占位除外） |
| E | README L72 | 不再出现「OR 11.5–17 / 6.4e-23」，改为指向 +35.93 主结果 |
| F | 版本注记 | D-71 一行已追加，TODO 已标完成 |
| G | 自检 | `git diff --stat` 仅含：论文英/中 markdown、latex/main.tex、latex/main.pdf、README.md，无代码/数据改动 |

---

## 7. 交付

- 论文英/中 markdown（标题 + COI + 版本注记）
- `latex/main.tex`（标题 + running title + COI）+ 重编译 `latex/main.pdf`
- `README.md` L72 改句
- 回报：改动文件清单 + 每判据 A–G 自检结果
