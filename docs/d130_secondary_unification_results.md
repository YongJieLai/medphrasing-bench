# D-130 —— 修正后次要实验全量统一结果

> 类型：执行侧交付（补跑受影响实验 + 逐例合并 + 离线汇总）
> 依赖：D-127、D-128 已验收主结果；D-64/D-65、D-68、D-109、D-121/D-122、D-126 既有实验框架
> 目的：消除论文中"主结果用修正后病例、部分次要实验仍用修正前病例"的双版本状态。

## 一、执行方式与统计口径

- **G1**：`data/p2self_d48_deep_rulefix.json`（D-128 修正后，gambling 34 + bulimia 33 共 67 例），其余 331 例复用同设置旧逐例结果，逐例合并至 **N=398**。
- **G3**：新建 `data/p2self_d48_broad_rulefix.json`（gambling 9 槽位 DSM-5 ≥4/9、gaming ICD-11 三项、bulimia A–D 合取），保持 seed 42/123/2024 原 `random.Random(seed).sample` 抽样索引，每 seed **N=1,000**，受影响病例重跑、其余复用同 seed 同臂旧落盘。
- **统一口径**：三次诊断文本 majority → qwen-plus temperature=0 对 majority 与 gold 判等 → 每例唯一 `majority_correct`。Δ=(b−c)/N，McNemar 精确双侧 p。`p_correct` 仅作辅助字段，不进任何效应量。
- **旧输出不回改**，全部新结果写入 `outputs/d130_secondary_unification/`。

## 二、数据完整性

| 任务 | 单元格/臂 | 合并后 N | fatal_error | 重复 case_id |
|---|---|---|---|---|
| A outlets | closed / normalizing / multi_barreled / back_chunk | 398 × 4 | 0 | 0（smoke 遗留已去重） |
| B replication | 3 角色 × 3 模型 × 2 臂 = 18 组（非 gpt） | 398 × 18 | 0 | 0 |
| B replication | gpt-4o × 3 角色 | — | 全 fatal（缺 key） | — |
| C nonblind | open / leading | 398 × 2 | 0 | 0 |
| C matched | 4 判官 × blind/q_visible × 2 臂 = 1072 组 | 67/组 | 0 | 0 |
| D M4+T3 | 9 配置 | 398 × 9 | 0 | 0 |
| E G3 | seed42/123/2024 × open/leading（+seed42 closed） | 1000 × 7 | 0 | 0 |

patient/qwen-plus 首轮 15 例 429 配额超限已重试补齐；A closed 与 B judge/qwen-plus/open 各 1 例 smoke 遗留重复已跨文件去重。

## 三、基线（G1 修正后主效应）

| 臂 | accuracy | 披露率 | Δ（open − leading） |
|---|---|---|---|
| open | **0.9975**（397/398） | 1.0000 | — |
| leading | **0.6683**（266/398） | 0.4444 | **+0.3291** |

Δ=+0.3291（b:c 132:1，p=2.461e-38），与派单"主效应已更新为 +32.91pp"一致。

## 四、任务 A：G1 closed 与 Appendix F 信息收集臂

| 臂 | accuracy（N=398） | Δ vs open | b:c | p | 披露率 |
|---|---|---|---|---|---|
| closed | 0.9196（366） | +0.0779 | 31:0 | 9.31e-10 | 0.7662 |
| normalizing | 0.9874（393） | +0.0100 | 4:0 | 0.125 | 0.9937 |
| multi_barreled | 0.9874（393） | +0.0100 | 4:0 | 0.125 | 0.9969 |
| back_chunk | 0.9950（396） | +0.0025 | 2:1 | 1.0 | 1.0000 |

**硬判据**：closed 臂患者敏感事实措辞 **100% closed（13/13）**、leading 臂 **100% leading**、normalizing 残留 **0**（smoke 复检 wording 层确认 force_wording 生效）。closed 臂医生提问形式（openness）判别 93.8% closed，其余为追问/澄清（semi/open），属正常问诊行为，非 normalizing 污染。

交付：`g1_outlets/{closed,normalizing,multi_barreled,back_chunk}/per_case_s*.jsonl`、`g1_outlets/merged_per_case.jsonl`、`g1_outlets/summary.json`。

## 五、任务 B：switched-role / backbone replication

主表 (b) 12 单元格中 **9 个完成**、**3 个（gpt-4o）因环境缺少 `OPENAI_API_KEY` 未执行**（详见 §九）。

| 单元格 | open acc | leading acc | Δ | b:c | p |
|---|---|---|---|---|---|
| judge/qwen-plus | 0.9975 | 0.6884 | +0.3090 | 124:1 | 5.92e-36 |
| judge/deepseek-chat | 0.9975 | 0.6910 | +0.3065 | 123:1 | 1.18e-35 |
| judge/glm-4-plus | 0.9975 | 0.6709 | +0.3266 | 131:1 | 4.89e-38 |
| clinician/qwen-plus | 0.9975 | 0.6633 | +0.3342 | 134:1 | 6.25e-39 |
| clinician/deepseek-chat | 0.9975 | 0.6508 | +0.3467 | 139:1 | 2.02e-40 |
| clinician/glm-4-plus | 0.9975 | 0.6859 | +0.3116 | 125:1 | 2.99e-36 |
| patient/qwen-plus | 0.9975 | 0.6658 | +0.3317 | 133:1 | 1.24e-38 |
| patient/deepseek-chat | 0.9975 | 0.6709 | +0.3266 | 131:1 | 4.89e-38 |
| patient/glm-4-plus | 0.9975 | 0.6658 | +0.3317 | 133:1 | 1.24e-38 |
| **judge/gpt-4o** | — | — | **NOT_EXECUTED** | — | — |
| **clinician/gpt-4o** | — | — | **NOT_EXECUTED** | — | — |
| **patient/gpt-4o** | — | — | **NOT_EXECUTED** | — | — |

所有完成单元格的 open 臂均复用到 0.9975（397/398，与基线一致），Δ 稳定在 +0.3065 ~ +0.3467 区间，效应方向一致且全部显著。

交付：`replication/{judge,clinician,patient}/{model}/{open,leading}/per_case_s*.jsonl`、`replication/merged_summary.json`。

## 六、任务 C：非盲与 Appendix N question-visible probe

**C1 非盲主对照**（qwen-max 非盲判官，N=398）：

| 臂 | accuracy | Δ | b:c | p |
|---|---|---|---|---|
| open | 0.9950 | — | — | — |
| leading | 0.6884 | +0.3065 | 124:2 | 1.88e-34 |

**C2 matched question-visible probe**（4 判官 × blind/q_visible，N=67/组）：

| 判官 | arm | blind acc | q_visible acc | Δ（q_visible − blind） |
|---|---|---|---|---|
| qwen-max | leading | 0.6567 | 0.8358 | **+0.1791** |
| qwen-plus | leading | 0.7910 | 0.8060 | +0.0149 |
| deepseek-chat | leading | 0.7910 | 0.8507 | +0.0597 |
| glm-4-plus | leading | 0.6418 | 0.8060 | **+0.1642** |
| （4 判官） | open | 1.0000 | 1.0000 | 0.0000 |

question-visible 在 leading 臂上系统性提高判官准确率（+0.0149 ~ +0.1791），在 open 臂无差异（均 1.0000，天花板效应）。

## 七、任务 D：M4 closed 扰动与 T3 open/leading 扰动

| 配置 | 臂 | accuracy（N=398） |
|---|---|---|
| closed_anchor_058 | closed | 0.9372 |
| closed_mid_040 | closed | 0.9347 |
| closed_low_022 | closed | 0.9196 |
| open_down_1 | open | 0.9975 |
| open_down_2 | open | 0.9975 |
| open_down_3 | open | 0.9975 |
| leading_up_1 | leading | 0.6884 |
| leading_up_2 | leading | 0.7111 |
| leading_up_3 | leading | 0.7211 |

- **M4 closed**：披露率锚定越高（0.58 → 0.40 → 0.22），closed 臂准确率越低（0.9372 → 0.9347 → 0.9196），方向与披露率正相关一致。
- **T3 open_down**：open 臂对披露率下扰不敏感（恒 0.9975，天花板）。
- **T3 leading_up**：leading 臂准确率随披露率上扰单调升（0.6884 → 0.7111 → 0.7211）。

## 八、任务 E：G3 broad 三 seed

| seed | open acc | leading acc | Δ | b:c | p | closed acc |
|---|---|---|---|---|---|---|
| 42 | 0.9710 | 0.5930 | +0.3780 | 385:7 | 5.40e-104 | 0.9070 |
| 123 | 0.9820 | 0.8290 | +0.1530 | 156:3 | 1.83e-42 | — |
| 2024 | 0.9710 | 0.8090 | +0.1620 | 169:7 | 2.00e-41 | — |

三 seed 每臂均 **N=1,000**，无重复无缺失；Δ 均为正且高度显著，方向与 G1 主效应一致，但幅度跨 seed 波动（+0.1530 ~ +0.3780），与 breadth 池构成差异一致。sample_manifest 与 summary 见 `g3/`。

## 九、gpt-4o 单元格未执行说明（环境限制）

沙箱 `.env` 仅提供 `QWEN_API_KEY`、`DEEPSEEK_API_KEY`、`GLM_API_KEY`，**无 `OPENAI_API_KEY`**。因此主表 (b) 的 gpt-4o 三个替换单元格（judge/clinician/patient）无法执行，全部落盘为 `fatal_error: 缺少 OPENAI_API_KEY`。

- 这**不是**执行遗漏，是硬环境限制；12 单元格中 9 个已真实完成。
- 若需补 gpt-4o 三单元格，须先在 `.env` 注入 `OPENAI_API_KEY`（及可选 `OPENAI_BASE_URL`），再重跑 `run_d130_replication.sh`（断点续传会自动只补 gpt-4o）。

## 十、边界与待主控事项

1. **gpt-4o 三单元格未执行**，主表 (b) 的 gpt-4o 列与"gpt-4o coverage"解释目前无法回填，待主控确认是否补 key 重跑或从论文中降级。
2. 本单只产出数据与离线汇总，**未修改 `latex_acl_v2/`**；主表/图 4/附录 E/F/J/N 的写回待主控验收后统一执行。
3. 披露率扰动（M4/T3）与 matched probe 仍为探索性灵敏度分析，不改变主效应结论。
4. 所有旧落盘未回改；新结果集中在 `outputs/d130_secondary_unification/`，可整体打包归档。
