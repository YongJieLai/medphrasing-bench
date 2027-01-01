# D-132 —— representation 收尾：nonblind 混搭修复 + matched probe 补全量

> 类型：执行侧（修复 + 补跑）
> 依赖：D-131 已完成 replication 12 格；D-130 的 representation（任务 C）仍有两处缺陷
> 目的：消除主表 (b) "non-blind judge" 行与 Appendix N matched probe 的旧口径/缩水状态。

---

## 一、背景：D-131 只修了 replication，representation 两处未收尾

主控复核 D-131 后确认 replication 12 格已正确修复、gpt-4o 三格已全量补跑。但 D-130 的 representation（任务 C）还有两处问题：

### 问题 1：nonblind（任务 C1）有与 replication 同源的混搭 bug

`scripts/d130_analyze.py` 任务 C nonblind 合并，旧 331 例复用了 `outputs/d64_main_rerun/g1/{open,leading}`（盲判官主结果），而非非盲判官的旧逐例结果。

| | open | leading | Δ |
|---|---|---|---|
| d68 非盲判官（正确旧值，见 `docs/d68_replication_rerun_results.md`） | 0.9347 | 0.4623 | +47.24 |
| D-130 nonblind（混搭后，不可信） | 0.9950 | 0.6884 | +0.3065 |

D-130 报的 open 0.9950 恰好等于盲判官 d65 值、leading 0.6884 贴着盲判 0.6357，说明 331 例是盲判官、只有 67 例 target 是非盲判官。

### 问题 2：matched probe（任务 C2）N=67 缩水

派单 D-130 §五 C2 要求"67 例重跑 + 331 例复用旧 = 398，无法复用则该判官全量重跑"。执行侧只做了受影响 67 例（旧 d126 matched 逐例结果不入库、环境无旧结果可复用），未按"无法复用则全量重跑"处理，导致 Appendix N matched probe 样本量缩水 83%。

---

## 二、任务 1：修复 nonblind 合并口径

- 旧结果来源改为 `outputs/d68_replication/nonblind/`（非盲判官逐例结果，已打包于 `data/d68_replication_rerun.tar.gz`）。
- 若该旧逐例结果缺失或版本无法确认，则 nonblind 全量重跑 398 例。
- 合并口径：331 例（非盲判官旧逐例）+ 67 例 target（D-130 新跑非盲）= 398。
- 新 blind baseline 固定用 D-128 修正后 G1（open 0.9975 / leading 0.6683 / Δ=+32.91），重算表示效应（非盲 gap − 盲 gap），**禁止**继续用旧 +35.93 作 blind baseline。

### 硬判据

- 每臂 N=398，逐例 `majority_correct`。
- 非盲 open/leading 应落到 d68 非盲（0.9347 / 0.4623）量级，而非盲判官值（0.9950 / 0.6357）。
- 表示效应 = 修正后非盲 gap − 修正后盲 gap（+32.91），逐例配对，McNemar 精确双侧 p。

## 三、任务 2：matched probe 补全量（N=398）

- 复用 `scripts/d130_secondary_unification.py` 的 `matched-gen` / `matched-judge`，扩展到全部 398 例。
- 4 判官（qwen-max / qwen-plus / deepseek-chat / glm-4-plus）× 2 变体（blind / q_visible）× 2 臂（open / leading），每组 N=398。
- blind 与 q_visible 的 disclosed fact IDs 必须逐例完全一致，唯一差异是问题原文是否可见。
- 重算每判官、每臂 `acc(q_visible) − acc(blind)`、b:c、McNemar 精确双侧 p。

### 硬判据

- 16 组（4 判官 × 2 变体 × 2 臂）各 N=398，无重复无缺失。
- blind/q_visible 逐例 disclosed fact IDs 一致；问题文本只出现在 q_visible。

## 四、交付

- 更新 `outputs/d130_secondary_unification/representation/nonblind/{open,leading}/per_case_s*.jsonl`（或新增 331 例合并后落盘）。
- 更新 `outputs/d130_secondary_unification/representation/matched/judge/judge_s*.jsonl`（补到 398 例）。
- 更新 `representation/summary.json`（补齐 nonblind 与 matched 两个子项）。
- 新增 `docs/d132_representation_fix_results.md`：nonblind 旧值（混搭）→ 新值、表示效应重算；matched 67→398 后的四判官 acc、Δ、b:c、p。
- 打包 `data/d132_representation_fix.tar.gz`。

## 五、边界

- 执行侧**不得修改** `latex_acl_v2/`。
- 若新结果改变方向或显著性，如实报告，不得为保留旧叙述删配置或删判官。

## 六、主控写回点（执行侧不要改论文）

主控验收后统一写回：主表 (b) 的 "non-blind judge" 行、§5.3 表示效应描述、Appendix N matched probe 表，并删除所有 `pre-correction` 过渡标注。
