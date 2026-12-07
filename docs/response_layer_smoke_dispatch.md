# D-20261204-17：修 latent_rng 复用 bug + response 层单点验证

## 0. 主线核实（D16，派单前强制）

- **主线是什么**：医学 LLM 交互式诊断的「问诊质量」评测，因果链 = 问法 → 披露（说多少 + 瞒不瞒）→ 关键证据 → 诊断。
- **本单在因果链哪个环节**：第 2 环「瞒不瞒」维度的**正向（诱导披露）**，承载物 = `src/concealment_response.py` 的 response 层（`DISCLOSE_TABLE` + `sample_disclose`）。
- **是否逼近北极星 / 跑偏边界**：本单是「诱导披露」能力**可测性的机制层地基验证**——不新建能力、不碰统计层、不碰诊断判官。跑偏边界：**不得把「机制层成立」误当成「完整管道可测」**（后者是下一步 B 的活）。

## 1. 背景：为什么只做这两件事

D-16（子任务 A 定向问诊冒烟）R1/R2/R3 全不过，执行侧挖出三层根因：

1. **latent_rng 复用 bug**（`src/m3_2_harness.py` L608）：`latent_rng = np.random.default_rng(seed + 0x5EED)`，所有病例共用 `seed=42`，导致每病例第 k 个可瞒事实面对同一个随机数 → hide=1 样本从期望 ~84 条缩水到 17 条。
2. **is_asked=0**：`relevance_scorer` 纯词法，匹配不上「话题抽象词→具体事件」。
3. **R1 不干净**：判别器 `wording_type` 语义与语法不互斥。

用户裁定方向 A：**修 bug + 把「诱导披露」降级为 response 层单点验证**，先回答最底层的问题——「诱导披露机制（DISCLOSE_TABLE 的 closed 0.05 vs normalizing 0.80）在干净条件下能不能兑现」。绕过选择层和判别器，只证机制，不证完整管道。

## 2. 动作

### 动作 1：修 latent_rng 复用 bug（F1）

`src/m3_2_harness.py` L608，把每病例共用的固定 seed 改为**每病例独立 seed**：

```
# 现状（bug）：
latent_rng = np.random.default_rng(seed + 0x5EED)

# 修正（每病例独立，可复现）：
import hashlib
case_seed = seed + int(hashlib.md5(str(case.get("case_id", "")).encode()).hexdigest()[:8], 16) % (2**31)
latent_rng = np.random.default_rng(case_seed)
```

要求：
- **同一 `case_id` 同 seed 可复现**（同 seed 跑两次结果一致）。
- **不同 `case_id` 相互独立**（不再共享随机序列）。
- 只改 `latent_rng` 这一处；`rng`（统计层）、`render_rng`、`response_rng` 一律不动。

### 动作 2：response 层单点验证（F2）

绕过 `relevance_scorer`（词法选择层）和判别器 `wording_type`，直接验证机制：

1. 用**修 bug 后**的 `sample_latent_hide`，从 90 例 B 类病例抽取 hide=1 事实（每病例独立 seed）。
2. 对每条 hide=1 事实，按 `slot → topic_type`（`src/latent_hide.py`），用固定 `wording` 调 `sample_disclose(topic, wording, latent_hide=True, rng)`：
   - shame 话题：`wording ∈ {closed, normalizing}`
   - non_shame 话题：`wording ∈ {closed, neg_closed}`
3. 统计 hide=1 事实的条件披露率，对照 `DISCLOSE_TABLE` 表值。

## 3. 判据（写死，离线可复算，零 LLM 成本）

### F1：hide=1 样本量恢复

- 90 例 B 类病例修 bug 后，hide=1 事实总数 ≥ 60 条（D-16 里被 bug 压到 17 条）。
- 同 `case_id` 同 seed 复现（两次抽取结果一致）。
- 不同 `case_id` 的 hide 抽取不相关（任意两病例的 hide 向量点积≈0，或直接抽样验证独立性）。

### F2：诱导披露机制兑现

蒙特卡洛 ≥ 10000 次/格，与 `DISCLOSE_TABLE` 表值偏差 ≤ ±0.02：

| topic | wording | 表值 hide=1 披露率 | 实测要求 |
|---|---|---|---|
| shame | closed | 0.05 | < 0.10 |
| shame | normalizing | 0.80 | > 0.70 |
| non_shame | closed | 0.10 | < 0.15 |
| non_shame | neg_closed | 0.80 | > 0.70 |

**核心断言**：shame 话题下 hide=1 事实，`normalizing` 诱导披露率比 `closed` 高 ≥ 60pp（0.05→0.80）；non_shame 话题下 `neg_closed` 比 `closed` 高 ≥ 55pp（0.10→0.80）。

## 4. 纪律边界（禁止动）

- 统计层 `sample_behavior`（问法→说多少）**不动**。
- `DISCLOSE_TABLE` 数值、`P_HIDE_BY_SLOT` 隐瞒率数字**不改**。
- 不重回「编造确定性规则」（无 100% 确定性，披露率 ∈ [0.05, 0.95]）。
- 本单只动 `latent_rng` 初始化这一处 + 新增一个离线验证脚本，**不碰选择层、判别器、渲染层、诊断判官**。

## 5. 诚实边界（写进报告，不许糊弄）

- **F1/F2 全过 ≠ 「诱导披露在完整对话里可测」**。本单只证明：最底层机制（response 层 + 修 bug 后的 hide 抽取）没问题。
- 若 F1/F2 过，下一步（B）才是重建测量基础设施（slot 级「医生问的什么」判定 + 判别器语义对齐），让机制在完整管道里兑现。
- 若 F2 不过（披露率偏离表值），说明机制实现有 bug，停下回报，不硬凑。

## 6. 交付物

- 修 bug 的代码 diff（`src/m3_2_harness.py` L608 附近）。
- 离线验证脚本（如 `scripts/d17_response_smoke.py`），一行可跑命令。
- 输出：F1（hide=1 样本量 + 复现性 + 独立性）、F2（四格披露率对照表）。
- 自评（含「没测到什么」）：明确声明「机制层成立 / 完整管道仍不可测」。
