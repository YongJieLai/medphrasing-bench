# D-131 —— replication 合并口径修复 + gpt-4o 三单元格补跑

> 类型：执行侧（修复 + 补跑）
> 依赖：D-130 已交付 replication 9 个非 gpt 单元格（主控复核发现合并口径 bug）；D-68/D-115/D-117/D-83/D-119 等旧 switched-role 逐例结果
> 目的：修复 D-130 任务 B 的合并口径错误，并补跑缺失的 gpt-4o 三个替换单元格。

---

## 一、背景：D-130 replication 合并口径 bug（主控复核发现，必须修复）

D-130 的 `scripts/d130_analyze.py` 任务 B 合并逻辑，对 judge / clinician / patient 三种替换、以及 qwen-plus / deepseek-chat / glm-4-plus 三种模型，**统一**用主设置结果作为"旧结果"：

```
old_dir = "outputs/d64_main_rerun/g1/open"      # 主设置：qwen-max 判官 + qwen-flash clinician/patient
old_dir = "outputs/d65_leading_rerun/g1/leading"
```

由此导致的错误：

- 每个 switched-role 单元格的 331 例（未受影响病例）**实际上没有切换角色**，仍复用主设置（qwen-max 判官 + qwen-flash clinician/patient）的结果。
- 只有 67 例 target（gambling 34 + bulimia 33）真正切换了角色。
- 后果：9 个 Δ 值（+30.65 ~ +34.67）是"331 例主设置 + 67 例切换"的混合，**不是纯 switched-role 结果，不可信**。佐证：9 个单元格的 leading acc 全部挤在 0.6508~0.6910、贴着主 leading 0.6683，而旧 backbone 复现（qwen-plus clinician 0.5829）会明显偏离主值，说明 331 例主设置把 67 例切换的差异稀释掉了。

**正确口径**（按 D-130 派单 §四"复用同设置旧逐例结果"）：

| 替换类型 | 正确旧结果来源 |
|---|---|
| judge 替换（qwen-plus / deepseek-chat / glm-4-plus） | 对应判官在旧映射 398 例上的逐例判等结果（`outputs/d68_replication/multijudge/`、D-115/D-116 判官实验） |
| clinician 替换 | 对应 clinician 在旧映射 398 例上的结果（`outputs/d68_replication/backbone/`、`outputs/d117_clinician_glm/`、D-118） |
| patient 替换 | 对应 patient backbone 的旧结果（`outputs/d83_patient_backbone/`、`outputs/d119_patient_glm/`、D-120） |

各旧结果均已打包：`data/d68_replication_rerun.tar.gz`、`data/d117_clinician_glm.tar.gz`、`data/d119_patient_glm.tar.gz` 等；逐例路径见 `docs/d68_replication_rerun_results.md`、`docs/d115_d116_dispatch_judges.md`、`docs/d117_d119_glm_results.md`、`docs/d83_patient_backbone_results.md`、`docs/d118_d120_gpt_results.md`。

---

## 二、任务 1：修复 replication 9 个非 gpt 单元格合并口径

对 judge / clinician / patient × qwen-plus / deepseek-chat / glm-4-plus 共 **9 个单元格**，用**对应 switched-role 旧逐例结果**替换 d64/d65 主结果作为 `old_dir`，重新合并（剔除 67 例 target → 替换为新跑 67 例）。

- 若对应旧逐例结果存在且版本可确认（相同 case_id、相同设置、相同输入版本），复用其 331 例 + 新跑 67 例，保持 N=398。
- 若对应旧逐例结果缺失或无法确认版本，该单元格**全量重跑 398 例**，并在结果文档注明。
- **禁止**再用 d64/d65 主结果充当 switched-role 旧结果。
- open 臂证据完整、对判官不敏感，但**leading 臂必须严格按切换后的角色/判官复用或重跑**，不得混搭主设置。

## 三、任务 2：补跑 gpt-4o 三个替换单元格

judge / clinician / patient × gpt-4o × open / leading，共 3 单元格。

- **环境**：需要 `OPENAI_API_KEY`；如本机走 ClashX，另设 `OPENAI_PROXY_URL=http://127.0.0.1:7890`。脚本 `scripts/d116_gpt_judge.py::_openai_client` 已支持 `OPENAI_BASE_URL` / `OPENAI_PROXY_URL`，且已用 `httpx2.Client(proxy=..., trust_env=False)` 显式挂代理（不依赖 `HTTPS_PROXY`）。
- **模型名**：脚本当前硬编码 `"gpt-4o"`。执行前先确认 `gpt-4o` 是否仍可通过 API 访问；若已下线，改用当前 OpenAI 可用模型（旗舰 `gpt-6.3-astra` 或 `chat-latest`），并在每条 per_case 记录里显式写入实际 `model` 字段。主控将据此更新论文主表 (b) 列名，执行侧**不得**擅自改论文。
- **无旧结果**：gpt-4o 三个单元格**全量重跑 398 例**，不得复用任何非 gpt-4o 逐例结果。
- **coverage 解释**：同步重算 gpt-4o clinician 的轮数、敏感槽覆盖、披露率与覆盖率解释（对应 D-130 派单 §四第 5 条、论文 Appendix D 的 +80.90 outlier 分析），不能只更新效应量。

## 四、硬判据

1. 12 单元格（9 修复 + 3 补跑）全部 N=398，逐例 `majority_correct`。
2. 每单元格的 331 例复用自**对应 switched-role**旧结果（或全量重跑），不得用 d64/d65 主结果混搭。
3. gpt-4o 三单元格全量重跑，无 `fatal_error`（除真实模型不可用需注明外）。
4. Δ=(b−c)/N、McNemar 精确双侧 p，逐例配对重算；`p_correct` 不进效应量。
5. 执行侧**不得修改** `latex_acl_v2/`。
6. 结果文档逐单元格列出：新跑例数 / 复用例数 / 全量重跑标记 / 版本审计 / 实际模型名。

## 五、交付

- 更新 `outputs/d130_secondary_unification/replication/{judge,clinician,patient}/{model}/{open,leading}/per_case_s*.jsonl`（gpt-4o 三格新增，非 gpt 九格按正确口径重合并）。
- 更新 `outputs/d130_secondary_unification/replication/merged_summary.json` 与 `coverage_summary.json`。
- 新增 `docs/d131_replication_fix_results.md`，逐项列出旧值（D-130 混搭值）→ 新值（修复后）、样本量、复用例数、新跑例数、变化原因。
- 打包 `data/d131_replication_fix.tar.gz`（新跑逐例 + 合并汇总 + 脚本 + 结果文档）。

## 六、主控写回点（执行侧不要改论文）

主控验收后统一写回主表 (b) 的 12 个 Δ 值、Appendix D 的 gpt-4o clinician coverage 分析，并删除所有 `pre-correction sensitivity analysis` 过渡标注。
