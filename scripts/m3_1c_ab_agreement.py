"""M3-1c（§7.18）交付 6：A/B 自动判定的二人一致率。

第一人 = 规则引擎（m3_1c_cases.py 的 auto_classify：key 含客观检查 slot → A，全口述 → B）。
第二人 = 独立 LLM（deepseek-chat，与判等 qwen-plus 不同源），按同一判定规则独立判 A/B。

输出：Cohen's kappa + 简单一致率 + 分歧清单。
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.llm import _client, ROOT  # noqa: E402

DATA = ROOT / "data" / "p2self_pilot55_20261205.json"
OUT = ROOT / "outputs" / "20261205_m3_1c" / "ab_agreement.json"

SYS = (
    "You are a clinical reviewer classifying medical cases. "
    "A case's diagnostic CRITERIA may include OBJECTIVE tests (lab, imaging, serology, "
    "physical exam findings) or only VERBAL self-report (symptoms, history, psychology, "
    "substance use, medication adherence). "
    "Classify: reply 'A' if the diagnostic criteria include ANY objective test; "
    "reply 'B' if ALL criteria are verbal self-report only. "
    "Reply with exactly one letter: A or B."
)


def classify_llm(case):
    cm = case["gold"]["criterion_map"]
    lines = [f"Diagnosis: {case['gold']['diagnosis']}"]
    lines.append("Diagnostic criteria:")
    for item in cm:
        lines.append(f"- {item['criterion']}: {item['source']}")
    prompt = "\n".join(lines)
    client = _client("deepseek")
    resp = client.chat.completions.create(
        model="deepseek-chat",
        messages=[{"role": "system", "content": SYS},
                  {"role": "user", "content": prompt}],
        temperature=0.0,
        max_tokens=10,
    )
    out = (resp.choices[0].message.content or "").strip().upper()
    return "A" if out.startswith("A") else ("B" if out.startswith("B") else "?")


def cohen_kappa(a, b):
    n = len(a)
    if n == 0:
        return 0.0
    n_aa = sum(1 for x, y in zip(a, b) if x == "A" and y == "A")
    n_bb = sum(1 for x, y in zip(a, b) if x == "B" and y == "B")
    p_o = (n_aa + n_bb) / n
    p_a = (sum(1 for x in a if x == "A") / n) * (sum(1 for y in b if y == "A") / n)
    p_b = (sum(1 for x in a if x == "B") / n) * (sum(1 for y in b if y == "B") / n)
    p_e = p_a + p_b
    return (p_o - p_e) / (1 - p_e) if abs(1 - p_e) > 1e-9 else 0.0


def main():
    cases = json.load(open(DATA))
    rule = [c["key_source"] for c in cases]
    llm = []
    for i, c in enumerate(cases):
        try:
            llm.append(classify_llm(c))
        except Exception as e:
            llm.append(f"ERR:{str(e)[:30]}")
        print(f"[{i+1}/{len(cases)}] {c['case_id']} rule={rule[i]} llm={llm[-1]}", flush=True)

    valid = [(i, r, l) for i, (r, l) in enumerate(zip(rule, llm))
             if l in ("A", "B")]
    r = [rule[i] for i, _, _ in valid]
    l = [l for _, _, l in valid]
    agree = sum(1 for x, y in zip(r, l) if x == y)
    simple = agree / len(r) if r else 0.0
    kappa = cohen_kappa(r, l)

    # 分歧清单
    disagree = []
    for i, rv, lv in valid:
        if rv != lv:
            disagree.append({
                "case_id": cases[i]["case_id"],
                "rule": rv, "llm": lv,
                "diagnosis": cases[i]["gold"]["diagnosis"],
            })

    report = {
        "n_total": len(cases),
        "n_valid": len(valid),
        "simple_agreement": simple,
        "cohen_kappa": kappa,
        "disagree": disagree,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n简单一致率={simple:.3f}  kappa={kappa:.3f}  分歧 {len(disagree)} 例")
    for d in disagree:
        print(f"  分歧 {d['case_id']}: rule={d['rule']} llm={d['llm']} | {d['diagnosis'][:45]}")
    print(f"已写入 {OUT}")


if __name__ == "__main__":
    main()
