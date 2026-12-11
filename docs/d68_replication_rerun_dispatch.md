# D-68 —— 复现实验重算（多判官 / 多种子 / 非盲 / backbone 四组）

> 派单时间：2026-12-11
> 类型：实验（执行侧重跑 + 落盘）→ 论文侧回填（主控验收后）
> 优先级：P0（论文里 4 处「pending re-computation」placeholder 若不带新数字，等于给审稿人留了作废数据）
> 依赖：response_rng bug 已修（D-64）、leading 臂 force_wording=leading 已修（D-65）

---

## 0. 背景

response_rng 复用 bug 修复后，论文 §4.3/§4.6/§4.7 还有 4 组复现实验的旧值**已作废但仍挂在论文里当 placeholder**。这些数字必须用修复后 harness 重跑，否则「复现性」这一章是空的。

**作废的 pre-fix 值（不得复用，只作对照）**：
- 多判官：qwen-plus +10.05、deepseek-chat +10.55
- backbone 升级：+13.07 (55:3)
- 非盲判官：+28.14（open 0.9121 vs leading 0.6307）及其分解（−8.29 / −12.06 / spurious +15.83）
- 多种子：seeds 123/2024 尚无数字

**当前已对齐值（对照组）**：主效应 +35.93 (144:1, p=6.5×10⁻⁴²)、G3 广度池 +39.00 (398:8, seed 42)。

---

## 1. 任务一（执行侧，P0）：四组重跑 + 逐例落盘

### A. 非盲判官（§4.3）
- 398 例行为定义主池，用**非盲判官**（读含措辞对话），leading 臂用 `force_wording="leading"`（同 D-65 修复口径）。
- 重算：非盲 open vs leading 差距、open 臂格式损失、leading 措辞污染净增、spurious 效应合计。

### B. 多种子（§4.6）
- 广度池 1,000 例样本 × **seeds 123 / 2024**，open vs leading，修复后 harness。
- 重算：各 seed 的 Δ 与 b:c，与 seed 42 的 +39.00 对照，报跨种子一致性。

### C. 多判官（§4.7）
- 同一 398 例行为定义池的 evidence lists（修复后 harness 重新生成），用 **qwen-plus**、**deepseek-chat** 两判官重判。
- 重算：两判官的 open vs leading Δ 与 b:c（majority 二值口径）。

### D. backbone 升级（§4.7）
- clinician 由 qwen-flash 升级为 **qwen-plus**，重新生成 open/leading 两臂对话，判官固定 qwen-max。
- 重算：backbone 升级后的 open vs leading Δ 与 b:c。

**硬判据**：
- 四组全部报 **majority 二值口径**的 Δ 和 b:c，与 D-65 对齐。
- 每组**逐例落盘 jsonl**，供主控重算。
- 不得复用任何 pre-fix 结果；不得在旧数字上「微调」。

---

## 2. 任务二（论文侧，依赖主控验收）：placeholder 回填

任务一数字落盘后，**先停**，等主控逐例重算验收。验收通过后，主控另发回填指令（或本单续做），将 §4.3/§4.6/§4.7 的以下 placeholder 替换为新值：

| 位置 | 现 placeholder | 替换为 |
|---|---|---|
| §4.3 | `+28.14 … pre-fix non-blind values *pending re-computation*` | A 组新值 |
| §4.6 | `multi-seed re-runs (seeds 123/2024) are pending re-computation` | B 组新值 |
| §4.7 | `+10.05 qwen-plus, +10.55 deepseek-chat … superseded … placeholders` | C 组新值 |
| §4.7 | `+13.07 points, 55:3 … pending re-computation` | D 组新值 |

**红线**：任务二必须在主控验收任务一数字后执行，不得跳过验收擅自回填。

---

## 3. 明确不做

- 不做 D-66R（markdown 补丁）、D-67（G2 池核查）。
- 不重跑 G1/G2/G3 主数字（+35.93 / +1.33 / +39.00 已对齐，除非 D-67 另有结论）。

## 4. 交付

- `docs/d68_replication_rerun_results.md`（四组重跑结果汇总 + 各判据）
- `data/d68_replication_rerun.tar.gz`（四组逐例 jsonl，**必须**提交供主控重算）
