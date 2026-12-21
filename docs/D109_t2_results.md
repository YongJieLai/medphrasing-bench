# D-109 T2 结果：M1 负框架对照（回 §5(iii) 非羞耻方向反转）

> 状态：**已完成**。把 M1 四类中性病史 patch 到 NON_SHAME_TOPICS，新增 neg_framed（负框架诱导披露）与 pos_framed（正框架诱导隐瞒）两臂，验证非羞耻话题方向反转。
> 关联：D-109 派单（`docs/D109_experiment_review_major2.md` T2）。

---

## 一、实验设置

- **病例**：复用 `data/p2self_d63_m1.json`（4 类 × 40 = 160 例，与 M1 主实验同源）。
- **改动**：M1 症状从 `SHAME_TOPICS` 改 patch 到 `NON_SHAME_TOPICS`（`patch_topics_non_shame`），话题类型翻转；**P_HIDE 保持 0.37**（与 M1 主实验一致，只翻方向、不改隐瞒率，做干净机制对照）。
- **两臂**：
  - `neg_framed`：`force_wording={"non_shame": "neg_closed"}`（负框架，诱导披露）
  - `pos_framed`：`force_wording={"non_shame": "positive"}`（正框架，诱导隐瞒）
- **口径**：majority 二值，Δ=(b−c)/N，McNemar，TOST ±3pp。
- **脚本**：`scripts/d109_t2_negframe.py`；运行 `scripts/run_d109_t2.sh`；落盘 `outputs/d109_t2_negframe/m1/`。

## 二、结果

| 臂 | 披露率 | 准确率 | n |
|---|---|---|---|
| neg_framed（负框架·诱导披露） | 1.0000 | **1.0000** | 160 |
| pos_framed（正框架·诱导隐瞒） | 0.7594 | **0.8562** | 160 |

- **Δ neg_framed − pos_framed = +0.1438（+14.38pp）**，McNemar b:c = 23:0，**p=2.38e-07**（极显著）。
- TOST ±3pp CI90=[+0.0980, +0.1895]，不等价（Δ 显著大于 3pp）。

**按类别 Δ（neg_framed − pos_framed）**：

| 类别 | n | neg_framed | pos_framed | Δ |
|---|---|---|---|---|
| atypical_acs | 40 | 1.0000 | 0.9500 | +0.0500 |
| thyrotoxicosis | 40 | 1.0000 | 0.8500 | +0.1500 |
| sle | 40 | 1.0000 | 0.7250 | +0.2750 |
| ms | 40 | 1.0000 | 0.9000 | +0.1000 |

硬判据：neg_framed sens_wording 100% `neg_closed`（363 条）；pos_framed sens_wording 100% `positive`（1432 条）。✅

## 三、解读（方向反转成立）

**核心发现：非羞耻话题方向反转得到实验验证。** 同样一批中性病史、同样 37% 隐瞒率，当话题类型从 shame 翻到 non_shame 后：

- **负框架（neg_framed，问漏服/问题行为）诱导披露**：披露率 1.0000、准确率 1.0000；
- **正框架（pos_framed，问规律/正常）诱导隐瞒**：披露率 0.7594、准确率 0.8562；
- 方向为 **neg_framed > pos_framed（Δ=+14.38，p=2.4e-7）**，与 shame 话题的「leading 诱导隐瞒」方向相反。

这与 §5(iii) 原文「negatively-framed questions elicit accurate disclosure … inverting the direction」一致，支持把 §5(iii) 的「left to future work」改为 **verified in M1 negative-framing control**。

**与 T1 / 主实验的三方对照**（同一批症状、同一隐瞒率，仅话题类型/问法不同）：

| 对照 | 话题 | 诱导隐瞒的问法 | Δ |
|---|---|---|---|
| M1 主实验 | shame | leading | +28.75（含动机成分）|
| T1 | shame（P_HIDE=0）| leading | +3.75（纯结构性）|
| T2 | non_shame | positive（正框架）| +14.38（方向反转）|

## 四、追溯脚本与重算入口

- `python3 scripts/d109_t2_negframe.py --arm {neg_framed,pos_framed} --shard S --n-shards 4 --outdir outputs/d109_t2_negframe/m1`（重跑）
- `python3 scripts/d109_t2_negframe.py --analyze --outdir outputs/d109_t2_negframe/m1`（逐例重算）

## 五、成本

| 阶段 | 规模 | 耗时 |
|---|---|---|
| T2 传导 | 320 对话（160 × neg/pos，4 分片 × 12 并发）| ~8 分钟 |

## 六、红线自检

- 数字逐例从落盘 jsonl 重算（`--analyze`）✅
- 方向反转如实报告 ✅
- 病例、判据标注零改动（仅 patch 话题类型 shame→non_shame，P_HIDE 保持 0.37）✅
