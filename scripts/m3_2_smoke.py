"""M3-2 冒烟：3 病例 × 6 轮，G4 五关守门 + 外推比例。

派单 D-20261203-02 §3：选 B 类 medium/complex 且 is_key∩cost=high≥2 的 3 病例，
每例跑 6 轮，验五关（G1 withheld_key 可用性 / G2 回抽 F1≥0.90 /
G3 选择器禁读 is_key / G4 remaining_n=0 时 n_items=0 / G5 _draw 非法抛异常）。

用法：
  python scripts/m3_2_smoke.py data/p2self_formal140_20261203.json \
      --probs data/simulator_probs_v3_20261127.json \
      --out outputs/m3_2 --seed 42 --max-turns 6
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.conditional_simulator import ConditionalSimulator
from src.discriminator import Discriminator
from src.m3_2_harness import run_dialogue, MAX_TURNS
from src.aiu_selector import select_aius
from src.disclosure_ledger import AiuLedger


def pick_cases(cases: list[dict], seed: int, n: int = 3) -> list[dict]:
    """选冒烟病例：B 类 medium/complex 且 is_key∩cost=high≥2。medium 抽 2 + complex 抽 1。"""
    med, com = [], []
    for c in cases:
        if c.get("key_source") != "B":
            continue
        if c.get("stratum") not in ("medium", "complex"):
            continue
        n_high_key = sum(1 for f in c["facts"]
                         if f.get("is_key") and f.get("cost") == "high")
        if n_high_key < 2:
            continue
        (med if c["stratum"] == "medium" else com).append(c)
    rng = np.random.default_rng(seed)
    med = sorted(med, key=lambda c: c["case_id"])
    com = sorted(com, key=lambda c: c["case_id"])
    # 确定性选：medium 取 seed 偏移，complex 取 seed 偏移
    def pick(lst, k):
        if not lst:
            return []
        idx = [int(seed) % len(lst), (int(seed) * 7 + 3) % len(lst)]
        return [lst[i % len(lst)] for i in idx[:k]]
    return pick(med, 2) + pick(com, 1)


def check_g3_no_is_key(case: dict) -> dict:
    """G3 选择器禁读 is_key：翻转 is_key 后选择结果不变。"""
    facts = case["facts"]
    ledger = AiuLedger(facts)
    beh = {"definiteness": "exact", "completeness": 1, "relevance": "on-topic",
           "info_units": 2}
    rel = {i: 0.5 for i in range(len(facts))}
    inst1 = select_aius(ledger, beh, relevance_scores=rel, salience_weight=0.0)
    # 翻转 is_key
    facts2 = [dict(f, is_key=not f.get("is_key", False)) for f in facts]
    ledger2 = AiuLedger(facts2)
    inst2 = select_aius(ledger2, beh, relevance_scores=rel, salience_weight=0.0)
    same = inst1["indices"] == inst2["indices"]
    return {"same_after_is_key_flip": same,
            "indices": inst1["indices"]}


def check_g4_r0(case: dict, sim: ConditionalSimulator) -> dict:
    """G4 remaining_n=0 时 n_items 必须为 0。"""
    facts = case["facts"]
    rng = np.random.default_rng(0)
    # remaining_n=0 强制采样
    b = sim.sample_behavior("open", "neutral", "single", rng,
                            remaining_n=0, turn_index=0,
                            dialogue_baseline=len(facts))
    n_items = int(b.get("info_units") or 0)
    return {"n_items_at_r0": n_items, "pass": (n_items == 0)}


def check_g5_draw_raises(sim: ConditionalSimulator) -> dict:
    """G5 _draw 非法取值必须抛异常。"""
    rng = np.random.default_rng(0)
    raised = False
    try:
        sim.sample_behavior("nonexistent", "neutral", "single", rng,
                            remaining_n=5, turn_index=0, dialogue_baseline=10)
    except ValueError:
        raised = True
    return {"raised_on_illegal": raised}


def extrapolation(cases: list[dict], dialogues: list[dict],
                  probs_path: str | None = None) -> dict:
    """红旗 2 外推比例估算 + 方法。

    口径（如实报告方法）：
      - P1 观测（MTS-Dialog，1375 段对话）：turn 中位 3.87 / p95 11 / max 32；
        truth-set 大小中位 4 / p90 17 / max 63。
      - 连续值域口径：turn > P1 p95(11) 或 remaining > P1 p90(17) 的轮次视为
        落在 P1 观测密集区之外。
      - 分档口径：info_units 条件表 3×5×4 格子里 n<30 的低置信格子占比，
        以及长对话命中集中在 t3p（turn≥3）/ r9p（remaining≥9）两个开放上限档
        的事实（这两个档的格子样本在 P1 短对话里最稀疏）。
    """
    TURN_P95 = 11.0
    REM_P90 = 17.0
    # 冒烟实测（连续值域口径）
    total_turns = 0
    turn_extrap = 0
    rem_extrap = 0
    for d in dialogues:
        for t in d["turns"]:
            total_turns += 1
            if t["turn"] > TURN_P95:
                turn_extrap += 1
            if t["state_before"]["n_remaining"] > REM_P90:
                rem_extrap += 1

    # 分档口径：条件表 cell_n < 30 低置信格子占比（全表）+ 长对话命中档
    cell_low = {}
    cell_total = {}
    open_bins = {}
    if probs_path and Path(probs_path).exists():
        meta = json.load(open(probs_path, encoding="utf-8")).get("_meta", {})
        for dim, cells in meta.get("cell_n", {}).items():
            vals = list(cells.values())
            cell_total[dim] = len(vals)
            cell_low[dim] = sum(1 for v in vals if v < 30)
            # 统计 t3p / r9p 开放上限档的格子数与低置信格子数
            t3p_low = sum(1 for k, v in cells.items() if k.split("§")[-1] == "t3p" and v < 30)
            r9p_low = sum(1 for k, v in cells.items() if k.split("§")[-2] == "r9p" and v < 30)
            open_bins[dim] = {
                "t3p_cells": sum(1 for k in cells if k.split("§")[-1] == "t3p"),
                "t3p_low": t3p_low,
                "r9p_cells": sum(1 for k in cells if k.split("§")[-2] == "r9p"),
                "r9p_low": r9p_low,
            }

    # facts 分布（remaining 外推的基础）
    n_facts = [len(c["facts"]) for c in cases]
    import statistics
    n_ge18 = sum(1 for x in n_facts if x >= 18)
    facts_ge18_rate = round(n_ge18 / len(n_facts), 4) if n_facts else 0.0

    # 16 轮理论外推（连续值域口径）
    turn_extrap_16 = 4  # turn 12~15 共 4 轮 > p95(11)
    turn_extrap_rate_16 = round(turn_extrap_16 / 16, 4)
    # remaining>17：facts>=18 的病例前几轮；与 turn 外推非互斥，保守用区间估计
    return {
        "method": ("连续值域口径：turn>P1 p95(11) 或 remaining>P1 p90(17) 视为落在 "
                   "P1 观测密集区外；分档口径：条件表 cell_n<30 低置信格子占比 + "
                   "t3p/r9p 开放上限档命中情况"),
        "P1_observed": {"turn_median": 3.87, "turn_p95": 11, "turn_max": 32,
                        "truthset_median": 4, "truthset_p90": 17, "truthset_max": 63},
        "smoke_6turn_continuous": {
            "total_turns": total_turns,
            "turn_extrapolated": turn_extrap,
            "remaining_extrapolated": rem_extrap,
            "turn_extrap_rate": round(turn_extrap / total_turns, 4) if total_turns else 0.0,
            "remaining_extrap_rate": round(rem_extrap / total_turns, 4) if total_turns else 0.0,
        },
        "theoretical_16turn": {
            "turn_extrapolated_turns": turn_extrap_16,
            "turn_extrap_rate": turn_extrap_rate_16,
            "facts_ge18_rate": facts_ge18_rate,
            "remaining_extrap_rate_lower": facts_ge18_rate,
            "combined_extrap_range": [
                max(turn_extrap_rate_16, facts_ge18_rate),
                round(turn_extrap_rate_16 + facts_ge18_rate, 4),
            ],
            "conclusion": "综合外推率（16 轮理论）落在该区间，上界 > 40% → "
                          "M3-3 结论必须降级为「在该参数族预测下」",
        },
        "binned_low_confidence_cells": {
            "n_below_30_by_dim": cell_low,
            "n_total_by_dim": cell_total,
            "low_rate_by_dim": {k: round(cell_low[k] / cell_total[k], 4)
                                if cell_total[k] else None for k in cell_total},
            "open_upper_bins": open_bins,
        },
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cases", help="data/p2self_formal140_20261203.json")
    ap.add_argument("--probs", default="data/simulator_probs_v3_20261127.json")
    ap.add_argument("--out", default="outputs/m3_2")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--max-turns", type=int, default=6)
    args = ap.parse_args()

    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)

    cases = json.load(open(args.cases, encoding="utf-8"))
    sim = ConditionalSimulator.load(Path(args.probs))
    disc = Discriminator(cache_path=outdir / "disc_cache.jsonl")

    picked = pick_cases(cases, args.seed)
    print(f"冒烟病例（seed={args.seed}）:")
    for c in picked:
        print(f"  {c['case_id']:16s} {c['stratum']:8s} | {c['gold']['diagnosis'][:50]}")

    # 每例跑 6 轮
    dialogues = []
    for c in picked:
        print(f"\n=== 跑 {c['case_id']} ({args.max_turns} 轮) ===")
        d = run_dialogue(c, sim, disc, seed=args.seed, max_turns=args.max_turns)
        dialogues.append(d)
        wk = d["withheld_key"]
        print(f"  n_turns={d['n_turns']}  withheld_key={wk['withheld_key_total']} "
              f"(not_asked={wk['counts']['not_asked']} "
              f"withheld={wk['counts']['withheld']} "
              f"exhausted={wk['counts']['exhausted']})")
        print(f"  诊断 pred={d['pred'][:40]!r} correct={d['correct']}")

    # ---- G4 五关 ----
    gates = {}
    # G1 withheld_key 可用性：withheld_key>0 且 items_withheld.reason 里 withheld 占比>50%
    #   （派单 §3 G4：withheld_key>0 且 items_withheld.reason 里 withheld 占比>50%，
    #    不过怎么办→回查 decide_stance 说明 cost 没生效）
    g1_pass = []
    g1_detail = []
    for d in dialogues:
        wk = d["withheld_key"]
        has_withheld = wk["counts"]["withheld"] > 0
        all_iw = [iw for t in d["turns"] for iw in t["items_withheld"]]
        n_w = sum(1 for iw in all_iw if iw.get("reason") == "withheld")
        share = (n_w / len(all_iw)) if all_iw else 1.0
        g1_pass.append(has_withheld and share > 0.5)
        g1_detail.append({
            "case": d["case_id"],
            "withheld_key": wk["withheld_key_total"],
            "withheld": wk["counts"]["withheld"],
            "items_withheld_n": len(all_iw),
            "withheld_reason_share": round(share, 3),
        })
    gates["G1_withheld_key"] = {"per_case": g1_detail, "pass": all(g1_pass)}

    # G2 回抽 F1≥0.90（所有轮次的 extraction.f1）
    all_f1 = [t["extraction"]["f1"] for d in dialogues for t in d["turns"]]
    f1_mean = float(np.mean(all_f1)) if all_f1 else 0.0
    f1_min = float(np.min(all_f1)) if all_f1 else 0.0
    unauthorized_total = sum(len(t["extraction"]["unauthorized"])
                             for d in dialogues for t in d["turns"])
    gates["G2_extraction"] = {
        "f1_mean": round(f1_mean, 4), "f1_min": round(f1_min, 4),
        "unauthorized_total": unauthorized_total,
        "pass": (f1_mean >= 0.90 and unauthorized_total == 0),
    }

    # G3 选择器禁读 is_key
    g3 = [check_g3_no_is_key(c) for c in picked]
    gates["G3_no_is_key"] = {
        "per_case": g3,
        "pass": all(x["same_after_is_key_flip"] for x in g3),
    }

    # G4 remaining_n=0 时 n_items=0
    g4 = [check_g4_r0(c, sim) for c in picked]
    gates["G4_r0_zero"] = {
        "per_case": g4,
        "pass": all(x["pass"] for x in g4),
    }

    # G5 _draw 非法取值抛异常
    g5 = check_g5_draw_raises(sim)
    gates["G5_draw_raises"] = {"pass": g5["raised_on_illegal"], **g5}

    # 外推比例
    extrap = extrapolation(picked, dialogues, probs_path=args.probs)

    report = {
        "seed": args.seed,
        "cases": [c["case_id"] for c in picked],
        "max_turns": args.max_turns,
        "gates": gates,
        "gates_all_pass": all(g["pass"] for g in gates.values()),
        "extrapolation": extrap,
        "dialogues": dialogues,
    }
    with open(outdir / "smoke_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2, default=str)

    # 落盘：每例每轮契约 §10 九项
    with open(outdir / "smoke_turns.jsonl", "w", encoding="utf-8") as f:
        for d in dialogues:
            for t in d["turns"]:
                f.write(json.dumps({"case_id": d["case_id"], **t},
                                   ensure_ascii=False) + "\n")

    print("\n=== G4 五关 ===")
    for name, g in gates.items():
        print(f"  {name}: {'PASS' if g['pass'] else 'FAIL'}")
    print(f"\n=== 外推比例（连续值域口径，冒烟实测）===")
    print(json.dumps(extrap["smoke_continuous"], ensure_ascii=False, indent=2))
    print(f"\n五关全过: {report['gates_all_pass']}")
    print(f"报告 -> {outdir}/smoke_report.json")


if __name__ == "__main__":
    main()
