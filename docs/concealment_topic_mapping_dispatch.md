# D-20261204-12 派单：隐瞒建模话题维度重构 + W3 口径裁定

> 定位：承接 D-20261204-11 的验收发现 2/3（`docs/concealment_response_results.md`），
> 纠正"cost 档"与"话题类型"的错位，并落实用户拍板的两点（点 1 W3 口径、点 2 话题映射）。

---

## 0. 主线核实（D16 三问，派单前强制）

1. **主线是什么**：医学 LLM 交互式诊断的「问诊质量」评测。
   因果链 = 问法 → 披露（说多少 + 瞒不瞒）→ 关键证据 → 诊断。
2. **本单在哪个环节**：因果链第 2 环「瞒不瞒」维度，规则层（先验层 + 响应层）。
3. **是否逼近北极星 / 跑偏边界**：不跑偏。本单只是把隐瞒建模的"映射钥匙"
   从 cost（敏感度档）纠正为 slot（话题类型），让响应层与先验层一起对齐
   Callon 2016 的"话题特定方向反转"。**禁止项**：统计层 `sample_behavior`
   （问法→说多少）不动；隐瞒率实锤数字（37/24/16）不改；不重回编造确定性规则。

---

## 1. 数据事实（slot 分布摸底，100 例 B 类病例的 is_key 事实）

| slot | 总数 | cost 分布 | 归类 |
|---|---|---|---|
| substance_use | 54 | high 54 | 羞耻型·可瞒 |
| alcohol_use | 16 | high 16 | 羞耻型·可瞒 |
| smoking | 9 | high 9 | 羞耻型·可瞒 |
| sexual_history | 43 | high 43 | 羞耻型·可瞒 |
| intimate_partner | 24 | high 24 | 羞耻型·可瞒 |
| binge_purge | 14 | high 13 / low 1 | 羞耻型·可瞒 |
| self_harm | 4 | high 4 | 羞耻型·可瞒 |
| trauma_mechanism | 20 | high 20 | 羞耻型·可瞒（混合创伤真相与创伤后症状，slot 级近似） |
| social_history | 46 | high 45 / mid 1 | 羞耻型·可瞒（含失业/关系破裂/赌博/被控制/家人不知） |
| medication_adherence | 59 | high 59 | 非羞耻型·可瞒 |
| tb_adherence | 4 | high 4 | 非羞耻型·可瞒 |
| associated_symptoms | 52 | high 50 / low 2 | 不可瞒（客观伴随症状） |
| mood | 32 | high 31 / mid 1 | 不可瞒（情绪症状，主诉） |
| anhedonia / sleep / energy | 5 / 8 / 5 | 混合 | 不可瞒（客观症状） |
| onset_duration / aggravating_relieving | 11 / 8 | 混合 | 不可瞒（客观病程/诱因） |
| past_medical_history / family_history / medication_history | 9 / 3 / 2 | 混合 | 不可瞒（客观史） |
| diet_exercise / occupation | 3 / 3 | high 3 | 不可瞒（客观史） |
| lab_result / physical_exam / serology / imaging | 21 / 11 / 6 / 5 | 多为 low | 不可瞒（检查客观结果） |

**结论**：原 `latent_hide` 抽取条件 `is_key && cost>=mid` 会把 16 个"不可瞒" slot
（客观症状/检查结果，约 184 条）也纳入隐瞒抽取——**客观症状不是患者会隐瞒的对象**，
这是 D-11 的发现 2 背后的深层原因之一：mid 档里根本没有用药事实（mid 只有
sleep/energy/mood/social_history 各 1 条），而是"用药依从性"被错标进了 high 档。

---

## 2. 话题映射（点 2，核心设计）

### 2.1 三类话题

```python
SHAME_TOPICS = {  # 羞耻型：open/normalizing 诱导披露，leading 诱导隐瞒（Callon 物质滥用方向）
    "substance_use", "alcohol_use", "smoking",
    "sexual_history", "intimate_partner", "binge_purge",
    "self_harm", "trauma_mechanism", "social_history",
}
NON_SHAME_TOPICS = {  # 非羞耻型：负向封闭诱导披露，宽泛 open 诱导隐瞒（Callon 用药依从性方向）
    "medication_adherence", "tb_adherence",
}
CONCEALABLE_TOPICS = SHAME_TOPICS | NON_SHAME_TOPICS  # 11 slot，其余 16 slot 不参与隐瞒
```

### 2.2 先验隐瞒率按话题锚定（替代 cost 档）

| slot | 类型 | 隐瞒率锚 | 锚来源 | 状态 |
|---|---|---|---|---|
| substance_use / alcohol_use | 羞耻 | **0.37** | Software Advice（物质滥用） | 实锤 |
| smoking | 羞耻 | **0.37** | 归入物质类（保守上界） | 归类·待补 |
| sexual_history | 羞耻 | **0.24** | SMILE（性行为） | 实锤 |
| medication_adherence / tb_adherence | 非羞耻 | **0.16** | Software Advice（用药） | 实锤 |
| intimate_partner / binge_purge / self_harm / trauma_mechanism / social_history | 羞耻 | **0.37** | 无直接锚 | 占位·待补 |

**诚实边界**：37/24/16 三个数字是实锤；smoking 与 5 个"占位"话题暂无直接文献锚，
暂用 0.37 作保守占位，在代码与报告中**显式标注"待补文献"**，不得冒充实锤。

### 2.3 响应层按话题类型映射（替代 cost 档）

`DISCLOSE_TABLE` 与 `wording_type` 的 key 从 `cost`（high/mid）改为
`topic_type`（shame/non_shame），由 `topic_type(slot)` 从 slot 推出。
披露概率数值沿用 D-11（Callon 锚定的方向+量级），仅改 key 与映射入口：

| topic_type | 诱导披露的问法 | 诱导隐瞒的问法 | 中性基线 |
|---|---|---|---|
| shame（原 high 逻辑） | open / normalizing | leading | closed |
| non_shame（原 mid 逻辑） | neg_closed（问漏服） | broad_open / positive | closed |

---

## 3. W3 口径裁定（点 1）

**裁定**：37/24/16 是"患者天生隐瞒倾向"的锚，与"医生问法调制后的结果"必须分离。

- 校验基准 = **中性问法（closed）下的条件边际隐瞒率**，不是"自然问法分布加权边际"。
- 理由：自然问法里 normalizing+open 占 49.5%，把 high 隐瞒率从 37% 压到 21%——那是
  "医生问得好"的正面表现，不应算成"模型误差"。
- 期望（closed 下边际隐瞒 = P_hide·(1−p1) + (1−P_hide)·(1−p0)，p0/p1 沿用 D-11）：
  - substance/alcohol/smoking（0.37）：≈ 0.383
  - sexual_history（0.24）：≈ 0.266
  - medication/tb（0.16）：≈ 0.186

---

## 4. 派单卡

### 交付物
1. 改 `src/latent_hide.py`：抽取条件 `is_key && cost>=mid` → `is_key && slot ∈ CONCEALABLE_TOPICS`；
   隐瞒率按 slot 锚定（§2.2 表），不再是 cost 档。
2. 改 `src/concealment_response.py`：新增 `topic_type(slot)` + `P_HIDE_BY_SLOT`；
   `DISCLOSE_TABLE`/`wording_type`/`p_disclose` 的维度从 cost 改为 topic_type。
3. 改 `src/m3_2_harness.py`：调用点传 slot（或话题类型）而非 cost。
4. 冒烟脚本（~30 例，零/低 LLM 成本优先用离线复算）+ 结果报告。

### 判据（写死，全过才验收）
- **T1 可瞒性过滤**：16 个不可瞒 slot 进入 latent_hide 的事实数 = 0；11 个可瞒 slot 全部进入。
- **T2 响应方向按话题**：shame 类 leading 隐瞒率↑、open/normalizing↓；non_shame 类
  neg_closed↓、broad_open/positive↑（各自方向正确，与 D-11 W1 同口径）。
- **T3 先验锚定**：closed 中性问法下，substance/alcohol/smoking ≈0.383、
  sexual ≈0.266、medication/tb ≈0.186（§3 期望，离线可复算）。
- **T4 统计层不动**：`sample_behavior`（问法→说多少）未被触碰。
- **T5 不重回编造**：全部概率 + 文献锚定，披露率 ∈ [0.05,0.95]，无 100% 确定性规则。

### 纪律边界
- 37/24/16 实锤不改；smoking 与 5 个占位话题必须标注"待补文献"，不得冒充实锤。
- 统计层 `sample_behavior` 不动（响应层只决定"瞒不瞒"，与"说多少"正交，独立 rng）。
- 冒烟先行：T1–T5 机制正确性过了，才进规模重跑基线（那是下一单，本单不做）。
