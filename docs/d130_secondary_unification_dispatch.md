# D-130 —— 修正后次要实验全量统一（closed / replication / representation / M4-T3 / outlets / G3）

> 类型：执行侧（补跑受影响实验 + 逐例合并 + 离线汇总）
> 依赖：D-127、D-128、D-129；D-64/D-65 当前 harness；D-68、D-109、D-121/D-122、D-126 的既有实验框架
> 目的：消除当前论文中“主结果使用修正后病例、部分次要实验仍使用修正前病例”的双版本状态。
> 决策：不重跑已验收的 D-127/D-128 主结果；只补跑受影响病例并与未受影响旧日志逐例合并。执行侧不得直接修改 LaTeX。

---

## 一、背景与必须解决的问题

D-128 修正了 G1 的 398 例病例映射，并重新生成 gambling 34 例 + bulimia 33 例的 open/leading 对话及诊断；其余 331 例复用旧结果。当前主效应已更新为 +32.91pp，但以下次要分析仍来自旧映射：

1. closed 臂及 Appendix F 的其他信息收集臂；
2. 主表 (b) 的 switched-role/backbone replication；
3. 非盲判官与 Appendix N question-visible probe；
4. M4 closed 扰动及 T3 open/leading 扰动；
5. G3 breadth 的三个 seed。

G3 使用 `data/p2self_d48_broad.json`，与 G1 case_id 无重叠，但 broad 中 gambling/gaming/bulimia 仍是旧的 4/3/3 判据映射，不能视为修正后结果。

本单完成后，论文中不得再保留“pre-correction sensitivity analysis”作为常态版本；所有保留的主文和附录结果必须来自修正后的病例与统一 majority 口径。

---

## 二、数据、版本与统计红线

1. **不覆盖旧病例**：
   - G1 使用 `data/p2self_d48_deep_rulefix.json`；若工作区没有，从 `data/d128_rulefix.tar.gz` 提取。
   - G3 新建 `data/p2self_d48_broad_rulefix.json`，不得覆盖 `data/p2self_d48_broad.json`。
2. 不改变任何 `case_id`、既有 `fact_id` 或 `gold.diagnosis`。只允许按 D-128 已拍板规则修正映射、补充必要事实与元数据。
3. G1 只强制重跑 gambling 34 + bulimia 33，共 67 例；其余 331 例可复用相同设置下的旧逐例结果。gaming 仅标签/metadata 修正，不因标签本身重跑。
4. 所有诊断准确率统一为：**三次诊断文本 majority → qwen-plus temperature=0 对 majority 诊断与 gold 判等 → 每例唯一 `majority_correct`**。
5. `p_correct` 只能作为辅助字段保留，不得进入论文表格、图或效应量。Δ=(b−c)/N，McNemar 精确双侧 p。
6. 每例保存三次原始诊断、majority 诊断、gold、majority_correct；同时保留输入证据/对话哈希、模型、seed、配置和事实披露 IDs。
7. 旧输出不回改。全部新结果写入 `outputs/d130_secondary_unification/`。
8. **合并红线**：只有相同 case_id、相同设置、相同输入版本的未受影响病例才能复用。若某项旧逐例日志缺失或无法确认版本，该设置必须全量重跑，禁止用汇总均值拼接。
9. leading 臂敏感事实 normalizing 残留必须为 0；closed 臂必须为 forced closed，normalizing 残留为 0。
10. 执行侧不得修改 `latex_acl_v2/`。主控验收后统一写回。

---

## 三、任务 A：G1 closed 与 Appendix F 信息收集臂

### A1. closed baseline

- 对修正后的 67 例运行 closed：`force_wording="closed"`，phase1 strategy=closed。
- 复用 `scripts/d121_closed_full.py` 的传导与硬判据；open/leading 基线直接使用 D-128 合并结果。
- 与未受影响 331 例的 D-121 closed 逐例结果合并，保持 N=398。
- 输出 open/closed/leading accuracy、披露率、open−closed、closed−leading、open−leading 的 Δ/b:c/p。

### A2. 其他 outlet 臂

为避免 Appendix F 仍保留旧映射，对相同 67 例补跑：

- normalizing；
- multi-barreled；
- back-chunking；
- leading agreement 所需的问答与判等字段。

沿用 `scripts/d49_main_conduction.py` 及当前 fixed harness 的臂定义，不重新设计 outlet。与其余 331 例同设置逐例结果合并，重算 Table `tab:outlets` 的 disclosure、completeness、spillover、agreement 及对应诊断准确率差。

### 交付

- `outputs/d130_secondary_unification/g1_outlets/{closed,normalizing,multi_barreled,back_chunking,leading}/per_case_s*.jsonl`
- `outputs/d130_secondary_unification/g1_outlets/merged_per_case.jsonl`
- `outputs/d130_secondary_unification/g1_outlets/summary.json`

### 硬判据

- 每个臂合并后 398 例，无重复、无缺失。
- closed/normalizing  wording 强制正确，无 normalizing 污染 closed。
- 主表 closed 与 M4 closed_baseline 必须来自同一批 merged 结果，不得再次出现两个 closed baseline。

---

## 四、任务 B：switched-role / backbone replication

复用 `scripts/d68_replication_rerun.py` 及对应 D-113/D-115/D-116/D-117/D-118 的设置，覆盖主表 (b) 的全部单元格：

1. **replacement judge**：qwen-plus、deepseek-chat、glm-4-plus、gpt-4o；
2. **replacement clinician**：qwen-plus、deepseek-chat、glm-4-plus、gpt-4o；
3. **replacement patient**：qwen-plus、deepseek-chat、glm-4-plus、gpt-4o。

### 执行方式

- 仅替换 judge 时，不必重新生成对话：用修正后的 evidence list 重判受影响 67 例；其余 331 例可复用同设置旧逐例判官结果。
- 替换 clinician 或 patient 时，必须重新生成受影响 67 例的 open/leading 对话并判官；其余 331 例可复用同设置旧逐例结果。
- qwen-max/qwen-flash 主设置不得重跑或覆盖 D-128 已验收主结果。
- 每个单元格合并后必须 N=398，并重新计算 Δ、b:c 和 McNemar p。
- 同步重算 gpt-4o clinician 的轮数、敏感槽覆盖、披露率及覆盖率解释，不能只更新效应量。

### 交付

- `outputs/d130_secondary_unification/replication/{judge,clinician,patient}/{model}/per_case_s*.jsonl`
- `outputs/d130_secondary_unification/replication/merged_summary.json`
- `outputs/d130_secondary_unification/replication/coverage_summary.json`

### 硬判据

- 12 个替换单元格全部齐全；每格 398 例且逐例 majority。
- 不得将 D-127/D-128 已完成的“直接删除三判官”当作本任务的 switched-role replication。
- 若某旧设置没有可复用逐例结果，该设置全 398 例重跑，并在结果文档中注明。

---

## 五、任务 C：非盲与 Appendix N question-visible probe

### C1. 非盲主对照

- 复用 `scripts/d68_replication_rerun.py::build_nonblind_text`。
- 对受影响 67 例生成/使用修正后的 open/leading 对话，qwen-max 非盲判官，三次诊断 majority。
- 合并其余 331 例同设置旧结果，重算非盲 open/leading accuracy 与 gap。
- 使用 D-128 修正后的 blind 结果作为新 blind baseline，重算表示效应绝对值及百分比；禁止继续用旧 +35.93 作为 blind baseline。

### C2. Appendix N matched probe

- 复用 `scripts/d126_representation_matched.py` 的 blind 与 q-visible 构造，保证两者披露证据完全相同，唯一差异为问题原文是否可见。
- 四判官：qwen-max、qwen-plus、deepseek-chat、glm-4-plus。
- 对受影响 67 例重跑；其余 331 例可复用同设置旧逐例结果。若无法保证输入证据完全一致，该判官全量重跑。
- 重算每判官、每臂 `acc(q-visible)−acc(blind)`、b:c 和 McNemar p。

### 交付

- `outputs/d130_secondary_unification/representation/nonblind/per_case_s*.jsonl`
- `outputs/d130_secondary_unification/representation/matched/{model}/per_case_s*.jsonl`
- `outputs/d130_secondary_unification/representation/summary.json`

### 硬判据

- blind 与 q-visible 的 disclosed fact IDs 完全一致；问题文本只出现在 q-visible。
- 表示效应的分母和 blind baseline 必须明确为修正后 G1，不得沿用旧 24% 而不重算。
- 188 混合池不受 D-128 影响，不在本任务重跑；其 ~91% 结果可保留并与修正后 G1 分开陈述。

---

## 六、任务 D：M4 与 T3 披露率扰动

### D1. M4 closed 扰动

复用 `scripts/d122_m4_rerun.py` 的精确配置，不从论文四舍五入值反推：

| 配置 | (p0,p1) |
|---|---|
| closed_baseline | (0.95,0.05) |
| closed_anchor_058 | (0.80,0.20) |
| closed_mid_040 | (0.50,0.23) |
| closed_low_022 | (0.30,0.08) |

- closed_baseline 直接复用任务 A 的修正后 merged 结果，不重复跑。
- 其余三个配置只 monkey-patch `shame.closed`，对受影响 67 例重跑并与其余 331 例同配置旧结果合并。
- open/leading 使用 D-128 修正后基线。

### D2. T3 open/leading 扰动

复用 `scripts/d109_t3_disclosure.py` 的配置：

- open_down_1、open_down_2、open_down_3：(0.80,0.60)、(0.60,0.40)、(0.40,0.20)，同时作用于 shame.open 与 shame.normalizing；
- leading_up_1、leading_up_2、leading_up_3：(0.75,0.15)、(0.85,0.30)、(0.95,0.50)，作用于 shame.leading。

只跑被扰动臂的受影响 67 例，另一臂使用 D-128 修正后基线；与其余 331 例同配置旧结果合并。

### 交付

- `outputs/d130_secondary_unification/disclosure_sensitivity/{config}/per_case_s*.jsonl`
- `outputs/d130_secondary_unification/disclosure_sensitivity/summary.json`

### 硬判据

- 每个配置合并后 N=398，配置参数与上述脚本常量一致。
- open−leading、open−closed、closed−leading 均逐例配对计算。
- 结果不支持旧方向或旧 U 形描述时，必须如实报告，不得为保留旧叙述删配置。

---

## 七、任务 E：G3 broad 映射修正与三个 seed 合并重跑

### E1. 修正 broad 映射

新建 `data/p2self_d48_broad_rulefix.json` 与 `data/broad_rulefix_mapping_audit.json`：

- gambling：9 判据槽位，DSM-5 ≥4/9，补时间窗和排除检查；
- gaming：ICD-11 三项核心特征 3/3，核对持续时间与功能损害，不套 DSM-5 IGD；
- bulimia：DSM-5 A–D，补每周至少一次、持续 3 个月及排除检查；
- substance-use：保持四项代表性 proxy，不宣称覆盖完整 11 判据。

每类至少抽查 10 例，全部 case_id/gold 不变。broad 当前各类约 422 例，以实际文件为准，不得硬编码样本数。

### E2. 保持三个 seed 的原抽样

- seeds：42、123、2024；每 seed 1,000 例。
- 使用 `scripts/d49_main_conduction.py::load_g3` 的同一 `random.Random(seed).sample` 索引算法，不得重新设计抽样或更换病例。
- 先修正 broad，再按原索引取病例；记录每个 seed 的 case_id 清单和内容哈希。
- 对样本中的 gambling/bulimia 重跑 open/leading；gaming 若仅标签变化可复用旧对话。
- seed 42 额外重跑受影响病例的 closed，用于主表 closed 列；seed 123/2024 closed 非论文必需，可不跑。
- 未受影响病例复用同 seed、同臂、同设置旧逐例结果；无法确认版本则该 seed/臂全量重跑。

### 交付

- `outputs/d130_secondary_unification/g3/{seed42,seed123,seed2024}/{open,leading,closed}/per_case_s*.jsonl`
- `outputs/d130_secondary_unification/g3/sample_manifest.json`
- `outputs/d130_secondary_unification/g3/summary.json`

### 硬判据

- 每个 seed 每臂 N=1,000，无重复、无缺失；seed 42 closed 也为 N=1,000。
- 样本 case_id 清单与旧 seed 抽样完全一致；只有病例映射/必要事实按规则修正。
- 分别报告三个 seed 的 open/leading accuracy、Δ/b:c/p 和 seed 42 closed，不得只报告 pooled 三 seed 均值。

---

## 八、建议实现与运行顺序

1. 先完成任务 E1 的 broad 映射审计，并确认 G1 rulefix 文件可用。
2. 新建 `scripts/d130_secondary_unification.py` 及必要的 `run_d130_*.sh`，优先复用既有脚本函数，不修改旧输出目录。
3. 先做每任务 2–3 例 smoke，检查 majority、逐例字段、forced wording 和合并逻辑，再分片全跑。
4. 任务 A → B → C → D → E；各任务可独立并行，但汇总前必须完成逐例验收。
5. 最后运行统一 `--analyze`，生成 `outputs/d130_secondary_unification/final_summary.json`，逐项列出旧值、新值、样本量、复用例数、新跑例数和变化原因。

建议分片输出支持断点续跑；不得用 `.response` 缓存替代最终逐例 JSONL 验收。

---

## 九、结果文档与交付包

生成 `docs/d130_secondary_unification_results.md`，必须包含：

1. 各任务新跑/复用病例数及版本审计；
2. closed 与 Appendix F 新表；
3. 主表 (b) 全部替换单元格及 gpt-4o coverage；
4. 非盲与 Appendix N 新结果、修正后表示效应；
5. M4/T3 全配置结果；
6. G3 三 seed 新结果及 broad 映射抽检；
7. 与旧值差异及不支持旧结论的地方；
8. 明确是否已不存在仍需标记为 pre-correction 的保留实验。

打包 `data/d130_secondary_unification.tar.gz`，包含：

- 新增/复用映射审计与 sample manifest；
- 全部新跑逐例 JSONL、merged JSONL 和汇总 JSON；
- 新脚本与运行配置；
- 结果文档。

---

## 十、主控写回点（执行侧不要改论文）

主控验收后统一更新：

- 主表 G1 closed、G3、主表 (b)；图 3a 可恢复 closed；
- §5.1–5.5 的 closed、表示效应、G3 与 robustness 描述；
- Appendix A/C/D/E/F/J/N/O；
- `fig_replication.pdf` 及必要图源数据；
- 删除所有过渡性的 `pre-correction sensitivity analysis` / `original-mapping` 标注。

若某项未通过硬判据，对应论文位置保持 n/a 或旧映射明确标注，不得写成已完成统一。若新结果改变方向、显著性或机制解释，必须如实写回，禁止回退到旧映射。
