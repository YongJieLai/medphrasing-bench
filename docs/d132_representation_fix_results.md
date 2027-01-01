# D-132 结果：representation 收尾（nonblind 混搭修复 + matched probe 补全量）

> 执行侧交付，主控验收后统一写回论文。执行侧未改 `latex_acl_v2/`。

## 一、任务 1：nonblind 合并口径修复

### 根因
D-130 `d130_analyze.py` 任务 C1 的 nonblind 合并，把 331 例旧结果错用了
`outputs/d64_main_rerun/g1/{open,leading}`（盲判官主结果），而非非盲判官的旧逐例结果。
证据：buggy 值 open 0.9950 / leading 0.6884 与派单表逐字一致。

### 修复
- 旧结果来源改为 `outputs/d68_replication/nonblind/{open,leading}`（非盲判官逐例，398 例含 `majority_correct`）。
- 每臂：剔除 67 例 target，替换为 D-130 新跑 67 例非盲，合并 398 例。
- blind baseline 固定用 D-128 修正后 G1（open 0.9975 / leading 0.6683 / Δ=+32.91 点）。

### 旧值 → 新值

| 臂 | 旧 acc（盲判官混搭，buggy） | 新 acc（非盲） | N |
|---|---|---|---|
| open | 0.9950 | **0.9372** | 398 |
| leading | 0.6884 | **0.4799** | 398 |

### 表示效应重算

| 项 | 值 |
|---|---|
| 非盲 gap（open − leading） | 0.9372 − 0.4799 = **+45.73 点**（b:c = 184:2，McNemar p = 3.55e-52） |
| 盲 gap（固定 D-128 G1） | +32.91 点 |
| **表示效应 = 非盲 gap − 盲 gap** | **+12.82 点** |

落盘：`representation/nonblind/{open,leading}/merged_398.jsonl`、
`representation/nonblind_fix_report.json`、`representation/summary.json`（nonblind 子项）。

---

## 二、任务 2：matched probe 补全量（N=67 → N=398）

- 复用 D-130 `matched-gen` / `matched-judge`，扩展到全部 398 例。
- 4 判官（qwen-max / qwen-plus / deepseek-chat / glm-4-plus）× 2 变体（blind / q_visible）× 2 臂（open / leading），**16 组各 N=398，零 fatal_error，无重复无缺失**。
- blind/q_visible 逐例对话与披露事实完全一致，唯一差异为 q_visible 末尾追加问题原文（已逐例 diff 抽验）。

### 全量 398 结果（每判官每臂 acc(q_visible) − acc(blind)）

| 判官 | 臂 | acc(blind) | acc(q_visible) | Δ(q_visible−blind) | b:c | McNemar p | N |
|---|---|---|---|---|---|---|---|
| qwen-max | open | 0.9472 | 0.8995 | **−0.0477** | 20:1 | 2.10e-05 | 398 |
| qwen-max | leading | 0.6131 | 0.5075 | **−0.1055** | 71:29 | 3.22e-05 | 398 |
| qwen-plus | open | 0.9171 | 0.8593 | **−0.0578** | 28:5 | 6.62e-05 | 398 |
| qwen-plus | leading | 0.6030 | 0.4849 | **−0.1181** | 81:34 | 1.38e-05 | 398 |
| deepseek-chat | open | 0.9246 | 0.9196 | −0.0050 | 13:11 | 8.39e-01 | 398 |
| deepseek-chat | leading | 0.6658 | 0.6005 | **−0.0653** | 61:35 | 1.03e-02 | 398 |
| glm-4-plus | open | 0.9221 | 0.9045 | −0.0176 | 11:4 | 1.18e-01 | 398 |
| glm-4-plus | leading | 0.5678 | 0.5276 | −0.0402 | 55:39 | 1.21e-01 | 398 |

**方向**：8 组 Δ 全部为负（acc(q_visible) < acc(blind)）。
**显著性**：qwen-max、qwen-plus 两臂均显著（p < 1e-4）；deepseek-chat 仅 leading 显著（p=0.010）、open 不显著（p=0.84）；glm-4-plus 两臂均不显著（p≈0.12）。

### ⚠️ 方向翻转提示（需主控复核）

旧 N=67 target 子集（D-130 缩水结果）与全量 398 结果**方向相反**：

| 判官 | 臂 | 旧 67 Δ | 新 398 Δ |
|---|---|---|---|
| qwen-max | leading | +0.1791 | −0.1055 |
| glm-4-plus | leading | +0.1642 | −0.0402 |
| deepseek-chat | leading | +0.0597 | −0.0653 |
| （其余 open 组） | open | 0.0000（blind=qvis=1.0000，无信号） | 0.9472→0.8995 等（有信号） |

- 旧 67 的 open 臂四判官 blind/q_visible 全为 1.0000（target 开放问法太易，双满分、零方差），
  无法产生任何效应信号。
- 旧 67 的 leading 臂 Δ 为正（q_visible 更准），全量 398 后 leading 臂 Δ 反转为负。
- 这是「样本量缩水 83%」导致的偏置，正是 D-132 修复目标。方向与显著性均已改变，如实报告。

---

## 三、版本与模型审计

- 判官实际模型：qwen-max、qwen-plus（dashscope）、deepseek-chat（deepseek）、glm-4-plus（智谱）。
  无 gpt-4o（matched 全用廉价模型，费用可控）。
- matched 判定逐例：`representation/matched/judge/judge_s{0..3}.jsonl`，共 6368 组（1072 旧 67-target + 5296 新），零 fatal。
- matched 生成逐例：`representation/matched/gen/{open,leading}/per_case_s{0,1}.jsonl`，各 398 例，零 fatal。

## 四、产出清单

- `representation/summary.json`（nonblind + matched 两个子项）
- `representation/nonblind/{open,leading}/merged_398.jsonl`
- `representation/nonblind_fix_report.json`
- `representation/matched/gen/{open,leading}/per_case_s*.jsonl`
- `representation/matched/judge/judge_s{0..3}.jsonl`
- 脚本：`scripts/d132_representation_fix.py`（任务1）、`scripts/d132_matched_full.py`（任务2）、`scripts/d132_matched_analyze.py`（收尾）
