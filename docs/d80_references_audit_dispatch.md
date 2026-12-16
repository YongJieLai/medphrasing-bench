# D-80 派单：参考文献真实性核查 + 补全（高优先级，涉及学术诚信）

## 目标

当前 `latex/references.bib` 有 **26 条**，论文正文 `\cite` 实际引用 **20 个 key**。存在两类必须解决的问题：

1. **疑似虚假/占位引用**（未来年份、无编号、光秃标题、自造数据集）——必须删除或替换为真实文献；
2. **信息不完整/不一致**（缺作者、标题对不上、卷期页年份待核）——必须补全到「名字、标题、作者、年份、期刊/会议、编号」全部真实且一致。

**本单是学术诚信红线，不允许任何编造。** 每一条最终落到 bib 的文献，都必须能给出可回溯的真实来源（arXiv 页面 / 期刊 DOI / 官方报告页）。

---

## 一、现状盘点（我这边先查到的，供你复核，不算定论）

### 1. 论文引用的 20 个 key（都必须真实、可解析）
```
abidi2018  agentclinic  beckman1984  callon2016aids  callon2016jgim
clinverse  deepmind     dipsy         doctorr1        liebig
maque      meddialbench mobayes       mtsdialog       patientsim
pwp        saps         softwareadvice2014  ustriagebench  verisim
```

### 2. bib 里有 6 条**未被正文引用**（多余条目，需逐个决定删或补引用）
```
agenthospital  medconceal  reveal  promed  medclarify  maidxo
```

---

## 二、我这边预查到的疑似问题清单（你逐条复核 + 落证据）

> 我用 arXiv API 预查了大部分编号（结果见下），但**这只是预判线索**，最终结论由你独立复核给出，每条附可回溯证据。

### A. 已确认「编号真实存在」的（15 条，但作者/标题需再核是否与 bib 一字不差）
| key | arXiv 编号 | 我查到的一作/标题 | 需你复核 |
|---|---|---|---|
| agenthospital | 2405.02957 | Junkai Li, Agent Hospital | 作者字段 bib 只写「Li, J. and others」，需补全 |
| meddialbench | 2604.06846 | Xiaotian Luo, MedDialBench | 一致 |
| doctorr1 | 2510.04284 | Yunghwei Lai, Doctor-R1 | 一致 |
| maque | 2509.24958 | Linlu Gong, MAQuE | 一致 |
| saps | 2403.08495 | Yusheng Liao, SAPS | bib 作者已列，核一致 |
| pwp | 2606.17441 | Moritz Schlager, Patients With Personality | bib 缺作者，需补 |
| liebig | 2501.09484 | Zhaocheng Liu | bib 作者已列，核一致 |
| agentclinic | 2405.07960 | Samuel Schmidgall, AgentClinic | bib 作者已列，核一致 |
| patientsim | 2505.17818 | Daeun Kyung, PatientSim | bib 作者已列，核一致 |
| verisim | 2604.10441 | Sina Mansouri, VeriSim | 一致 |
| mobayes | 2604.20022 | Yusuf Kesmen, MoBayes | 一致 |
| dipsy | 2611.38986 | Jisu Shin, DIPSY | 一致 |
| clinverse | 2610.34878 | Sirry Chen, ClinVerse | 一致 |
| ustriagebench | 2612.04587 | Mai Shimada, US Triage Bench | 一致 |
| maidxo | 2506.22405 | **Harsha Nori, "Sequential Diagnosis with Language Models"** | ❗ bib 标题写「MAI-DxO / SDBench」，**对不上**，见问题 B |

### B. 已确认「标题/作者对不上」的（引用错误，必须改）
- **`maidxo`**：bib 标题 `MAI-DxO / SDBench`，但 arXiv:2506.22405 实际是 **Harsha Nori 等的 "Sequential Diagnosis with Language Models"**。且此 key 未被正文引用（多余条目之一）→ **建议直接删除**，或改为真实标题+作者。

### C. 高度疑似虚假/占位（重点查证）
| key | bib 现状 | 疑点 |
|---|---|---|
| `reveal` | `ICLR 2027, withdrawn`，无 arXiv 编号 | 2027 是未来年份，且「withdrawn」= 已撤回，**引用撤回稿是硬伤**。除非能找到真实源，否则删除 |
| `medconceal` | `arXiv:2604.08788, COLM 2026` | 我预查该编号**超时未返回**，需你复核；标题仅「MedConceal」无副标题，可疑 |
| `deepmind` | `DeepMind Psychiatry`, `arXiv:2610.40476` | 标题像占位名，我**未查到该编号**，需你复核；大概率是编造 |
| `promed` | `ProMed`, `ACL 2026` | 无编号无作者，需你查证真实源 |
| `medclarify` | 仅 `MedClarify` | 无年份、无作者、无编号，纯占位 → 若找不到真实源则删除 |

### D. 自造数据集不能当公开文献引用（必须处理）
- **`mtsdialog`**：bib note 写「Co-authored by medical annotators and clinicians; source of the 5,325 calibration pairs」。这是**本项目自建数据集**，不是已发表文献。**必须改为脚注/正文说明**（「calibration pairs collected with medical annotators, details in Section~3.1」），或引用真实的数据集发布链接；**不得以 `@misc` 文献条目形式出现在 References 列表**（否则审稿人点进去找不到，视为虚假引用）。

### E. 期刊/报告文献需逐字核对（真实，但字段要准）
| key | 需核对 |
|---|---|
| beckman1984 | Beckman & Frankel 1984, Ann Intern Med 101(5):692-696 — 核作者拼写、卷期页 |
| callon2016jgim | Callon 等 2016, J Gen Intern Med 31(10):1141-1147 — 核作者全名单 |
| callon2016aids | Callon 等 2016, AIDS Behav 20(5):1108-1115 — 核作者、页码 |
| abidi2018 | Abidi 等 2018, Curr Med Res Opin 34(4):567-572 — 核作者、卷期页 |
| softwareadvice2014 | Software Advice "Patient Deception Report 2014", n=3075 — 核标题与来源页存在 |

---

## 三、执行清单（按顺序）

### 步骤 1：逐条核查全部 26 条 bib
对每条，用 **arXiv API（`https://export.arxiv.org/api/query?id_list=`）+ Semantic Scholar / Google Scholar / 期刊官网** 至少一种独立来源，核对以下字段是否真实一致：
- 标题（一字不差，含副标题）
- 作者全名单（含排序、拼写）
- 年份、期刊/会议名、卷/期/页（如有）
- arXiv 编号（必须真实存在，指向同一篇）
- DOI（如能拿到）

### 步骤 2：按核查结果分类处理
1. **真实且完整** → 保留，补全缺失的 author 字段（很多 `@misc` 没有 author）。
2. **真实但字段错**（如 maidxo 标题错）→ 修正为真实标题+作者。
3. **查无实据/未来年份/撤回**（reveal、medconceal、deepmind、promed、medclarify 等）→ **删除**；若该 key 被正文引用，正文该处 `\cite` 必须同步删除或替换为真实文献（替换需你给出真实候选，我来定）。
4. **自造数据集**（mtsdialog）→ 移出 References，改为正文脚注/数据说明。
5. **多余条目**（6 个未被引用）→ 逐个决定：删（优先）或补一处正文引用（仅当该文献确实支撑某论点时）。

### 步骤 3：核对「引用语义一致性」
不只是「cite key 能解析」，还要确认**每处 `\cite{...}` 的位置引用的文献与上下文论点匹配**（例如 `\cite{liebig}` 引的是 Liu 的 inquiry-diagnosis 论文，不是别的）。列出「cite 位置 → 文献 → 论点是否匹配」的核对表。

### 步骤 4：补全缺失引用（"补充参考文献"）
正文若引用了某个主张但**没有对应文献**，或删掉虚假引用后出现论证空缺，列出「需要补充真实文献」的清单（含建议方向），**由我（主控）拍板补充哪几篇**，你只提供候选真实文献（附 arXiv/DOI），不擅自写入。

### 步骤 5：输出核查报告
写 `docs/d80_references_audit_results.md`，逐条给出：
- 编号 / 标题 / 作者 / 年份 / 来源 / 核查结论（真实✅ / 已修正 / 已删除 / 已改脚注）
- 每条附可回溯证据（arXiv 链接或 DOI）

---

## 四、红线

1. **零编造**：任何一条最终留在 References 的文献都必须真实存在、可被审稿人打开验证。查不到的宁可删，不可留。
2. **删除的 key 若被正文 `\cite` 引用，必须同步处理正文**，不得留下 undefined citation。
3. **禁改任何实验数字与正文结论**——本单只动 References 与必要的 `\cite` 处理。
4. **补充文献前先报候选给主控**，等拍板，不擅自写进 bib。
5. 最终重编译 `main.tex`，确认无 `undefined citation` / `undefined reference` 警告，正文仍 ≤8 页。

## 五、验收标准

- `grep -cE "^@" latex/references.bib` 的条目数与核查报告一致；
- 每条条目均有 author + 真实编号/DOI，无「光秃标题」「未来年份」「withdrawn」「自造数据集 @misc」；
- `pdflatex` 编译无 undefined citation；
- 核查报告逐条可回溯。
