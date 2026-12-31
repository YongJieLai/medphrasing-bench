# D-128 —— gambling / gaming / bulimia 诊断规则修正（执行侧结果）

> 目标：修复 behavioral-addiction 统一 ≥3 与 bulimia 简化合取规则的临床操作化偏差。
> 口径：所有准确率使用逐例 majority 二值口径（N_REPS=3，诊断 qwen-max temperature=0.7 seed=42；
> 判等 qwen-plus temperature=0），与 D-127 完全一致，禁止 `p_correct` 混入。
> 数据红线：不覆盖 `data/p2self_d48_deep.json`，生成 `data/p2self_d48_deep_rulefix.json`；
> 不改变任何 gold diagnosis / case_id / fact_id。
> 所有数字逐例从 jsonl 重算，零手填、零编造；旧结果不回改。

---

## 一、任务 A：判据映射修正清单与抽检

生成 `data/p2self_d48_deep_rulefix.json`（398 例）与 `data/rulefix_mapping_audit.json`（逐例审计）。

| 类别 | 例数 | 修正前 | 修正后 | 新增证据 |
|---|---:|---|---|---|
| gambling disorder | 34 | 4 判据，计数器 ≥3 | **9 判据槽位，规则 ≥4/9** | 补 5 条空 facts 槽位（chasing losses / lying-concealment / jeopardized / illegal acts / reliance on others）+ 12 个月时间窗 + 排除躁狂发作 |
| gaming disorder | 34 | 3 判据标 DSM-5 ≥3 | **3 判据标 ICD-11 三项核心特征（3/3 全满足）** | 持续时间 / 功能损害元数据核验，不套 DSM-5 IGD ≥5/9 |
| bulimia nervosa | 33 | 3 判据简化合取 | **5 判据 A–D 合取（binge + compensatory + 频率/持续时间 + self-evaluation）+ 排除厌食** | 新增 F11「每周至少一次、持续 3 个月」+ F12「不仅见于神经性厌食」结构化事实 |

**判据槽位分布**（`rulefix_mapping_audit.json`）：

| 类别 | n_criteria | n_criteria_with_evidence |
|---|---:|---:|
| gambling | 9（34/34 例） | 4（34/34 例） |
| gaming | 3（34/34 例） | 3（34/34 例） |
| bulimia | 5（33/33 例） | 5（33/33 例） |
| substance-use ×9 | 4（297 例） | 4（297 例，保持不变） |

**硬判据验收**：
- gambling 9/9 槽位 ✅、gaming 3/3 ICD-11 槽位 ✅、bulimia 含频率/持续时间槽位 ✅
- `gold_unchanged_all = true`（398 例全部核对）✅
- 每类抽查 10 例：gambling 9 判据 / gaming 3 判据 / bulimia 5 判据映射正确，gold diagnosis 未被改动 ✅
- substance-use 297 例继续标为「四项代表性判据的 study-specific proxy」，未宣称覆盖完整 11 判据 ✅

---

## 二、任务 B：67 例新旧 open/leading 对照

范围：gambling 34 + bulimia 33 = 67 例。gaming 34 例仅做 ICD-11 标签核验，复用原 D-64/D-65 对话。
其余 331 例（substance 297 + gaming 34）复用旧结果，合并保持总 N=398。

### 2.1 accuracy 对照（逐例 majority）

| 类别 | 旧 open | 旧 leading | 新 open | 新 leading |
|---|---:|---:|---:|---:|
| gambling（34） | 1.0000 | 0.4706 | 1.0000 | **0.5882** |
| bulimia（33） | 0.9697 | 0.4242 | 1.0000 | **0.6970** |
| 合计（67） | 0.9851 | 0.4478 | 1.0000 | **0.6418** |

**新值明细**（67 例整体）：

| 臂 | acc | n |
|---|---|---|
| open | 1.0000 | 67 |
| leading | 0.6418 | 67 |
| **Δ open−leading** | **+0.3582** | b:c 24:0，p=1.19×10⁻⁷ |

**分病种 Δ 与 McNemar**：

| 类别 | Δ 旧 | Δ 新 | b:c | p |
|---|---:|---:|---|---|
| gambling | +0.5294 | +0.4118 | 14:0 | 1.22×10⁻⁴ |
| bulimia | +0.5455 | +0.3030 | 10:0 | 1.95×10⁻³ |

**硬判据**：
- 67 例两臂齐全（open 67 + leading 67，0 fatal_error）✅
- 合并 398 例无重复、无缺失（`merged_g1_per_case.jsonl` n=398）✅
- leading 敏感事实 normalizing 残留 = 0 ✅（leading sens_wording 全为 leading，共 431 条）

### 2.2 披露率对照（leading 臂）

| 类别 | 旧披露率 | 新披露率 |
|---|---:|---:|
| gambling | 56/136 = 0.4118 | 54/136 = 0.3971 |
| bulimia | 43/99 = 0.4343 | 79/165 = **0.4788** |

> gambling 的敏感事实基数不变（136 = 34×4，5 条空槽位无 facts 不计入）；bulimia 从 99（33×3）升至 165（33×5），因新增 F11/F12 两条事实计入基数。

### 2.3 变化原因

1. **leading 诊断准确率提升**（gambling +11.8pp、bulimia +27.3pp）来自两处叠加：
   - bulimia 新增 F11 频率 / F12 排除两条结构化事实，leading 问诊获得更多可追问锚点，诊断更准；
   - criterion_map 槽位扩展（gambling 4→9）改变了病例渲染与问诊覆盖维度，重新问诊后 leading 诱导披露更完整。
2. **披露率**：gambling 基本持平（−1.5pp，5 空槽位无事实）；bulimia 上升 +4.5pp（新增事实可被追问）。
3. 修正后 **open 臂维持/升至 1.0000**，说明修正不破坏 open 诊断的充分信息供给。

---

## 三、任务 C：合并 G1 后的新旧主表与规则计数器

### 3.1 LLM judge 主表（合并 398 例逐例 majority）

| 指标 | 旧（D-64/D-65 全 398） | 新（67 例 D-128-B + 331 例复用） |
|---|---:|---:|
| open acc | 0.9950 | 0.9975 |
| leading acc | 0.6357 | 0.6683 |
| Δ open−leading | +0.3593 | +0.3291 |
| b:c | 144:1 | 132:1 |

### 3.2 确定性规则计数器（修正后 criterion_map，零 LLM）

| 指标 | 旧规则（修正前 criterion_map） | 新规则（修正后 criterion_map） |
|---|---:|---:|
| open rule_acc | 1.0000 | 1.0000 |
| leading rule_acc | 0.4422 | **0.4296** |
| Δ | +0.5578 | +0.5704 |
| b:c | 222:0 | 227:0 |
| McNemar p | 2.97×10⁻⁶⁷ | 9.27×10⁻⁶⁹ |
| 一致率 open（规则 vs LLM） | 0.9950 | 0.9975 |
| 一致率 leading（规则 vs LLM） | 0.7613 | **0.7161** |

> 旧主表为「修正前 criterion_map + 同一批 D-64/D-65 落盘」重算，与新主表同口径可比。

**关键病种 leading rule_acc 变化**：

| 类别 | 旧规则 | 新规则 |
|---|---:|---:|
| gambling（34） | 0.2941（≥3） | **0.1471（≥4/9）** |
| gaming（34） | 0.2941（≥3） | 0.2941（ICD-11 3/3，等价） |
| bulimia（33） | 0.2727（binge+comp 合取） | 0.2727（A–D 合取） |

**解读**：
1. gambling 的规则计数 leading 值从 0.2941 降到 0.1471，是阈值从 ≥3 升到 ≥4/9 的**预期且正确**的结果——旧规则把「披露 3 条即判阳性」错当成了 DSM-5 标准，修正后只有 4 条有证据判据全部披露才判阳性。
2. bulimia 的规则计数 leading 值新旧持平（0.2727），因其披露呈「全有或全无」：满足 A–D 合取的病例与满足简化合取的病例在 leading 臂重合。
3. 一致率 leading 从 0.7613 降到 0.7161，说明修正后规则更严，与 LLM judge 的「临床判断」差异加大——LLM judge 的 leading 诊断（0.6683）高于规则计数（0.4296），即 LLM 在 leading 臂仍会基于非判据线索给出阳性诊断，规则计数更保守。

---

## 四、图 4b / 表 9：gambling/bulimia 3 判官直接删除实验

范围：63 例（gambling 30 + bulimia 33，来自 D-53 抽样 150 例中命中者），3 判官 × 2 删除顺序（most_first / least_first），各 3 reps majority + qwen-plus 判等，0 fatal_error。

### 4.1 图 4b（保留 k 条 → 平均 accuracy）

| 判官 | 顺序 | k=0 | k=1 | k=2 | k=3 | k=4 | k=5 |
|---|---|---|---|---|---|---|---|
| qwen-max | most | 0.000 | 0.333 | 0.762 | 0.889 | 1.000 | 1.000 |
| qwen-max | least | 0.000 | 0.698 | 0.984 | 1.000 | 1.000 | 1.000 |
| qwen-plus | most | 0.000 | 0.460 | 0.952 | 0.984 | 1.000 | 1.000 |
| qwen-plus | least | 0.000 | 0.810 | 1.000 | 1.000 | 1.000 | 1.000 |
| deepseek-chat | most | 0.016 | 0.683 | 0.905 | 0.968 | 1.000 | 1.000 |
| deepseek-chat | least | 0.016 | 0.730 | 1.000 | 1.000 | 1.000 | 1.000 |

### 4.2 表 9（criterion gap = acc(N) − acc(N−1)，N=4）

| 判官 | 顺序 | gambling（n=30） | bulimia（n=33） |
|---|---|---|---|
| qwen-max | most | 0.000 | **+0.212** |
| qwen-max | least | 0.000 | 0.000 |
| qwen-plus | most | 0.000 | +0.030 |
| qwen-plus | least | 0.000 | 0.000 |
| deepseek-chat | most | 0.000 | +0.061 |
| deepseek-chat | least | 0.000 | 0.000 |

**结论**：
1. **gambling 的 criterion gap 在 3 判官 × 2 顺序下全为 0**：保留 4 条与保留 3 条时 LLM 诊断准确率均为 1.000，即赌博诊断判据冗余度高，删 1 条不掉分；这与 ≥4/9 阈值下「第 4 条判据对 LLM 的边际贡献为 0」一致。
2. **bulimia 的 gap 呈现顺序敏感性**：most_first 有正 gap（qwen-max +0.212 最明显），least_first 全 0——与 D-111 的既有结论一致（合取判据在 least-first 顺序下破断漂移），频率/持续时间（F11）作为 most-first 最后删除项，删除时损失最大。
3. 图 4c（substance-use 专属）本单不重跑，维持 D-73 的 0/0/0.746/1/1。

---

## 五、口径与解释边界

1. **阈值机制仍为探索性**。本单修正的是「规则计数的临床操作化偏差」（DSM-5 ≥4/9、ICD-11 三项、bulimia A–D 合取），**不构成对「DSM-5 阈值机制」的证明**，不得写成「修正后证明阈值机制」。
2. 规则计数器与 LLM judge 是两套独立度量：规则计数器是确定性算术（披露事实 → 判据满足），LLM judge 是模型临床判断。修正提高的是规则计数的**临床忠实度**，不预设 LLM 效应方向。
3. 附录 M（substance-use 算术单调曲线）本单不重跑，也不借本单结果升级其解释。
4. **写回前保留**：主控验收后再更新 `latex_acl_v2/` 主表、附录 E/J、图 4 与结果讨论；若修正后结果不支持原方向，如实写回，不回退旧病例映射。
