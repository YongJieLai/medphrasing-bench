# D-92 派单：叙事收敛三处（摘要升级 + 边界命名 + 贡献措辞）

## 背景

论文已完成 D-87（patient backbone 措辞）、D-88（framing 重构）、D-91（受控探针定位 + 协议落文）。主控通篇复核后，结论是：**内容只剩"把散落的收敛结论在摘要/引言/贡献列表里对齐"这一件事没做完**，具体三处（全部纯写作，不碰数字）。

核心收敛结论（本单要落进去的"锚"）：
> 边界判据 = **关键证据是否可隐瞒（concealable vs non-concealable）**，不是"行为定义 vs 器质"的疾病本体论二分。M1（器质但病史依赖，翻 +28.75）已经证明这一点，但摘要/引言/贡献列表还没把它说透。

---

## 任务 1：摘要末句升级——把边界从"计数 vs 化验"点出到"可隐瞒性"

- **文件**：`latex_acl/main.tex` 摘要段
- **锚点**（当前原文）：
  > `... Behavior-defined disorders are diagnosed by counting symptom criteria, so poor wording reduces the symptoms a patient reports and thereby flips the diagnosis, whereas organic disorders are diagnosed from laboratory findings rather than symptom counts, so wording barely moves their diagnosis. We call this dividing line the evidence-chain threshold (ECT).`
- **改法**：把机制表述从"counting symptom criteria / laboratory findings"这个表象，升级到"concealable / cannot be concealed"这个判据。**不新增 M1 数字（控制摘要字数），只改措辞**。定稿：
  > `... the dividing line is set by whether the key evidence is concealable: behavior-defined disorders are diagnosed by counting symptoms the patient can withhold, so poor wording reduces what is reported and flips the diagnosis, whereas organic disorders are diagnosed from laboratory findings that cannot be concealed, so wording barely moves them. We call this dividing line the evidence-chain threshold (ECT).`

## 任务 2：引言 ECT 定义段 + 贡献 (i) 的命名收敛

### 2a. 引言 ECT 定义段（`latex_acl/sections/01_introduction.tex` L34）

- **锚点**（当前原文）：
  > `Behavior-defined disorders are diagnosed by counting symptom criteria, so poor wording reduces the symptoms a patient reports and thereby flips the diagnosis; organic disorders are diagnosed from laboratory findings rather than symptom counts, so wording barely moves their diagnosis. We call this dividing line the evidence-chain threshold (ECT).`
- **改法**：同任务 1 的方向，把"计数 vs 化验"点出到"可隐瞒性"。定稿：
  > `The dividing line is set by whether the key evidence is concealable: behavior-defined disorders are diagnosed by counting symptoms the patient can withhold, so poor wording reduces what is reported and flips the diagnosis; organic disorders are diagnosed from objective findings that cannot be concealed, so wording barely moves them. We call this dividing line the evidence-chain threshold (ECT).`

### 2b. 贡献 (i)（`latex_acl/sections/01_introduction.tex` L36）

- **锚点**（当前原文）：
  > `\textbf{(i)} A \emph{measurement finding} about interactive LLM evaluation: endpoint-only scoring hides how an agent's questioning shapes what it can learn; we isolate this blind spot and quantify it as a boundary---phrasing moves the final answer only for disorders whose criteria are the behaviors themselves, not for those diagnosed from objective findings.`
- **改法**：两个动作一起做——① 把 "criteria are the behaviors themselves" 升级为 "key evidence is concealable"；② 把"发现"和"评测协议"收编成一体（协议不再只埋在 Discussion）。定稿：
  > `\textbf{(i)} A \emph{measurement finding and an evaluation protocol} for interactive LLM evaluation: phrasing moves the final answer only where the key evidence is \emph{concealable} (the patient's reported symptoms), not where it is objective---so endpoint-only scoring erases a boundary that the ontology-stratified, wording-aware protocol of Section~5 exposes.`

## 任务 3：确保 §4.4 边界段与全文措辞一致（只核对，不重写）

- **文件**：`latex_acl/sections/04_experiments.tex` L59 已有标题 `The boundary is about evidence concealability, not disease type.`，与上述收敛一致，**保持不动**。
- 仅需核对：任务 1/2 改完后，全文 `concealable` / `non-concealable` / `can be withheld` / `cannot be concealed` 的措辞是否统一，无冲突表述。

---

## 红线

1. **禁改任何数字**（+35.93 / +1.46 / +28.75 / +39.00 / +55.78 / 0.6127 / 0.0865 / p 值等一律不动）。
2. **核心主张不动摇**：措辞改变披露的质、只有披露量传导到诊断、边界由可隐瞒性划定、机制是 ECT。
3. **只改 `latex_acl/`**，冻结 `latex/`（ICML 版）不动。
4. 任务 1 的摘要**不新增 M1 数字**（控制字数，只改机制措辞）；任务 2a 同理。
5. 贡献结构保持 (i)(ii)(iii) 三样不变，只是 (i) 的措辞升级，**不新增第四条贡献、不新增术语品牌**。
6. 正文仍 ≤8 页（当前 9 页超限，本单是纯措辞替换，净增字数应≈0 或略减；若因本单改动导致再超，标注"本单净增行数"回报，不擅自删内容）。

## 验收标准

- 三处定稿英文逐字（或严格按定稿改写）落在指定锚点；
- `concealable` / `non-concealable` 措辞全文统一；
- 数字零改动；
- 正文页数未因本单进一步恶化。

## 交付

写 `docs/d92_naming_summary_changelog.md`：三处"原文 → 改后"逐字对照 + 重编译页数 + 全文 `concealable` 措辞核对结果。
