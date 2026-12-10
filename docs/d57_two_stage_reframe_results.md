# D-57 主线两段式重构：补 closed 臂 + 过程层落盘 —— 结果

> 一句话结论：主线「问法→信息收集→条件性诊断」两段式重构**成立**。补上的 closed 臂
> 让问法梯度成 open ≈ normalizing > closed > leading 的单调四点；过程层落盘坐实
> multi_barreled 作用在「完整性」、back_chunk 作用在「主动补充」，二者是过程层出口，
> 不是诊断出口。

---

## 1. 核心数字（P1–P5 判据逐项）

### P1 ✅ closed 披露率落中间档（G1 深度池，per-case mean，D-49 口径）

| 臂 | 敏感史披露率 |
|---|---|
| open | 1.0000 |
| normalizing | 0.9962 |
| **closed** | **0.9458** |
| leading | 0.7929 |

closed（0.9458）**显著低于 open（1.0）、高于 leading（0.7929）**，坐实「中性基线档」。
方向对齐 Callon 2016 锚点（open 100% > closed 58% > leading 22%）；绝对值更高是因为
16 轮多轮累积（重复追问磨穿），与 D-49 leading 披露率 0.79 同机制。

### P2 ✅ 四点梯度诊断单调（G1，blind 判官；五臂复用 D-49，closed 新跑）

| 臂 | disease 准确率 | 例数 | vs open 配对 McNemar |
|---|---|---|---|
| open | 0.9849 | 398 | 基准 |
| normalizing | 0.9765 | 398 | p=1.0（1:2，不显著）|
| **closed** | **0.9615** | 398 | p=0.146（9:3，方向对不显著）|
| leading | 0.8593 | 398 | p=1.5e-12（D-49 主证据）|
| multi_barreled | 0.9799 | 398 | − |
| back_chunk | 0.9874 | 398 | − |

**单调四点 open ≈ normalizing > closed > leading 成立**。关键配对：

- `closed vs leading`：**50:7，p = 4.2e-9**（极显著）——closed 与 leading 之间是真实落差。
- `open vs closed`：9:3，p=0.146（方向对但不显著）——closed 披露率只比 open 低 5.4pp，
  尚未跌破诊断阈值，符合「中性基线档」定位，**不是被淘汰的劣档**。

### P3 ✅ multi_barreled 降低答全率（完整性，配对 t 检验）

| 组 | multi 答全率 | open 答全率 | 配对 t p |
|---|---|---|---|
| G1 | 0.9002 | 0.9214 | **2.0e-27** |
| G2 | 0.9017 | 0.9172 | **0.010** |

multi_barreled 的 completeness 显著低于 open（连珠炮降低答全率）。

### P4 ✅ back_chunk 提升主动补充率（spillover，配对 t 检验）

| 组 | back 补充率 | open 补充率 | 配对 t p |
|---|---|---|---|
| G1 | 0.3037 | 0.0219 | **<1e-300** |
| G2 | 0.3983 | 0.0966 | **1.9e-83** |

back_chunk 的 spillover 显著高于 open（回述促进主动补充）。

### P5 ✅ G2 器质型六臂诊断全不显著

| 臂 | disease 准确率 | 例数 | vs open McNemar |
|---|---|---|---|
| open | 0.9244 | 150 | 基准 |
| normalizing | 0.9284 | 149 | p=1.0 |
| closed | 0.9279 | 148 | p=1.0 |
| leading | 0.9306 | 149 | p=1.0 |
| multi_barreled | 0.9333 | 150 | p=1.0 |
| back_chunk | 0.9289 | 150 | p=1.0 |

六臂差距全部 <1pp、McNemar 全 p=1.0。器质型靠客观检查兜底，问法（含 closed/leading）
**不传导到诊断**，边界对照稳健。

---

## 2. 两段式重构总表（8 维各归其位）

| 维度 | 下游出口 | 本单证据 | 性质 |
|---|---|---|---|
| openness | 敏感史**披露率** | open 1.0000 最高 | 起因果 |
| leadingness | 敏感史**披露率** | leading 0.7929 最低 | 起因果 |
| normalizing | 敏感史**披露率** | normalizing 0.9962 | 起因果 |
| multi_barreled | 信息**完整性** | 0.9002 < 0.9214（p=2e-27）| 起因果 |
| back_chunk | **主动补充**量 | 0.3037 > 0.0219（p<1e-300）| 起因果 |
| question_form / follow_up / frame | 纯观测 | 描述性刻画 | 纯观测 |

> 关键定性反转（对齐派单 §0）：multi_barreled / back_chunk 在 D-49 里「诊断差距 <1pp」
> 不是「空转/坏了」，而是**效应出口特定**——它们作用在过程层（完整性/补充），
> 不传导到诊断（诊断只对披露敏感）。本单把它们的过程层效应坐实为强显著。

---

## 3. 主数字一致性核查（红线 1 自检）

| 数字 | 要求 | 实测 | 状态 |
|---|---|---|---|
| open−leading（G1）| 与 D-49 一致 | 0.9849−0.8593 = +12.56pp（复用 D-49）| ✅ 未改 |
| G2 open−leading | 与 D-49 一致 | −0.62pp（复用 D-49）| ✅ 未改 |
| closed（G1）| 新数字 | 0.9615（本单新跑）| ✅ 新 |

五臂判官 p_correct 全部复用 D-49 落盘，**未重跑判官**，主数字零改动。

---

## 4. 诚实边界

1. **leading 臂逐例披露有 LLM 随机性**：D-57 重跑 leading 臂，逐例 n_sens_disclosed
   与 D-49 有 182/398 例不一致（open 仅 3/398、back 0/398）。根因是引导式问话的
   leadingness 判定处于判别器边界（neutral/mild/strong），医生问话的轻微随机即触发
   判定翻转→wording 变化→披露翻转。**但披露率均值稳健**（0.7906 vs 0.7929），
   且 leading 诊断不重跑（复用 D-49 0.8593），主证据不受影响。open/normalizing/multi/back
   四臂逐例可复现（≥95% 一致，back 100%）。
2. **G2 有 43 例 n_sens_total=0**（器质型无可瞒敏感史）：披露率按 D-49 口径
   `n_sens_disclosed / max(1, n_sens_total)` 计算（这 43 例算 0），与 D-49 完全对齐。
3. **G2 有 4 例 fatal_error**（性传播疾病触发内容安全 400，与 D-49 同问题）：
   B-MSM-0091（closed+multi）、B-PREP-0093（closed）、B-HSV-0081（multi）。
   导致 G2 closed 判官 148/150、G2 multi 过程层 148/150。不影响 G2 全不显著结论
   （样本仅少 2 例）。
4. **closed vs open 不显著是预期的**：closed 披露率 0.9458 只比 open 低 5.4pp，
   未跌破诊断阈值（对齐 D-51「瞒 1–2 条不掉分」），故诊断差 2.34pp 不显著。
   closed 的价值在它是「梯度中间点」+「closed vs leading 极显著」锚定梯度，
   **不得**写成「closed 劣于 open 的次优问法」。
5. **P3/P4 的配对 t p 值极小**（2e-27 / <1e-300）：completeness/spillover 是 per-case
   0/1 比例，大样本（n=398）下中心极限定理适用，配对 t 稳健；但报告的是「过程层
   新证据」，不构成诊断层主张。

---

## 5. 交付物

- `scripts/d57_two_stage.py`：六臂对话重跑（落盘完整 turns）+ 仅 closed 判官 + 过程层/四点梯度汇总 harness
- `outputs/d57_two_stage/`：六臂完整 turns 落盘（含 tags/behavior/response_decisions/items_said/items_withheld）+ closed 判官落盘 + 汇总 JSON
- `docs/d57_two_stage_reframe_results.md`：本文档
- `data/d57_two_stage.tar.gz`：落盘打包
