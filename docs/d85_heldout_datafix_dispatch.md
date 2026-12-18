# D-85 派单：held-out 数据补交 + 判等口径修复重判

## 背景

主控已复核 D-84 held-out 结果。**病例合成层通过**（10 疾病 300 例、关键事实 0 例落可瞒话题、300/300 sens_slot 为空、判据独立性落地），**"翻 0/2 被证伪"的逻辑论证成立**（分离「可隐瞒性」与「客观性」，反证核心论点）。

但发现**两个硬伤**，本单补齐：

1. **对话结果数据未落盘**：仓库只有病例合成 `data/p2self_d84_heldout.json`，没有 open/leading 两臂的对话结果 jsonl/tar.gz。主控无法逐例重算 Δ 数字，违反派单红线第 4 条。
2. **判等粒度缺陷**：gold 用笼统疾病名，与病例事实的具体性不匹配，导致判等假阴性污染「平」类测量——Anemia open acc=0.0000（30 例全「错」，实为 iron deficiency anemia 被判 ≠ Anemia）、Pancreatic neoplasm Δ=+0.10（adenocarcinoma vs cancer 随机波动）。

---

## 任务一（执行侧）：补交对话结果数据

1. 把 `outputs/d84_heldout/{open,leading}/dialogues_s*.jsonl`（600 例对话全部）打包为 `data/d84_heldout.tar.gz` 提交。
2. 打包范围：open + leading 两臂全部 `dialogues_s*.jsonl`（含 `majority`、`majority_correct`、`diagnosis`、`case_id` 等字段），分片文件（`s0`–`s7`）全部带上。
3. 若 `outputs/d84_heldout/d84_heldout.json`（汇总）存在，一并打包。
4. 提交后主控将用 `scripts/d84_heldout_conduction.py --summarize` 从落盘 jsonl **逐例重算** Δ 数字，与报告对照。

## 任务二（执行侧）：修复判等口径，重判 Anemia + Pancreatic neoplasm

### 根因

- `call_judge_disease(client, majority, gold)` 的 gold 取 `case["gold"]["diagnosis"]`，为笼统名（`"Anemia"`、`"Pancreatic neoplasm"`）。
- 但病例事实指向具体亚型，qwen-max 正确输出 `"iron deficiency anemia"` / `"pancreatic adenocarcinoma"`，qwen-plus 判等把「正确亚型」判为「≠ 笼统 gold」，产生假阴性。

### 修复方案（二选一，执行侧评估后选更干净的一种）

**方案 A（推荐）：gold 具体化。**
- 在病例 `gold` 里为每个疾病补一个 `gold_specific` 字段（如 Anemia → `iron deficiency anemia`；Pancreatic neoplasm → `pancreatic adenocarcinoma`），重判时用 `gold_specific` 作判等 gold。
- 只改判等的 gold 输入，**不改病例 facts、不改判据标注、不改对话生成**。

**方案 B：判等规则放宽为「词根/范畴共享判对」。**
- 输出与 gold 共享诊断词根（`anemia`、`pancreatic`）即判对。

### 重判范围（最小）

- 只重判 **Anemia（30 例）** 与 **Pancreatic neoplasm（30 例）** 两个受污染疾病，open + leading 两臂 = 120 例判等。
- **对话不用重跑**：qwen-max 的诊断输出已存于对话结果的 `majority` 字段，只需用修复后的 gold 重新 `call_judge_disease` 判等，重算 open/leading acc 与 Δ。
- 若执行侧本地对话结果已丢失，需重跑这 2 疾病的对话（优先复用，避免重跑）。

### 预期与如实

- 修复后预期：Anemia 应变为 open≈1.0 / leading≈1.0 / Δ=0（干净的「平」）；Pancreatic neoplasm 应 Δ 归零（或接近 0）。
- **如实报告**修复后数字；若修复后仍有非零 Δ，如实分析（不得掩盖、不得改判据标注）。

## 红线

1. **判据标注已冻结，不得修改**（8 平 2 翻不动）。
2. **病例 facts、病例合成数据不改**（只改判等 gold 口径，或按方案 A 加 `gold_specific` 字段，不得动 facts/is_key/slot）。
3. **翻/平分开报命中**，禁止合并成总命中率。
4. **对话结果必须落盘**（任务一），主控据此逐例重算。
5. 重判结果不得声称「翻」类命中（Panic/Cluster 的 0/2 结论不受本单影响，保持原样）。
6. 数字可逐例重算，附追溯脚本。

## 验收标准

- 任务一：`data/d84_heldout.tar.gz` 含 600 例对话全部 jsonl，主控 `--summarize` 重算的 Δ 与报告一致。
- 任务二：Anemia 与 Pancreatic neoplasm 用修复口径重判后的 open/leading acc、Δ 如实；Anemia 不再出现 open acc=0 的假阴性；判等修复方案说明清楚。
- 判据标注、病例 facts 零改动；翻/平分开报命中。

## 交付

- `data/d84_heldout.tar.gz`（对话结果）
- `docs/d85_judge_fix_results.md`（判等修复方案说明 + Anemia/Pancreatic 重判前后对比 + 更新后的 10 疾病 Δ 表）
- 更新 `docs/d84_heldout_results.md`（用修复后数字替换 §二表格中 Anemia/Pancreatic 两行，并注明修复口径）
