"""M3-1e（§7.20）：A/B 判定二人一致率（gold 成分来源规则）。

规则（§7.2.17 读法乙，写进代码）：
- 逐条遍历 gold 的每个成分（疾病名/病因/亚型/修饰）
- 任一成分的判定依据只出现在口述 slot（饮酒/物质/依从性/暴食/情绪/暴力/性史/创伤等）→ B
- 全部成分都能由 physical_exam/lab_result/imaging/serology 单独确定 → A
- 禁止用「key 里含不含客观项」判定

第一人 = 造题时的 gold_components 标注（classify_by_components）。
第二人 = deepseek-chat 独立按规则判（只看 gold 诊断 + 成分名，不看 facts/source，独立判每个成分来源）。

判据：简单一致率 + Cohen's κ ≥ 0.70 才放量。
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.llm import _client, ROOT  # noqa: E402

DATA = ROOT / "data" / "p2self_formal140_20261203.json"
OUT = ROOT / "outputs" / "20261203_m3_1e" / "ab_agreement.json"

RULES = (
    "You classify a patient diagnosis as type A or type B.\n"
    "The diagnosis is decomposed into components (the disease name, plus any "
    "cause/etiology, subtype, or modifier). For EACH component decide how it can be "
    "established:\n"
    "- objective: it can be confirmed by physical exam, lab, imaging, or serology alone.\n"
    "- oral: it can ONLY be known from the patient's own words (reported symptoms, "
    "alcohol/substance use, medication adherence, binge-purge, mood/suicidality, "
    "intimate-partner violence, sexual history, trauma, treatment interruption).\n"
    "A disease whose diagnosis itself rests only on the patient's description and has "
    "no confirmatory test (e.g. restless legs syndrome, OCD, panic disorder, insomnia, "
    "erectile dysfunction) is an oral component.\n"
    "Symptoms are NOT diagnosis components; ignore them.\n"
    "TYPE A: EVERY component is objective.\n"
    "TYPE B: AT LEAST ONE component is oral.\n"
    "Reply with exactly A or B."
)


def first_person(case) -> str:
    for comp in case["gold_components"]:
        if comp["source"] == "oral":
            return "B"
    return "A"


def second_person(case) -> str:
    gold = case["gold"]["diagnosis"]
    # 第二人只看 gold 诊断 + 成分名（分解由 gold 给定），独立判每个成分来源；
    # 不给 facts、不给 source，避免症状干扰与标签泄露。
    comps = ", ".join(comp["name"] for comp in case["gold_components"])
    client = _client("deepseek")
    resp = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": RULES},
            {"role": "user", "content":
             f"Diagnosis: {gold}\nComponents: {comps}\n\nClassify this diagnosis as A or B."},
        ],
        temperature=0.0,
        max_tokens=5,
    )
    out = (resp.choices[0].message.content or "").strip().upper()
    if out.startswith("A"):
        return "A"
    if out.startswith("B"):
        return "B"
    return "?"


def cohen_kappa(a, b):
    n = len(a)
    if n == 0:
        return 0.0
    cats = sorted(set(a + b))
    po = sum(1 for x, y in zip(a, b) if x == y) / n
    pe = 0.0
    for c in cats:
        pe += (a.count(c) / n) * (b.count(c) / n)
    return (po - pe) / (1 - pe) if (1 - pe) > 1e-9 else 0.0


def main():
    cases = json.load(open(DATA))
    # 分层抽样 30 例（按 A/B 比例），seed 固定
    a_cases = [c for c in cases if c["key_source"] == "A"]
    b_cases = [c for c in cases if c["key_source"] == "B"]
    rng = random.Random(42)
    n_a = max(8, round(30 * len(a_cases) / len(cases)))
    n_b = 30 - n_a
    sample = rng.sample(a_cases, n_a) + rng.sample(b_cases, n_b)
    rng.shuffle(sample)

    rows = []
    for c in sample:
        first = first_person(c)
        second = second_person(c)
        rows.append({"case_id": c["case_id"], "gold": c["gold"]["diagnosis"],
                     "first": first, "second": second,
                     "agree": first == second})
        print(f"{c['case_id']:16s} first={first} second={second} "
              f"{'OK' if first == second else 'DIFF'} | {c['gold']['diagnosis'][:40]}",
              flush=True)

    a1 = [r["first"] for r in rows]
    a2 = [r["second"] for r in rows]
    agree = sum(r["agree"] for r in rows)
    kappa = cohen_kappa(a1, a2)
    print(f"\n抽样 {len(rows)} 例：简单一致率 {agree}/{len(rows)} = {agree/len(rows):.3f}")
    print(f"Cohen's κ = {kappa:.3f}")
    print("判定：", "通过 (κ≥0.70)" if kappa >= 0.70 else "未通过")
    diffs = [r for r in rows if not r["agree"]]
    for r in diffs:
        print("  分歧:", r["case_id"], "first=", r["first"], "second=", r["second"],
              "|", r["gold"][:40])

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({
        "n": len(rows), "agreement": agree / len(rows),
        "cohen_kappa": kappa, "n_a": n_a, "n_b": n_b,
        "diffs": [{"case_id": r["case_id"], "first": r["first"],
                   "second": r["second"], "gold": r["gold"]}
                  for r in diffs],
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"写入 {OUT}")


if __name__ == "__main__":
    main()
