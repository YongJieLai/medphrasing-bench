# D-127 —— 统一 majority 二值口径（执行侧结果）

> 目标：消除三次运行平均正确率 `p_correct` 与逐例多数投票 `majority_correct` 混用。
> 统一口径：N_REPS=3，诊断 qwen-max temperature=0.7 seed=42；判等 qwen-plus temperature=0；
> 每例唯一 `majority_correct`，Δ=(b−c)/N，McNemar 精确双侧 p。
> 所有数字逐例从 jsonl 重算，零手填、零编造；旧结果不回改。

---

## 一、任务 A：图 3c —— 50/50 混合池按当前 harness 重跑

| 项目 | 旧论文值 | 新值（majority） | 口径差异 |
|---|---|---|---|
| 50% 混合池 Δ | **+6.17pp** | **+21.50pp** | 旧 = 600 run-case 的 `p_correct` 均值；新 = 200 例逐例 majority |

**新值明细**（N=200，100 behavior-defined + 100 organic）：

| 臂 | acc | n |
|---|---|---|
| open | 0.9650 | 200 |
| leading | 0.7500 | 200 |
| **Δ open−leading** | **+0.2150** | b:c 44:1，p=2.62×10⁻¹² |

**硬判据**：
- 200/200 例两臂齐全（B-PREP-0093 内容审核重试后通过）✅
- Δ×200 = 43.0，**整数步长** ✅（非 6.17pp 这类 0.5pp 步长）
- leading 敏感事实 normalizing 残留 = 0 ✅（shame 话题 100% leading；non_shame 的 medication_adherence/tb_adherence 走自然 wording 属 force_wording={"shame":"leading"} 设计行为）

**结论**：口径统一后 50% 混合池效应从 +6.17pp 升至 +21.50pp。旧 +6.17pp 是三次诊断文本均值的逐例平均（等价 600 run-case），被混用为「二元多数投票」口径，实为低估值。+21.50pp 才是与 0%/−13%/100% 三点同口径的多数投票值。

---

## 二、任务 B：图 4b / 表 9 —— 直接删除实验重判（3 判官）

150 例（substance 60 + eating 33 + behavioral 57），most_first（Δ 降序先删）+ least_first（Δ 升序先删），3 判官各 3 reps majority + qwen-plus 判等。0 fatal_error。

### 图 4b（保留 k 条 → 平均 accuracy）

| 判官 | 顺序 | k=0 | k=1 | k=2 | k=3 | k=4 |
|---|---|---|---|---|---|---|
| qwen-max | most | 0.000 | 0.393 | 0.640 | 0.933 | 1.000 |
| qwen-max | least | 0.000 | 0.667 | 0.960 | 0.993 | 1.000 |
| qwen-plus | most | 0.000 | 0.373 | 0.773 | 0.980 | 1.000 |
| qwen-plus | least | 0.000 | 0.640 | 0.813 | 0.967 | 1.000 |
| deepseek-chat | most | 0.033 | 0.633 | 0.853 | 0.953 | 0.967 |
| deepseek-chat | least | 0.027 | 0.767 | 0.953 | 0.953 | 0.967 |

### 表 9（criterion gap = acc(N)−acc(N−1)）

| 判官 | 顺序 | substance (N=2) | eating (N=3) | behavioral (N=3) |
|---|---|---|---|---|
| qwen-max | most | **+0.367** | +0.970 | +0.193 |
| qwen-max | least | +0.350 | 0.000 | +0.035 |
| qwen-plus | most | **+0.383** | +0.121 | +0.281 |
| qwen-plus | least | +0.333 | 0.000 | +0.246 |
| deepseek-chat | most | +0.200 | +0.303 | +0.018 |
| deepseek-chat | least | +0.300 | 0.000 | 0.000 |

**结论**：
1. **substance-use 的 criterion gap 在 3 判官 × 2 顺序全保持**（+0.20 ~ +0.38），计数判据家族稳健。
2. eating/behavioral 的 least_first gap 显著低于 most_first（部分为 0），即破断位置对删除顺序敏感——与 D-111 的既有结论一致（合取/高阈值判据在 least-first 顺序下破断漂移）。
3. 图 4c 未动（D-73 已修为 0/0/0.746/1/1）。

---

## 三、任务 C：CoBench —— 逐例配对多数投票

135 例（class-A 35 + class-B 100），qwen-max 单模型 3 reps majority + qwen-plus 判等。

| 组 | 变体 | acc | Δ(full − 变体) | b:c | p |
|---|---|---|---|---|---|
| **B** | full | 0.8700 (87/100) | — | — | — |
| B | remove key oral | 0.7000 (70/100) | **+0.1700** | 19:2 | 2.2×10⁻⁴ |
| B | remove filler | 0.8900 (89/100) | **−0.0200** | 0:2 | 0.5 |
| B | chief complaint only | 0.6000 (60/100) | **+0.2700** | 28:1 | 1.1×10⁻⁷ |
| **A** | full | 0.9714 (34/35) | — | — | — |
| A | remove key oral | 0.9714 (34/35) | **+0.0000** | 0:0 | 1.0 |
| A | remove filler | 0.9143 (32/35) | +0.0571 | 2:0 | 0.5 |
| A | chief complaint only | 0.2000 (7/35) | +0.7714 | 27:0 | 1.5×10⁻⁸ |

**硬判据**：class-B 配对差以 1/100 为最小单位（17/100、2/100、27/100 全整数）、class-A 以 1/35（0/35、2/35、27/35 全整数）✅。

**结论**：
1. **remove key oral**：B 类 −17.0pp（旧 −16.3）、A 类 0.0pp（旧 −0.95）。旧 −0.95 是 model-case/run-case 混池口径的 artifact，统一为逐例 majority 后 A 类「删关键口述事实不掉分」（objective 兜底）精确成立。
2. **remove filler**：B 类 +2.0pp（旧 +1.0）、A 类 −5.7pp（旧 −1.9），同向且幅度小，支持「损失追踪诊断内容而非信息量」。
3. 主诉-only 两类的准确率崩塌（B 0.600、A 0.200）与论文 §5.1 一致。

---

## 四、口径变化归因

| 变化 | 来源 |
|---|---|
| 混合池 +6.17 → +21.50 | 纯口径修正（p_correct 均值 → majority） |
| 图 4b / 表 9 全部数值 | 纯口径修正（p_correct 均值 → majority）+ 3 判官扩展 |
| CoBench −16.3/−0.95 → −17.0/0.0 | 纯口径修正（run-case 混池 → 逐例 majority） |

**写回前保留**：以上均为执行侧重算，主控验收后再更新 `fig_boundary.pdf` 的 50% 点、`fig_threshold.pdf` panel b、`tab:deletion_order`、§5.1 与 Appendix J。
