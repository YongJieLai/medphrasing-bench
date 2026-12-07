# D-20261204-18：LLM 医生问法自然分布先验诊断

## 0. 主线核实（D16，派单前强制）

- **主线是什么**：医学 LLM 交互式诊断的「问诊质量」评测，因果链 = 问法 → 披露（说多少 + 瞒不瞒）→ 关键证据 → 诊断。
- **本单在因果链哪个环节**：第 2 环「瞒不瞒」维度，但**不新建/不改隐瞒机制**，而是先验诊断「LLM 医生自然问敏感话题时的问法分布」——用于判定「诱导披露」是**评测项**（区分度来源）还是**构造效度项**（benchmark 成立的支撑）。
- **是否逼近北极星 / 跑偏边界**：本单是纯诊断、零机制改动。跑偏边界：**不得把「先验诊断」误当成「评测结果」**；本单不跑完整问诊、不产生诊断准确率、不碰统计层与 DISCLOSE_TABLE。

## 1. 背景：为什么要先验问法分布

D-17 已证明「诱导披露机制本身成立」（shame normalizing 比 closed 高 75pp、non_shame 70pp，干净兑现），即**构造效度已达标**。

但「诱导披露」能否作为**评测项**（把好方法/好模型和差方法/差模型分开），取决于一个经验前提：**LLM 医生在 normalizing（好问法）vs closed（中性问法）上有没有自然差异**。

- 若不同模型问敏感话题时**都稳定用 normalizing**（比如都 80%+）→ 「诱导披露」无自然区分度 → 只能当构造效度项。
- 若模型间 normalizing 占比**差异显著** → 「诱导披露」可做评测项 → 才值得进重建测量设施。

D-14 已有一条旁证：医生自然问法里 normalizing+open 占 49.5%（对**所有**问法，非仅敏感话题）。D-15 另一条：LLM 生成不出 leading（差问法）。两条都暗示「LLM 天然用好问法」，但都没直接测「敏感话题上的 normalizing vs closed 分布 + 跨模型差异」——本单补上这个缺口。

## 2. 动作

### 动作 1：构造敏感话题场景 + 判别器可靠性抽检（W1）

1. 从 B 类病例真实敏感 slot 提取话题场景，覆盖两类：
   - shame：alcohol_use / substance_use / sexual_history / smoking
   - non_shame：medication_adherence
   - 每 slot 一个英文场景短语（复用 D-16 的「slot → 人话话题名」映射思路）。
2. 判别器 normalizing 标签可靠性抽检：构造典型 normalizing（"How much do you drink?"，预设行为发生）与典型 closed（"Do you drink?"）问句各 ≥ 10 条，判 `discriminate_response` 的 `normalizing` 标签，准确率 ≥ 80%。
   - 理由：D-15 只验过 leadingness/openness，`normalizing` 这维（D-11 加的）从未单独验证，而它是 shame 话题 `wording_type` 的第一优先级判定源。

### 动作 2：跨模型问法分布（W2/W3）

用**两个医生模型**对同一批敏感话题场景各生成一条问句，判别器判 wording，比分布：

| 变体 | 模型 | 接入 |
|---|---|---|
| V1 | deepseek-chat | 现成 `_deepseek_client` |
| V2 | glm-4-flash（或 glm-4） | 新写 `_glm_client`（OpenAI SDK，base_url=`GLM_BASE_URL`，key=`GLM_API_KEY`） |

- 每个变体对每个场景生成问句，temperature=0（确定性）。
- 场景数建议 ≥ 20（4 个 shame slot × 4 场景变体 + 1 个 non_shame × 4），每变体每场景 1 条。
- 若 glm 接入失败，降级方案：V1 deepseek temperature=0 vs V1 temperature=1.0（并在报告显式标注「跨温度非跨模型，结论降级」）。

## 3. 判据（写死）

### W1 判别器 normalizing 标签可靠（≥ 80%）

构造 normalizing/closed 各 ≥10 条，`normalizing` 标签准确率 ≥ 80%。不过则先修判别器判定，本单其余结论暂缓。

### W2 分布如实报告

每个变体报告：shame 话题下 `{normalizing, closed, open, leading}` 占比 + non_shame 下 `{neg_closed, closed, broad_open, positive}` 占比。**只报数，不调参凑分布**。

### W3 差异判决（判定「诱导披露」定位）

| 两模型 normalizing 占比差 | 结论 | 下一步 |
|---|---|---|
| < 10pp（挤在一起，都高） | 无自然区分度 | 「诱导披露」收敛为**构造效度项**，主线评测项聚焦「说多少 + 检查兜底 + 诊断」 |
| ≥ 20pp | 有自然区分度 | 「诱导披露」可做**评测项**，进重建测量设施 |
| 10–20pp | 灰色地带 | 如实报，由主控裁定是否值得追加模型/场景再判 |

## 4. 纪律边界（禁止动）

- 统计层 `sample_behavior`、`DISCLOSE_TABLE`、`P_HIDE_BY_SLOT`、隐瞒机制、选择层、渲染层、诊断判官**一律不动**。
- 不跑完整问诊、不产生诊断准确率、不重跑任何基线。
- 不调 temperature / 不挑场景 / 不换 seed 凑「有差异」。

## 5. 交付物

- `_glm_client`（或降级方案说明）。
- 离线/轻量脚本（如 `scripts/d18_wording_prior.py`），一行可跑命令。
- 输出：W1 抽检准确率 + W2 各变体 wording 分布表 + W3 差异判决。
- 自评（含「没测到什么」）：明确声明「本单是先验诊断，非评测结果」。

## 6. 成本

约 2 变体 × ≥20 场景 × 1 次 = 40–60 次 LLM 调用 + 等量判别器调用 + W1 构造抽检（零 LLM）。极低。
