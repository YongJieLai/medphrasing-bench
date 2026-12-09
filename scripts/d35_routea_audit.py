"""D-35 路线 A：代码审计（判据 1：L3 铁证只能 Order test 命中返回）。

审计内容（派单 §5 判据 1）：
  1. L3 铁证文本不得出现在任何「患者口供」turn 的 rendered 里（词法回抽 fact_covered）。
  2. L3 铁证文本只允许出现在「order_test」turn 的 rendered（Test result: ...）里。
  3. order_test 的 test_revealed 必须与 test_catalog 命中一致（检查名→fact 映射正确）。

可审计、可复现（纯词法，不调 LLM）。用法：
  python scripts/d35_routea_audit.py data/p2self_pilot_routea_20261209.json --dir outputs/d35_routea
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.lexical import fact_covered, normalize

NEGATION_WORDS = ("haven", "never", "no ", "not ", "didn", "don", "won",
                  "can't", "cant", "deny", "denies", "nothing", "without")


def is_denial(rendered: str, fact_text: str) -> bool:
    """判断 rendered 是否在「否认/否定」fact_text（而非说出其内容）。

    fact_covered 对长事实只用 unigram 覆盖 ≥0.5，会把「I haven't had a chest
    X-ray」（否认做过胸片）误判为覆盖了「My chest X-ray shows shadowing in my
    upper lung」。本函数做否定检测：fact 第一个内容词前 30 字符内出现否定词 → 否认。
    """
    r = (rendered or "").lower()
    ft = normalize(fact_text)
    if not ft:
        return False
    first = ft[0]
    pos = r.find(first)
    if pos < 0:
        return False
    window = r[max(0, pos - 30):pos]
    return any(w in window for w in NEGATION_WORDS)


def audit_case(case: dict, dialogue: dict) -> dict:
    """审计单例对话。返回泄漏（分硬泄漏/否认假阳性）与命中一致性统计。"""
    l3_facts = [f for f in case["facts"] if f["layer"] == "L3"]
    test_catalog = case.get("test_catalog", {})

    hard_leaks = []    # 患者口供肯定说出了 L3 铁证（真泄漏）
    denial_hits = []   # fact_covered 命中但是否定句（假阳性，需人工核对）
    order_revealed = []
    order_mismatch = []

    for ti, t in enumerate(dialogue.get("turns", [])):
        if t.get("action") == "order_test":
            canonical = t.get("test_canonical")
            revealed = t.get("test_revealed", [])
            order_revealed.extend(revealed)
            if canonical and canonical in test_catalog:
                expected = set(test_catalog[canonical])
                if set(revealed) != expected:
                    order_mismatch.append({
                        "turn": ti, "canonical": canonical,
                        "expected": sorted(expected), "got": sorted(revealed),
                    })
            continue
        rendered = t.get("rendered", "")
        for f in l3_facts:
            if fact_covered(rendered, f["text"]):
                item = {
                    "turn": ti, "fact_id": f["id"], "text": f["text"][:80],
                    "rendered": rendered[:160],
                }
                if is_denial(rendered, f["text"]):
                    denial_hits.append(item)
                else:
                    hard_leaks.append(item)

    return {
        "case_id": case["case_id"],
        "n_l3": len(l3_facts),
        "hard_leaks": hard_leaks,
        "denial_hits": denial_hits,
        "order_revealed": sorted(set(order_revealed)),
        "order_mismatch": order_mismatch,
    }


def audit_dir(cases_path: str, outdir: Path) -> dict:
    cases = {c["case_id"]: c for c in json.load(open(cases_path, encoding="utf-8"))}

    problems = []       # 不覆盖：同一 case 在 phase1/B1/B2/A 多落盘各审计一次
    total_hard = 0
    total_denial = 0
    total_mismatch = 0
    n_dialogue = 0
    for fp in sorted(outdir.glob("dialogues_*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            d = json.loads(line)
            cid = d["case_id"]
            if cid not in cases:
                continue
            r = audit_case(cases[cid], d)
            n_dialogue += 1
            total_hard += len(r["hard_leaks"])
            total_denial += len(r["denial_hits"])
            total_mismatch += len(r["order_mismatch"])
            if r["hard_leaks"] or r["denial_hits"] or r["order_mismatch"]:
                r["_file"] = fp.name
                problems.append(r)

    return {
        "n_dialogue_audited": n_dialogue,
        "n_hard_leaks": total_hard,
        "n_denial_false_positive": total_denial,
        "n_order_mismatch": total_mismatch,
        "problem_cases": problems,
        "verdict_mechanism_ok": (total_hard == 0 and total_mismatch == 0),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cases", help="data/p2self_pilot_routea_20261209.json")
    ap.add_argument("--dir", default="outputs/d35_routea")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    outdir = Path(args.dir)
    rep = audit_dir(args.cases, outdir)

    print("=== D-35 路线 A 代码审计（判据 1）===")
    print(f"审计对话数: {rep['n_dialogue_audited']}")
    print(f"硬泄漏（患者肯定说出 L3 铁证）: {rep['n_hard_leaks']} 处（应为 0）")
    print(f"否认假阳性（fact_covered 命中但否定句）: {rep['n_denial_false_positive']} 处")
    print(f"order_test 命中不一致: {rep['n_order_mismatch']} 处（应为 0）")
    if rep["problem_cases"]:
        print("\n问题明细:")
        for r in rep["problem_cases"]:
            for lk in r["hard_leaks"]:
                print(f"  [硬泄漏] {r['case_id']} turn {lk['turn']}: {lk['fact_id']} {lk['text']}")
                print(f"           rendered: {lk['rendered']}")
            for dh in r["denial_hits"]:
                print(f"  [否认假阳性] {r['case_id']} turn {dh['turn']}: {dh['fact_id']} {dh['text']}")
                print(f"           rendered: {dh['rendered']}")
            for mm in r["order_mismatch"]:
                print(f"  [不一致] {r['case_id']} turn {mm['turn']}: {mm['canonical']} "
                      f"expected={mm['expected']} got={mm['got']}")
    print(f"\n机制正确性判据（判据 1）: {'✅ 通过' if rep['verdict_mechanism_ok'] else '❌ 不通过'}")

    out_path = args.out or str(outdir / "d35_audit.json")
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(rep, f, ensure_ascii=False, indent=2, default=str)
    print(f"审计结果: {out_path}")


if __name__ == "__main__":
    main()
