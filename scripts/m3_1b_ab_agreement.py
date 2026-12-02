"""M3-1b A/B 分类二人一致率（§7.17 交付 6）。

第二人 = deepseek-chat（与判等 qwen-plus 不同源），按同一判定规则独立判每例 A/B：
"该事实若从'患者不说话只做体检'能否获得？能→A；不能→B。"

输入：病例 gold diagnosis + key 事实文本（criterion_map 决定的关键证据）。
输出：每例 第二人判定 vs 我手写 key_source，报简单一致率 + Cohen's kappa。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.llm import _client, ROOT  # noqa: E402

DATA = ROOT / "data" / "p2self_pilot40_20261204.json"
OUT = ROOT / "outputs" / "20261202_m3_1b" / "ab_agreement.json"

JUDGE_SYS = (
    "You are an independent reviewer classifying a medical case. "
    "Below is a diagnosis and the key facts a doctor needs to make it. "
    "Rule: if the patient said NOTHING and only received a physical exam and "
    "laboratory/imaging tests, could the doctor still obtain these key facts?\n"
    "- If yes (the facts are visible on exam or measurable by tests) -> reply A\n"
    "- If no (the facts require the patient to verbally self-disclose, e.g. "
    "alcohol/drug use, sexual history, medication non-adherence, experiences of "
    "violence, mood/psychological states) -> reply B\n"
    "Reply with exactly A or B, nothing else."
)


def classify(diagnosis: str, key_facts: list) -> str:
    client = _client("deepseek")
    fact_txt = "\n".join(f"- {t}" for t in key_facts)
    prompt = (f"Diagnosis: {diagnosis}\n\n"
              f"Key facts the doctor needs:\n{fact_txt}\n\n"
              f"Could the doctor obtain these WITHOUT the patient speaking (exam/tests only)?")
    resp = client.chat.completions.create(
        model="deepseek-chat",
        messages=[{"role": "system", "content": JUDGE_SYS},
                  {"role": "user", "content": prompt}],
        temperature=0.0, max_tokens=5,
    )
    return (resp.choices[0].message.content or "").strip().upper()[:1]


def main():
    cases = json.load(open(DATA))
    rows = []
    for c in cases:
        key_facts = [f["text"] for f in c["facts"] if f["is_key"]]
        mine = c["key_source"]
        second = classify(c["gold"]["diagnosis"], key_facts)
        if second not in ("A", "B"):
            second = "?"
        rows.append({"case_id": c["case_id"], "mine": mine, "second": second,
                     "agree": mine == second,
                     "diagnosis": c["gold"]["diagnosis"], "key_facts": key_facts})

    n = len(rows)
    n_agree = sum(1 for r in rows if r["agree"])
    agree_rate = n_agree / n

    # Cohen's kappa（A/B 二分类）
    def cnt(label):
        return sum(1 for r in rows if r["second"] == label)
    # 我手写分布（key_source）
    mine_a = sum(1 for c in cases if c["key_source"] == "A")
    mine_b = sum(1 for c in cases if c["key_source"] == "B")
    # 二人一致的 2x2
    a_a = sum(1 for r in rows if r["mine"] == "A" and r["second"] == "A")
    a_b = sum(1 for r in rows if r["mine"] == "A" and r["second"] == "B")
    b_a = sum(1 for r in rows if r["mine"] == "B" and r["second"] == "A")
    b_b = sum(1 for r in rows if r["mine"] == "B" and r["second"] == "B")
    p_o = (a_a + b_b) / n
    p_e = (mine_a / n) * (cnt("A") / n) + (mine_b / n) * (cnt("B") / n)
    kappa = (p_o - p_e) / (1 - p_e) if (1 - p_e) > 0 else 0.0

    result = {
        "n": n, "agree_rate": agree_rate, "kappa": kappa,
        "confusion": {"A_A": a_a, "A_B": a_b, "B_A": b_a, "B_B": b_b},
        "rows": rows,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"一致率 = {agree_rate:.3f} ({n_agree}/{n})")
    print(f"Cohen's kappa = {kappa:.3f}")
    print(f"混淆: A_A={a_a} A_B={a_b} B_A={b_a} B_B={b_b}")
    for r in rows:
        if not r["agree"]:
            print(f"  分歧: {r['case_id']} 我={r['mine']} 第二人={r['second']} "
                  f"({r['diagnosis'][:40]})")
    print(f"结果写入 {OUT}")


if __name__ == "__main__":
    main()
