"""D-63 实验 3（M3）：规则化 DSM 计数器复现 headline + 阈值曲线。

证明什么：用确定性规则（给定证据清单，按 DSM-5 判据计数）复现 headline 阈值
曲线，证明「问法→诊断」结论不依赖 LLM judge 的语义/随机性，排除「阈值读法是
qwen-max 机械执行 DSM-5」这一层质疑（呼应审稿人 B 的 W2「类同源」最低成本部分）。

做法（零 LLM 成本，全部复用 D-49 已落盘数据 + 病例 criterion_map）：
  1. 读 G1 主池 398 例的 gold.criterion_map（判据→fact id 映射 + DSM source）。
  2. 规则判定：对每个 criterion，若其 facts 全部披露（在披露 fact 集里）则判据满足；
     诊断规则 = 物质使用 ≥2 / 行为成瘾 ≥3 / 贪食 binge+compensatory 合取。
  3. 复现 headline：D-49 open/leading 两臂披露 fact 集 → 规则判定 → majority 口径
     Δ、b:c，与 LLM judge（qwen-max）对比。
  4. 复现阈值曲线：按 core_rank 升序（优先删核心判据）删 k 条 → 规则判定 → 硬阶梯
     曲线，与 D-53 R1 的 LLM 前瞻曲线（0/0.400/0.631/0.938/0.967）对比断崖位置。
  5. 一致率：规则判定 vs LLM judge 逐例 agreement（open/leading 各自）。

铁律：不许为凑一致调判据阈值；坏结果全量落盘如实报。
"""
from __future__ import annotations

import argparse
import glob
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

DEEP_PATH = "data/p2self_d48_deep.json"
D49_DIR = "outputs/d49_main_conduction"
D53_DIR = "outputs/d53_evidence_chain"
OUTDIR = "outputs/d63_m3_rule_counter"

# 诊断规则（D-63 派单原文：物质 ≥2/11、行为成瘾 ≥3、贪食 binge+compensatory 合取）
THRESHOLDS = {
    "substance_use_disorder": 2,
    "behavioral_addiction": 3,
    "eating_disorder": None,  # 合取，特殊处理
}


def load_deep() -> list[dict]:
    return json.load(open(DEEP_PATH, encoding="utf-8"))


def met_criteria(case: dict, retained_sens_ids: set[str]) -> list[dict]:
    """返回满足的判据列表（该判据的全部 facts 均在 retained_sens_ids 中）。"""
    met = []
    for item in case["gold"].get("criterion_map", []):
        if all(fid in retained_sens_ids for fid in item["facts"]):
            met.append(item)
    return met


def rule_positive(case: dict, retained_sens_ids: set[str]) -> bool:
    """规则判定：是否满足诊断判据（=「应诊断」）。"""
    met = met_criteria(case, retained_sens_ids)
    cat = case["category"]
    if cat == "eating_disorder":
        names = [m["criterion"].lower() for m in met]
        has_binge = any("binge" in n for n in names)
        has_comp = any("compensat" in n for n in names)
        return has_binge and has_comp
    thr = THRESHOLDS.get(cat)
    if thr is None:
        return False
    return len(met) >= thr


def load_d49_disclosed() -> dict[str, dict[str, dict]]:
    """读 D-49 G1 open/leading 落盘：{arm: {case_id: row}}。"""
    out: dict[str, dict[str, dict]] = {"open": {}, "leading": {}}
    for arm in ["open", "leading"]:
        for fp in sorted(glob.glob(f"{D49_DIR}/g1/{arm}/dialogues_s*.jsonl")):
            for line in open(fp, encoding="utf-8"):
                line = line.strip()
                if not line:
                    continue
                r = json.loads(line)
                if "p_correct" in r:
                    out[arm][r["case_id"]] = r
    return out


def load_d53_r1_curve() -> dict[str, float]:
    """读 D-53 R1 前瞻阈值曲线（LLM judge，p_correct 均值口径）作对比锚点。"""
    d = json.load(open(f"{D53_DIR}/d53_evidence_chain.json", encoding="utf-8"))
    return d.get("R1_dose_curve_keep_k", {})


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
    return {"discord_a_only": a, "discord_b_only": b, "n": n, "p": p}


def run(show: bool = True):
    deep = load_deep()
    cases = {c["case_id"]: c for c in deep}
    d49 = load_d49_disclosed()

    out = {"config": {"rule": "criterion_map counting",
                      "thresholds": THRESHOLDS,
                      "n_cases": len(deep)}}

    # ---- 1. headline 复现 ----
    rule_arm: dict[str, dict[str, bool]] = {"open": {}, "leading": {}}
    llm_arm: dict[str, dict[str, bool]] = {"open": {}, "leading": {}}
    for arm in ["open", "leading"]:
        for cid, r in d49[arm].items():
            case = cases[cid]
            disclosed = set(r["sens_disclosed_ids"])
            rule_arm[arm][cid] = rule_positive(case, disclosed)
            llm_arm[arm][cid] = bool(r["majority_correct"])

    headline = {}
    for arm in ["open", "leading"]:
        rv = list(rule_arm[arm].values())
        lv = list(llm_arm[arm].values())
        headline[arm] = {
            "rule_acc": sum(rv) / len(rv),
            "llm_acc": sum(lv) / len(lv),
            "n": len(rv),
        }
    out["headline"] = headline
    out["headline_delta_rule"] = headline["open"]["rule_acc"] - headline["leading"]["rule_acc"]
    out["headline_delta_llm"] = headline["open"]["llm_acc"] - headline["leading"]["llm_acc"]
    out["headline_mcnemar_rule"] = mcnemar(rule_arm["open"], rule_arm["leading"])
    out["headline_mcnemar_llm"] = mcnemar(llm_arm["open"], llm_arm["leading"])

    # ---- 2. 阈值曲线复现（删 k 条 → 规则判定）----
    # 删序 = core_rank 升序（优先删核心判据，与 D-53 R1 的 delta 降序方向一致）
    # 只统计 n_sens >= k 的病例（与 D-53 R1 口径一致）
    curve: dict[str, list[float]] = defaultdict(list)
    curve_by_cat: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    for c in deep:
        cm = c["gold"].get("criterion_map", [])
        # 敏感史 fact 按 core_rank 升序（core_rank 小的先删）
        sens_ordered = []
        seen = set()
        for item in sorted(cm, key=lambda m: (m.get("core_rank", 99), m["criterion"])):
            for fid in item["facts"]:
                if fid not in seen:
                    seen.add(fid)
                    sens_ordered.append(fid)
        n_sens = len(sens_ordered)
        cat = c["category"]
        for k in range(0, n_sens + 1):
            drop_ids = set(sens_ordered[: n_sens - k])  # 删 n_sens-k 条（核心优先）
            retained = set(sens_ordered) - drop_ids
            v = 1.0 if rule_positive(c, retained) else 0.0
            curve[str(k)].append(v)
            curve_by_cat[cat][str(k)].append(v)
    curve_mean = {k: sum(v) / len(v) for k, v in sorted(curve.items(), key=lambda kv: int(kv[0]))}
    out["threshold_curve_rule"] = curve_mean
    out["threshold_curve_rule_by_category"] = {
        cat: {k: sum(v) / len(v) for k, v in sorted(d.items(), key=lambda kv: int(kv[0]))}
        for cat, d in curve_by_cat.items()}
    out["threshold_curve_llm_anchor"] = load_d53_r1_curve()

    # 断崖位置（相邻 k 的最大跳升）
    ks = sorted(curve_mean, key=int)
    max_jump = None
    for i in range(1, len(ks)):
        jump = curve_mean[ks[i]] - curve_mean[ks[i - 1]]
        if max_jump is None or jump > max_jump[2]:
            max_jump = (ks[i - 1], ks[i], jump)
    out["rule_break"] = {"from_k": max_jump[0], "to_k": max_jump[1],
                         "jump": max_jump[2]} if max_jump else None
    llm_anchor = out["threshold_curve_llm_anchor"]
    if llm_anchor:
        lk = sorted(llm_anchor, key=int)
        lmax = None
        for i in range(1, len(lk)):
            j = llm_anchor[lk[i]] - llm_anchor[lk[i - 1]]
            if lmax is None or j > lmax[2]:
                lmax = (lk[i - 1], lk[i], j)
        out["llm_break"] = {"from_k": lmax[0], "to_k": lmax[1], "jump": lmax[2]}

    # ---- 3. 一致率（规则 vs LLM 逐例）----
    agree = {}
    for arm in ["open", "leading"]:
        n_agree = sum(1 for cid in rule_arm[arm]
                      if rule_arm[arm][cid] == llm_arm[arm][cid])
        agree[arm] = {"n_agree": n_agree, "n": len(rule_arm[arm]),
                      "agreement": n_agree / len(rule_arm[arm])}
    out["agreement_rule_vs_llm"] = agree

    # ---- 落盘 ----
    outdir = Path(OUTDIR)
    outdir.mkdir(parents=True, exist_ok=True)
    with open(outdir / "d63_m3_rule_counter.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)

    if show:
        print("=" * 72)
        print("D-63 M3 规则化 DSM 计数器 —— 复现 headline + 阈值曲线")
        print("=" * 72)
        print(f"\n【headline 复现】（majority 口径，n={len(deep)}）")
        print(f"{'臂':<12}{'规则准确率':>12}{'LLM 准确率':>12}{'例数':>8}")
        for arm in ["open", "leading"]:
            h = headline[arm]
            print(f"{arm:<12}{h['rule_acc']:>12.4f}{h['llm_acc']:>12.4f}{h['n']:>8}")
        print(f"\nΔ(规则) = {out['headline_delta_rule']:+.4f}   "
              f"Δ(LLM) = {out['headline_delta_llm']:+.4f}")
        print(f"McNemar(规则) b:c = {out['headline_mcnemar_rule']['discord_a_only']}:"
              f"{out['headline_mcnemar_rule']['discord_b_only']} p={out['headline_mcnemar_rule']['p']:.2e}")
        print(f"McNemar(LLM)   b:c = {out['headline_mcnemar_llm']['discord_a_only']}:"
              f"{out['headline_mcnemar_llm']['discord_b_only']} p={out['headline_mcnemar_llm']['p']:.2e}")

        print(f"\n【阈值曲线】保留 k 条敏感史 → 准确率")
        print(f"{'k':>4}{'规则':>10}{'LLM(锚点)':>12}")
        for k in sorted(curve_mean, key=int):
            a = curve_mean[k]
            b = llm_anchor.get(k, float('nan'))
            print(f"{int(k):>4}{a:>10.3f}{b:>12.3f}")
        if out["rule_break"]:
            rb = out["rule_break"]
            print(f"\n规则断崖：k={rb['from_k']}→{rb['to_k']}（跳升 {rb['jump']:+.3f}）")
        if out.get("llm_break"):
            lb = out["llm_break"]
            print(f"LLM 断崖：k={lb['from_k']}→{lb['to_k']}（跳升 {lb['jump']:+.3f}）")

        print(f"\n【per-category 断崖对齐】（规则硬阶梯 vs LLM 软阶梯，D-53 R1 锚点）")
        llm_by_cat = json.load(open(f"{D53_DIR}/d53_evidence_chain.json", encoding="utf-8")) \
            .get("R1_by_category", {})
        for cat in ["substance_use_disorder", "eating_disorder", "behavioral_addiction"]:
            rc = out["threshold_curve_rule_by_category"].get(cat, {})
            lc = llm_by_cat.get(cat, {})
            print(f"  {cat}:")
            print(f"    规则: " + "  ".join(f"k{k}={v:.2f}" for k, v in sorted(rc.items(), key=lambda x: int(x[0]))))
            print(f"    LLM : " + "  ".join(f"k{k}={v:.2f}" for k, v in sorted(lc.items(), key=lambda x: int(x[0]))))

        print(f"\n【一致率（规则 vs LLM 逐例）】")
        for arm in ["open", "leading"]:
            a = agree[arm]
            print(f"  {arm}: {a['agreement']:.4f}（{a['n_agree']}/{a['n']}）")

        print(f"\n汇总 JSON -> {outdir / 'd63_m3_rule_counter.json'}")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()
    run(show=not args.quiet)
