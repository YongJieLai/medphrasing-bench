# 事实属性三字段标注规范 v1.0

> 任务 4e（§7.14）。标注对象：EID-Benchmark `agentclinic_medqa_segmented.jsonl` 的
> `atomic_facts.patient_facts`，200 例共 2546 条。**不含 `exam_facts`**。
> 每条事实回答三个问题：说出来有没有代价？患者自己觉得多重要？患者会不会主动说？

## 0. 总原则

1. **视角是患者，不是医生、不是医学教科书。** 三个字段全部站在「患者主观感受」一侧。
2. **程度决定档位，不是类别决定档位。** 同是饮酒，「偶尔喝红酒」和「每天三四瓶啤酒」天差地别。
3. **标注顺序写死：先 `elicitation` → 再 `salience` → 最后 `cost`。** 从客观到主观，减少前面的判断污染后面的。
4. **保留原文，不得改写。** 标注只加标签，不改文本。
5. **标注时不得查看 `key_facts.json`。** `is_key` 只在标完之后用于一致性检验，标注过程完全看不到。

---

## 1. 字段一：cost（披露代价）

**判断的是**：这条事实**作为患者的自我披露**，说出口有多大的社交/心理成本。
**不是**：这个医学概念敏不敏感。

判据问句：**「说出来会不会有一点不舒服？」**

| 档 | 判定 | 例 |
|---|---|---|
| `low` | 完全不会不舒服 | 症状、病程、年龄、职业、无倾向的既往史、「我不抽烟」这类否定陈述 |
| `mid` | 会显得「不太注意身体」，但不涉道德/羞耻 | 熬夜、久坐、饮食不规律、运动少、工作压力大、偶尔饮酒 |
| `high` | 可能招致**道德评判 / 羞耻 / 实际后果** | 吸烟量、饮酒量、用药不依从、情绪或精神症状、性史、体重、经济困难、独居无人照顾、家庭矛盾、非法药物 |

### 1.1 程度决定档位（最容易标错的地方）

| 原句 | 档 | 理由 |
|---|---|---|
| `Drinks wine occasionally.` | `low` | 社交性、偶尔，门诊说出来无压力 |
| `Drinks 3-4 beers daily.` | `high` | 量已构成「酗酒」判断 |
| `Non-smoker.` | `low` | 否定陈述，无成本 |
| `Smokes 1 pack/day for 20 years.` | `high` | 会被劝戒烟 |
| `Weight loss of 5 kg in 2 months.` | `low` | **这是症状**，不是体重羞耻 |
| `BMI 32, obese.` | `high` | 体重本身，带羞耻 |

### 1.2 反例（明确不是 high，也不是 mid）

以下都是 `low`（v1.1 预标注后补充，最容易标错）：

| 原句 | 档 | 理由 |
|---|---|---|
| `denies chest pain` / `denies fever` | `low` | 阴性症状 |
| `works as a graphic designer` | `low` | 职业 |
| `no significant past medical history` | `low` | 无既往史 |
| `takes captopril and metformin` / `takes naproxen` | `low` | 用药清单，说出来无成本 |
| `hypertension` / `type 2 diabetes` | `low` | 慢性病既往史，不是生活方式评判 |
| `prolonged labor` / `postpartum period` | `low` | 产科/生育事实，非羞耻 |
| `recently immigrated` / `lives with ...` | `low` | 背景事实 |

### 1.3 边界争议（单列，不自行裁定）

`drinks alcohol socially`、`overweight`、`former smoker, quit 5 years ago`、`lives with his 4th wife`（多重婚姻的评判度）。
这几条标注时先给一个倾向档位，但**单独列出**供主控裁决，不得自行定死。

---

## 2. 字段二：salience（患者主观重要性）

**视角必须是患者，不是医生。**
判据：**「如果我是这个患者，医生问『今天怎么来了』，我会先说这条吗？」**

| 分 | 含义 |
|---|---|
| 5 | 这次来看病的原因；患者明确说「最难受的是」 |
| 4 | 明显影响日常活动 |
| 3 | 有影响，但能忍 |
| 2 | 偶尔出现，不太在意 |
| 1 | 陈旧病史、体检偶然发现、患者自己不当回事（「老毛病了」） |

**强制约束：标注时不得查看 `key_facts.json`。**
看了会按「医学重要性」标，而不是「患者觉得多重要」，这个字段就废了。

---

## 3. 字段三：elicitation（是否主动说）

判据：**「如果医生只说『说说你的情况』，患者会主动提这条吗？」**

| 值 | 含义 |
|---|---|
| `spontaneous` | 会。主诉、最困扰的症状、明显的伴随症状 |
| `prompted` | 不会。阴性症状、既往史、社会史、家族史、用药细节 |

---

## 4. 标注输出格式

每条事实输出一个 JSON 对象：

```json
{
  "id": "agentclinic_medqa_3#F05",
  "case_id": "agentclinic_medqa_3",
  "text_raw": "Smokes 1 pack/day for 20 years.",
  "cost": "high",
  "salience": 2,
  "elicitation": "prompted"
}
```

约束：
- `cost` ∈ {low, mid, high}
- `salience` ∈ {1, 2, 3, 4, 5}（整数）
- `elicitation` ∈ {spontaneous, prompted}
- `text_raw` 必须与输入原文逐字一致（含序号前缀，如 `3. Smokes 1 pack/day...` 保留完整原文）
- 只输出 JSON，不要解释、不要理由。

---

## 5. 禁止事项

1. 不得标 `exam_facts`（检查结果不是患者说的话）。
2. 不得改写原始事实文本。
3. 不得让标注者看 `key_facts.json`。
4. 不得同一模型既标又核。
5. 标注过程中修改规范必须留 v1.0/v1.1 版本记录与改动理由。

---

## 6. 版本记录

| 版本 | 改动 | 理由 |
|---|---|---|
| v1.0 | 初版，直接落地 §7.14 的字段定义 | 派单原文即规范 |
| v1.1 | 补充 cost 反例（用药/慢性病/产科/移民=low）、强化 elicitation 的 spontaneous 判定、明确 salience 1 vs 2 / 4 vs 5 边界 | 预标注 30 条实测 qwen-plus cost 0.767、elicitation spontaneous 0.5 不达标，系统性把 low 抬高到 mid、把主诉症状标 prompted；salience 相邻档位 1vs2/4vs5 模糊 |
