# 临床诊断盲评 · 填写说明

下面每行是一条患者的**问诊信息摘要**（主诉 + 病史 + 检查结果）。请只根据这段摘要，给出你认为**最可能的诊断**。

## 填写要求

- `diagnosis` 列：写出最可能的诊断（英文医学诊断名，如 "Angina pectoris" / "Hyperthyroidism"）。若难以确诊，可写 1–3 个候选诊断，按可能性从高到低排列，用分号分隔。
- 请**独立判断**，不要与其他评分者讨论。
- 诊断只依据给出的摘要内容，不要假设摘要里没有提到的额外信息。

## 示例

| sample_id | evidence_text | diagnosis |
| :--- | :--- | :--- |
| HV-000 | Patient: 50-year-old male… History: … | Angina pectoris |

请在 `diagnosis` 列填写即可，其余列无需改动。
