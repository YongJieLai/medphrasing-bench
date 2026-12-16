# D-80 参考文献真实性核查报告

> 状态：论文侧完成（核查 + 分类处理 + 语义核对 + 重编译）。
> 核查工具：arXiv API（`export.arxiv.org`）+ Crossref API（`api.crossref.org`）+ 网页检索（Software Advice 报告来源页）。
> 结论：26 条 bib → **19 条保留（全部真实、字段可回溯）** + **7 条移除（6 条删除 + 1 条改正文脚注）**。编译无 undefined citation，正文仍 ≤8 页。

---

## 一、总览

| 处理 | 数量 | key |
|---|---|---|
| 真实✅保留（字段已核对/补全） | 12 | saps, liebig, beckman1984, callon2016jgim, agentclinic, patientsim, verisim, dipsy, clinverse, ustriagebench, softwareadvice2014, meddialbench |
| 已修正后保留（标题/作者/卷期页有误，已改） | 7 | doctorr1, maque, pwp, mobayes, deepmind, callon2016aids, abidi2018 |
| 删除（虚假/占位/多余） | 6 | reveal, medclarify, promed, maidxo, agenthospital, medconceal |
| 改正文脚注（自造数据集） | 1 | mtsdialog |
| **合计** | **26** | |

关键更正（与主控预查不同的结论）：

1. **`medconceal`（arXiv:2604.08788）真实存在**，非虚假。主控预查「超时未返回」是网络原因。真实标题为 *MedConceal: A Benchmark for Clinical Hidden-Concern Reasoning Under Partial Observability*（Yikun Han 等，2026-04-09）。但它是**未被正文引用的多余条目**，故按「多余条目删（优先）」处理，未保留。
2. **`deepmind`（arXiv:2610.40476）真实存在**，非编造。但 bib 标题「DeepMind Psychiatry」是占位名，真实标题为 *Training language models in simulation for psychiatric intake*（Samuel Schmidgall 等，56 作者）。**该 key 被正文引用（1 次）**，故改为真实标题 + 作者，保留。

---

## 二、逐条核查结果（26 条，附可回溯证据）

### A. 真实✅保留（12 条，字段一字核对一致）

| key | 标题/作者 | 证据 |
|---|---|---|
| `saps` | Automatic Interactive Evaluation for LLMs with State Aware Patient Simulator；Liao, Meng, Wang, Liu, Wang, Wang | [arXiv:2403.08495](https://arxiv.org/abs/2403.08495) |
| `liebig` | Exploring the Inquiry-Diagnosis Relationship with Advanced Patient Simulators；Liu 等 10 人，bib 名单与 arXiv 逐位一致 | [arXiv:2501.09484](https://arxiv.org/abs/2501.09484) |
| `beckman1984` | The Effect of Physician Behavior on the Collection of Data；Beckman & Frankel；Ann Intern Med 101(5):692–696 | [DOI:10.7326/0003-4819-101-5-692](https://doi.org/10.7326/0003-4819-101-5-692) |
| `callon2016jgim` | Assessing Problematic Substance Use in HIV Care…；Callon 等 10 人全名单一致；JGIM 31(10):1141–1147 | [DOI:10.1007/s11606-016-3733-z](https://doi.org/10.1007/s11606-016-3733-z) |
| `agentclinic` | AgentClinic: A Multimodal Agent Benchmark…；Schmidgall 等 6 人一致 | [arXiv:2405.07960](https://arxiv.org/abs/2405.07960) |
| `patientsim` | PatientSim: A Persona-Driven Simulator…；Kyung 等 8 人一致 | [arXiv:2505.17818](https://arxiv.org/abs/2505.17818) |
| `verisim` | VeriSim: A Configurable Framework…；Mansouri 等 8 人一致 | [arXiv:2604.10441](https://arxiv.org/abs/2604.10441) |
| `dipsy` | DIPSY: Evaluating Diagnostic Information Acquisition…；Shin 等 9 人一致 | [arXiv:2611.38986](https://arxiv.org/abs/2611.38986) |
| `clinverse` | ClinVerse: A Realistic Multi-Agent Diagnostic Environment…；Chen 等 5 人一致 | [arXiv:2610.34878](https://arxiv.org/abs/2610.34878) |
| `ustriagebench` | US Triage Bench: Models Answer the Question Asked…；Shimada 等 5 人一致 | [arXiv:2612.04587](https://arxiv.org/abs/2612.04587) |
| `softwareadvice2014` | Patient Deception Report 2014；Software Advice，n=3,075（HIT Consultant / Medscape 双重独立确认） | [报告页](http://www.softwareadvice.com/medical/industryview/patient-deception-report-2014/) |
| `meddialbench` | MedDialBench: Benchmarking LLM Diagnostic Robustness…；Luo, Jiang, Wu | [arXiv:2604.06846](https://arxiv.org/abs/2604.06846) |

### B. 已修正后保留（7 条）

| key | 原 bib 问题 | 修正 | 证据 |
|---|---|---|---|
| `doctorr1` | 标题仅「DOCTOR-R1」，无作者 | 补全标题 *Doctor-R1: Mastering Clinical Inquiry with Experiential Agentic Reinforcement Learning* + 5 作者 | [arXiv:2510.04284](https://arxiv.org/abs/2510.04284) |
| `maque` | 标题仅「MAQuE」，无作者 | 补全标题 *MAQuE: Benchmarking the Inquiry Capability of Medical Agents in Interactive Settings* + 5 作者 | [arXiv:2509.24958](https://arxiv.org/abs/2509.24958) |
| `pwp` | 缺作者 | 补 6 作者 + others（实 18 人） | [arXiv:2606.17441](https://arxiv.org/abs/2606.17441) |
| `mobayes` | 作者「Fay Majid Elhassan」多出 Majid | 改「Fay Elhassan」+ 补 6 作者 + others（实 10 人） | [arXiv:2604.20022](https://arxiv.org/abs/2604.20022) |
| `deepmind` | 标题「DeepMind Psychiatry」是占位名 | 改真实标题 *Training language models in simulation for psychiatric intake* + 6 作者 + others（实 56 人） | [arXiv:2610.40476](https://arxiv.org/abs/2610.40476) |
| `callon2016aids` | 作者仅 3 人 + others；标题 Non-Adherence 大小写 | 补全 7 作者全名单；标题改「Non-adherence」 | [DOI:10.1007/s10461-015-1231-7](https://doi.org/10.1007/s10461-015-1231-7) |
| `abidi2018` | **卷期页错误 34(4)**；标题缺副标题 | 改 **34(3):567–572**；补副标题 *A Comparison of Survey and Medical Record Data* | [DOI:10.1080/03007995.2018.1424623](https://doi.org/10.1080/03007995.2018.1424623) |

### C. 删除（6 条，均未被正文引用）

| key | 删除理由 |
|---|---|
| `reveal` | 未来年份（2027）+ `withdrawn`（已撤回），无 arXiv 编号，无法回溯 |
| `medclarify` | 纯占位：仅标题「MedClarify」，无年份/作者/编号 |
| `promed` | 仅「ProMed, ACL 2026」，无编号无作者，无法对应到唯一真实文献（arXiv 虽有同名 *ProMed: Shapley Information Gain…* [2508.13514](https://arxiv.org/abs/2508.13514)，但 bib 无任何可对应字段） |
| `maidxo` | 标题错：bib「MAI-DxO / SDBench」，实际 arXiv:2506.22405 为 *Sequential Diagnosis with Language Models*（Harsha Nori 等）；且未被引用 |
| `agenthospital` | 真实存在（[arXiv:2405.02957](https://arxiv.org/abs/2405.02957)），但未被正文引用的多余条目 → 按「删（优先）」处理 |
| `medconceal` | 真实存在（[arXiv:2604.08788](https://arxiv.org/abs/2604.08788)），但未被正文引用的多余条目 → 按「删（优先）」处理；如需补引用可随时补回 |

### D. 改正文脚注（1 条）

| key | 处理 |
|---|---|
| `mtsdialog` | 自造数据集，从 References 移除。正文两处 `\cite{mtsdialog}` 改为纯正文数据说明（§3.1 已详述语料来源与规模），无论证空缺 |

- `01_introduction.tex`：`…in a clinician-authored simulated dialogue corpus~\cite{mtsdialog}` → `…(Section~3.1)`
- `03_methods.tex`：`co-authored by medical annotators and clinicians~\cite{mtsdialog}` → 删除 cite（正文已说明）

---

## 三、引用语义一致性核对表（步骤 3）

19 个被引用 key 全部指向**主题匹配**的真实论文（均为 patient simulator / 交互式医疗 agent / 诊断评估领域），无张冠李戴。逐条匹配：

| cite 位置 | 文献（真实标题） | 论点匹配 |
|---|---|---|
| §1 `\cite{deepmind}` | Training language models in simulation for psychiatric intake | ⚠️ 见下方「待拍板 1」 |
| §1 `\cite{maque}` | MAQuE: Benchmarking the Inquiry Capability… | ⚠️ 见下方「待拍板 2」 |
| §2 `\cite{doctorr1,agentclinic,meddialbench}` | Doctor-R1 / AgentClinic / MedDialBench | ✅ 均为多轮诊断访谈训练/评估 |
| §2 `\cite{agentclinic,doctorr1,patientsim,saps,liebig,pwp,verisim,meddialbench,mobayes,dipsy,clinverse,ustriagebench}` | 各 patient simulator | ✅ 均对应「患者模拟器如何处置措辞」比较（附录 F 同表） |
| §3 `\cite{softwareadvice2014,abidi2018}` | Software Advice 报告 / Abidi 2018 | ✅ 均提供人群隐瞒率锚点 |
| §3 `\cite{callon2016jgim,callon2016aids}` | Callon 2016 两篇音频研究 | ✅ 分别锚定羞耻/非羞耻主题披露方向 |
| §3 `\cite{beckman1984}` | Beckman & Frankel 1984 | ✅ 医生行为影响数据收集的经典文献 |

---

## 四、补缺清单（步骤 4）

**无论证空缺，无需补新文献。** 理由：删除的 6 个 key 均未被正文引用；`mtsdialog` 改脚注后其数据来源已在 §3.1 正文充分说明。

可选增强（供主控拍板，非必需）：若希望为「binary trust gate / three facts per turn」两处机制描述补上更贴切的文献支撑，可考虑：
- 「硬编码信任门」→ 若确指某篇，请主控指定；我未擅自引入。

---

## 五、编译验证（步骤 5）

- `pdflatex + bibtex + pdflatex ×2` 全通过（exit 0）。
- **undefined citation / undefined reference：0**（bib 19 key ↔ 正文 19 key 完全对应）。
- **Overfull hbox：0**。
- 正文 §1–§6（含 Conclusion + Future Work）完整落**第 8 页**，附录从第 9 页起 → 正文 ≤8 页红线达成。

---

## 六、待主控拍板事项（我不擅自改正文）

1. **`deepmind` 正文描述**：§1 写「DeepMind's patient sits behind a hardcoded binary trust gate that ignores phrasing」。真实论文（arXiv:2610.40476）是 RL 训练精神科接诊 agent，其 patient 为「精神科医生角色扮演标准患者」，摘要未出现「binary trust gate」机制。此描述可能不精确，是否微调正文措辞请主控定夺（红线禁我擅改正文结论）。
2. **`maque` 正文描述**：§1 写「MAQuE's patient releases at most three facts per turn」。我未逐字核对 MAQuE 内部披露上限是否为「3」，如主控要求严格，我可再取 MAQuE 全文核该数字。
3. **`medconceal` 是否补引用**：该文真实存在且与「隐瞒」主题高度相关，但当前未被引用。若主控希望将其作为相关工补入 §2/附录 F，我可补一条正文引用（需主控确认位置）。

---

## 七、文件变更清单

- `latex/references.bib`：26 → 19 条（重写，全部真实 + author + 编号/DOI）。
- `latex/sections/01_introduction.tex`：`mtsdialog` cite 改正文脚注式说明。
- `latex/sections/03_methods.tex`：`mtsdialog` cite 移除（正文已说明）。
- `latex/main.pdf`：重编译产物。
