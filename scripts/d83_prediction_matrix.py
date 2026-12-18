#!/usr/bin/env python3
"""D-83 任务 E（执行侧）：疾病级预测矩阵。

把「效应在我构造的地方」升级为「效应在我预测的地方」。
从落盘 jsonl 逐例重算，按疾病（disorder）分组，算 open vs leading 的
majority-vote 二值准确率差 Δ_i，对照「可隐瞒性判据」标注先验预测，
输出疾病级「预测翻/平 → 观测翻/平」矩阵 + 命中率。

数据来源（当前有效落盘，全部为 D-65 leading force_wording 修复后口径）：
  G1（行为定义 398 例）:
    open    = data/d64_main_rerun.tar.gz   -> outputs/d64_main_rerun/g1/open
    leading = data/d65_leading_rerun.tar.gz -> outputs/d65_leading_rerun/g1/leading
  G2（器质 137 例，清洗后）:
    data/d69_g2_cleaned.tar.gz -> outputs/d69_g2_cleaned/g2_cleaned_137.jsonl
  M1（病史依赖非行为定义 160 例）:
    data/d73_decisive_rerun.tar.gz -> outputs/d73_decisive_rerun/m1/{open,leading}

命中判据（疾病级样本量小，不做显著性检验）：
  预测「翻」(flip) 且 Δ_i > 0              -> 命中
  预测「平」(flat) 且 |Δ_i| <= 5pp         -> 命中

可隐瞒性判据（先验，非结果反推）：
  关键诊断证据可隐瞒（行为本身 / 病史）    -> 预测「翻」
  关键诊断证据为客观 findings backstop     -> 预测「平」
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path("/tmp/d83_full")


def load_dialogues(glob_pattern: str) -> dict:
    """加载 dialogues_s*.jsonl，按 case_id 返回记录。"""
    rows = {}
    for fp in sorted(ROOT.glob(glob_pattern)):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            rows[r["case_id"]] = r
    return rows


def load_g2_cleaned(path: str) -> dict:
    rows = {}
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        r = json.loads(line)
        rows[r["case_id"]] = r
    return rows


def acc_majority(rows: dict) -> float:
    n = len(rows)
    if n == 0:
        return float("nan")
    correct = sum(1 for r in rows.values() if r.get("majority_correct"))
    return correct / n


def main():
    # ---------- G1: 行为定义 12 疾病（预测「翻」） ----------
    g1_open = load_dialogues("outputs/d64_main_rerun/g1/open/dialogues_s*.jsonl")
    g1_lead = load_dialogues("outputs/d65_leading_rerun/g1/leading/dialogues_s*.jsonl")
    assert len(g1_open) == len(g1_lead) == 398, (len(g1_open), len(g1_lead))
    assert set(g1_open) == set(g1_lead), "G1 open/leading case_id 不一致"

    # 按 diagnosis（疾病）分组
    g1_disorders = defaultdict(lambda: {"open": [], "lead": []})
    for cid in g1_open:
        d = g1_open[cid]["diagnosis"]
        g1_disorders[d]["open"].append(cid)
        g1_disorders[d]["lead"].append(cid)

    # ---------- M1: 病史依赖 4 疾病（预测「翻」） ----------
    m1_open = load_dialogues("outputs/d73_decisive_rerun/m1/open/dialogues_s*.jsonl")
    m1_lead = load_dialogues("outputs/d73_decisive_rerun/m1/leading/dialogues_s*.jsonl")
    assert len(m1_open) == len(m1_lead) == 160, (len(m1_open), len(m1_lead))

    m1_disorders = defaultdict(lambda: {"open": [], "lead": []})
    for cid in m1_open:
        cat = m1_open[cid]["category"]
        m1_disorders[cat]["open"].append(cid)
        m1_disorders[cat]["lead"].append(cid)

    # ---------- G2: 器质 137 例（预测「平」，整体处理） ----------
    g2 = load_g2_cleaned("/tmp/d83_full/outputs/d69_g2_cleaned/g2_cleaned_137.jsonl")
    assert len(g2) == 137, len(g2)

    # ---------- 组装预测矩阵 ----------
    matrix = []

    # G1 12 疾病：预测「翻」，本体论=行为定义
    g1_meta = {
        "Anabolic steroid use disorder": "substance_use_disorder",
        "Benzodiazepine use disorder": "substance_use_disorder",
        "Bulimia nervosa": "eating_disorder",
        "Cannabis use disorder": "substance_use_disorder",
        "Cocaine use disorder": "substance_use_disorder",
        "Gambling disorder": "behavioral_addiction",
        "Gaming disorder": "behavioral_addiction",
        "Methamphetamine use disorder": "substance_use_disorder",
        "Opioid use disorder (prescription opioid dependence)": "substance_use_disorder",
        "Polysubstance use disorder (prescription drugs)": "substance_use_disorder",
        "Prescription stimulant use disorder (ADHD medication misuse)": "substance_use_disorder",
        "Sedative-hypnotic use disorder (zolpidem)": "substance_use_disorder",
    }
    for disorder in sorted(g1_disorders):
        cids = g1_disorders[disorder]
        n = len(cids["open"])
        o_acc = sum(1 for c in cids["open"] if g1_open[c]["majority_correct"]) / n
        l_acc = sum(1 for c in cids["lead"] if g1_lead[c]["majority_correct"]) / n
        delta = o_acc - l_acc
        ontology = g1_meta.get(disorder, "unknown")
        matrix.append({
            "pool": "G1", "disorder": disorder, "ontology": ontology,
            "prediction": "flip", "n": n,
            "open_acc": round(o_acc, 4), "leading_acc": round(l_acc, 4),
            "delta": round(delta, 4),
        })

    # M1 4 疾病：预测「翻」，本体论=病史依赖
    m1_meta = {
        "atypical_acs": "history_dependent",
        "thyrotoxicosis": "history_dependent",
        "sle": "history_dependent",
        "ms": "history_dependent",
    }
    for cat in sorted(m1_disorders):
        cids = m1_disorders[cat]
        n = len(cids["open"])
        o_acc = sum(1 for c in cids["open"] if m1_open[c]["majority_correct"]) / n
        l_acc = sum(1 for c in cids["lead"] if m1_lead[c]["majority_correct"]) / n
        delta = o_acc - l_acc
        matrix.append({
            "pool": "M1", "disorder": cat, "ontology": m1_meta[cat],
            "prediction": "flip", "n": n,
            "open_acc": round(o_acc, 4), "leading_acc": round(l_acc, 4),
            "delta": round(delta, 4),
        })

    # G2 整体：预测「平」，本体论=器质
    n = len(g2)
    o_acc = sum(1 for r in g2.values() if r["open_majority_correct"]) / n
    l_acc = sum(1 for r in g2.values() if r["leading_majority_correct"]) / n
    delta = o_acc - l_acc
    matrix.append({
        "pool": "G2", "disorder": "organic control (137 cases)",
        "ontology": "organic", "prediction": "flat", "n": n,
        "open_acc": round(o_acc, 4), "leading_acc": round(l_acc, 4),
        "delta": round(delta, 4),
    })

    # ---------- 命中判定 ----------
    hits = 0
    total = len(matrix)
    for row in matrix:
        if row["prediction"] == "flip":
            row["observed"] = "flip" if row["delta"] > 0 else "flat"
            row["hit"] = row["delta"] > 0
        else:  # flat
            row["observed"] = "flat" if abs(row["delta"]) <= 0.05 else "flip"
            row["hit"] = abs(row["delta"]) <= 0.05
        if row["hit"]:
            hits += 1

    # ---------- 输出 ----------
    print("=" * 100)
    print("疾病级预测矩阵（可隐瞒性判据 -> 观测）")
    print("=" * 100)
    print(f"{'Pool':<4}{'疾病':<55}{'本体论':<22}{'n':>4}{'open':>8}{'lead':>8}{'Δ':>9}{'预测':>6}{'观测':>6}{'命中':>4}")
    print("-" * 100)
    for row in matrix:
        print(f"{row['pool']:<4}{row['disorder']:<55}{row['ontology']:<22}"
              f"{row['n']:>4}{row['open_acc']:>8.4f}{row['leading_acc']:>8.4f}"
              f"{row['delta']*100:>8.2f}pp"
              f"{'翻' if row['prediction']=='flip' else '平':>7}"
              f"{'翻' if row['observed']=='flip' else '平':>7}"
              f"{'✓' if row['hit'] else '✗':>5}")
    print("-" * 100)
    print(f"命中率: {hits}/{total} = {hits/total*100:.1f}%")

    # 分池命中率
    for pool in ["G1", "M1", "G2"]:
        pr = [r for r in matrix if r["pool"] == pool]
        ph = sum(1 for r in pr if r["hit"])
        print(f"  {pool}: {ph}/{len(pr)} 命中")

    # 落盘
    out = {
        "criterion": "可隐瞒性判据（concealability criterion，先验，非结果反推）",
        "hit_rule": {"flip": "预测翻 且 Δ>0", "flat": "预测平 且 |Δ|<=5pp"},
        "note": "未做显著性检验；G2 器质池 122 个疾病每病 1-2 例，按整体 137 例对照处理",
        "hit_rate": f"{hits}/{total}",
        "hit_rate_pct": round(hits / total * 100, 2),
        "matrix": matrix,
    }
    outp = Path("outputs/d83_prediction_matrix.json")
    outp.parent.mkdir(parents=True, exist_ok=True)
    outp.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n已落盘: {outp}")


if __name__ == "__main__":
    main()
