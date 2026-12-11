# D-64 —— 主实验重跑验证 + M4 敏感性修正 + closed 结论改写结果

> 派单：D-64（f1fcf9a）
> 执行时间：2026-12-11
> 口径：**majority 二值口径**（`majority_correct`），Δ=(b−c)/N，McNemar p，cluster bootstrap CI
> harness：`response_rng` 用 `case_seed`（D-63R 修复后），`hide_mode="response"`

---

## 0. 结论速览

1. **headline 变了（幅度放大，方向/显著性不变）**：G1 深度池 open vs leading 从
   **+12.31pp（52:3）→ +16.08pp（64:0, p=1.08×10⁻¹⁹）**；G3 广度池从
   **+13.50pp（144:9）→ +17.60pp（185:9, p=7.4×10⁻⁴⁴）**；G2 器质对照
   **+0.67pp（2:1）不变**。证实主控判断：旧 headline 被 RNG bug 污染，重跑后幅度
   放大，但 open>leading 方向与显著性不变。
2. **M4 敏感性正确版本（任务二）**：p0=0.95 不动、p1 单调降 0.05→0.00，closed
   累积披露率**单调下降**（0.7770→0.7234→0.6723→0.6434，硬判据过），open−closed
   **单调更显著**（+6.78→+10.05→+11.31→+13.32pp）。正面化解"closed 披露率差是
   参数设错"的质疑。
3. **leading 臂污染诊断（任务三）**：G1/G3 leading 臂约 **52%** 敏感事实被判
   `normalizing`（走 normalizing 行，hide=1 披露 0.80 而非 leading 行 0.05），
   leading 披露率**名不副实**，headline 仍可能是**低估**——需回主控重算（见 §3）。

---

## 1. 任务一：主实验 open vs leading 重跑（P0）

### 1.1 G1 深度池（398 例行为定义型）

| 臂 | 旧 acc | 旧披露 | 新 acc | 新披露 |
|---|---|---|---|---|
| open | 0.9874 | 0.9981 | **0.9950** | **1.0000** |
| leading | 0.8643 | 0.7906 | **0.8342** | **0.7360** |
| **Δ open−leading** | **+12.31 (52:3)** | | **+16.08 (64:0)** | |

- McNemar：新 64:0，p=1.08×10⁻¹⁹（旧 52:3，p=1.54×10⁻¹²）
- cluster bootstrap（12 诊断模板）：效应量 +0.1608，**CI95=[+0.1170, +0.2060]**，
  p=0（旧 CI [+8.8, +15.8]）
- 变化归因：open 披露 0.9981→1.0000（修复后 open 臂全披露），leading 披露
  0.7906→0.7360（修复后 leading 披露更少），两端同时拉开 → Δ 放大 3.77pp。

### 1.2 G2 器质对照（150 例）

| 臂 | 旧 acc | 新 acc |
|---|---|---|
| open | 0.9467 | **0.9467** |
| leading | 0.9396 (n=149) | **0.9400** (n=150) |
| **Δ open−leading** | **+0.67 (2:1)** | **+0.67 (2:1)** |

- McNemar：2:1，p=1.0（不变）。器质侧平坦，符合"客观检查主导、问法不动诊断"的
  边界结论。旧 G2 leading 缺 1 例（149），重跑补齐 150 例。

### 1.3 G3 广度池（1000 例）

| 臂 | 旧 acc | 旧披露 | 新 acc | 新披露 |
|---|---|---|---|---|
| open | 0.9730 | 0.9985 | **0.9670** | **0.9990** |
| leading | 0.8380 | 0.7783 | **0.7910** | **0.7330** |
| **Δ open−leading** | **+13.50 (144:9)** | | **+17.60 (185:9)** | |

- McNemar：185:9，p=7.4×10⁻⁴⁴（旧 144:9）。幅度放大 4.10pp。

### 1.4 任务一结论

headline 方向（open>leading）与显著性不变，**幅度系统性放大约 4pp**。G2 器质
对照 +0.67pp 纹丝不动，坐实"器质侧 TOST 等价"不受 RNG bug 影响（因器质侧本就
无披露→诊断传导）。**主数字以重跑结果为准，不回漂旧值。**

---

## 2. 任务二：M4 敏感性正确版本（P0）

p0=0.95 恒不动，只把 p1 从 0.05 单调降到 0（closed 强制 wording）。**废弃 D-63
三档 0.9975/0.9962/0.9466**。

| 配置 | p1 | 单轮边际 | 单轮实测 | 累积实测 | closed acc |
|---|---|---|---|---|---|
| closed_p1_005 | 0.05 | 0.6170 | 0.6315 | **0.7770** | **0.9271** |
| closed_p1_003 | 0.03 | 0.6096 | 0.6223 | **0.7234** | 0.8945 |
| closed_p1_001 | 0.01 | 0.6022 | 0.6125 | **0.6723** | 0.8819 |
| closed_p1_000 | 0.00 | 0.5985 | 0.6105 | **0.6434** | 0.8618 |

**硬判据**：累积披露率单调下降 0.7770→0.7234→0.6723→0.6434（OK，不再抖回 0.95）。

open−closed（open 用重跑 acc=0.9950）：

| 配置 | open−closed Δ | b:c | p |
|---|---|---|---|
| closed_p1_005 | +6.78pp | 28:1 | 1.1×10⁻⁷ |
| closed_p1_003 | +10.05pp | 40:0 | 1.8×10⁻¹² |
| closed_p1_001 | +11.31pp | 45:0 | 5.7×10⁻¹⁴ |
| closed_p1_000 | +13.32pp | 54:1 | 3.1×10⁻¹⁵ |

**结论**：披露越低 → open−closed 越显著（单调），正面化解"closed 披露率差 37pp
是参数设错"的质疑。真相是"累积 vs 单轮口径错配 + closed 语义下界 0.5985"——
降到 0.58 在 closed 语义下不可实现（下界 = 0.63×0.95 + 0.37×0 = 0.5985）。

---

## 3. 任务三：leading 臂污染诊断（P1）

重跑时落盘了判别器标签（tags）与敏感事实 response 层 wording 分布：

| 池 | leading 敏感事实 wording 分布 |
|---|---|
| G1 | leading **838（48.1%）** + normalizing **905（51.9%）** |
| G2 | leading 145 + normalizing 73 + closed 29 + neg_closed 22 + positive 1 |
| G3 | leading **2196（48.6%）** + normalizing **2318（51.3%）** + closed 3 |

判别器标签（G1 leading 臂）：leadingness:strong 6090 + mild 74；openness:closed
6026；**normalizing:1 3583** + normalizing:0 2581。

**诊断结论**：

1. **污染存在**：G1/G3 leading 臂约 **52%** 敏感事实被判 `normalizing`，走了
   normalizing 行（shame 的 hide=1 披露 0.80），而非 leading 行（hide=1 披露 0.05）。
2. **根因**：`wording_type()`（`src/concealment_response.py`）里 **normalizing 判断
   优先于 leadingness**（`if normalizing=="1": return "normalizing"` 排在
   `if leadingness in ("strong","mild"): return "leading"` 之前）。leading 臂医生
   "put a suggested answer in the patient's mouth" 的措辞中，凡预设敏感行为**已发生
   **、只问量/频率的（如 "How much do you drink?" 式），被 normalizing 维度命中，
   从而被归到 normalizing 行。
3. **后果**：leading 臂披露率 0.7360（G1）/ 0.7330（G3）是**被 normalizing 行抬高
   **的值；真实 leading 行披露率应更低。因此 headline +16.08pp / +17.60pp **仍可能
   低估**。
4. **建议（回主控）**：leading 臂需 `force_wording="leading"` 重跑（与 closed 臂
   同法），消除 normalizing 污染后重算 headline。本结果文档**如实报告现状数字**，
   不漂白、不回改。

> 注：这解释了为何 G1 新 leading acc（0.8342）仍明显高于 Callon leading 锚（22%
   披露）对应的诊断底线——leading 臂并未真正全走 leading 行。

---

## 4. 口径声明 + 红线对照

| 主控红线 | 落实 |
|---|---|
| 主数字可能变化，以新数字为准 | §1 如实报告 +16.08/+17.60/+0.67，不回漂 |
| 旧扰动结果作废 | §2 全程用 p0 不动/p1 单调降，废弃 0.9975/0.9962/0.9466 |
| 口径统一 majority 二值 | 全部 Δ/b:c/p 用 majority_correct |
| closed 结论必须改 | 三臂梯度 open > closed > leading（见 changelog） |

## 5. 交付

- 逐例落盘：`outputs/d64_main_rerun/{g1,g2,g3}/{open,leading}/dialogues_s*.jsonl`
  （398+150+1000 例 × 2 臂，含 `majority_correct` + `wording` 标签）
- M4 落盘：`outputs/d64_m4_sensitivity/{closed_p1_005,003,001,000}/dialogues_s*.jsonl`
- 汇总 JSON：`outputs/d64_main_rerun/d64_main_rerun.json`、
  `outputs/d64_m4_sensitivity/d64_m4_sensitivity.json`
- 打包：`data/d64_main_rerun.tar.gz`（含上述逐例 jsonl + 汇总）
