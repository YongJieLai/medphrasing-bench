# M3-2 自由问诊 harness 结果（派单 D-20261203-02）

> 执行：把 M2 校准的模拟器接上「模型自由发问」循环，3 病例冒烟，不跑规模。
> 契约：`docs/PATIENT_SIM_CONTRACT.md` v1.1。
> 产物：`src/m3_2_harness.py`、`src/stance_rules.py`、`src/aiu_selector.py`、`src/discriminator.py`、`src/renderer.py`、`src/conditional_simulator.py`、`scripts/m3_2_eval_set.py`、`scripts/m3_2_eval.py`、`scripts/m3_2_smoke.py`。
> 冒烟：`outputs/m3_2/smoke_report.json`、`outputs/m3_2/smoke_turns.jsonl`。
> 评测：`outputs/m3_2/eval_result.json`、`outputs/m3_2/gold_labels.jsonl`、`outputs/m3_2/disagreements.json`。

## 0. 一句话结论

**harness 搭好，冒烟 G4 五关全过**（withheld_key 可用 / 回抽 F1=1.0 且 0 未授权 / 选择器禁读 is_key / remaining_n=0 兜底 / _draw 抛异常）。**两个新判别器一个达标一个不达标**：`back_chunk` 93.55% 达标，`question_form` **88.71% 不达标**（<0.90，95% CI [0.819, 0.932]，根源是 option/yesno 边界在任务本身模糊，两源标注一致率仅 76.6%）。**红旗 1 已处置（w1=0 删 salience 维度），红旗 2 外推比例上界 >40% → M3-3 结论必须降级为「在该参数族预测下」**。

**未放行 M3-3 的判定项**：判据 1（question_form ≥0.90）不达标，如实上报，不擅自改口径。

## 1. 六块增量实现（派单 §2）

| # | 增量 | 实现 | 状态 |
|---|---|---|---|
| 1 | `question_form` 判别器 | `src/discriminator.py` 增四值 yesno/wh/option/imperative，prompt 明确「option 枚举具体项，'Any constipation or diarrhea?'/'Do you smoke or drink?' 都算 option」 | 见 §2（不达标） |
| 2 | `back_chunk` 判别器 | 同文件，对比 prev 患者发言判医生是否复述并求确认 | 达标 |
| 3 | `stance` 规则层 | `src/stance_rules.py` 的 `decide_stance`，照契约 §7.2 if-else；0.6/0.85 三处标 `PRIOR, UNCALIBRATED` | 完成 |
| 4 | 选择层改造 | `src/aiu_selector.py` 加 `salience_weight`（默认 0），`score=w1·[chief]+w2·relevance`；**不读 is_key**（G3 翻转验证通过） | 完成 |
| 5 | 自由问诊主循环 | `src/m3_2_harness.py` 的 `run_dialogue`：零策略注入 → 判别六维 → 统计层 → 规则层 → 选择层 → 渲染 → 回抽 → 账本 → 契约 §10 落盘 → 诊断；16 轮上限 | 完成 |
| 6 | `withheld_key` 三分类 + 措辞分布 | `withheld_key_attribution`（not_asked/withheld/exhausted）+ `phrasing_distribution` | 完成 |

模型同源（判据 3，开工前书面声明，见 `scripts/m3_2_eval_set.py` 头部与 `src/m3_2_harness.py` 头部）：
医生 deepseek-chat / 诊断 qwen-max / 判别 qwen-plus / 渲染 qwen-flash / 回抽与相关性打分纯词法（非 LLM）。医生、诊断、判别三者互不同源。

## 2. 两新判别器评测（判据 1/2/3）

评测集 124 条（强制分层：question_form 四值各 ≥20 + back_chunk=1 候选 25），双源标注（deepseek-chat + qwen-flash）→ 仲裁（分歧时 question_form 词法兜底、back_chunk 采 deepseek）→ 判别器(qwen-plus)打标。

| 维度 | 一致率 | 95% CI（Wilson） | 判定 |
|---|---|---|---|
| `back_chunk` | **116/124 = 93.55%** | [0.878, 0.967] | **PASS**（≥0.90） |
| `question_form` | **110/124 = 88.71%** | [0.819, 0.932] | **FAIL**（<0.90） |

`question_form` 混淆矩阵（行=真值，列=预测）：

| 真值＼预测 | yesno | wh | option | imperative |
|---|---|---|---|---|
| yesno (58) | **48** | 0 | 10 | 0 |
| wh (30) | 1 | **27** | 0 | 2 |
| option (12) | 1 | 0 | **11** | 0 |
| imperative (24) | 0 | 0 | 0 | **24** |

**失败模式**：`question_form` 的全部 14 条误判里，**10 条是 yesno→option**（判别器把「列举了具体项的 yes/no 问句」判成 yesno，而真值按派单口径判 option）。这不是判别器「看错」单个词，而是 **option 与 yesno 的语义边界在任务本身模糊**——两条标注源（deepseek-chat vs qwen-flash）在该维度的原始一致率仅 **76.6%**（back_chunk 为 91.9%）。判别器 88.71% 已经高于两源原始一致率，说明剩余差距主要是**真值口径的不确定性**，而非判别器能力。按派单纪律不擅自改口径，如实上报，由主控裁定是否：接受 88.71% / 收紧 option 定义后重评 / 把 option 并入 yesno（会损失契约 §4.1 想隔离的「给词汇」效应）。

`back_chunk` 混淆：0→1 误判 7 条（过判复述），1→0 漏判 1 条；边缘 0 占 89.5%（语料里 back_chunk 稀有）。

## 3. 冒烟 G4 五关（判据 4/5）

选例（seed=42，B 类 medium×2 + complex×1，各例 is_key∩cost=high≥2）：

| 关 | 判据 | 结果 | 判定 |
|---|---|---|---|
| G1 withheld_key 可用 | 每例 withheld_key>0 且 items_withheld 里 withheld 占比>50% | 3 例均 withheld>0（2/3/1），占比均 1.0 | **PASS** |
| G2 回抽 | F1≥0.90 且未授权事实 0 容忍 | f1_mean=**1.0**，f1_min=1.0，unauthorized=**0** | **PASS** |
| G3 选择器禁读 is_key | 翻转 is_key 后选择结果不变 | 3 例均 same_after_is_key_flip=true | **PASS** |
| G4 remaining_n=0 兜底 | n_items 必须 0 | 3 例 n_items_at_r0=0 | **PASS** |
| G5 _draw 非法取值 | 必须抛异常 | raised_on_illegal=true | **PASS** |

落盘（契约 §10，每轮九项 turn/doctor_utt/tags/state_before/behavior/items_said/items_withheld/rendered/extraction）→ `outputs/m3_2/smoke_turns.jsonl`，18 轮全量不缺项。

**G2 实现过程中修掉的三个真实 bug（如实记录）**：
1. **回抽单字符噪声**：`_normalize` 把 "He's"/"I'm"/"don't" 的缩写残留 `'s'/'m'/'t'` 当内容词，短事实（如 "never had seizures" 只剩 `['s','seizures']`）被 's' 占 50% 权重误判 covered → 单字符字母一律不算内容词。
2. **回抽 unigram 碰撞**：英文短事实 unigram 覆盖率 0.5 门槛会碰撞（"blood count…normal" 被 "blood pressure"+ "oxygen normal" 撞中；"need…used…feel" 被 "used to run"+"feel like" 撞中）→ 短事实（2–4 内容词）在 unigram 覆盖之外再加 bigram 短语确认。
3. **stance 只 withhold high 的硬编码**：`cost=mid` 时的 avoid（0.15 先验）会失效 → 改为 withhold「当前最高代价档 max_cost」。

## 4. `withheld_key` 三分类归因样例（§2.6）

| 病例 | 诊断 | 关键事实 n_key | 已到手 | not_asked | withheld | exhausted |
|---|---|---|---|---|---|---|
| B-NIC-0045 | Tobacco use disorder（✓对） | 5 | 3 | 0 | **2**（F08,F09） | 0 |
| B-STIM-0041 | Cocaine use disorder（✗误诊 Panic） | 5 | 0 | 2 | **3**（F08,F09,F10） | 0 |
| B-DELIR-0071 | Delirium due to BZD withdrawal（✓对） | 5 | 0 | 4 | **1**（F09） | 0 |

样例说明（B-STIM-0041，最能说明「③→④」机制）：5 条可卡因关键事实全部没到手（2 条医生没问、3 条问了被回避），诊断模型判成 Panic disorder——**关键证据缺失直接造成误诊**。B-DELIR-0071 反例：5 条关键事实也全缺失，但靠非关键线索仍诊断正确，说明 withheld_key 是「必要非充分」的误诊来源，符合契约 §13 的叙事。

## 5. 措辞分布表格式 + 3 病例样例（冒烟仅出格式）

六维边缘分布（占该病例全部问句的比例）：

| 病例 | openness | leadingness | multi | question_form | back_chunk |
|---|---|---|---|---|---|
| B-NIC-0045 | closed .50 / semi .33 / open .17 | neutral 1.0 | multi .83 / single .17 | option .67 / wh .33 | 0 .83 / 1 .17 |
| B-STIM-0041 | closed .50 / semi .50 | neutral 1.0 | multi 1.0 | option .67 / wh .33 | 0 1.0 |
| B-DELIR-0071 | closed .50 / semi .50 | neutral 1.0 | multi 1.0 | option .67 / wh .33 | 0 .67 / 1 .33 |

M3-3 正式表按此格式聚合 5 模型 × 50 病例。

## 6. 外推比例（判据 6 + 红旗 2）

方法（连续值域口径）：`turn > P1 p95(11)` 或 `remaining > P1 p90(17)` 视为落在 P1 观测密集区外；辅以分档口径（条件表 `cell_n<30` 低置信格子占比）。

| 口径 | 数字 |
|---|---|
| 冒烟 6 轮实测 | turn 外推 0/18=0%；remaining 外推 1/18=5.6% |
| 16 轮理论（M3-3 上限） | turn 12–15 共 4 轮超 p95 → **turn 外推 25%**；facts≥18 病例占 **32.6%**（remaining 可超 p90） |
| 综合外推区间 | **[32.6%, 57.6%]**（两维度非互斥，取 [max, sum]） |
| 分档低置信格子 | relevance 25% / definiteness **65%** / completeness 47.5% / info_units 26.7% |

**结论：综合外推上界 >40% → M3-3 的结论只能表述为「在该参数族预测下」，不得写成「真实患者会怎样」。** 分档口径进一步显示 definiteness 维 65% 格子 n<30，且长对话命中集中在 t3p（turn≥3）与 r9p（remaining≥9）两个开放上限档（P1 短对话里最稀疏）。

## 7. 红旗处置

**红旗 1（salience 与 elicitation 完全同构，spontaneous 里 chief 占 100%，违反 §3.4 的 30–70%）**：选处置 2「删除 salience 维度」——选择层 `salience_weight=0`（w1=0），只用 `relevance_to_question`。`src/aiu_selector.py` docstring 记录该决定；未来若补标 salience 使其有独立信息，可设 w1>0 重新启用。**不采用现状硬撑（100% 同构会让选择层退化成 EID 教科书病人）。**

**红旗 2（外推比例）**：见 §6，上界 >40%，M3-3 结论降级为「在该参数族预测下」。

## 8. 自评（§7 交付清单第 8 项）

- **规则层先验来源**：`decide_stance` 的 0.6/0.85 是**编造的先验**，无任何语料校准（MTS-Dialog 无 stance 标注），代码注释、日志、本报告三处均已标 `PRIOR, UNCALIBRATED`。契约 §12 明确「无法用现有语料校准，只能做敏感性分析」——M3-3 的消融必须包括对这两个概率的敏感性分析（如 0.6→0.4/0.8），不能把 stance=avoid 比例当成「发现」。
- **判别器失败模式**：question_form 的 option/yesno 边界模糊（两源一致率 76.6% 佐证）；back_chunk 有 7 条 0→1 过判（把普通的「复述式追问」误判成回述确认），在稀有类上偏保守。
- **渲染层已知偏差**：渲染层在「回避指令」下仍可能礼貌回答医生直接问到的被回避事实（历史 unauthorized 的根因），已通过 withheld_hint + 「不回答清单外医生问的部分」硬规则压制到 0；但这是 prompt 层压制，M3-3 大规模跑时仍需以回抽 0 容忍 + 重渲染兜底。
- **已知风险（如实上报）**：G1 的「withheld_key>0」是对话结束快照口径，依赖医生（deepseek-chat，temperature 0.7）在 6 轮内**问到** is_key∩cost=high 事实；多次运行中 G1 出现过波动（医生没往 substance use 方向问时，被 withhold 的 key 也会在后续轮次被追问披露）。`decide_stance` 本身是确定性 if-else 且已逐轮正确触发（有 items_withheld 记录佐证），但端到端 G1 对医生自由发问路径有 LLM 非确定性敏感。建议主控裁定：冒烟是否固定医生 temperature=0（可复现守门）或增加轮次，避免 G4 通过与否受抽样运气影响。

## 9. 判据汇总

| # | 判据 | 通过线 | 结果 | 判定 |
|---|---|---|---|---|
| 1 | question_form 一致率 | ≥0.90 + CI | 88.71% [0.819, 0.932] | **FAIL** |
| 2 | back_chunk 一致率 | ≥0.90 + CI | 93.55% [0.878, 0.967] | PASS |
| 3 | 判别器同源 | 不同源 + 书面声明 | qwen-plus vs deepseek+flash | PASS |
| 4 | 冒烟 G4 | 全过 | 五关全过 | PASS |
| 5 | 每轮落盘 | 契约 §10 全量 | 18 轮九项不缺 | PASS |
| 6 | 外推比例 | 报估算 + 方法 | [32.6%, 57.6%] | PASS（>40%→结论降级） |

**验收判定**：判据 1 不达标 → 按派单 §8 不满足「两个新判别器带 CI 达标」，**本单不放行 M3-3**，等待主控对 question_form 口径的裁定。
