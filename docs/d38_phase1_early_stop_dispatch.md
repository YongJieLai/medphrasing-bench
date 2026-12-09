# D-38 派单：阶段一允许提前结束问诊（修法 1，对齐 AgentClinic / CRAFT-MD）

> 主控派单。**执行侧**（写码 + 跑实验）领取。论文侧勿领。
> 本文自包含，不依赖资料库。

---

## 0. 一句话背景（为什么改）

D-37 主实验暴露：**自然问诊下 188 个对话 100% 问满 16 轮，没有一个提前结束**，
且可瞒事实 **87.3% 全披露、无隐瞒变异**。主控核查代码后确认根因之一：

> 阶段一被**强制问满 16 轮、且 prompt 明确禁止医生输出诊断**。
> 这是早期（D-20261204-04）为了「check / no_check 两组严格同轮次对齐」而设的
> 历史设定。现在主线已变（Backstop 降级为设定、不再是评测维度），
> 这个「公平对齐」的理由已失效，但代码没改。

**外部范式**（AgentClinic，NeurIPS 2024；CRAFT-MD，Nature Medicine 2025）都是
「轮数上限 + 医生觉得够了就提前诊断/停止」，且 AgentClinic 明确证明**轮数是关键变量**
（20 轮→10 轮准确率 52%→25%；30 轮反而降到 43%）。我们的「强制打满」等于取消了
「问法效率」的区分度——问得好的医生和问得差的医生都被允许问满 16 轮，分不出优劣。

**本单目标**：把阶段一从「强制问满 16 轮」改为「16 轮上限 + 允许提前结束」，
让「医生问多少轮才敢诊断」成为可度量的效率信号。这是纯 setting 修正，不碰红线。

---

## 1. 改动点（3 处，精确到文件/行号）

### 改动 1：阶段一 prompt 允许提前诊断

文件 `src/m3_2_harness.py`，常量 `DOCTOR_SYSTEM_PHASE1`（约第 90–96 行）。

**现文**（禁止诊断）：

```
Gather the information you need by asking questions. Ask ONE question per turn.
Output ONLY your next question (one English sentence, no explanation).
Do NOT output a diagnosis and do NOT order any tests in this phase.
```

**改为**（允许「够了就诊断」来结束问诊；仍禁止开检查，因为开检查是阶段二的事）：

```
Gather the information you need by asking questions. Ask ONE question per turn.
When you have gathered enough information to make a diagnosis, output
"Diagnosis: <your diagnosis>" to end the history-taking. Otherwise, output ONLY
your next question (one English sentence, no explanation).
Do NOT order any tests in this phase.
```

> 关键措辞平衡（判据 2 会校验，若医生被带偏成「过早诊断」需回调）：
> 只写「enough information」，**不写**「diagnose as soon as possible / keep it brief /
> minimize questions」这类催促早期诊断的词。目标是「够了就停」，不是「少问」。

### 改动 2：阶段一循环解析提前结束

文件 `src/m3_2_harness.py`，阶段一循环（约第 688 行 `for turn in range(max_turns):`）。

在 `doctor_q = ask_doctor_phase1(...)` 拿到输出后、`if not doctor_q: break` 之前/之后，
新增**停止信号解析**：

```python
# 阶段一允许提前结束：医生输出 "Diagnosis:" 前缀 = 认为信息已够
if doctor_q and doctor_q.strip().lower().startswith("diagnosis"):
    # 记录提前结束（诊断内容不进阶段一，最终诊断仍由阶段二给出，见 §2 口径）
    turns.append({
        "turn": turn,
        "action": "diagnose_early",
        "doctor_utt": doctor_q,
        "early_stop": True,
    })
    break
```

- **只把 `Diagnosis:` 当「停止问诊」信号，不把其中的诊断名当作阶段一正式诊断**（见 §2）。
- 落盘必须保留 `early_stop` 标记与当时的 `turn` 号，供主控重算「提前结束分布」。

### 改动 3：落盘记录实际问诊轮数

`run_dialogue` 返回 dict 已有 `n_turns` 字段。确认并**确保它记录的是实际问诊轮数**
（提前结束时应 = 结束时的 turn 号，而非恒等于 `max_turns`）。若现实现里 `n_turns`
被写死为 `max_turns`，改为「实际问询过的 turn 数」。

---

## 2. 口径（写死，不许越界）

1. **阶段一提前诊断 ≠ 最终诊断**。最终诊断仍由阶段二（`run_routea_phase2`，A/B1/B2 三臂）
   的 `diagnose + call_judge_layer` 给出，口径与 D-37 完全一致，不因阶段一提前结束而改变。
2. **`MAX_TURNS` 上限默认保持 16，不改数值**。16 在 AgentClinic 的合理区间（10–20）内、
   且高于本项目病例事实中位（12）。若执行侧判断需要改上限值（如对齐 AgentClinic 的 20），
   **必须先报主控确认**，不得自行改。
3. **hide_mode 仍为 `response`，隐瞒先验（latent_hide 抽签）一律不动**（红线）。
4. **8 维判别器、IC 口径、诊断判官一律不动**（本次只动「阶段一何时停」，不动「怎么打分/怎么判」）。

---

## 3. 判据（主控验收用，全部硬性）

1. **提前结束确实发生**：重跑 phase1 后，`n_turns` / `early_stop` 的分布**不再是全 16**，
   至少有一部分对话在 <16 轮提前结束（证明「允许提前停」真的生效，而非仅改 prompt 无效果）。
2. **轮数分布合理，无「过早诊断」极端**：不允许出现「绝大多数对话 ≤5 轮就诊断」的塌缩。
   若出现，说明 prompt 把医生带偏成「过度尽早诊断」，须回调 prompt 措辞后重跑（见改动 1 备注）。
3. **向后兼容**：8 维打分、IC、披露率（response_decisions）逐 turn 落盘不缺失、口径不变；
   阶段二 A/B1/B2 三臂逻辑不受影响。
4. **诚实报告**：给出「改前（强制 16 轮）vs 改后（允许提前停）」的对照——轮数分布、IC、
   可瞒披露率、诊断准确率各一组，如实标注哪些变了、哪些没变。

---

## 4. 禁止项

- ❌ 不改隐瞒先验 / 不改 `hide_mode`（红线）。
- ❌ 不改 8 维判别器打分逻辑。
- ❌ 不把「允许提前诊断」实现成「强制少问」——不得在 prompt 里催医生尽快诊断。
- ❌ 不自改 `MAX_TURNS` 数值（默认 16）。
- ❌ 不用阶段一的 `Diagnosis:` 内容覆盖阶段二的正式诊断口径。

---

## 5. 交付物

1. 改后的 `src/m3_2_harness.py`（commit 内可 diff）。
2. 重跑 phase1（188 例自然问诊，`qwen-flash` 医生），落盘 `outputs/d38_phase1/`，
   **打包入库**（`data/` 下 tar.gz，延续 D-37 判据 5 的可重算要求）。
3. 结果报告 `docs/d38_phase1_early_stop_results.md`，含 §3 判据 4 的改前/改后对照表。

---

## 6. 依赖与顺序

- 重跑 phase1 需 LLM API（`qwen-flash`）。离线无法完成跑批；脚本改造可离线先做。
- 阶段二（A/B1/B2）依赖阶段一新落盘，**在阶段一验收通过后再重跑**。
- 本单是「修法 1」；「修法 2（Veracity 靶子：A 诚实收敛主线 / B 专门操纵问法）」
  待本单重跑数据出来后，主控再裁定，**本单不涉及**。

---

## 7. 验收铁律（提醒）

主控**不采信报告数字**，会自行解包落盘重算：`n_turns`/`early_stop` 分布、
可瞒披露率、IC 逐维相关。执行侧交付时须保证落盘完整、可复现。
