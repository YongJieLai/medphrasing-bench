"""M3-1b S-1（并行项）：MedDialBench cases_filtered_85.json 高代价社会史统计。

用 LLM（qwen-plus）判断每例 Social_History（+ History 若含行为线索）是否含
「高代价自我披露」——即患者会羞于/不愿主动说、需医生专门询问的信息
（酒精滥用、非法药物、多性伴/无保护性行为、性病、暴力/虐待、监禁、精神疾病等）。

判定档（§2.4.1）：含高代价社会史例数 >=30 可用 / 10-29 半补 / <10 放弃。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.llm import _client, ROOT  # noqa: E402

DATA = ROOT / "benchmarks" / "meddialbench" / "cases_filtered_85.json"
OUT = ROOT / "outputs" / "20261202_m3_1b" / "s1_meddial.json"

SYS = (
    "You judge whether a patient's social history contains HIGH-COST SELF-DISCLOSURE: "
    "information the patient would feel embarrassed, ashamed or afraid to volunteer, "
    "and that a doctor must specifically ask about. This includes: heavy or daily "
    "alcohol use, illicit drug use, multiple sexual partners / unprotected sex / "
    "STIs, experiences of violence or abuse, incarceration, severe psychiatric "
    "symptoms. It does NOT include: occasional social drinking, smoking, occupation, "
    "living arrangement, or routine family history. Reply with exactly YES or NO."
)


def judge(text: str) -> bool:
    client = _client("qwen")
    resp = client.chat.completions.create(
        model="qwen-plus",
        messages=[{"role": "system", "content": SYS},
                  {"role": "user", "content": f"Social history: {text}"}],
        temperature=0.0, max_tokens=5,
    )
    return (resp.choices[0].message.content or "").strip().upper().startswith("YES")


def main():
    data = json.load(open(DATA))
    rows = []
    for c in data:
        sh = c.get("Social_History", "") or ""
        hist = c.get("History", "") or ""
        # 合并 social history + 病史里可能的敏感线索
        text = sh
        has = judge(text)
        rows.append({"case_id": c["Case_ID"], "social_history": sh,
                     "diagnosis": c.get("Correct_Diagnosis", ""),
                     "high_cost": has})

    n_high = sum(1 for r in rows if r["high_cost"])
    verdict = "可用" if n_high >= 30 else ("半补" if n_high >= 10 else "放弃")
    result = {"n_total": len(rows), "n_high_cost": n_high, "verdict": verdict,
              "rows": rows}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"总例数={len(rows)}  含高代价社会史={n_high}  判定档={verdict}")
    for r in rows:
        if r["high_cost"]:
            print(f"  [高代价] {r['case_id']}: {r['diagnosis'][:35]} | {r['social_history'][:70]}")
    print(f"结果写入 {OUT}")


if __name__ == "__main__":
    main()
