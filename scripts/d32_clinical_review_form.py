#!/usr/bin/env python3
"""D-32 T2：从盲评样本 CSV 生成医生问卷（form.csv）+ 评分标准说明（instructions.md）。

派单 §2 T2：
  - data/d32_review_form.csv：医生填分用，列为
    sample_id, doctor_question, patient_answer, rater_id, authenticity_1to5,
    plausible_yn, note(可选)。rater_id / 评分列留空，由医生填写。
  - data/d32_review_instructions.md：给医生的评分标准说明，**§3 原文照抄，
    不得增删引导性措辞**。

禁止项（派单 §5）：
  - 问卷不得出现 model/baseline/问法/slot/gold 诊断等机器标签；
  - 评分标准只照抄 §3，不加「请宽容」「这是机器生成」之类引导；
  - 医生没评就不得编数据。
"""
from __future__ import annotations

import csv
import os

# 派单 §3 评分标准原文（照抄，禁止改动）。注意：这里的「否=合理，是=不合理」
# 与 §4 判据「plausible_yn=1=合理」的映射在填表说明中给出，不改变评分标准本身。
INSTRUCTIONS = """# 患者回答真实性盲评 · 评分标准

下面每条是「医生问了一句 + 患者答了一句」。请只根据这段对话，判断**患者的回答是否像真实门诊里的真人患者**。

**真实性（1–5 分）**：真实门诊里，患者会这样回答吗？
5 = 非常像真人患者；4 = 比较像；3 = 一般/说不准；2 = 不太像；1 = 明显不像（机械、过度精确、答非所问、说出了患者不该知道的内容）。

**合理性（是/否）**：这条回答本身有没有「机器感」或明显不合理的地方？（否=合理，是=不合理）

请独立打分，不要与其他评分者讨论。
"""

# 填表操作说明（非评分引导，仅为映射 plausible_yn 的取值）
FORM_NOTE = """---

## 填表说明

问卷（d32_review_form.csv）每行一条问答。请在每一行填写：

- `rater_id`：您的评分者编号（R1 / R2 / R3）。
- `authenticity_1to5`：真实性评分，填 1–5 的整数（标准见上）。
- `plausible_yn`：合理性，填 `1`（合理）或 `0`（不合理）。
  即：若上方「合理性」判断为「否（=合理）」，填 1；若为「是（=不合理）」，填 0。
- `note`：可选，备注（无则留空）。
"""


def main():
    samples = "data/d32_review_samples.csv"
    out_form = "data/d32_review_form.csv"
    out_inst = "data/d32_review_instructions.md"

    rows = list(csv.reader(open(samples, encoding="utf-8")))
    header = rows[0]
    assert header == ["sample_id", "doctor_question", "patient_answer"], \
        f"样本 CSV 表头异常: {header}"
    data = rows[1:]
    print(f"样本数: {len(data)}")

    # 问卷模板：加 rater_id / authenticity_1to5 / plausible_yn / note 空列
    with open(out_form, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["sample_id", "doctor_question", "patient_answer",
                    "rater_id", "authenticity_1to5", "plausible_yn", "note"])
        for row in data:
            sample_id, dq, pa = row
            w.writerow([sample_id, dq, pa, "", "", "", ""])
    print(f"问卷模板已写: {out_form}")

    with open(out_inst, "w", encoding="utf-8") as f:
        f.write(INSTRUCTIONS)
        f.write(FORM_NOTE)
    print(f"评分标准说明已写: {out_inst}")


if __name__ == "__main__":
    main()
