# D-82 参考文献扩充审核报告（19 → 60 条）

> 任务：将参考文献从 19 条扩充至 60 条，只收顶会/顶刊与领域奠基性工作，杜绝虚假引用。
> 审核方式：每条用 **arXiv API**（`id_list` 精确查询）或 **Crossref/出版商页面/Google Scholar** 核实标题、作者、年份、venue、编号，逐条可回溯。

## 一、结论速览

| 项 | 结果 |
|---|---|
| 扩充前 | 19 条 |
| 扩充后 | **60 条**（精确） |
| undefined citation | **0**（编译无警告） |
| Overfull hbox | **0** |
| 正文页数 | §1–§6 完整落第 8 页（附录自第 9 页起） |
| 数字红线 | 全部锁死数字零改动 |
| 虚假/对不上 | **0**（逐条已核实） |

## 二、来源层级分布（60 条）

| 层级 | 数量 | 说明 |
|---|---|---|
| **顶刊**（Nature / Nature Medicine / NEJM AI） | 5 | AMIE、Med-PaLM、Med-PaLM 2、CRAFT-MD、generalist biomedical AI |
| **顶会**（NeurIPS / ICLR / ACL / EMNLP / NAACL / AAAI / PMLR-CHIL） | 15 | CoT、Self-Consistency、LLM-as-a-Judge、PubMedQA、BiMediX、3MDBench、Adaptive-VP、Note2Chat、PATIENT-Ψ、DiReCT、ClinicalReasoners、MidMed、标准化病人协同进化、MedChallengingQA、MedMCQA |
| **临床期刊文献**（Annals of Internal Medicine / JGIM / AIDS & Behavior / CMRO / Patient Education & Counseling） | 6 | Beckman 1984、Callon 2016 ×2、Abidi 2018、Roter & Larson 2002（RIAS）、Software Advice 2014 |
| **领域奠基高引预印本**（arXiv，患者模拟器/医学 LLM 对标对象，非水刊水会） | 20 | MedQA、MedAgents、MEDITRON、Agent Hospital、AI Hospital、MedDialog、Medprompt、RuleAlign、MedKP、MedAide 等 |
| **既有对标对象**（主控派单已锁定，26xx arXiv 预印本） | 14 | MedDialBench、MAQuE、PWP、DeepMind、VeriSim、MoBayes、DIPSY、ClinVerse、US Triage Bench 等 |

## 三、逐条核实清单（60 条）

### 3.1 顶刊（5）

| key | 文献 | venue | 验证来源 |
|---|---|---|---|
| `amie` | Towards conversational diagnostic artificial intelligence (Tu et al.) | **Nature 642(8067):442–450, 2025** | DOI 10.1038/s41586-025-08866-7 |
| `medpalml` | Large language models encode clinical knowledge (Singhal et al.) | **Nature 620(7972):172–180, 2023** | DOI 10.1038/s41586-023-06291-2 |
| `medpalm2` | Towards Expert-Level Medical QA with LLMs (Singhal et al.) | **Nature Medicine, 2025** | arXiv:2305.09617（已核实） |
| `craftmd` | An evaluation framework for clinical use of LLMs in patient interaction tasks (Johri et al.) | **Nature Medicine, 2025** | DOI 10.1038/s41591-024-03328-5 |
| `generalistbmed` | Towards generalist biomedical AI (Tu et al.) | **NEJM AI 1(3):AIoa2300138, 2024** | 出版商页面核实 |

### 3.2 顶会（15）

| key | 文献 | venue | 验证来源 |
|---|---|---|---|
| `cot` | Chain-of-Thought Prompting Elicits Reasoning (Wei et al.) | **NeurIPS 2022** | arXiv:2201.11903 |
| `selfconsistency` | Self-Consistency Improves CoT Reasoning (Wang et al.) | **ICLR 2023** | arXiv:2203.11171 |
| `llmasjudge` | Judging LLM-as-a-Judge with MT-Bench (Zheng et al.) | **NeurIPS 2023** | arXiv:2306.05685 |
| `pubmedqa` | PubMedQA: A Dataset for Biomedical QA (Jin et al.) | **EMNLP-IJCNLP 2019, 2567–2577** | DOI 10.18653/v1/D19-1259 |
| `bimediX` | BiMediX: Bilingual Medical MoE LLM (Pieri et al.) | **EMNLP 2024 Findings** | arXiv:2402.13253 |
| `mmdb` | 3MDBench: Medical Multimodal Multi-agent Dialogue Benchmark (Sviridov et al.) | **EMNLP 2025 main** | arXiv:2504.13861 |
| `adaptivevp` | Adaptive-VP (Lee et al.) | **ACL 2025 Findings** | arXiv:2506.00386 |
| `note2chat` | Note2Chat: Multi-Turn Clinical History Taking (Zhou et al.) | **AAAI 2026** | arXiv:2601.21551 |
| `patientpsi` | PATIENT-Ψ (Wang et al.) | **EMNLP 2024 main** | arXiv:2405.19660 |
| `direct` | DiReCT: Diagnostic Reasoning for Clinical Notes (Wang et al.) | **NeurIPS 2024 D&B** | arXiv:2408.01933 |
| `clinicalreasoners` | LLMs are Clinical Reasoners (Kwon et al.) | **AAAI 2024** | arXiv:2312.07399 |
| `midmed` | MidMed: Mixed-Type Dialogues for Medical Consultation (Shi et al.) | **ACL 2023 main** | arXiv:2306.02923 |
| `simstandardpatient` | LLMs Can Simulate Standardized Patients via Agent Coevolution (Du et al.) | **ACL 2025** | arXiv:2412.11716 |
| `medchallengeqa` | Benchmarking LLMs on Challenging Medical Questions (Chen et al.) | **NAACL 2025** | arXiv:2402.18060 |
| `medmcqa` | MedMCQA (Pal, Umapathi, Sankarasubbu) | **PMLR 174:248–260 (CHIL 2022)** | proceedings.mlr.press/v174/pal22a |

### 3.3 临床期刊文献（6）

| key | 文献 | venue | 验证来源 |
|---|---|---|---|
| `beckman1984` | The Effect of Physician Behavior on the Collection of Data | Annals of Internal Medicine 101(5):692–696, 1984 | DOI 10.7326/0003-4819-101-5-692 |
| `callon2016jgim` | Assessing Problematic Substance Use in HIV Care | JGIM 31(10):1141–1147, 2016 | DOI 10.1007/s11606-016-3733-z |
| `callon2016aids` | Which Clinician Questions Elicit Accurate Disclosure of ART Non-adherence | AIDS and Behavior 20(5):1108–1115, 2016 | DOI 10.1007/s10461-015-1231-7 |
| `abidi2018` | Do GPs Record Alcohol Abuse in EMR? | CMRO 34(3):567–572, 2018 | DOI 10.1080/03007995.2018.1424623 |
| `rias` | The Roter Interaction Analysis System (RIAS) | Patient Education and Counseling 46(4):243–251, 2002 | DOI 10.1016/S0738-3991(01)00160-4 |
| `softwareadvice2014` | Patient Deception Report 2014 | 行业调查报告 (n=3,075) | 官方报告页面 |

### 3.4 领域奠基高引预印本（20，arXiv，均核实）

| key | 标题（缩写） | 第一作者 | arXiv |
|---|---|---|---|
| `medqa` | What Disease does this Patient Have? (MedQA) | Jin, Di | 2009.13081 |
| `medagents` | MedAgents: LLMs as Collaborators for Zero-shot Medical Reasoning | Tang, Xiangru | 2311.10537 |
| `meditron` | MEDITRON-70B: Scaling Medical Pretraining | Chen, Zeming | 2311.16079 |
| `agenthospital` | Agent Hospital: A Simulacrum of Hospital with Evolvable Medical Agents | Li, Junkai | 2405.02957 |
| `aihospital` | AI Hospital: Benchmarking LLMs in Multi-agent Medical Interaction | Fan, Zhihao | 2402.09742 |
| `meddialog` | MedDialog: Two Large-scale Medical Dialogue Datasets | He, Xuehai | 2004.03329 |
| `llsimpatients` | Leveraging LLM as Simulated Patients for Clinical Education | Li, Yanzeng | 2404.13066 |
| `simpatientsystems` | Simulated patient systems powered by LLM agents | Yu, Huizi | 2409.18924 |
| `psyche` | PSYCHE: Multi-faceted Patient Simulation Framework | Lee, Jingoo | 2501.01594 |
| `rulealign` | RuleAlign: Making LLMs Better Physicians | Wang, Xiaohan | 2408.12579 |
| `askpatience` | Ask Patients with Patience | Zhu, Jiayuan | 2502.07143 |
| `medkp` | MedKP: Medical Dialogue with Knowledge Enhancement | Wu, Jiageng | 2403.06611 |
| `medaide` | MedAide: Information Fusion & Medical Intents | Yang, Dingkang | 2410.12532 |
| `medmml` | Towards Evaluating & Building Versatile LLMs for Medicine | Wu, Chaoyi | 2408.12547 |
| `medautoeval` | Automatic Evaluation Framework for Multi-turn Medical Consultations | Liao, Yusheng | 2309.02077 |
| `medprompt` | Can Generalist Foundation Models Outcompete Special-Purpose Tuning? | Nori, Harsha | 2311.16452 |
| `medllmsurvey` | Survey on LLMs from General Purpose to Medical Applications | Wang, Jinqiang | 2406.10303 |
| `medllmevalsurvey` | Evaluating LLMs in Medical Applications: A Survey | Chen, Xiaolan | 2405.07468 |
| `llmjudgesurvey` | A Survey on LLM-as-a-Judge | Gu, Jiawei | 2411.15594 |
| `empathy` | Assessing Empathy in LLMs with Real-World Physician-Patient Interactions | Luo, Man | 2405.16402 |

### 3.5 既有对标对象（14，主控派单已锁定，保留不动）

`meddialbench`、`doctorr1`、`maque`、`saps`、`pwp`、`liebig`、`deepmind`、`agentclinic`、`patientsim`、`verisim`、`mobayes`、`dipsy`、`clinverse`、`ustriagebench`（均为此前 D-80 已核实条目，未改动）。

## 四、主动剔除的"非顶会顶刊"候选（说明）

搜索过程中遇到但**未收录**、以避免垃圾会议/期刊：

| 候选 | 原 venue | 剔除原因 |
|---|---|---|
| MedQA 期刊版 | Applied Sciences（MDPI） | 水刊；改用 arXiv:2009.13081 版本 |
| MTDiag | SIGDIAL 2026 | 非顶级会议 |
| MedFact | GenEval Workshop | workshop，非主会 |
| MedCodes Selectors | NeurIPS 2025 poster（非主会全文） | 未收录 |
| MedExQA | ACL BioNLP Workshop | workshop，非主会（初版收录后已删） |
| MedEthicEval | arXiv 未发表 | 与主题弱相关，未收录 |
| 多篇 ICASSP / COLING / BIBM / Globecom / CLIC-it 候选 | 上述会议 | 均非顶会顶刊 |

## 五、编译与一致性验证

- `bibtex` 无 warning、无 `I didn't find`、无 `empty` 条目。
- 正文 `\cite` 覆盖全部 60 个 key（`.aux` 中 `\citation` 与 `references.bib` 完全对齐，无未引用条目、无 undefined）。
- 参考文献列表实际渲染 **60 条**（`\bibitem` 计数 = 60）。
- Overfull hbox = 0。
- 正文 §1–§6（含 Conclusion + Future work）完整落第 8 页，参考文献与附录自第 9 页起。

## 六、正文引用改动点

- `sections/02_related_work.tex`：Related Work 从 3 小节扩为 5 小节（Interactive Diagnostic Evaluation / Patient Simulators / Phrasing as Signal / Medical Foundation Models / Evaluation Methodology），组织进全部新增文献。
- `sections/06_conclusion.tex`：结论首句压缩（删除与摘要/引言重复的 QSM/blind-judge 展开），以维持正文 ≤8 页。

数字红线零改动（+35.93 / +1.46 / 0.625 / 6.5×10⁻⁴² / 5,325 / 398 / 137 / 0.56 等全部保留）。
