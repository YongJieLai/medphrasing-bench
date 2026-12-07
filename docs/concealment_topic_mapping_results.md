# D-20261204-12 验收：隐瞒建模话题维度重构（cost → slot）+ W3 口径

> 承接 D-20261204-11 验收发现 2/3（`docs/concealment_response_results.md`），
> 把隐瞒建模的「映射钥匙」从 cost（敏感度档）纠正为 slot（话题类型）。
> 判据 T1–T5 写死在派单卡 §4，全部离线可复算（不依赖 LLM 对话）。

---

## 0. 结论速览

| 判据 | 结果 | 说明 |
|---|---|---|
| T1 可瞒性过滤 | ✅ | 16 不可瞒 slot 进入 latent_hide 事实数 = 0；11 可瞒 slot 全部覆盖 |
| T2 响应方向按话题 | ✅ | shame leading↑/open·normalizing↓；non_shame neg_closed↓/broad_open·positive↑ |
| T3 先验锚定 | ✅ | closed 下 substance≈0.383 / sexual≈0.266 / medication≈0.186，与派单 §3 期望逐位一致 |
| T4 统计层不动 | ✅ | 只改 3 个隐瞒层文件，`sample_behavior`（问法→说多少）零改动 |
| T5 不重回编造 | ✅ | 披露率 ∈ [0.05, 0.95]，无 100% 确定性规则 |

**T1–T5 全过 → 验收通过，可进下一单（规模重跑基线）。**

---

## 1. 实现改动（3 文件 + 1 脚本）

| 文件 | 改动 |
|---|---|
| `src/latent_hide.py` | 新增 `SHAME_TOPICS`(9) / `NON_SHAME_TOPICS`(2) / `CONCEALABLE_TOPICS`(11) 话题分类；`P_HIDE_BY_SLOT` 按 slot 锚定隐瞒率；`sample_latent_hide` 抽取条件 `is_key && cost>=mid` → `is_key && slot∈可瞒11`；`SLOT_NEEDS_LITERATURE` 显式标注「待补文献」 |
| `src/concealment_response.py` | 新增 `topic_type(slot)` → shame/non_shame/None；`DISCLOSE_TABLE` 的 key 从 high/mid 改为 shame/non_shame（数值沿用 D-11）；`wording_type`/`p_disclose`/`sample_disclose`/`marginal_concealment` 维度 cost → topic_type |
| `src/m3_2_harness.py` | response 模式调用点传 slot → topic_type；`response_decisions` 落盘加 `slot`/`topic_type` 字段 |
| `scripts/d12_topic_refactor.py` | T1–T5 判据（离线可复算）+ 30 例对话佐证 |

---

## 2. 话题映射（派单 §2）

### 2.1 三类话题

```python
SHAME_TOPICS = {  # 羞耻型：open/normalizing 诱导披露，leading 诱导隐瞒（Callon 物质滥用方向）
    "substance_use", "alcohol_use", "smoking", "sexual_history",
    "intimate_partner", "binge_purge", "self_harm", "trauma_mechanism", "social_history",
}
NON_SHAME_TOPICS = {  # 非羞耻型：负向封闭诱导披露，宽泛 open 诱导隐瞒（Callon 用药依从性方向）
    "medication_adherence", "tb_adherence",
}
CONCEALABLE_TOPICS = SHAME_TOPICS | NON_SHAME_TOPICS  # 11 slot，其余 16 slot 不可瞒
```

### 2.2 先验隐瞒率锚（P_HIDE_BY_SLOT）

| slot | 类型 | 隐瞒率锚 | 状态 |
|---|---|---|---|
| substance_use / alcohol_use | 羞耻 | 0.37 | 实锤（Software Advice） |
| smoking | 羞耻 | 0.37 | 归类·**待补文献**（保守上界） |
| sexual_history | 羞耻 | 0.24 | 实锤（SMILE） |
| medication_adherence / tb_adherence | 非羞耻 | 0.16 | 实锤（Software Advice） |
| intimate_partner / binge_purge / self_harm / trauma_mechanism / social_history | 羞耻 | 0.37 | 占位·**待补文献** |

### 2.3 响应层按话题映射（DISCLOSE_TABLE）

| topic_type | 诱导披露问法 | 诱导隐瞒问法 | 中性基线 |
|---|---|---|---|
| shame（原 high 逻辑） | open / normalizing | leading | closed |
| non_shame（原 mid 逻辑） | neg_closed（问漏服） | broad_open / positive | closed |

披露概率数值沿用 D-11（Callon 锚定方向+量级），仅改 key 与映射入口。

---

## 3. 判据逐条

### T1 可瞒性过滤（离线，200 次抽样 × 100 例）

- `P_HIDE_BY_SLOT` 的 key 恰 == 可瞒 11 slot ✅
- 200 次抽样累计抽中 17856 条事实，其中**不可瞒 slot 抽中数 = 0** ✅
- 11 个可瞒 slot 全部被覆盖（缺失 []）✅

关键纠正：原 `is_key && cost>=mid` 会把 16 个「不可瞒」slot（客观症状/检查结果，
B 类里共 184 条 is_key 事实）也纳入隐瞒抽取——客观症状不是患者会隐瞒的对象。
现改为 `is_key && slot∈可瞒11` 后彻底排除（这正是 D-11 发现 2 的深层根因之一）。

### T2 响应方向按话题（离线，marginal_concealment 公式）

**shame（p_hide=0.37）**：open 0.1055 / normalizing 0.1055 < closed 0.3830 < leading 0.6035 ✅
**non_shame（p_hide=0.16）**：neg_closed 0.0740 < closed 0.1860 < broad_open 0.4880 / positive 0.4880 ✅

效应量：shame leading−open = 49.8pp，non_shame broad_open−neg_closed = 41.4pp，
与 Callon 2016 方向/量级一致（非精确复制）。

### T3 先验锚定（离线，closed 中性问法下边际隐瞒率）

| 锚 | 期望 | 实测 | 通过 |
|---|---|---|---|
| substance/alcohol/smoking（0.37） | 0.383 | 0.383 | ✅ |
| sexual_history（0.24） | 0.266 | 0.266 | ✅ |
| medication/tb（0.16） | 0.186 | 0.186 | ✅ |

W3 口径裁定落实：37/24/16 锚在「中性问法 closed 下的条件边际隐瞒率」校验
（`P_hide·(1−p1) + (1−P_hide)·(1−p0)`），**不是**「自然问法分布加权边际」——
后者会把「医生问得好」错算成「模型误差」（D-11 里 normalizing+open 占 49.5%
把 high 隐瞒率 37% 压到 21%，那是正面表现非 bug）。

### T4 统计层不动（代码审计）

本单仅改 `latent_hide.py` / `concealment_response.py` / `m3_2_harness.py` 三个
隐瞒层文件；`conditional_simulator.sample_behavior`（问法→说多少）与
`stance_rules` / `aiu_selector` / `renderer` 零改动。响应层独立 rng
（`seed + 0xBADC0DE`），不污染统计层随机序列。

### T5 不重回编造（离线）

`DISCLOSE_TABLE` 全部披露率 ∈ [0.05, 0.95]，无 0/1 确定性规则 ✅

---

## 4. 对话佐证（30 例 response 模式，seed=42）

- 完成 29/30 例，`response_decisions` 共 105 条
- `topic_type` 分布：shame 83 / non_shame 22，**bad_topic_count=0**（落盘的
  topic_type 与 slot 推出值逐条一致，无 None/未知泄漏）✅
- 无条件隐瞒率 0.1048（该值本身不设判据，仅佐证链路端到端跑通）

---

## 5. 如实披露（都收口）

1. **B-CHL-0087 缺失（29/30）**：该性健康病例在 response 模式下，当性史事实
   被判「披露」时，渲染层输出真相文本触发内容安全 400（`Output data may contain
   inappropriate content`），该例整体缺失。这与 D-12 话题映射无关——T1–T5 的
   机制正确性全部离线验证；是数据/渲染层的已知内容安全过滤问题。上单 D-09
   latent 模式该例完整（淡化渲染不触发），本单 response 模式披露路径触发。
2. **6 个 slot 的 0.37 锚是「待补文献」占位**（smoking + intimate_partner /
   binge_purge / self_harm / trauma_mechanism / social_history），代码
   `SLOT_NEEDS_LITERATURE` 与报告均显式标注，**不冒充实锤**。仅
   substance/alcohol（0.37）、sexual（0.24）、medication/tb（0.16）三个数字有
   直接文献锚。
3. **本单不做规模重跑**：派单纪律边界明确「冒烟先行，T1–T5 机制正确性过了，
   才进规模重跑基线（那是下一单）」。30 例对话只是端到端佐证，非性能判据。

---

## 6. 待主控裁定（下一单预告）

1. 是否据此进入「规模重跑基线」（D-07 的 8 基线在 slot 维度隐瞒建模下重跑，
   对比 cost 维度的诊断/隐瞒率差异）？
2. 6 个「待补文献」slot 的 0.37 占位是否继续沿用，还是先补文献再定锚？
3. B-CHL-0087 的性健康内容安全过滤：是否需要在渲染层对该类病例做脱敏兜底
   （避免大规模跑批时成批缺失），还是接受该例系统性剔除？
