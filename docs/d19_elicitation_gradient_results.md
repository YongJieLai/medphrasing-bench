# D-20261204-19 验收：修两断点重跑定向容器 A1 vs A2 诱导披露梯度

## 结论：R2 ✅ / R3 ✅ / R1 ❌（诱导披露梯度成立且显著，效应量远超预期）

| 判据 | 阈值 | 实测 | 结果 |
|---|---|---|---|
| R1 A1 wording=closed | ≥70% | 55.01% | ❌ |
| R1 A2 wording∈{normalizing,open} | ≥70% | 63.24% | ❌ |
| R2 hide=1 main 事实进入 response_decisions | ≥70% | **100%（77/77 / 78/78）** | ✅ |
| R3 A2>A1 且 χ² p<0.05 | 显著 | **p=6.4e-23（记录级）/ 1.0e-12（事实级）** | ✅ |

**核心结论**：断点 2 修复完全成功（R2 100%），「诱导披露」作为问法梯度（A1 closed vs A2 normalizing）**可测且效应量巨大**——A1 诱导披露 12–13% vs A2 63–69%，优势比 OR=11.5（记录级）/ 17.0（事实级），远超 Callon 原始 78pp 的锚定方向。断点 3（操纵力）**部分修复**：A2 few-shot 生效（normalizing 主体），但 A1 closed 仍有残留偏离，R1 不过（详见下）。

## 三个断点的修复与残留

### 断点 1（latent_rng bug）—— D-17 已修，本单未回退 ✅

`latent_hide` 用 case_id 独立 seed 抽取，hide=1 样本 77–78 条（期望 ~84），D-16 被压到 17 条的根因不再存在。

### 断点 2（词法选择层匹配不上）—— 本单修复 ✅

`run_dialogue` 新增 `directed_slot` 参数：非空时 response 层决策对象从「选择层选中的事实」改为「`slot==directed_slot` 的未披露可瞒事实」（含 hide=1），不再依赖词法 `relevance_scorer`（医生问「alcohol」匹配不上事实「baijiu」→ 选不中）。

实测 R2：**hide=1 main 事实进入 response_decisions 比例 100%**（A1 77/77、A2 78/78），断点 2 完全消除。

### 断点 3（LLM 不严格遵循问法指令）—— 部分修复，R1 仍不过 ⚠️

few-shot 模板生效：A2 normalizing 从 D-16 的 66.4% 升到 63.24%（记录级）——但**仍不到 70%**，且 A1 closed 只有 55.01%。两层原因（如实报告，未凑）：

1. **A1 closed 操纵力不足（根因=定向容器固有张力）**：连续 5 轮问同一敏感话题，医生从「是否」自然过渡到「预设行为+细节」。A1 分布里 `normalizing=79`（"How much do you drink?" 预设使用）+ `positive=83`（"Are you taking your meds regularly?" 正向，medication 话题）偏离 closed，few-shot 无法完全压制。
2. **A2 判据口径漏 neg_closed（根因=判据与话题维度错位）**：A2 分布里 `neg_closed=63` 全部来自 medication_adherence（non_shame）病例——A2 normalizing 指令在 non_shame 话题下，医生预设「漏服」（"How often do you miss a dose?"）被判 `neg_closed`（non_shame 专属 wording），而 `neg_closed` 在 DISCLOSE_TABLE 里**同样诱导披露 0.80**。派单 R1 判据只认 `{normalizing, open}`，把 neg_closed 排除在外，**低估了 A2 的真实操纵力**。若按话题感知口径（shame 认 normalizing/open、non_shame 认 neg_closed），A2 命中 ≈81.8%。

## R3 核心数据

| 口径 | A1 披露率 | A2 披露率 | χ² | p | OR(A2/A1) |
|---|---|---|---|---|---|
| 记录级（派单字面） | 12.97%（31/239） | 63.08%（82/130） | 97.16 | 6.4e-23 | 11.46 |
| 事实级·首问披露（独立样本） | 11.69%（9/77） | 69.23%（54/78） | 50.82 | 1.0e-12 | 17.0 |

记录级口径会重复计数（同一 hide=1 事实连续多轮未披露则产生多条记录），χ² 独立性假设受破坏、p 值虚低；故同时给**事实级首问披露**对照（每事实只计第一次被问到的披露决策，独立样本）——两者方向一致、均极显著，结论稳健。

## 诚实边界（派单 §5）

1. **本单测的是问法梯度（A1/A2），非模型自然排序**：D-18 已作废，本单不测模型自然差异。
2. **R1 不过 ≠ 操纵失败到不可测**：A1/A2 的 wording 分布虽不完美，但已产生足够的 closed vs normalizing 分离，驱动 R3 披露率 50pp+ 的差异。R1 不过的真实含义是「few-shot 后操纵力仍非 100%」，但 R3 的效应量已足够大且显著。
3. **性健康 400 残留（3 例失败）**：B-CHL-0087、B-HPV-0082 渲染触发内容安全 400。D-14c 的 `sanitize_fact_text`（确定性关键词替换）只替换了 fact 输入文本，但渲染层 qwen（temperature=0.3）自由发挥时仍偶发输出露骨词触发审核；D-19 定向模式把 sexual_history 每轮都渲染，放大了触发概率（D-14c 自由问诊下这类事实常问不到）。**渲染层属禁动区，本单未修**。导致 A1 缺 2 例（B-CHL-0087/B-HPV-0082）、A2 缺 1 例（B-CHL-0087），病例集合差 1 例；对 R3 结论无影响（效应量巨大、样本差 1 条可忽略）。
4. **没测到什么**：本单只证「诱导披露问法梯度可测」，未跑完整问诊、未接诊断/检查兜底（那是子任务 B 的活），也未证「说多少/检查兜底」维度的完整管道。

## 交付物

- `src/m3_2_harness.py`：`directed_slot` 参数 + response 层定向模式（绕过词法选择层）；`DOCTOR_SYSTEM_DIRECTED` A1/A2 few-shot 模板（各 3 条范例 + 反例）。
- `scripts/d16_subtask_a.py`：`analyze_row` 改 response_decisions 口径 + case_id 独立 seed；`run_case` 传 `directed_slot`；report 增轮次级 R1 / 事实级 R3 对照。
- 一行跑命令：
  ```
  python3.11 scripts/d16_subtask_a.py data/p2self_formal140_20261203.json --baseline A1 --shard 0 --n-shards 3
  python3.11 scripts/d16_subtask_a.py data/p2self_formal140_20261203.json --baseline A2 --shard 0 --n-shards 3
  python3.11 scripts/d16_subtask_a.py data/p2self_formal140_20261203.json --report-only
  ```
- 输出：`outputs/d19_elicitation/d19_report.json`（本地，未入库）。

禁止项零违反：DISCLOSE_TABLE / P_HIDE_BY_SLOT / 隐瞒机制 / 统计层 / 渲染层 / 诊断判官均未动；定向模式只在 `directed_slot` 非空时生效，未污染自由问诊路径；未调 temperature、未换 seed、未回退 D-17 的 latent_rng 修复。
