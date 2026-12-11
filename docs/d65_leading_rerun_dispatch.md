# D-65 —— leading 臂 force_wording 重跑 + 论文数字残留修复

> 派单时间：2026-12-11
> 类型：实验（执行侧）+ 写作（论文侧）
> 优先级：P0（决定最终 headline，闭环 leading 臂 normalizing 污染）
> 依赖：D-64 主实验重跑已完成，`force_wording` 机制已在 `d64_m4_sensitivity.py:96` 验证（closed 臂）

---

## 0. 背景（D-64 验收结论）

D-64 主实验重跑数字全部对齐（主控逐例重算：G1 +16.08(64:0)、G2 +0.67(2:1)、G3 +17.60(185:9)，M4 敏感性单调下降通过）。但 D-64 任务三诊断出一个**未闭环的污染**：

**leading 臂约 52% 敏感事实被判 `normalizing`**（G1 905/1743=51.9%、G3 2318/4517=51.3%），走了 normalizing 行（shame hide=1 披露 0.80），而非 leading 行（hide=1 披露 0.05）。

根因与 closed 臂污染**同源**：`wording_type()`（`src/concealment_response.py:124-131`）里 `normalizing=="1"` 判断**优先于** `leadingness in ("strong","mild")`，leading 臂医生"预设行为已发生、只问量/频率"的措辞被 normalizing 维度命中。

**后果**：leading 臂披露率 0.7360 是**被 normalizing 行抬高的值**，真实 leading 披露率应更低 → headline +16.08 **仍低估**。这与 closed 臂污染完全对称——closed 臂已用 `force_wording="closed"` 修复（披露率 0.9458→0.7770），leading 臂必须用 `force_wording="leading"` 做**同款修复**，否则就是"修了 closed 不修 leading"的双标。

---

## 1. 任务一（执行侧，P0）：leading 臂 force_wording=leading 重跑

**目的**：消除 leading 臂 52% normalizing 污染，得到最终 headline。

**做法**：
- 复用 `d64_main_rerun.py` 的 G1/G2/G3 重跑逻辑，给 leading 臂加 `force_wording="leading"`（与 `d64_m4_sensitivity.py:96` 的 `force_wording="closed"` 完全对称）。
- open 臂**不重跑**，复用 D-64 重跑结果（open 披露率已 1.0000，无污染）。
- G2 器质对照的 leading 臂也 force_wording=leading 重跑（虽然 G2 器质侧本就平坦，但要保持口径一致）。

**硬判据**：
- 报 leading 臂敏感事实 wording 分布，确认 100% 走 leading 行（normalizing 归零）。
- 报 leading 累积披露率，确认**明显下降**（从 0.736 往下降，不再是 normalizing 抬高的值）。
- 报 open−leading Δ（majority 二值口径），预期**进一步放大**（>+16.08）。
- **headline 若变化，以新数字为准，回主控重算**，不得漂白。

**禁止**：不得在 +16.08 上"微调"——必须原样报告 force_wording=leading 后的新数字。

---

## 2. 任务二（论文侧，P0，依赖任务一）：论文数字残留修复 + headline 回填

D-64 改论文时**漏改 leading 披露率**，造成两处残留（主控已核实）：

| 位置 | 现状（错） | 应改为 |
|---|---|---|
| §4.1 校准表（L138） | `leading \| 0.3965 \| 0.7929 \| 22%` | 累积披露率 0.7929 → **任务一重跑后的新值** |
| §4.2 披露率梯度（L146） | `1.0000 (open) ≈ 0.9962 (normalizing) > 0.7770 (closed) > 0.7929 (leading)` | **自相矛盾**（0.7770 < 0.7929，但梯度写 closed > leading）——改为 `open > closed > leading` 且 leading 用重跑新值 |
| §5.3（L172） | `disclosure gap of only 0.26 (open 1.000 vs. leading 0.736)` | 0.736 → 重跑新值 |

**红线**：这三处 leading 披露率必须统一到**任务一重跑后的同一数值**，且梯度 `open > closed > leading` 必须数学成立。

**headline 回填**：任务一重跑后，摘要/§4.4/§5.3 的 headline +16.08 若变化，统一回填新值。

---

## 3. 明确不做（防范围蔓延）

- **不修 `wording_type()` 的 normalizing 优先级**（本次用 force_wording 绕过，与 closed 臂对称；wording_type 的优先级语义问题记为已知机制瑕疵，另行评估，不阻塞 headline）。
- **不重跑 normalizing 臂**（它不在 open/closed/leading 三臂主轴，本次不扩大范围）。
- **不动 closed 臂**（D-63R force_wording=closed 已正确，0.7770/0.9271 已定稿）。

---

## 4. 交付

- `docs/d65_leading_rerun_results.md`（任务一：G1/G2/G3 leading force_wording 重跑结果 + wording 分布 + 逐例落盘）
- `data/d65_leading_rerun.tar.gz`（含逐例 jsonl，**必须**提交，供主控重算）
- 论文 v15 统一落地（任务二：leading 披露率残留修复 + headline 回填 + 梯度自洽）
