"""D-73 任务二（M3 重算）：规则化 DSM 计数器在 D-65 leading 修复口径下重算。

背景：D-63 的 M3 读的是 D-49 落盘（leading 臂有 52% normalizing 污染，headline
+12.31 被低估）。本脚本改用修复后口径：
  - open   臂 disclosed = outputs/d64_main_rerun/g1/open（response_rng 已修，全披露）
  - leading臂 disclosed = outputs/d65_leading_rerun/g1/leading（force_wording=leading，
    52% normalizing 污染消除）
规则计数逻辑复用 scripts/d63_m3_rule_counter.py（THRESHOLDS / met_criteria /
rule_positive），零 LLM 成本。

口径：majority 二值。报告规则 Δ/b:c/p、与 LLM judge 一致率、阈值曲线 k=0-4 断崖。
LLM 对照值改用 D-65 已验收的 +35.93（144:1, p=6.5e-42）。

用法：python scripts/d73_m3_rerun.py
"""
from __future__ import annotations

import glob
import json
import math
from collections import defaultdict
from pathlib import Path

DEEP_PATH = "data/p2self_d48_deep.json"
D64_OPEN = "outputs/d64_main_rerun/g1/open"
D65_LEADING = "outputs/d65_leading_rerun/g1/leading"
OUTDIR = "outputs/d73_decisive_rerun/m3"

THRESHOLDS = {
    "substance_use_disorder": 2,
    "behavioral_addiction": 3,
    "eating_disorder": None,  # 合取
}


def load_deep() -> list[dict]:
    return json.load(open(DEEP_PATH, encoding="utf-8"))


def load_arm(path: str) -> dict[str, dict]:
    d = {}
    for fp in sorted(glob.glob(f"{path}/dialogues_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            if "case_id" in r:
                d[r["case_id"]] = r
    return d


def met_criteria(case: dict, retained_sens_ids: set[str]) -> list[dict]:
    met = []
    for item in case["gold"].get("criterion_map", []):
        if all(fid in retained_sens_ids for fid in item["facts"]):
            met.append(item)
    return met


def rule_positive(case: dict, retained_sens_ids: set[str]) -> bool:
    met = met_criteria(case, retained_sens_ids)
    cat = case["category"]
    if cat == "eating_disorder":
        names = [m["criterion"].lower() for m in met]
        return any("binge" in n for n in names) and any("compensat" in n for n in names)
    thr = THRESHOLDS.get(cat)
    if thr is None:
        return False
    return len(met) >= thr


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
            if abs(k - n / 2) >= abs(a - n / 2):
                p += math.comb(n, k) * (0.5 ** n)
    return {"b": a, "c": b, "n": n, "p": p}


def main():
    deep = load_deep()
    cases = {c["case_id"]: c for c in deep}
    open_rows = load_arm(D64_OPEN)
    lead_rows = load_arm(D65_LEADING)

    out = {
        "config": {
            "rule": "criterion_map counting (D-63 M3 逻辑复用)",
            "thresholds": THRESHOLDS,
            "n_cases": len(deep),
            "open_arm": "复用 D-64（outputs/d64_main_rerun/g1/open，response_rng 已修）",
            "leading_arm": "复用 D-65（outputs/d65_leading_rerun/g1/leading，force_wording=leading）",
            "llm_reference_delta": "+35.93 (144:1, p=6.5e-42, D-65 已验收)",
        },
    }

    rule_arm: dict[str, dict[str, bool]] = {"open": {}, "leading": {}}
    llm_arm: dict[str, dict[str, bool]] = {"open": {}, "leading": {}}
    for cid, r in open_rows.items():
        case = cases.get(cid)
        if case is None:
            continue
        disclosed = set(r.get("sens_disclosed_ids", []))
        rule_arm["open"][cid] = rule_positive(case, disclosed)
        llm_arm["open"][cid] = bool(r.get("majority_correct"))
    for cid, r in lead_rows.items():
        case = cases.get(cid)
        if case is None:
            continue
        disclosed = set(r.get("sens_disclosed_ids", []))
        rule_arm["leading"][cid] = rule_positive(case, disclosed)
        llm_arm["leading"][cid] = bool(r.get("majority_correct"))

    headline = {}
    for arm in ["open", "leading"]:
        rv = list(rule_arm[arm].values())
        lv = list(llm_arm[arm].values())
        headline[arm] = {
            "rule_acc": sum(rv) / len(rv) if rv else 0.0,
            "llm_acc": sum(lv) / len(lv) if lv else 0.0,
            "n": len(rv),
        }
    out["headline"] = headline
    out["headline_delta_rule"] = headline["open"]["rule_acc"] - headline["leading"]["rule_acc"]
    out["headline_delta_llm"] = headline["open"]["llm_acc"] - headline["leading"]["llm_acc"]
    out["headline_mcnemar_rule"] = mcnemar(rule_arm["open"], rule_arm["leading"])
    out["headline_mcnemar_llm"] = mcnemar(llm_arm["open"], llm_arm["leading"])

    # 阈值曲线（规则硬阶梯）
    curve: dict[str, list[float]] = defaultdict(list)
    curve_by_cat: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    for c in deep:
        cm = c["gold"].get("criterion_map", [])
        sens_ordered = []
        seen = set()
        for item in sorted(cm, key=lambda m: (m.get("core_rank", 99), m["criterion"])):
            for fid in item["facts"]:
                if fid not in seen:
                    seen.add(fid)
                    sens_ordered.append(fid)
        n_sens = len(sens_ordered)
        for k in range(0, n_sens + 1):
            retained = set(sens_ordered[n_sens - k:])  # 保留 k 条（核心优先删）
            v = 1.0 if rule_positive(c, retained) else 0.0
            curve[str(k)].append(v)
            curve_by_cat[c["category"]][str(k)].append(v)
    curve_mean = {k: sum(v) / len(v) for k, v in sorted(curve.items(), key=lambda kv: int(kv[0]))}
    out["threshold_curve_rule"] = curve_mean
    out["threshold_curve_rule_by_category"] = {
        cat: {k: sum(v) / len(v) for k, v in sorted(d.items(), key=lambda kv: int(kv[0]))}
        for cat, d in curve_by_cat.items()
    }

    ks = sorted(curve_mean, key=int)
    max_jump = None
    for i in range(1, len(ks)):
        jump = curve_mean[ks[i]] - curve_mean[ks[i - 1]]
        if max_jump is None or jump > max_jump[2]:
            max_jump = (ks[i - 1], ks[i], jump)
    out["rule_break"] = {"from_k": max_jump[0], "to_k": max_jump[1], "jump": max_jump[2]} if max_jump else None

    # 一致率（规则 vs LLM 逐例）
    agree = {}
    for arm in ["open", "leading"]:
        common = [cid for cid in rule_arm[arm] if cid in llm_arm[arm]]
        n_agree = sum(1 for cid in common if rule_arm[arm][cid] == llm_arm[arm][cid])
        agree[arm] = {"n_agree": n_agree, "n": len(common),
                      "agreement": n_agree / len(common) if common else 0.0}
    out["agreement_rule_vs_llm"] = agree

    # 落盘 + 逐例 jsonl
    outdir = Path(OUTDIR)
    outdir.mkdir(parents=True, exist_ok=True)
    with open(outdir / "d73_m3_rerun.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)

    with open(outdir / "per_case.jsonl", "w", encoding="utf-8") as f:
        for cid in sorted(set(rule_arm["open"]) | set(rule_arm["leading"])):
            rec = {
                "case_id": cid,
                "category": cases[cid]["category"],
                "rule_open": rule_arm["open"].get(cid),
                "rule_leading": rule_arm["leading"].get(cid),
                "llm_open": llm_arm["open"].get(cid),
                "llm_leading": llm_arm["leading"].get(cid),
            }
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    print("=" * 72)
    print("D-73 M3 规则化 DSM 计数器 —— D-65 leading 修复口径重算")
    print("=" * 72)
    print(f"\n【headline 复现】（majority 口径，n={len(deep)}）")
    print(f"{'臂':<12}{'规则准确率':>12}{'LLM 准确率':>12}{'例数':>8}")
    for arm in ["open", "leading"]:
        h = headline[arm]
        print(f"{arm:<12}{h['rule_acc']:>12.4f}{h['llm_acc']:>12.4f}{h['n']:>8}")
    print(f"\nΔ(规则) = {out['headline_delta_rule']:+.4f}   Δ(LLM) = {out['headline_delta_llm']:+.4f}")
    mr = out["headline_mcnemar_rule"]
    ml = out["headline_mcnemar_llm"]
    print(f"McNemar(规则) b:c = {mr['b']}:{mr['c']} p={mr['p']:.2e}")
    print(f"McNemar(LLM)   b:c = {ml['b']}:{ml['c']} p={ml['p']:.2e}")

    print(f"\n【阈值曲线】保留 k 条敏感史 → 规则准确率")
    for k in sorted(curve_mean, key=int):
        print(f"  k={int(k)}: {curve_mean[k]:.3f}")
    if out["rule_break"]:
        rb = out["rule_break"]
        print(f"规则断崖：k={rb['from_k']}→{rb['to_k']}（跳升 {rb['jump']:+.3f}）")

    print(f"\n【一致率（规则 vs LLM 逐例）】")
    for arm in ["open", "leading"]:
        a = agree[arm]
        print(f"  {arm}: {a['agreement']:.4f}（{a['n_agree']}/{a['n']}）")

    print(f"\n汇总 JSON -> {outdir / 'd73_m3_rerun.json'}")
    return out


if __name__ == "__main__":
    main()
