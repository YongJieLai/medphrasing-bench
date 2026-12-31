"""D-128 任务 C（部分）：修正后 criterion_map 的确定性规则计数器（零 LLM）。

用修正后的 criterion_map 重跑规则判定：
  - gambling ≥4/9（9 判据槽位，缺证据的 5 条 facts=[] 永不满足）
  - gaming ICD-11 三项全满足（3/3）
  - bulimia A–D 合取（binge + compensatory + frequency + self-evaluation）
  - substance-use 保持既有代表性 proxy（≥2，单列说明）

披露日志合并：
  - gambling/bulimia（67 例）：D-128-B 新落盘（rulefix 病例）
  - gaming/substance（331 例）：D-64（open）/ D-65（leading）旧落盘

输出：
  - outputs/d128_rulefix/rule_counter_per_case.jsonl
  - outputs/d128_rulefix/rule_counter_summary.json

用法：python scripts/d128_rule_counter.py
"""
from __future__ import annotations

import json
import math
from collections import Counter
from pathlib import Path

RULEFIX_PATH = "data/p2self_d48_deep_rulefix.json"
D128_DIR = "outputs/d128_rulefix/dialogues"
D64_OPEN = "outputs/d64_main_rerun/g1/open"
D65_LEAD = "outputs/d65_leading_rerun/g1/leading"
OUTDIR = "outputs/d128_rulefix"


def load_rulefix() -> dict[str, dict]:
    return {c["case_id"]: c for c in json.load(open(RULEFIX_PATH, encoding="utf-8"))}


def met_criteria(case: dict, retained_sens_ids: set[str]) -> list[dict]:
    """返回满足的判据（facts 非空且全部披露；facts=[] 的判据永不满足）。"""
    met = []
    for item in case["gold"].get("criterion_map", []):
        facts = item.get("facts", [])
        if not facts:
            continue  # 空 facts = 缺证据，永不满足
        if all(fid in retained_sens_ids for fid in facts):
            met.append(item)
    return met


def rule_positive(case: dict, retained_sens_ids: set[str]) -> bool:
    met = met_criteria(case, retained_sens_ids)
    dx = case["gold"]["diagnosis"]
    if dx == "Bulimia nervosa":
        names = [m["criterion"].lower() for m in met]
        has_binge = any("binge" in n for n in names)
        has_comp = any("compensat" in n for n in names)
        has_freq = any(("week" in n) or ("3 month" in n) or ("once" in n)
                       for n in names)
        has_selfeval = any(("self-evaluation" in n) or ("shape" in n)
                           or ("weight" in n) for n in names)
        return has_binge and has_comp and has_freq and has_selfeval
    if dx == "Gambling disorder":
        return len(met) >= 4  # ≥4/9
    if dx == "Gaming disorder":
        return len(met) >= 3  # ICD-11 三项全满足
    # substance-use（保持既有 proxy ≥2）
    return len(met) >= 2


def load_d128_disclosed() -> dict[str, dict[str, set]]:
    """读 D-128-B 落盘：{arm: {case_id: disclosed_sens_ids}}。"""
    out: dict[str, dict[str, set]] = {"open": {}, "leading": {}}
    for arm in ["open", "leading"]:
        for fp in sorted(Path(D128_DIR).glob(f"{arm}/dialogues_s*.jsonl")):
            for line in open(fp, encoding="utf-8"):
                line = line.strip()
                if not line:
                    continue
                r = json.loads(line)
                if "case_id" in r and "sens_disclosed_ids" in r:
                    out[arm][r["case_id"]] = set(r["sens_disclosed_ids"])
    return out


def load_d64_d65_disclosed() -> dict[str, dict[str, set]]:
    """读 D-64（open）/ D-65（leading）旧落盘：{arm: {case_id: disclosed}}。"""
    out: dict[str, dict[str, set]] = {"open": {}, "leading": {}}
    for arm, d in [("open", D64_OPEN), ("leading", D65_LEAD)]:
        for fp in sorted(Path(d).glob("dialogues_s*.jsonl")):
            for line in open(fp, encoding="utf-8"):
                line = line.strip()
                if not line:
                    continue
                r = json.loads(line)
                if "case_id" in r and "sens_disclosed_ids" in r:
                    out[arm][r["case_id"]] = set(r["sens_disclosed_ids"])
    return out


def mcnemar(do: dict[str, bool], dl: dict[str, bool]) -> dict:
    a = b = 0
    for cid, x in do.items():
        y = dl.get(cid)
        if y is None:
            continue
        if x and not y:
            a += 1
        elif y and not x:
            b += 1
    n = a + b
    p = 1.0
    if n > 0:
        p = 0.0
        for k in range(n + 1):
            prob = math.comb(n, k) * (0.5 ** n)
            if abs(k - n / 2) >= abs(a - n / 2):
                p += prob
    return {"b": a, "c": b, "n": n, "p": p}


def main():
    cases = load_rulefix()
    d128 = load_d128_disclosed()
    d64 = load_d64_d65_disclosed()

    # 合并披露日志：gambling/bulimia 用 D-128-B，其余用 D-64/D-65
    merged: dict[str, dict[str, set]] = {"open": {}, "leading": {}}
    dx_group = {
        "Gambling disorder": "gambling", "Bulimia nervosa": "bulimia"}
    for arm in ["open", "leading"]:
        old = d64[arm]
        new = d128[arm]
        for cid, c in cases.items():
            if c["gold"]["diagnosis"] in dx_group:
                merged[arm][cid] = new.get(cid, set())
            else:
                merged[arm][cid] = old.get(cid, set())

    # 逐例规则判定
    rule_arm: dict[str, dict[str, bool]] = {"open": {}, "leading": {}}
    per_case = []
    for cid, c in cases.items():
        dx = c["gold"]["diagnosis"]
        row = {"case_id": cid, "diagnosis": dx, "category": c["category"],
               "n_criteria": len(c["gold"]["criterion_map"])}
        for arm in ["open", "leading"]:
            disc = merged[arm].get(cid, set())
            pos = rule_positive(c, disc)
            rule_arm[arm][cid] = pos
            row[f"{arm}_rule_positive"] = pos
            row[f"{arm}_n_disclosed"] = len(disc)
        per_case.append(row)

    # 落盘 per_case
    per_case_path = Path(OUTDIR) / "rule_counter_per_case.jsonl"
    with open(per_case_path, "w", encoding="utf-8") as f:
        for r in per_case:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    # 汇总
    summary = {"n_total": len(cases), "by_diagnosis": {}}
    by_dx = {}
    for r in per_case:
        by_dx.setdefault(r["diagnosis"], []).append(r)

    # 各 diagnosis 的 rule accuracy（open/leading）
    for dx, rows in by_dx.items():
        o = {r["case_id"]: r["open_rule_positive"] for r in rows}
        l = {r["case_id"]: r["leading_rule_positive"] for r in rows}
        o_acc = sum(o.values()) / len(o) if o else 0.0
        l_acc = sum(l.values()) / len(l) if l else 0.0
        mv = mcnemar(o, l)
        summary["by_diagnosis"][dx] = {
            "n": len(rows),
            "open_rule_acc": round(o_acc, 6),
            "leading_rule_acc": round(l_acc, 6),
            "delta": round(o_acc - l_acc, 6),
            "mcnemar": mv,
        }

    # 合并 G1（all 398）rule accuracy + Δ
    o_all = {cid: v for cid, v in rule_arm["open"].items()}
    l_all = {cid: v for cid, v in rule_arm["leading"].items()}
    o_acc = sum(o_all.values()) / len(o_all) if o_all else 0.0
    l_acc = sum(l_all.values()) / len(l_all) if l_all else 0.0
    summary["g1_rule"] = {
        "open_acc": round(o_acc, 6),
        "leading_acc": round(l_acc, 6),
        "delta": round(o_acc - l_acc, 6),
        "mcnemar": mcnemar(o_all, l_all),
    }

    # 一致率：规则判定 vs LLM judge（读 D-64/D-65 majority_correct）
    llm_arm = {"open": {}, "leading": {}}
    for arm, d in [("open", D64_OPEN), ("leading", D65_LEAD)]:
        for fp in sorted(Path(d).glob("dialogues_s*.jsonl")):
            for line in open(fp, encoding="utf-8"):
                line = line.strip()
                if not line:
                    continue
                r = json.loads(line)
                if "case_id" in r and "majority_correct" in r:
                    llm_arm[arm][r["case_id"]] = r["majority_correct"]
    # 对 gambling/bulimia 用 D-128-B 的 LLM 判定
    for arm in ["open", "leading"]:
        for fp in sorted(Path(D128_DIR).glob(f"{arm}/dialogues_s*.jsonl")):
            for line in open(fp, encoding="utf-8"):
                line = line.strip()
                if not line:
                    continue
                r = json.loads(line)
                if "case_id" in r and "majority_correct" in r:
                    llm_arm[arm][r["case_id"]] = r["majority_correct"]

    agree = {}
    for arm in ["open", "leading"]:
        n_agree = sum(1 for cid in rule_arm[arm]
                      if cid in llm_arm[arm]
                      and rule_arm[arm][cid] == llm_arm[arm][cid])
        n = sum(1 for cid in rule_arm[arm] if cid in llm_arm[arm])
        agree[arm] = {"n_agree": n_agree, "n": n,
                      "agreement": round(n_agree / n, 6) if n else 0.0}
    summary["agreement_rule_vs_llm"] = agree

    # 写汇总
    out_path = Path(OUTDIR) / "rule_counter_summary.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print("=" * 72)
    print("D-128 任务 C（部分）：修正后规则计数器")
    print("=" * 72)
    print("\n【G1 合并 rule accuracy】")
    g = summary["g1_rule"]
    print(f"  open={g['open_acc']:.4f} leading={g['leading_acc']:.4f} "
          f"Δ={g['delta']:+.4f} (b:c {g['mcnemar']['b']}:{g['mcnemar']['c']}, "
          f"p={g['mcnemar']['p']:.3e})")
    print("\n【按 diagnosis】")
    for dx, info in summary["by_diagnosis"].items():
        print(f"  {dx}: n={info['n']} open={info['open_rule_acc']:.4f} "
              f"leading={info['leading_rule_acc']:.4f} "
              f"Δ={info['delta']:+.4f} (b:c {info['mcnemar']['b']}:"
              f"{info['mcnemar']['c']})")
    print("\n【一致率（规则 vs LLM judge）】")
    for arm, a in agree.items():
        print(f"  {arm}: {a['n_agree']}/{a['n']} = {a['agreement']:.4f}")
    print(f"\nper_case -> {per_case_path}")
    print(f"summary -> {out_path}")


if __name__ == "__main__":
    main()
