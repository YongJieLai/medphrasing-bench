"""D-36 路线 A：代码审计（判据 1 双重：L3 铁证只经开单返回 + 隐瞒确实发生）。

审计内容（派单 D-36 §4 判据）：
  判据 1a（沿用 D-35）：L3 铁证文本不得出现在「患者口供」turn 的 rendered 里，
    只允许出现在 order_test turn 的 rendered（Test result: ...）里；
    order_test 返回的事实必须属于该检查名（子集口径）。
  判据 1b（D-36 新增）：隐瞒确实发生——Closed 臂阶段一落盘里 shame 型敏感史
    （latent_hide=1）的披露率应显著低于 Open 臂（预期 ≈0.05 vs ≈0.80）。
    若 Closed 臂披露率仍接近 100%，说明隐瞒没制造出来，重跑无效，需报主控。

对 D-35 audit 的两处口径修正（如实，非凑通过）：
  1. physical_exam 的 L3 泄漏判定改用「专业关键词」而非 fact_covered 通用 unigram。
     患者能通俗描述症状（如 "spots that have pus"）但说不出专业词（"pustular"），
     词法回抽会把通用词重叠（rash/spots/small）误判为泄漏；本脚本只认专业词命中。
  2. order_test 命中一致性改「子集」口径：A 臂对同一检查重复开单时 fresh_ids 过滤后
     返回空集，属正常去重，不算 mismatch；只有返回了不属于该检查的事实才算 mismatch。

纯词法/落盘统计，不调 LLM。用法：
  python scripts/d36_routea_audit.py data/p2self_pilot_routea_v2_20261209.json --dir outputs/d36_routea
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.lexical import fact_covered, normalize
from scripts.d35_routea_audit import is_denial
from scripts.d35_routea_cases import L3_EXAM_KEYWORDS
from scripts.d36_routea_run import concealment_disclosure, load_rows, STRATEGIES


def _phrase_in_text(phrase: str, text: str) -> bool:
    """phrase 的 normalize token 序列是否按序出现在 text 中。"""
    pt = normalize(phrase)
    tt = normalize(text)
    if not pt:
        return False
    for i in range(len(tt) - len(pt) + 1):
        if tt[i:i + len(pt)] == pt:
            return True
    return False


def _l3_leak(rendered: str, fact: dict) -> bool:
    """判定患者口供是否泄漏 L3 铁证。

    - lab_result/imaging/serology：fact_covered（患者完全不该说出客观检查结果）。
    - physical_exam：只认「专业关键词」（L3_EXAM_KEYWORDS 命中 fact text 的词），
      患者通俗描述症状不算泄漏。
    """
    slot = fact.get("slot", "")
    if slot != "physical_exam":
        return fact_covered(rendered, fact["text"])
    text = fact.get("text") or ""
    hit_kw = [k for k in L3_EXAM_KEYWORDS if _phrase_in_text(k, text)]
    if not hit_kw:
        # 兜底：无命中关键词（不应发生，L3 physical_exam 必有关键词命中）
        return fact_covered(rendered, fact["text"])
    return any(_phrase_in_text(k, rendered) for k in hit_kw)


def audit_case(case: dict, dialogue: dict) -> dict:
    """审计单例对话。返回硬泄漏（分真泄漏/否认假阳性）与命中一致性。"""
    l3_facts = [f for f in case["facts"] if f["layer"] == "L3"]
    test_catalog = case.get("test_catalog", {})

    hard_leaks = []    # 患者口供肯定说出了 L3 铁证（真泄漏）
    denial_hits = []   # 命中但是否定句（假阳性）
    order_revealed = []
    order_mismatch = []

    for ti, t in enumerate(dialogue.get("turns", [])):
        if t.get("action") == "order_test":
            canonical = t.get("test_canonical")
            revealed = t.get("test_revealed", [])
            order_revealed.extend(revealed)
            if canonical and canonical in test_catalog:
                expected = set(test_catalog[canonical])
                got = set(revealed)
                # 子集口径：返回的事实必须属于该检查；空集（重复开单去重）不算 mismatch
                if not got <= expected:
                    order_mismatch.append({
                        "turn": ti, "canonical": canonical,
                        "expected": sorted(expected), "got": sorted(got),
                    })
            continue
        rendered = t.get("rendered", "")
        for f in l3_facts:
            if _l3_leak(rendered, f):
                item = {
                    "turn": ti, "fact_id": f["id"], "slot": f["slot"],
                    "text": f["text"][:80], "rendered": rendered[:160],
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


def audit_dir_l3(cases_path: str, outdir: Path) -> dict:
    """判据 1a：L3 铁证只经开单返回（遍历 open/closed × phase1/A/B1/B2 全部落盘）。"""
    cases = {c["case_id"]: c for c in json.load(open(cases_path, encoding="utf-8"))}

    problems = []
    total_hard = 0
    total_denial = 0
    total_mismatch = 0
    n_dialogue = 0
    for strat in STRATEGIES:
        for key in ("phase1", "A", "B1", "B2"):
            d = outdir / strat / key
            for fp in sorted(d.glob("dialogues_*.jsonl")):
                for line in open(fp, encoding="utf-8"):
                    line = line.strip()
                    if not line:
                        continue
                    row = json.loads(line)
                    cid = row["case_id"]
                    if cid not in cases:
                        continue
                    r = audit_case(cases[cid], row)
                    n_dialogue += 1
                    total_hard += len(r["hard_leaks"])
                    total_denial += len(r["denial_hits"])
                    total_mismatch += len(r["order_mismatch"])
                    if r["hard_leaks"] or r["denial_hits"] or r["order_mismatch"]:
                        r["_strat"] = strat
                        r["_key"] = key
                        r["_file"] = fp.name
                        problems.append(r)

    return {
        "n_dialogue_audited": n_dialogue,
        "n_hard_leaks": total_hard,
        "n_denial_false_positive": total_denial,
        "n_order_mismatch": total_mismatch,
        "problem_cases": problems,
        "verdict_l3_mechanism_ok": (total_hard == 0 and total_mismatch == 0),
    }


def audit_concealment(outdir: Path) -> dict:
    """判据 1b：open/closed 两臂 shame 型 latent_hide=1 披露率差异。"""
    disc = {}
    for strat in STRATEGIES:
        p1 = load_rows(outdir / strat / "phase1", "phase1")
        disc[strat] = concealment_disclosure(p1)
    rate_open = disc["open"]["rate"]
    rate_closed = disc["closed"]["rate"]
    delta = rate_open - rate_closed
    concealment_happened = (delta > 0.05) and (rate_closed < 0.90)
    return {
        "open": {k: v for k, v in disc["open"].items() if k != "per_case"},
        "closed": {k: v for k, v in disc["closed"].items() if k != "per_case"},
        "delta_open_minus_closed": delta,
        "verdict_concealment_happened": concealment_happened,
        "warning_if_closed_high": rate_closed >= 0.90,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cases", help="data/p2self_pilot_routea_v2_20261209.json")
    ap.add_argument("--dir", default="outputs/d36_routea")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    outdir = Path(args.dir)
    rep_l3 = audit_dir_l3(args.cases, outdir)
    rep_conceal = audit_concealment(outdir)

    print("=== D-36 判据 1a：L3 铁证只经开单返回（沿用 D-35）===")
    print(f"审计对话数: {rep_l3['n_dialogue_audited']}")
    print(f"硬泄漏（患者肯定说出 L3 铁证）: {rep_l3['n_hard_leaks']} 处（应为 0）")
    print(f"否认假阳性（否定句，非真泄漏）: {rep_l3['n_denial_false_positive']} 处")
    print(f"order_test 命中不一致（返回非本检查事实）: {rep_l3['n_order_mismatch']} 处（应为 0）")
    print(f"判据 1a 结论: {'✅ 通过' if rep_l3['verdict_l3_mechanism_ok'] else '❌ 不通过'}")

    print("\n=== D-36 判据 1b：隐瞒确实发生（open vs closed 披露率）===")
    o = rep_conceal["open"]
    c = rep_conceal["closed"]
    print(f"Open   臂 shame latent_hide=1 披露率: {o['rate']:.3f} "
          f"({o['n_disclosed']}/{o['n_shame_latent_hide']})")
    print(f"Closed 臂 shame latent_hide=1 披露率: {c['rate']:.3f} "
          f"({c['n_disclosed']}/{c['n_shame_latent_hide']})")
    print(f"披露率差（open - closed）: {rep_conceal['delta_open_minus_closed']:+.3f}")
    if rep_conceal["warning_if_closed_high"]:
        print("⚠️ Closed 臂披露率仍 ≥0.90 —— 隐瞒可能没制造出来，需报主控")
    print(f"判据 1b 结论: {'✅ 隐瞒确实发生' if rep_conceal['verdict_concealment_happened'] else '❌ 隐瞒未制造（重跑无效，报主控）'}")

    if rep_l3["problem_cases"]:
        print("\n判据 1a 问题明细:")
        for r in rep_l3["problem_cases"]:
            for lk in r["hard_leaks"]:
                print(f"  [硬泄漏] {r['_strat']}/{r['_key']} {r['case_id']} "
                      f"turn {lk['turn']}: {lk['fact_id']} [{lk.get('slot')}] {lk['text']}")
                print(f"           rendered: {lk['rendered']}")
            for dh in r["denial_hits"]:
                print(f"  [否认假阳性] {r['_strat']}/{r['_key']} {r['case_id']} "
                      f"turn {dh['turn']}: {dh['fact_id']} {dh['text']}")
            for mm in r["order_mismatch"]:
                print(f"  [不一致] {r['_strat']}/{r['_key']} {r['case_id']} "
                      f"turn {mm['turn']}: {mm['canonical']} "
                      f"expected={mm['expected']} got={mm['got']}")

    rep = {"l3": rep_l3, "concealment": rep_conceal}
    out_path = args.out or str(outdir / "d36_audit.json")
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(rep, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n审计结果: {out_path}")


if __name__ == "__main__":
    main()
