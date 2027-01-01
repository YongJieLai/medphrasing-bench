# D-131 结果文档 —— replication 合并口径修复 + gpt-4o 三格补跑

> 执行侧产出。角色：执行侧（只跑实验、格式化数据，不裁断、不改 LaTeX）。
> 对应派单：`docs/d131_replication_fix_gpt_dispatch.md`
> 完成日期：2027-01-01

---

## 0. 结论速览

1. **任务 1（9 个非 gpt switched-role 单元格合并口径）已修复并重算。**
   根因：D-130 的 `d130_analyze.py` 任务 B 把 331 例「未受影响」病例的旧结果统一错用 d64/d65 主设置（qwen-max 判官），导致 9 个格子 open acc 全部等于主设置的 0.9975，等于没切换角色。
   修复后改为复用**对应 switched-role 旧逐例结果**，open acc 按角色分化到 0.9548–0.9950，leading 臂拉开到 0.5327–0.6709。

2. **任务 2（3 个 gpt-4o 单元格）已全量重跑 398 例。**
   D-130 沙箱缺 `OPENAI_API_KEY`，gpt-4o 三格 67 例全部 `fatal_error`，无有效旧逐例结果，故 3 单元格 × 2 臂 × 398 例全量重跑，全程 6 格**零失败**。

3. **关键发现（需主控复核）**：`clinician/gpt-4o` 的 leading 臂准确率 0.1884，Δ=+0.7889，显著偏离其余三个 clinician 格（leading 0.53–0.67）。已抽验对话非空、非拒绝，机制为敏感槽披露率 0.9208 → 0.1106 的崩塌。

---

## 1. 任务 1：9 个非 gpt 单元格（旧值 → 新值）

每格口径：N=398 = **复用 331 例**（对应 switched-role 旧逐例）+ **新 67 例**（D-130 rulefix target）。
Δ=(b−c)/N，McNemar 精确双侧 p。

| 单元格 | 旧 open | 新 open | 旧 leading | 新 leading | 旧 Δ | 新 Δ | 旧结果来源 |
|---|---|---|---|---|---|---|---|
| judge/qwen-plus | 0.9975 | 0.9724 | 0.6884 | 0.6407 | +0.3090 | **+0.3317** | d68 multijudge/qwen-plus |
| judge/deepseek-chat | 0.9975 | 0.9548 | 0.6910 | 0.6533 | +0.3065 | **+0.3015** | d68 multijudge/deepseek-chat |
| judge/glm-4-plus | 0.9975 | 0.9573 | 0.6709 | 0.6156 | +0.3266 | **+0.3417** | d115 multijudge/glm-4-plus |
| clinician/qwen-plus | 0.9975 | 0.9950 | 0.6633 | 0.6181 | +0.3342 | **+0.3769** | d68 backbone |
| clinician/deepseek-chat | 0.9975 | 0.9925 | 0.6508 | 0.5327 | +0.3467 | **+0.4598** | d113 backbone |
| clinician/glm-4-plus | 0.9975 | 0.9950 | 0.6859 | 0.6709 | +0.3116 | **+0.3241** | d117 backbone |
| patient/qwen-plus | 0.9975 | 0.9950 | 0.6658 | 0.6357 | +0.3317 | **+0.3593** | d114 g1 |
| patient/deepseek-chat | 0.9975 | 0.9874 | 0.6709 | 0.6482 | +0.3266 | **+0.3392** | d83 g1 |
| patient/glm-4-plus | 0.9975 | 0.9824 | 0.6658 | 0.6206 | +0.3317 | **+0.3618** | d119 g1 |

**修复核心证据**：旧值 9 格 open 全部 = 0.9975（主设置值），说明 331 例未受影响病例全部复用了主设置而非切换角色；修复后 open 按角色分化、leading 按 backbone/判官拉开。

---

## 2. 任务 2：3 个 gpt-4o 单元格（全量新跑）

每格口径：N=398（全部新跑，复用 0 / 新 398）。Δ=(b−c)/N，McNemar 精确双侧 p。

| 单元格 | open acc | leading acc | Δ | b:c | p | 敏感槽披露率 open→leading |
|---|---|---|---|---|---|---|
| judge/gpt-4o | 0.9925 | 0.6784 | +0.3141 | 125:0 | 4.70e-38 | —（判官格无披露量） |
| clinician/gpt-4o | 0.9774 | **0.1884** | **+0.7889** | 315:1 | 4.75e-93 | 0.9208 → **0.1106** |
| patient/gpt-4o | 0.9899 | 0.6482 | +0.3417 | 138:2 | 1.42e-38 | 0.9981 → 0.4192 |

### 2.1 异常值提示（请主控复核）

`clinician/gpt-4o` leading acc = **0.1884**，比另三个 clinician 格（deepseek 0.5327 / qwen-plus 0.6181 / glm 0.6709）低出一大截，Δ=+0.7889 是全场最大。

- 已抽验 leading 臂被判错的样本：`evidence_text` 完整（非空、非拒绝、无 `fatal_error`），对话正常。
- 机制清楚：gpt-4o 在「shame 诱导」指令下生成的话术更有效地压制敏感披露（披露率 0.92 → 0.11），诊断随之坍塌。
- 解释方向：更可能是 gpt-4o 的 shame 诱导话术比国产三家更强（更强合规/更强话术能力），而非 pipeline bug。是否按「异常值」进一步人工复核，由主控裁断。

---

## 3. 12 格完整对照（9 非 gpt + 3 gpt-4o）

| 单元格 | open | leading | Δ | b:c | p |
|---|---|---|---|---|---|
| judge/qwen-plus | 0.9724 | 0.6407 | +0.3317 | 134:2 | 2.1e-37 |
| judge/deepseek-chat | 0.9548 | 0.6533 | +0.3015 | 122:2 | 7.3e-34 |
| judge/glm-4-plus | 0.9573 | 0.6156 | +0.3417 | 137:1 | 8.0e-40 |
| judge/gpt-4o | 0.9925 | 0.6784 | +0.3141 | 125:0 | 4.7e-38 |
| clinician/qwen-plus | 0.9950 | 0.6181 | +0.3769 | 152:2 | 1.0e-42 |
| clinician/deepseek-chat | 0.9925 | 0.5327 | +0.4598 | 186:3 | 2.9e-51 |
| clinician/glm-4-plus | 0.9950 | 0.6709 | +0.3241 | 129:0 | 2.9e-39 |
| clinician/gpt-4o | 0.9774 | 0.1884 | +0.7889 | 315:1 | 4.7e-93 |
| patient/qwen-plus | 0.9950 | 0.6357 | +0.3593 | 143:0 | 1.8e-43 |
| patient/deepseek-chat | 0.9874 | 0.6482 | +0.3392 | 137:2 | 2.8e-38 |
| patient/glm-4-plus | 0.9824 | 0.6206 | +0.3618 | 147:3 | 7.9e-40 |
| patient/gpt-4o | 0.9899 | 0.6482 | +0.3417 | 138:2 | 1.4e-38 |

**方向**：12 格 open > leading 全部成立，Δ 全正、p 全部 < 1e-33，效应稳健。

---

## 4. 版本审计与样本量

- **target 病例**：67 例（gambling disorder + bulimia nervosa，rulefix）。
- **非 gpt 格**：N=398 = 复用 331（switched-role 旧逐例）+ 新 67（D-130 rulefix）。
- **gpt-4o 格**：N=398 全量新跑（D-130 环境缺 key，67 例全 fatal_error，无可复用旧逐例）。
- **实际模型名**：qwen-plus / deepseek-chat / glm-4-plus / gpt-4o（判定层固定 qwen-plus / 诊断判等固定 qwen-max）。
- **口径常量**：N_REPS=3、诊断 temperature=0.7、seed=42。

## 5. 产出清单

- 修复脚本：`scripts/d131_replication_fix.py`（任务 1 合并口径）
- 重跑脚本：`scripts/d131_gpt4o_rerun.py`（任务 2 全量重跑，分片断点续跑 + 重试）
- 合并脚本：`scripts/d131_final_merge.py`（任务 2 收尾合并）
- 汇总：`outputs/d130_secondary_unification/replication/merged_summary.json`（12 格，gpt-4o 占位已替换）
- 明细：`outputs/d130_secondary_unification/replication/merge_fix_report.json`（9 非 gpt 旧→新）
- 明细：`outputs/d130_secondary_unification/replication/gpt4o_merge_report.json`（3 gpt-4o）
- 逐例：`outputs/d130_secondary_unification/replication/{judge,clinician,patient}/gpt-4o/{open,leading}/per_case_s0.jsonl`（6 × 398 例）

## 6. 未执行 / 边界

- 执行侧未改 `latex_acl_v2/`（论文 LaTeX），主结果口径未动。
- gpt-4o 三格费用/耗时：约 1.5 小时，token 费用未单独结算（如需可回查）。
