# D-31 E-1 核实 8,505 实际调用构成

> 执行侧 · 2026-12-08 · 离线核销（读 `scripts/m3_1e_s05.py` 模型配置 + 数 `outputs/20261203_m3_1e/results.jsonl` 实际条数）。

## 1. 一句话结论

**8,505 = 135 case × 7 variants × 3 clinician models × 3 reps，其中「3 clinician models」= `deepseek-chat` / `deepseek-reasoner` / `qwen-max`（`m3_1e_s05.py` 的 `DIAG_MODELS` 写死），三个模型全部真实跑了，不是 qwen-flash。** 论文 §4.1 第 136 行把「§4.3 反事实基准的 3 模型」与「§4.2/§4.4 过程层对话医生降级为 qwen-flash」两件不同环节的事写在同一段，造成审稿人 W3-4 看到的「3 models vs 单 qwen-flash」表面矛盾。

## 2. 调用构成核销表

| 环节 | 模型 | 角色 | 配置位置 | 实际调用 |
|---|---|---|---|---|
| §4.3 反事实基准（8,505） | `deepseek-chat` | 临床医生（诊断） | `m3_1e_s05.py:51-54` `DIAG_MODELS` | 135×7×3 = 2835 全成功 |
| §4.3 反事实基准（8,505） | `deepseek-reasoner` | 临床医生（诊断） | 同上 | 2835 中 **6 次空输出**，成功 2829 |
| §4.3 反事实基准（8,505） | `qwen-max` | 临床医生（诊断） | 同上 | 2835 全成功 |
| §4.2/§4.4 过程层对话 | `qwen-flash` | 临床医生（对话） | `d14_rerun.py:116-119`（deepseek-chat 402 降级） | 不在 8,505 内 |
| 疾病层判官 | `qwen-plus` | 判官 | `JUDGE_BY_LAYER["disease"]` | 不在 8,505 内 |
| 病因层判官 | `deepseek-chat` | 判官 | `JUDGE_BY_LAYER["etiology"]` | 不在 8,505 内 |

**计划调用 = 135 × 7 × 3 models × 3 reps = 8,505；实际成功 = 8,499**（仅 `deepseek-reasoner` 有 6 次空输出）。

## 3. 逐项核销

1. **135 case 构成**：`results.jsonl` 405 条 = 135 唯一 case × 3 model；`key_source` 分布 B=300（100×3）、A=105（35×3），与「class B 100 + class A 35」一致。
2. **3 models 从哪来**：`m3_1e_s05.py:51-54`：
   ```python
   DIAG_MODELS = [
       ("deepseek", "deepseek-chat"),
       ("deepseek", "deepseek-reasoner"),
       ("qwen", "qwen-max"),
   ]
   ```
   三个模型全部出现在 `results.jsonl` 的 `model` 字段，且各自 135 条 case 记录、21 次/记录全跑。
3. **头条是否只用 qwen-flash 单模型**：**否**。`m3_1e_s05.py` 全文无 `qwen-flash`；`qwen-flash` 只出现在渲染层（`m3_3_run.py:54` `RENDER_MODEL`）与 D-20 子任务 B 的医生降级（`d14_rerun.py:116-119` 注释「deepseek-chat 余额不足 402，医生降级 qwen-flash」）。
4. **deepseek-reasoner 6 次空输出**：`B-OUD-0004/V1@all/rep2`、`B-BPD2-0012/V2/rep2`、`B-BPD2-0011/V2/rep1`、`B-IPV-0018/V1@all/rep0`、`B-DM-0019/V1@all/rep2`、`B-TB-0023/V3/rep0`（空字符串，非 error 标记）。占 8,505 的 0.07%，不影响主结果。

## 4. 根源判定：W3-4 是「表述混淆」，不是数据造假

论文 §4.1 第 136 行原文（自相矛盾点用粗体标出）：

> …runs on 135 structured cases… at seven variants × **3 clinician models** × 3 sampling repetitions = 8,505 diagnostic calls. The process-level scoring… **The clinician model is qwen-flash (deepseek-chat was out of balance); diagnosis uses qwen-max; the disease judge is qwen-plus.**

- 「3 clinician models」→ 指 §4.3 反事实基准的 `deepseek-chat/reasoner/qwen-max`，正确。
- 「The clinician model is qwen-flash」→ 指 §4.2/§4.4 过程层对话医生（deepseek-chat 402 降级），与 8,505 无关。
- 「diagnosis uses qwen-max」→ 不准确：§4.3 诊断用 3 模型，qwen-max 只是其一。

**三句话把三个不同环节的模型塞进同一段，导致「3 models」与「单 qwen-flash」表面冲突。实际数据无矛盾、无虚构多模型。**

## 5. 给论文侧 P-1 的修正建议

- §4.1 拆开写：**§4.3 反事实基准** = 3 临床医生模型（`deepseek-chat`/`deepseek-reasoner`/`qwen-max`）× 7 变体 × 3 reps = 8,505（实成功 8,499）；**§4.2/§4.4 过程层对话** = 医生 `qwen-flash`（`deepseek-chat` 余额不足降级）、诊断 `qwen-max`、疾病判官 `qwen-plus`。
- 删掉「diagnosis uses qwen-max」这句的歧义（§4.3 诊断是三模型，不是单 qwen-max）。
- 保留「deepseek-chat 余额不足」的诚实声明，但要明确它影响的是「§4.2/§4.4 过程层对话医生」与「病因判官」，**不影响 §4.3 的 3 模型 8,505 调用**（这三模型在 12-03 已跑完，余额问题是后续 D-20 才出现的）。
