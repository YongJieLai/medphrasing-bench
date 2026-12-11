# D-65 —— leading 臂 force_wording=leading 重跑结果

> 派单：D-65（b351524）
> 执行时间：2026-12-11
> 口径：**majority 二值口径**（`majority_correct`），Δ=(b−c)/N，McNemar p，cluster bootstrap CI
> harness：`response_rng` 用 `case_seed`（D-63R 修复后），`hide_mode="response"`，
> leading 臂 `force_wording={"shame": "leading"}`（仅羞耻型强制 leading，non_shame
> 走自然 wording，避免误落 closed 兜底）。

---

## 0. 结论速览

1. **normalizing 污染已消除（硬判据过）**：G1/G2/G3 leading 臂敏感事实
   `sens_wording` 分布 **100% 走 leading 行，normalizing 归零**（G1 1850 条全
   leading；G3 4613 条全 leading）。
2. **leading 披露率大幅下降**：G1 累积披露率 **0.7360 → 0.4426**、G3 **0.7330 →
   0.4156**，坐实旧值是被 normalizing 行（hide=1 披露 0.80）抬高的污染值。
3. **headline 进一步放大（且幅度远超预期）**：G1 open−leading **+16.08pp（64:0）→
   +35.93pp（144:1, p=6.5×10⁻⁴²）**；G3 广度池 **+17.60pp（185:9）→ +39.00pp
   （398:8, p=2.1×10⁻¹⁰⁶）**。headline 翻倍以上，证实主控"仍低估"判断，且低估
   幅度比预想更大。
4. **⚠ 需回主控裁定**：G2 器质对照 leading 臂经 force_wording 修正后，Δ 从
   **+0.67pp（2:1）→ +1.33pp（3:1, p=0.625）**，TOST ±3pp 由通过变为**边际不通过**
   （CI90 上界 [−0.86, +3.53]pp，3.53 > 3.0，超 0.53pp）。旧 +0.67 实为污染值，
   新 +1.33 才是正确口径下的器质对照数；但等价结论需软化为"小而非显著、TOST ±3pp
   边际"或重新议等价界（详见 §3）。

---

## 1. 任务一：leading 臂 force_wording 重跑（P0）

### 1.1 G1 深度池（398 例行为定义型）

| 臂 | D-64 acc | D-65 acc | D-64 披露 | D-65 披露 |
|---|---|---|---|---|
| open | 0.9950 | **0.9950**（复用，不重跑） | 1.0000 | 1.0000 |
| leading | 0.8342 | **0.6357** | 0.7360 | **0.4426** |
| **Δ open−leading** | +16.08 (64:0) | **+35.93 (144:1)** | — | — |

- McNemar：144:1，**p=6.5×10⁻⁴²**（旧 64:0，p=1.08×10⁻¹⁹）
- cluster bootstrap（12 诊断模板）：效应量 +0.3593，**CI95=[+0.2779, +0.4397]**，
  即 **[+27.8, +44.0]pp**（旧 [+11.7, +20.6]），p=0
- leading 累积披露率：0.7360 → **0.4426**（旧值被 normalizing 行抬高 0.29pp 级）
- `sens_wording`：**{leading: 1850}**（100% leading，normalizing 归零）

### 1.2 G2 器质对照（150 例）

| 臂 | D-64 acc | D-65 acc | D-64 披露 | D-65 披露 |
|---|---|---|---|---|
| open | 0.9467 | **0.9467**（复用） | 0.6814 | 0.6814 |
| leading | 0.9400 | **0.9333** | 0.3876 | **0.3096** |
| **Δ open−leading** | +0.67 (2:1) | **+1.33 (3:1)** | — | — |

- McNemar：3:1，**p=0.625**（旧 2:1，p=1.0）——仍**不显著**
- TOST ±3pp：CI90 由 [−1.24, +2.57]pp → **[−0.86, +3.53]pp**，上界 3.53pp **边际
  超出** 3pp（见 §3 详细说明）
- `sens_wording`：{leading: 256, neg_closed: 24, closed: 18, positive: 5}——shame 全
  leading，non_shame（neg_closed/positive）保留自然 wording，normalizing 归零

### 1.3 G3 广度池（1000 例）

| 臂 | D-64 acc | D-65 acc | D-64 披露 | D-65 披露 |
|---|---|---|---|---|
| open | 0.9670 | **0.9670**（复用） | 0.9990 | 0.9990 |
| leading | 0.7910 | **0.5770** | 0.7330 | **0.4156** |
| **Δ open−leading** | +17.60 (185:9) | **+39.00 (398:8)** | — | — |

- McNemar：398:8，**p=2.1×10⁻¹⁰⁶**（旧 185:9，p=7.4×10⁻⁴⁴）
- `sens_wording`：**{leading: 4613}**（100% leading，normalizing 归零）

### 1.4 G1 亚组 / 梯度内对比（force_wording 修正后）

| 对比 | D-64 | D-65 |
|---|---|---|
| open−closed | +6.78pp (28:1, p=1.1×10⁻⁷) | **不变**（open/closed 未重跑） |
| closed−leading | +9.29pp (56:19, p=2.2×10⁻⁵) | **+29.15pp (119:3, p=1.1×10⁻³¹)** |
| substance (297) | +14.8pp | **+30.98pp (93:1, p=9.6×10⁻²⁷)** |
| eating (33) | +24.2pp | **+54.55pp (18:0, p=7.6×10⁻⁶)** |
| behavioral (68) | +17.6pp | **+48.53pp (33:0, p=2.3×10⁻¹⁰)** |

三臂有序梯度（G1，majority 二值）：**open 0.9950 > closed 0.9271 > leading
0.6357**——梯度成立且更陡（leading 从 0.8342 降到 0.6357）。

---

## 2. 硬判据对照（D-65 派单 §1）

| 硬判据 | 结果 | 判定 |
|---|---|---|
| 敏感事实 wording 100% leading、normalizing 归零 | G1 {leading:1850}、G3 {leading:4613}，normalizing=0 | ✅ 过 |
| leading 累积披露率明显下降 | G1 0.7360→0.4426、G3 0.7330→0.4156 | ✅ 过 |
| open−leading Δ 进一步放大（>+16.08） | G1 +35.93、G3 +39.00 | ✅ 过（超预期放大） |
| headline 若变以新数字为准、不漂白 | 全量如实报告 +35.93/+39.00 | ✅ 过 |

---

## 3. ⚠ G2 TOST 边际变化（需回主控裁定）

D-64 的 G2 +0.67pp（2:1）是**污染口径**下的器质对照数：G2 leading 臂同样含
normalizing 污染（73/270 敏感事实被判 normalizing，走了 hide=1 披露 0.80 的高披露
行），虚高了 leading 披露 → 压低了 open−leading 差。force_wording=leading 修正后：

- G2 leading 披露率 0.3876 → 0.3096（污染消除，羞耻型事实真正走 leading 行 0.60/0.05）
- G2 leading acc 0.9400 → 0.9333（更少的披露 = 略低的诊断准确率，符合"器质侧也
  存在少量可瞒羞耻史、leading 压低其披露"的机制）
- **G2 Δ +0.67pp → +1.33pp（3:1, p=0.625，仍不显著）**
- **TOST ±3pp：CI90 [−1.24, +2.57] → [−0.86, +3.53]，上界 3.53pp 边际超出 3pp**
  （超 0.53pp）→ ±3pp 等价**由通过变为边际不通过**

**定性判断**：+1.33pp 的均值仍是"小"，p=0.625 仍"不显著"，器质侧"问法几乎不动
诊断"的实质结论不变；但"TOST ±3pp 严格等价"的表述需要处理。可选路径（回主控定）：
(a) 等价界从 ±3pp 放宽到 ±4pp（此时 CI90 上界 3.53 < 4，通过）；(b) 表述软化为
"小而非显著（+1.33pp, p=0.625），CI90 [−0.86, +3.53] 与 ±3pp 等价界边缘相交"；
(c) 维持 ±3pp 但明确"边缘"状态。**本次论文 v15 按 (b) 如实软化为"边缘等价/小而
非显著"，等价界放宽与否交由主控最终裁定。**

> 根因解释：G2 的 +1.33pp 不是新缺陷，而是**修正后的正确口径**——旧 +0.67 把
> leading 臂的 normalizing 污染（高披露）误当成"器质侧天然平坦"。修正后 leading
> 披露真实下降，器质侧那部分本就存在但"对诊断无关紧要"的可瞒羞耻史被正确压低，
> 差自然略扩大，但仍小、仍不显著。是否要为此放宽等价界，属主控的边界口径裁定。

---

## 4. 红线对照（D-65 派单 §2 红线）

| 红线 | 落实 |
|---|---|
| 三处 leading 披露率统一到重跑新值 | 论文 0.7929/0.736 → 0.4426（见 changelog） |
| 梯度 open>closed>leading 数学成立 | 1.0000 > 0.7770 > 0.4426 ✅ 自洽 |
| headline 若变以新数字为准、不漂白 | +16.08→+35.93、+17.60→+39.00 全量回填 |
| 不修 wording_type、不重跑 normalizing、不动 closed | ✅ 均未动 |

---

## 5. 交付

- 逐例落盘：`outputs/d65_leading_rerun/{g1,g2,g3}/leading/dialogues_s*.jsonl`
  （398+150+1000 例，含 `majority_correct` + `wording` 标签 + `sens_disclosed_ids`）
- 汇总 JSON：`outputs/d65_leading_rerun/d65_leading_rerun.json`、
  `outputs/d65_leading_rerun/d65_analysis.json`
- 打包：`data/d65_leading_rerun.tar.gz`（含逐例 jsonl + 汇总，**必须提交**供主控重算）
- 论文 v15 落地：`docs/d65_paper_v15_changelog.md` + latex + paper_en/zh v14 → 待
  D-65 数字定稿后统一改（见任务二）
