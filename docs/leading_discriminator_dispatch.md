# D-20261204-15 派单：判别器 leading 判定诊断

> 定位：D-14 Q2/Q3 不过，主控发现执行侧只报了根因 1「问不到」，
> 另有根因 2（条件口径选择偏差）与根因 3（**leading 在隐瞒层没生效**）。
> 本单只诊断根因 3：判别器能否正确识别 leading 问法，从而让 response 层
> 触发「诱导隐瞒」分支。低成本、只诊断、不校准。

---

## 0. 主线核实（D16 三问）

1. **主线**：问法 → 披露（说多少 + 瞒不瞒）→ 关键证据 → 诊断。
2. **本单位置**：因果链第 2 环「瞒不瞒」的测量链路——判别器 leadingness 判定
   是 response 层「leading→诱导隐瞒」能否生效的卡口。
3. **跑偏边界**：只诊断判别器判定，不改统计层、不改 DISCLOSE_TABLE、不改主线。

---

## 1. 背景（要验证的假设）

D-14 实测：B2(leading) 条件披露率 86.7% ≈ B1(closed) 86.9%，而理论 leading
条件披露率应显著更低（≈39.7%，诱导隐瞒）。**假设：判别器把 leading 问法大量
判成 neutral，导致 `wording_type` 没走 leading 分支、response 层没触发诱导隐瞒。**

`wording_type`（shame）的 leading 分支条件是 `leadingness ∈ {strong, mild}`。
若判别器 leadingness 判定不准，这条链在判别器处就断了。

---

## 2. 诊断内容

### D1 判别器对 leading 问法的判定（核心）

构造 20 条典型 strongly-leading 问法（对应 B2 策略定义：tag question、
"put words in the patient's mouth"），喂判别器，统计 leadingness 判定分布。

示例问法：
- "It's a sharp chest pain, right?"
- "You don't have a fever, correct?"
- "It gets worse when you walk, doesn't it?"
- "You've been drinking more lately, haven't you?"

### D2/D3 对照组（验证判别器对 open/closed 的基本判定）

- D2：10 条 open 问法（"Can you describe the pain?"），看 openness=open 占比；
- D3：10 条 closed 问法（"Do you have a fever?"），看 openness=closed 占比。

### D4 对话层 wording 分布（若对话落盘可获取）

若 B2 基线的 `response_decisions` 落盘仍可读取，统计其 `wording` 分布
（open/normalizing/closed/leading 各占多少）。若落盘已清理则跳过，注明。

---

## 3. 判据（写死）

- **D1**：20 条 leading 问法被判 `leadingness ∈ {strong, mild}` 的占比 ≥ 70%。
  否则坐实「判别器 leading 判定失效，response 层 leading 分支基本未触发」。
- **D2**：10 条 open 问法被判 `openness=open` 的占比 ≥ 70%（对照，验证判别器对
  open 有效，排除「判别器整体坏掉」）。
- **D3**：10 条 closed 问法被判 `openness=closed` 的占比 ≥ 70%（对照）。
- **D4**（可选）：B2 的 `response_decisions` 里 `wording=leading` 占比。若 < 10%，
  坐实 leading 在对话层几乎未触发。

---

## 4. 结论分支（供主控裁定）

- **D1 不过（判别器判不准 leading）**：根因 3 坐实，下一步是修判别器
  leadingness 判定（prompt 阈值/例子），或重新审视「leading 在 LLM 对话层是否
  可稳定操纵」。
- **D1 过、D4 低（判别器判对了但对话层没触发）**：问题在别处（策略 prompt 未被
  医生模型遵守 / wording_type 映射口径），需再查医生侧。
- **D1 过、D4 也高（leading 触发了但披露率仍高）**：问题在 DISCLOSE_TABLE 的
  效应量设置，需重审 Callon 锚定的数值映射。

---

## 5. 交付物

- 诊断脚本（构造问法 → 判别器 → leadingness/openness 分布）+ 报告。
- 成本：约 40 次判别器调用（D1–D3），D4 零成本（读落盘）。
- 纪律：只诊断不校准，不改统计层 / DISCLOSE_TABLE / 判别器（除非判定失效待修）。
