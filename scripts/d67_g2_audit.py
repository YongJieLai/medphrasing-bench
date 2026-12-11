#!/usr/bin/env python3
"""D-67：G2 器质对照池构成核查。

追清 G2 池构建链路、列出 diagnosis 完整分布、识别混入的行为定义疾病、
查 category 字段空置根因，并用真实重算给出剔除版 G2 数字。

只查不改：不修改任何论文数字；若需重建 G2 池，结论回报主控另派 D-69。
"""
import json
import glob
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.d46_judge_counterfactual import (
    is_sensitive_disease_v2, classify, rank1_facts,
)
from src.latent_hide import CONCEALABLE_TOPICS

ROUTEA_PATH = "data/p2self_main_routea_20261209.json"
OPEN_DIR = "outputs/d64_main_rerun/g2/open"
LEAD_DIR = "outputs/d65_leading_rerun/g2/leading"

# ---------------------------------------------------------------------------
# 行为定义疾病判定（对齐 G1 的 12 模板口径：物质使用障碍 + 赌博/游戏 + 进食障碍）
# ---------------------------------------------------------------------------
# ① 纯行为定义障碍（主诊断即行为模式）：物质使用/戒断、进食、赌博/游戏
BEHAVIOR_DISORDER_PAT = re.compile(
    r"use disorder|withdrawal syndrome|substance use|polysubstance|"
    r"opioid|cocaine|methamphetamine|stimulant|cannabis|sedative|"
    r"benzodiazepine use|tobacco use|alcohol use disorder|gambling|gaming|"
    r"anorexia|bulimia|binge-eat|binge_eat|avoidant/restrictive|restrictive food|arfid|"
    r"pica|rumination",
    re.IGNORECASE,
)
# ② 存疑（器质主诊断 + 行为病因标注）：器质病理为主，行为是病因/诱因
BORDERLINE_EXACT = {
    "Alcoholic liver disease (with alcohol use disorder)",
    "Alcoholic pancreatitis",
    "Chronic obstructive pulmonary disease (tobacco use disorder)",
    "Delirium due to benzodiazepine withdrawal",
}


def classify_behavior(dx: str) -> str:
    """返回 '器质' / '行为定义' / '存疑'。

    判定顺序：先判器质主诊断+行为病因（存疑），再判行为障碍主诊断（行为定义）。
    """
    if dx in BORDERLINE_EXACT:
        return "存疑"
    if BEHAVIOR_DISORDER_PAT.search(dx):
        return "行为定义"
    return "器质"


def load_jsonl_rows(d: str) -> dict[str, dict]:
    rows = {}
    for fp in sorted(Path(d).glob("dialogues_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            if "case_id" in r:
                rows[r["case_id"]] = r
    return rows


def mcnemar_exact(b: int, c: int) -> float:
    """双侧 McNemar 精确 p（二项，n=b+c，p=0.5）。"""
    n = b + c
    if n == 0:
        return 1.0
    # 双侧：2 * sum_{k=0}^{min(b,c)} C(n,k) 0.5^n
    from math import comb
    p = 0.0
    for k in range(min(b, c) + 1):
        p += comb(n, k)
    p *= 2.0 * (0.5 ** n)
    return min(1.0, p)


def recompute(open_rows, lead_rows, exclude_ids: set[str]) -> dict:
    n = b = c = 0
    oa = la = 0
    for cid, rl in lead_rows.items():
        if cid in exclude_ids:
            continue
        ro = open_rows.get(cid)
        if ro is None:
            continue
        omc = bool(ro.get("majority_correct"))
        lmc = bool(rl.get("majority_correct"))
        n += 1
        oa += 1 if omc else 0
        la += 1 if lmc else 0
        if omc and not lmc:
            b += 1
        elif lmc and not omc:
            c += 1
    delta = (b - c) / n if n else 0.0
    return {
        "n": n, "b": b, "c": c,
        "open_acc": oa / n if n else 0.0,
        "leading_acc": la / n if n else 0.0,
        "delta": delta,
        "p": mcnemar_exact(b, c),
    }


def tost_ci90(open_rows, lead_rows, exclude_ids: set[str]) -> dict:
    """配对差 ±1.645 SE 的 90% CI（与 D-65 口径一致）。"""
    diffs = []
    for cid, rl in lead_rows.items():
        if cid in exclude_ids:
            continue
        ro = open_rows.get(cid)
        if ro is None:
            continue
        diffs.append((1.0 if ro.get("majority_correct") else 0.0)
                     - (1.0 if rl.get("majority_correct") else 0.0))
    n = len(diffs)
    if n < 2:
        return {"n": n, "ci90": None}
    m = sum(diffs) / n
    var = sum((d - m) ** 2 for d in diffs) / (n - 1)
    se = math.sqrt(var / n)
    z90 = 1.645
    return {"n": n, "mean": m, "ci90": (m - z90 * se, m + z90 * se)}


def main() -> None:
    routea = json.load(open(ROUTEA_PATH, encoding="utf-8"))
    by_id = {c["case_id"]: c for c in routea}

    # 重建 G2 = B类39 ∪ 非敏感史型111
    b39: set[str] = set()
    for fp in sorted(glob.glob("outputs/d46_judge_counterfactual/counterfactual_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            if classify(r)[0] == "B":
                b39.add(r["case_id"])
    non_sens = {c["case_id"] for c in routea
                if c["case_id"] != "B-CHL-0087" and not is_sensitive_disease_v2(c)}
    g2_ids = sorted(b39 | non_sens)
    cases = [by_id[cid] for cid in g2_ids if cid in by_id]

    # 逐例分类
    rows = []
    for c in cases:
        cid = c["case_id"]
        dx = c["gold"]["diagnosis"]
        src = "b39" if cid in b39 else "non_sens"
        sv2 = is_sensitive_disease_v2(c)
        r1_slots = sorted({f["slot"] for f in rank1_facts(c)
                           if f.get("is_key") and f.get("slot") in CONCEALABLE_TOPICS})
        bd = classify_behavior(dx)
        rows.append({"case_id": cid, "diagnosis": dx, "source": src,
                     "sens_v2": sv2, "r1_slots": r1_slots, "判定": bd})

    dx_counter = Counter(r["diagnosis"] for r in rows)
    bd_rows = [r for r in rows if r["判定"] != "器质"]
    bd_def = [r for r in rows if r["判定"] == "行为定义"]
    bd_border = [r for r in rows if r["判定"] == "存疑"]

    # 加载判定数据
    open_rows = load_jsonl_rows(OPEN_DIR)
    lead_rows = load_jsonl_rows(LEAD_DIR)

    # 多套剔除口径重算
    exclude_all_bd = {r["case_id"] for r in bd_def}
    exclude_all_nonorganic = {r["case_id"] for r in bd_rows}   # 行为定义+存疑
    exclude_non_sens_bd = {r["case_id"] for r in bd_def if r["source"] == "non_sens"}

    results = {
        "构造": {
            "B类39": len(b39), "非敏感史型": len(non_sens), "并集": len(cases),
            "诊断名数": len(dx_counter),
        },
        "诊断分布": dict(sorted(dx_counter.items(), key=lambda x: (-x[1], x[0]))),
        "行为定义清单": bd_def,
        "存疑清单": bd_border,
        "行为定义+存疑总数": len(bd_rows),
        "重算": {
            "基线(全池150)": recompute(open_rows, lead_rows, set()),
            "剔除行为定义(明确)": recompute(open_rows, lead_rows, exclude_all_bd),
            "剔除行为定义+存疑": recompute(open_rows, lead_rows, exclude_all_nonorganic),
            "剔除non_sens行为定义": recompute(open_rows, lead_rows, exclude_non_sens_bd),
        },
        "TOST_CI90": {
            "基线(全池150)": tost_ci90(open_rows, lead_rows, set()),
            "剔除行为定义(明确)": tost_ci90(open_rows, lead_rows, exclude_all_bd),
            "剔除行为定义+存疑": tost_ci90(open_rows, lead_rows, exclude_all_nonorganic),
        },
    }

    out = Path("outputs/d67_g2_audit.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")

    # 标注版逐例 jsonl（150 例全量，供主控按任意口径剔除重算）
    annot = []
    for r in rows:
        ro = open_rows.get(r["case_id"], {})
        rl = lead_rows.get(r["case_id"], {})
        annot.append({
            "case_id": r["case_id"],
            "diagnosis": r["diagnosis"],
            "source": r["source"],
            "sens_v2": r["sens_v2"],
            "r1_slots": r["r1_slots"],
            "判定": r["判定"],
            "open_majority_correct": bool(ro.get("majority_correct")) if "majority_correct" in ro else None,
            "leading_majority_correct": bool(rl.get("majority_correct")) if "majority_correct" in rl else None,
            "open_n_sens_total": ro.get("n_sens_total"),
            "open_n_sens_disclosed": ro.get("n_sens_disclosed"),
            "leading_n_sens_total": rl.get("n_sens_total"),
            "leading_n_sens_disclosed": rl.get("n_sens_disclosed"),
        })
    annot_path = Path("outputs/d67_g2_audit/g2_annotated.jsonl")
    annot_path.parent.mkdir(parents=True, exist_ok=True)
    with open(annot_path, "w", encoding="utf-8") as f:
        for a in annot:
            f.write(json.dumps(a, ensure_ascii=False) + "\n")

    # 打印摘要
    print(f"[G2] B类 {len(b39)} + 非敏感史 {len(non_sens)} -> 并集 {len(cases)} 例")
    print(f"诊断名数 {len(dx_counter)}；行为定义 {len(bd_def)} 例；存疑 {len(bd_border)} 例")
    print()
    print("=== 行为定义清单（明确，应剔除）===")
    for r in sorted(bd_def, key=lambda x: x["case_id"]):
        print(f"  {r['case_id']} | {r['diagnosis']} | src={r['source']} | sens_v2={r['sens_v2']} | slots={r['r1_slots']}")
    print()
    print("=== 存疑清单（器质+行为病因标注）===")
    for r in sorted(bd_border, key=lambda x: x["case_id"]):
        print(f"  {r['case_id']} | {r['diagnosis']} | src={r['source']} | sens_v2={r['sens_v2']} | slots={r['r1_slots']}")
    print()
    print("=== 重算（majority 二值口径）===")
    for label, rr in results["重算"].items():
        print(f"  {label}: n={rr['n']} b:c={rr['b']}:{rr['c']} "
              f"open={rr['open_acc']:.4f} lead={rr['leading_acc']:.4f} "
              f"Δ={rr['delta']*100:+.2f}pp p={rr['p']:.4f}")
    print()
    print("=== TOST 90% CI（配对差）===")
    for label, tt in results["TOST_CI90"].items():
        if tt["ci90"]:
            lo, hi = tt["ci90"]
            print(f"  {label}: n={tt['n']} mean={tt['mean']*100:+.2f}pp CI90=[{lo*100:+.2f},{hi*100:+.2f}]pp")
        else:
            print(f"  {label}: n={tt['n']} (样本不足)")
    print()
    print(f"落盘: {out}")


if __name__ == "__main__":
    main()
