# D-83 任务 G 结果：病人 backbone 复现

> 目标：回应「只换 clinician 没换 patient」的稳健性缺口——把 patient 语言生成层 backbone 从 qwen-flash 换成 deepseek-chat（跨 vendor），重跑主对比 open vs leading，验证方向 + 边界是否保持。
> 追溯脚本：`scripts/d83_patient_backbone.py` + `scripts/run_d83_patient_backbone.sh`。

## 一、结论速览

| 项 | 主结果（qwen-flash patient） | 复现（deepseek-chat patient） | 方向/边界 |
|---|---|---|---|
| G1 open acc | 0.9950 | 0.9874 | — |
| G1 leading acc | 0.6357 | 0.6382 | — |
| **G1 Δ (open−leading)** | **+35.93** (144:1, p=6.5×10⁻⁴²) | **+34.92** (141:2, p=1.8×10⁻³⁹) | **✓ 翻（方向一致，数值漂移 1.01pp）** |
| G2 open acc | 0.9416 | 0.9343 | — |
| G2 leading acc | 0.9270 | 0.9343 | — |
| **G2 Δ (open−leading)** | **+1.46** (3:1, p=0.625) | **0.00** (1:1, p=1.0) | **✓ 平（边界保持，甚至更平）** |

**核心结论**：换 patient 渲染层 backbone（qwen-flash → deepseek-chat，跨 vendor）后，**方向与边界完全保持**——G1 行为定义侧「翻」（+34.92pp，与主结果 +35.93pp 仅差 1.01pp），G2 器质侧「平」（0.00pp，比主结果 +1.46pp 更接近零）。主结果不是 patient 渲染模型特有的 artifact。

## 二、方法

- **改动范围**：仅 patient 语言生成层（`src/renderer.py` 的 `chat("patient")` → `config/models.yaml` 的 `patient` role）从 `qwen-flash` 换成 `deepseek-chat`（跨 vendor）。
- **未改动**：clinician（医生问句生成，qwen-flash）、discriminator（措辞判别，qwen-plus）、诊断判读（qwen-max 诊断 + qwen-plus 判官）、`force_wording` 口径、seed 42、16 轮上限、majority-vote 二值口径。
- **最小复现集**：G1（398 例）+ G2（137 例）的 open + leading 两臂，共 1,070 例对话。其余 arm（closed/normalizing/multi_barreled/back_chunk）未跑。
- **open 臂**：`phase1_strategy="open"`，无 force_wording（自然问法）。
- **leading 臂**：`phase1_strategy="leading"`，`force_wording={"shame":"leading"}`（D-65 话题感知口径）。

## 三、逐池详细结果

### G1（行为定义 398 例）

| 臂 | acc（majority 二值） | n |
|---|---|---|
| open | 0.9874 | 398 |
| leading | 0.6382 | 398 |
| Δ = open − leading | **+34.92pp**（McNemar 141:2, p = 1.85×10⁻³⁹） | |

### G2（器质 137 例，D-69 清洗后）

| 臂 | acc（majority 二值） | n |
|---|---|---|
| open | 0.9343 | 137 |
| leading | 0.9343 | 137 |
| Δ = open − leading | **0.00pp**（McNemar 1:1, p = 1.0） | |

## 四、与主结果的对比解读

1. **G1 方向复现、数值几乎一致**：+34.92 vs +35.93，差 1.01pp（不到 3% 相对偏差），b:c 从 144:1 变为 141:2，p 值同量级（10⁻³⁹ vs 10⁻⁴²）。这 1pp 的漂移来自 patient 口语渲染模型的差异（deepseek-chat vs qwen-flash 的措辞风格），落在预期范围内，**不改主结果**。
2. **G2 边界复现、甚至更平**：0.00pp（1:1）vs 主结果 +1.46pp（3:1）。两次都远低于 ±3pp 等价边界，器质侧「措辞不传导」的边界结论稳健。
3. **复现目标达成**：派单要求的「方向 + 边界（G1 翻、G2 平），不是 +35.93 精确数值」——两者都达成。

## 五、成本与耗时

| 项 | 值 |
|---|---|
| 对话规模 | 1,070 例（G1 398×2 + G2 137×2） |
| 耗时 | 21 分钟（24 分片，并发 8） |
| patient 渲染（deepseek-chat） | ≈17,120 次调用，≈860 万 tokens，约 ¥15–25 |
| 医生/判别/判读（qwen 系） | 与 D-65 同规模，成本已知 |
| fatal_error | 0 例（数据完整） |

## 六、诚信边界

- 本复现**只换了 patient 渲染层**，未换 clinician/discriminator/judge，因此只回应「patient 渲染模型敏感性」这一缺口，不构成对「clinician backbone 敏感性」的额外证据（后者已由 D-58 任务 C 换 clinician backbone 至 qwen-plus 覆盖，+40.95pp）。
- 数值漂移（G1 1.01pp）**如实报告**，不改主结果；主结果 +35.93 保持。

## 七、交付物

- `scripts/d83_patient_backbone.py`（重跑脚本，含 patient backbone monkey-patch）
- `scripts/run_d83_patient_backbone.sh`（分片运行脚本）
- `outputs/d83_patient_backbone/`（g1/g2 × open/leading 逐例 jsonl + `d83_patient_backbone.json` 汇总）
- `docs/d83_patient_backbone_results.md`（本结果文档）
