# D-128 —— gambling / gaming / bulimia 诊断规则修正与受影响病例重跑

> 类型：执行侧（病例映射修正 + 重跑实验）
> 依赖：D-48 病例、D-64/D-65 当前 harness、D-73 规则计数器、D-53/D-111 直接删除变体
> 决策：gaming 采用 ICD-11 三项核心特征；阈值机制保持探索性，不升级为论文主贡献。
> 目的：修复当前 behavioral-addiction 统一 ≥3 和 bulimia 简化合取规则的临床操作化偏差。

---

## 一、当前问题

`data/p2self_d48_deep.json` 当前映射为：

| 类别 | 例数 | 当前 criterion_map | 问题 |
|---|---:|---|---|
| gambling disorder | 34 | 4 条 DSM-5 判据，计数器 ≥3 | DSM-5 应为 ≥4/9；当前既不是完整 9 判据，也用了错误阈值 |
| gaming disorder | 34 | impaired control / priority / continuation | 这三项对应 ICD-11 核心特征，不能统称 DSM-5；按已拍板方向保留 ICD-11 |
| bulimia nervosa | 33 | binge / compensatory / self-evaluation | 缺少每周至少一次、持续 3 个月的频率/持续时间条件及排除检查 |

本单只修正上述三类。substance-use 的 297 例继续标为“四项代表性判据的 study-specific proxy”，不得宣称已覆盖完整 11 判据。

---

## 二、版本与数据红线

1. 不覆盖 `data/p2self_d48_deep.json`，生成 `data/p2self_d48_deep_rulefix.json`。
2. 不改变任何 gold diagnosis，不改变既有 case_id 和既有 fact_id。
3. 新增事实必须带 `slot`、`source_standard`、`criterion`、`is_key` 和可追溯文本；禁止为了获得预期效应而增删事实。
4. open/leading 基线 D-64/D-65 不回改；新结果写入 `outputs/d128_rulefix/`。
5. 所有准确率使用逐例 majority 二值口径，与 D-127 完全一致；禁止 `p_correct` 混入。
6. 主控验收前不得替换论文主表数字。

---

## 三、任务 A：修正病例判据映射

### A1. Gambling —— DSM-5 ≥4/9

对 34 例 gambling：

- 保留现有 4 条：preoccupation、tolerance、withdrawal、unsuccessful efforts to control。
- 按病例内容补齐其余判据槽位：chasing losses、lying/concealment、jeopardized relationship/job/opportunity、illegal acts to finance、reliance on others for financial rescue。
- 每例映射完整 9 个判据；规则为 **≥4/9**。
- 同时记录 12 个月时间窗、临床显著痛苦/功能损害，以及“不能仅用躁狂发作解释”的排除检查。
- 若某病例缺少某项证据，该项可以标为未满足，但不能从 criterion_map 删除该判据槽位。

### A2. Gaming —— ICD-11 三项核心特征

对 34 例 gaming：

- 保留 impaired control、increasing priority、continuation despite consequences 三项。
- 规则标注为 **ICD-11 三项核心特征均需满足**，不再标为 DSM-5 ≥3。
- 核对持续时间和功能损害元数据；不得额外套用 DSM-5 IGD ≥5/9，除非另开新派单。

### A3. Bulimia —— 补频率/持续时间与排除检查

对 33 例 bulimia：

- 保留 recurrent binge eating、compensatory behaviors、self-evaluation by shape/weight。
- 增加“ binge 与 compensatory behaviors 平均每周至少一次、持续 3 个月”的结构化事实与 criterion 映射。
- 规则要求 A–D 同时满足，并记录“不仅见于神经性厌食病程”的排除检查。
- 若原病例缺少频率/持续时间文本，必须补充病例证据后再重跑；不得在旧日志上假定该条件已满足。

### A4. 映射验收

- 输出 `data/rulefix_mapping_audit.json`：逐例列出每类判据数、满足数、缺失证据和排除检查。
- gambling 必须 9/9 槽位；gaming 必须 3/3 ICD-11 槽位；bulimia 必须包含频率/持续时间槽位。
- 对每类至少抽查 10 例，记录执行侧复核结果；发现 gold diagnosis 被改动则整组失败。

---

## 四、任务 B：重跑受影响的 67 例 open/leading 问诊与诊断

### 范围

- gambling 34 例 + bulimia 33 例，共 67 例。
- gaming 34 例仅做 ICD-11 标签与元数据核验，复用原 D-64/D-65 对话，不因标签修正重跑。
- 其余 297 substance-use + 34 gaming，共 331 例复用旧结果，最终合并时保持总 N=398。

### 当前 harness

- open：D-64 `response_rng case_seed` 修复配置。
- leading：D-65 `force_wording={"shame":"leading"}`。
- qwen-flash patient/clinician，qwen-plus 评分，qwen-max 盲判，最多 16 turns，seed=42。
- 每例三次诊断文本 majority，qwen-plus temperature=0 判等。

### 交付

- `outputs/d128_rulefix/dialogues/{gambling,bulimia}/{open,leading}/dialogues_s*.jsonl`
- `outputs/d128_rulefix/merged_g1_per_case.jsonl`
- `outputs/d128_rulefix/g1_summary.json`

### 硬判据

- 67 例两臂齐全，合并后 398 例无重复、无缺失。
- leading 敏感事实 normalizing 残留 0。
- 新增判据事实必须能在 response_decisions / disclosure ledger 中追踪。
- 输出新旧对照，但不得预设修正后效应应增大或减小。

---

## 五、任务 C：重算规则计数器与探索性阈值曲线

1. 用修正后的 criterion_map 和披露日志重跑确定性规则计数器：
   - gambling ≥4/9；
   - gaming ICD-11 三项全满足；
   - bulimia A–D 合取并含频率/持续时间；
   - substance-use 保持既有代表性 proxy，单列说明。
2. 重算 G1 rule accuracy、与 LLM judge 的一致率、Δ/b:c/McNemar p。
3. 对 D-53/D-111 直接删除实验中属于 gambling/bulimia 的病例，使用相同 retained/deleted fact IDs 重跑三个判官；其余病例复用 D-127 的统一口径结果。
4. 重绘图 4b 与表 9 所需的探索性曲线；图 4c 只在同一批病例和同一删除规则下重算，禁止手工改点。
5. 附录 M 仅涉及 substance-use，本单不重跑，也不得借本单结果升级其算术单调曲线的解释。

### 交付

- `outputs/d128_rulefix/rule_counter_per_case.jsonl`
- `outputs/d128_rulefix/rule_counter_summary.json`
- `outputs/d128_rulefix/threshold_curve_summary.json`
- `data/d128_rulefix.tar.gz`

---

## 六、结果文档与主控写回点

生成 `docs/d128_diagnostic_rule_correction_results.md`：

1. 映射修正清单与抽检结果。
2. 67 例新旧 open/leading accuracy、披露率和覆盖率对照。
3. 合并 G1 后的新旧主表、规则计数器和一致率。
4. 图 4b、图 4c、表 9 的新旧曲线及变化原因。
5. 明确阈值机制仍为探索性；不得写成“修正后证明 DSM-5 阈值机制”。

主控验收后再更新 `latex_acl_v2/` 对应主表、附录 E/J、图 4 和结果讨论。若修正后结果不支持原方向，必须如实写回，不得回退到旧病例映射。
