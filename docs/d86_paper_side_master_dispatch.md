# D-86 派单：论文侧返修总单（归集 D-82/D-83/D-84 论文侧待做 + 撤 held-out）

## 背景

主控已完成三轮复核，结论如下：

1. **D-82/D-83 的论文侧写作任务（A/B/C/D/H）至今未做**——执行侧做完了预测矩阵、病人 backbone、held-out 三批实验，但论文侧（latex）还没动笔。
2. **held-out 实验（D-84 第三步 + D-85）整体废弃，不进论文。** 根因是实验设计缺陷：可隐瞒性是模拟器的**输入白名单**（`src/latent_hide.py` 的 `CONCEALABLE_TOPICS` 11 slot），不是输出；任何"用独立判据预测可隐瞒性效应"的实验，判据只要与白名单相关，就必然退化为逻辑蕴含（判据⇒结果），不是经验预测。写进论文只会让审稿人一眼看穿循环论证。
3. **疾病级预测矩阵（D-83 任务 E）同样废弃。** 它把"回顾性分解"包装成"预测"，100% 命中是循环红旗。
4. **反重言只靠 6 条真正独立（在白名单之外）的证据**，其中 5 条已在正文各自位置（M1 病史依赖、剂量曲线单调、零语义规则计数器、广度池、跨 vendor），唯一缺位的是 **Callon 方向反转 3.8×**（埋在 §3.1 Methods，未被调用）。故反重言的实际动作 = 把 Callon 提到正文（与本单任务 4 的 scope 声明合并）。

本单把论文侧所有待做返修一次性归集为 6 个任务。

---

## 任务 1：实验章三处补 So what takeaway（原 D-82 / D-83 任务 A）

在 `latex/sections/04_experiments.tex` 三处锚点句**之后**追加定稿英文（逐字，不改写；保留原段落文字）：

### 1-1 §4.2 stage one 末尾

- 锚点句：`This is \textbf{effect-outlet specificity}, not a simulator defect: only the disclosure outlet carries diagnostic weight.`
- 追加：`\emph{So what: phrasing changes disclosure along four qualities, but the diagnosis reads only the disclosure rate---the other three outlets are real effects that die at the process layer.}`

### 1-2 §4.4 器质平坦段末尾

- 锚点句：`... the etiology layer is even \emph{reversed} ($-0.0169$).`
- 追加：`\emph{So what: the boundary is drawn by whether the key evidence is concealable, not by disease ontology---so it transfers as a criterion, not as a fact about the few disorders we measured.}`

### 1-3 §4.5 "阈值是标准结构属性"段末尾

- 锚点句：`This shows the threshold is a property of the criterion structure, not of the LLM judge's semantics.`
- 追加：`\emph{So what: the threshold is an arithmetic property of the diagnostic criterion, not a quirk of the LLM judge---a zero-semantics rule counter breaks at the same line, so the vulnerability sits in the standard, not the model.}`

## 任务 2：§4.5 uniform 措辞软化（D-83 任务 B）

**只改一句**（§4.5 当前末句）：

- 原文：`The suppression is approximately uniform, not targeted.`
- 改为：`The suppression is therefore \emph{non-selective} rather than targeted; the positive case for uniformity rests on the count-dependence of the direct-deletion experiment below.`

理由：p=0.906 只能支持「无证据选择性」，不能支持「是均匀的」；「均匀」的正面证据是前瞻删除实验的 count-dependence（accuracy 只依赖丢失事实的**数量** $k$，不依赖**哪些**）。**全文 `uniform suppression` 术语保留**（§1、§4.5 结尾 So what、conclusion 均不动）。

## 任务 3：Discussion 补一段 ML so-what（D-83 任务 C）

在 `latex/sections/05_discussion.tex` 现有段落之后，新增一段（要点如下，论文侧润色成英文，≤5 句）：

> 对 ML 评测实践的含义：endpoint-only 的医学 LLM 评测（只看最终诊断准确率）会**抹平措辞敏感性的结构差异**——一个模型在行为定义疾病上因措辞差而漏诊，在聚合准确率里看不出来。因此医学问诊能力的 benchmark 应**按疾病本体论（行为定义 / 器质）分层报告**，并记录提问措辞；否则会系统性高估或低估模型真实的信息收集能力。同理，对 clinical inquiry agent 的 reward shaping 若只奖励最终诊断正确，会诱导 agent 走最省事的提问（leading / closed），因为边界外（器质）措辞不影响得分——但边界内（行为定义）措辞是承重变量。

## 任务 4：§4.4 补 scope 声明 + 把 Callon 方向反转提到正文（D-83 任务 D + D-84 反重言）

**4-1** 在 §4.4 开头段（`The naive hypothesis---that phrasing moves diagnosis uniformly---fails here.` 之后）加一句（英文，≤2 句）：

> 本论文 scope 限定在羞耻敏感病史（物质使用、性史、进食行为、行为成瘾）；Callon 2016b 显示非羞耻话题上措辞效应**方向反转**（3.8×），我们将其留在 future work。

**4-2** 把 Callon 2016b「方向反转 3.8×」这个事实，从 §3.1 Methods 的文献锚定段**提到正文**（放在 4-1 的 scope 声明处或 §4.4 边界段），作为一条**外部证据**：方向反转证明效应是真实的现象依赖，而非「构造它它就翻」的重言。

**这一条是反重言的唯一新增动作**。其余 5 条独立证据（M1 病史依赖、剂量曲线单调、零语义规则计数器、广度池、跨 vendor）已在正文各自位置，**不要重写、不要新增"证据链统领段"、不要喊"以下 6 条证据证明我们不是循环论证"这类自我辩护措辞**。让证据自然呈现即可。

## 任务 5：§4.7 病人 backbone 结果成文（D-83 任务 H，数据已齐）

数据来源：`docs/d83_patient_backbone_results.md`（执行侧已交付）。§4.7 加一句（英文，≤3 句）：

> 把 patient 语言生成层 backbone 从 qwen-flash 换成 deepseek-chat（跨 vendor）重跑主对比后，方向与边界完全保持：G1 行为定义侧「翻」（+34.92pp，与主结果 +35.93pp 差 1.01pp），G2 器质侧「平」（0.00pp，比主结果 +1.46pp 更接近零）。主结果不是 patient 渲染模型特有的 artifact。

数值如实（+34.92 / 0.00），不得改成主结果的 +35.93 / +1.46。

## 任务 6：撤 held-out 与预测矩阵的全部痕迹

**这是本单最关键的清理任务。**

1. **论文（latex 全部源文件）不得出现** held-out 实验、疾病级预测矩阵、命中率（hit rate）、`17/17`、`100%`、以及用于这些实验的 `pre-registered` / `prediction` 措辞。
2. **不得新增**任何"逐疾病方向一致性分解"表格或论述（它同样沾循环味道，增量价值低，不写）。
3. **不得写**"可瞒证据与器质疾病本体互斥"这类 Discussion——它把「客观检查不可瞒」这一模拟器构造设定伪装成外部医学事实，会坐实重言指控（主控已明确撤销此建议）。
4. 数据文件 `data/d84_heldout.tar.gz`、`data/p2self_d84_heldout.json` 及 `docs/d84_*`、`docs/d85_*` **保留在仓库作历史留档，但论文一律不引用、不据此成文**。
5. 病人 backbone（任务 5）**保留**——它是独立于判据的稳健性检查（换 patient 渲染模型），不是 held-out，不受本清理影响。

---

## 红线（全部任务）

1. **禁改任何已对齐数字**（+35.93 / +1.46 / +39.00 / +28.75 / +55.78 / 0.6127 / 0.0865 等一律不动）。
2. **核心论点不得动摇**：措辞改变披露的质、只有披露量传导到诊断、边界由可隐瞒性划定、机制是 ECT（阈值断裂）。
3. **正文 ≤8 页**；改完重编译，无 undefined citation、Overfull 无新增。
4. 任务 1 三处 takeaway 用定稿英文**逐字**插入，不扩写、不增删要点；任务 2 **只改那一句**，`uniform suppression` 术语全文保留。
5. 任务 6 撤得干净彻底，且**明确不写**上述 3 条违禁内容（尤其「可瞒/器质互斥」Discussion）。
6. 反重言不新增 claim、不新增数字、不写"证据链"自我辩护段，只做 Callon 提正文（任务 4-2）。
7. 中/英文 markdown 若有同步版本一并更新；latex 主源优先正确。

## 验收标准

- 任务 1/2：三处 takeaway 与定稿逐字一致、插入位置正确；uniform 只改一句；数字零改动。
- 任务 3/4/5：三处在指定位置、要点符合；病人 backbone 数值如实（+34.92 / 0.00），不改主结果。
- 任务 6：latex 全文 grep 无 held-out / hit rate / 17/17 / 100% / prediction matrix / pre-registered（用于这些实验）；无「可瞒/器质互斥」Discussion；无逐疾病分解表格。
- 正文 ≤8 页，重编译干净。

## 交付

`docs/d86_paper_side_changelog.md`：逐任务列出「改动位置 → 改动前 → 改动后 → 行号」，附重编译后的页数确认 + Overfull/undefined 检查 + 任务 6 的 grep 证明。
