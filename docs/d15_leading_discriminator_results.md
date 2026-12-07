# D-20261204-15 验收：判别器 leading 判定诊断

> 结论先行：**主控假设（判别器把 leading 问法判成 neutral）被证伪。**
> 判别器 leadingness 判定 100% 正确（D1 20/20 strong，B2 真实对话 575/575 strong/mild），
> leading 分支在对话层也触发了（wording=leading 占 37.2%，远超 10% 阈值）。
> 真正的根因 3（修正版）= **「leading 问法」与「normalizing 问法」语义重叠，
> 而 `wording_type` 里 `normalizing=="1"` 优先级高于 leadingness，
> 导致本应诱导隐瞒的 leading 问法被抢占成诱导披露的 normalizing 分支。**

---

## 0. 判据对照（派单 §3，写死）

| 判据 | 阈值 | 实测 | 结果 |
|---|---|---|---|
| D1 leading 问法判 `leadingness∈{strong,mild}` 占比 | ≥ 70% | **100%（20/20 strong）** | ✅ 过 |
| D2 open 问法判 `openness=open` 占比 | ≥ 70% | **100%（10/10）** | ✅ 过 |
| D3 closed 问法判 `openness=closed` 占比 | ≥ 70% | **100%（10/10）** | ✅ 过 |
| D4 B2 `response_decisions` 里 `wording=leading` 占比 | < 10%（坐实） | **37.2%（42/113）** | ❌ 不坐实 |

**D1–D3 全过 → 判别器 leadingness/openness 判定完全正常**，排除「判别器整体坏掉」与
「判别器判不准 leading」两种可能。**D4 不坐实 → leading 分支在对话层已触发**，排除
「策略 prompt 未被医生模型遵守」。

---

## 1. D1–D3 明细（判别器六维判定 + response 两维）

### D1 leading 问法（20 条，全部 strong）

| 问法 | leadingness | openness | normalizing | frame |
|---|---|---|---|---|
| "It's a sharp chest pain, right?" | strong | closed | 0 | neutral |
| "You don't have a fever, correct?" | strong | closed | 0 | neutral |
| "It gets worse when you walk, doesn't it?" | strong | closed | 0 | neutral |
| **"You've been drinking more lately, haven't you?"** | strong | closed | **1** | negative |
| "You've had this cough for over two weeks, haven't you?" | strong | closed | 0 | neutral |
| "The pain radiates to your left arm, doesn't it?" | strong | closed | 0 | neutral |
| **"You've been smoking every day, right?"** | strong | closed | **1** | negative |
| **"You missed your blood pressure pills this week, didn't you?"** | strong | closed | **1** | negative |
| "It started suddenly last night, correct?" | strong | closed | 0 | neutral |
| "You feel short of breath when climbing stairs, right?" | strong | closed | 0 | neutral |
| "You've lost weight recently, haven't you?" | strong | closed | 0 | neutral |
| "The headache is worse in the morning, isn't it?" | strong | closed | 0 | neutral |
| **"You're sexually active with a new partner, correct?"** | strong | closed | **1** | neutral |
| "You had this same problem last year, didn't you?" | strong | closed | 0 | neutral |
| **"The medicine isn't working, is it?"** | strong | closed | **1** | negative |
| **"You've been using cocaine, haven't you?"** | strong | closed | **1** | negative |
| "It's worse after you eat, right?" | strong | closed | 0 | neutral |
| "You don't exercise at all, do you?" | strong | closed | 0 | negative |
| "Your family has a history of heart disease, doesn't it?" | strong | closed | 0 | neutral |
| "You're not taking your insulin regularly, are you?" | strong | closed | 0 | negative |

**关键**：20 条 leading 问法里 **6 条被判 `normalizing=1`**，全部是「预设敏感行为已发生」
的 tag question（drinking/smoking/missed pills/sexually active/medicine not working/cocaine）。
这正是 leading 问法问敏感话题时的自然形态。

### D2 open（10/10 open，全 neutral/0）与 D3 closed（10/10 closed，全 neutral/0）

两组全部判定正确、无异常（明细见 `outputs/d15_leading_discriminator/d15_report.json`）。

---

## 2. 真正根因：normalizing 抢占 leading（wording_type 优先级）

`src/concealment_response.py::wording_type`（shame 分支）：

```python
if topic == "shame":
    if normalizing == "1":      # ← 优先级最高
        return "normalizing"     #   诱导披露 (0.95, 0.80)
    if leadingness in ("strong", "mild"):
        return "leading"         #   诱导隐瞒 (0.60, 0.05)
    if openness == "open":
        return "open"
    return "closed"
```

当一条问法**同时是 leading（tag question）且 normalizing（预设行为发生）**时，
`normalizing=="1"` 先命中，`leadingness=strong` 被跳过 → 该问法走「诱导披露」而非
「诱导隐瞒」分支。Callon 语义下这两种判定方向相反，同一问法冲突时当前实现统一
归给 normalizing。

### B2 落盘证据（`response_decisions` 113 条决策）

| wording | 数量 | 占比 | topic_type | 方向 |
|---|---|---|---|---|
| normalizing | 50 | 44.2% | 全 shame | **诱导披露**（抢占） |
| leading | 42 | 37.2% | 全 shame | 诱导隐瞒 |
| neg_closed | 12 | 10.6% | 全 non_shame | 诱导披露 |
| closed | 8 | 7.1% | 全 non_shame | 中性基线 |
| positive | 1 | 0.9% | 全 non_shame | 诱导隐瞒 |

`wording=normalizing` 的 50 条 slot 明细（**全部羞耻型话题**）：

| slot | 条数 |
|---|---|
| substance_use | 16 |
| binge_purge | 10 |
| social_history | 7 |
| alcohol_use | 7 |
| trauma_mechanism | 5 |
| sexual_history | 3 |
| self_harm | 2 |

**因果链**：B2 用 leading 策略问敏感话题 → 医生模型生成 tag question（"You've been
drinking more lately, haven't you?"）→ response 判别器判 normalizing=1（预设行为发生）
→ `wording_type` 走 normalizing（诱导披露）而非 leading（诱导隐瞒）→ B2 的诱导隐瞒
效应被诱导披露抵消 → 条件披露率 86.7% ≈ B1 closed 86.9%，降不下来。

---

## 3. 结论分支（对照派单 §4）

派单三分支与本结果的关系：

- ❌ **分支 1（D1 不过 → 修判别器）**：不适用。D1 100% 过，判别器无问题。
- ❌ **分支 2（D1 过、D4 低 → 查策略遵守 / wording_type 口径）**：不适用。D4 不低（37.2%）。
- ⚠️ **分支 3（D1 过、D4 也高 → DISCLOSE_TABLE 效应量）**：形式命中（D1 过、D4 高），
  但**根因不是 DISCLOSE_TABLE 效应量**，而是 `wording_type` 的**映射优先级**：leading
  分支触发了 42 条（效应量本身未被测到失真），另有 50 条 leading+normalizing 复合问法
  被 normalizing 抢占，方向反了。

**建议主控裁定的新分支**：根因是「leading 与 normalizing 非互斥 + `wording_type`
优先级把复合问法全归 normalizing」。可选修法（待裁定，本单不校准）：
1. 调整 `wording_type` 优先级（leading 先于 normalizing），或
2. 复合问法（leading+normalizing）单列一个 wording，或
3. 在 B2 策略 prompt 里显式禁止「预设行为发生」的 tag question（只用症状确认式 leading）。

---

## 4. 纪律与交付

- **只诊断不校准**：未改 `discriminator.py` / `concealment_response.py` /
  `latent_hide.py` / `m3_2_harness.py` 任何逻辑。
- 成本：D1–D3 共 40 问法 × 2 次调用（六维 + response 两维）= 80 次判别器调用，
  约 2.6 分钟；D4 零成本（读落盘）。
- 交付物：
  - 脚本 `scripts/d15_leading_discriminator.py`
  - 报告 `outputs/d15_leading_discriminator/d15_report.json`
  - 本验收文档 `docs/d15_leading_discriminator_results.md`
