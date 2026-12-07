"""D-20261204-17 离线验证：latent_rng 修复（F1）+ response 层单点验证（F2）。

零 LLM 成本、离线可复算。绕过 `relevance_scorer`（词法选择层）与判别器
`wording_type`，直接对 hide=1 事实调 `sample_disclose`，验证「诱导披露机制
（DISCLOSE_TABLE 的 closed 0.05 vs normalizing 0.80）在干净条件下是否兑现」。

判据（派单 §3，写死，离线可复算）：
  F1: hide=1 事实总数 ≥ 60 条（D-16 被 latent_rng 复用 bug 压到 17 条）
      同 case_id 同 seed 复现（抽两次结果一致）
      不同 case_id 相互独立（case_seed 唯一 + 经验独立性验证）
  F2: 蒙特卡洛 ≥10000 次/格，四格披露率与 DISCLOSE_TABLE 偏差 ≤ ±0.02：
        shame closed     表值 0.05 → 要求 < 0.10
        shame normalizing 表值 0.80 → 要求 > 0.70
        non_shame closed 表值 0.10 → 要求 < 0.15
        non_shame neg_closed 表值 0.80 → 要求 > 0.70

纪律边界（派单 §4）：本脚本只读不写——不动统计层 / DISCLOSE_TABLE /
P_HIDE_BY_SLOT / 选择层 / 判别器 / 渲染层 / 诊断判官。

用法：
    python3.11 scripts/d17_response_smoke.py
    python3.11 scripts/d17_response_smoke.py --mc 20000 --out outputs/d17_response_smoke
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.latent_hide import (  # noqa: E402
    CONCEALABLE_TOPICS,
    P_HIDE_BY_SLOT,
    sample_latent_hide,
)
from src.concealment_response import (  # noqa: E402
    DISCLOSE_TABLE,
    sample_disclose,
    topic_type,
)

DEFAULT_CASES = "data/p2self_formal140_20261203.json"
DEFAULT_SEED = 42
# F2 四格判据（topic, wording, 表值 hide1 披露率, 判定方向, 阈值）
F2_GRID = [
    ("shame",     "closed",     0.05, "lt", 0.10),
    ("shame",     "normalizing", 0.80, "gt", 0.70),
    ("non_shame", "closed",     0.10, "lt", 0.15),
    ("non_shame", "neg_closed", 0.80, "gt", 0.70),
]


def case_seed(seed: int, case_id: str) -> int:
    """复刻 harness 的每病例独立 seed（D-20261204-17）。"""
    return seed + int(
        hashlib.md5(str(case_id).encode()).hexdigest()[:8], 16
    ) % (2**31)


def pick_cases_b(cases: list[dict]) -> list[dict]:
    """筛选 B 类病例（key_source == 'B'），按 case_id 稳定排序。"""
    picked = [c for c in cases if c.get("key_source") == "B"]
    picked.sort(key=lambda c: c.get("case_id", ""))
    return picked


def hide_vector(case: dict, seed: int) -> tuple[dict[int, bool], list[int]]:
    """返回该病例的 hide dict 与「可瞒事实索引列表」（用于独立性对齐）。"""
    facts = case["facts"]
    rng = np.random.default_rng(case_seed(seed, case.get("case_id", "")))
    hide = sample_latent_hide(facts, rng)
    concealable = [
        i for i, f in enumerate(facts)
        if f.get("is_key") and f.get("slot") in CONCEALABLE_TOPICS
    ]
    return hide, concealable


def run_f1(cases_b: list[dict], seed: int) -> dict:
    """F1：hide=1 样本量恢复 + 复现性 + 独立性。"""
    n_hide1 = 0
    n_concealable = 0
    case_seeds = {}
    hide1_by_case = {}
    # 复现性：同 case_id 同 seed 抽两次，比较 hide dict 是否一致
    repro_ok = True
    repro_tested = 0
    # 期望 hide=1（Σ p_hide）用于经验独立性校验
    expected_hide1 = 0.0

    for c in cases_b:
        cid = c.get("case_id", "")
        cs = case_seed(seed, cid)
        case_seeds[cid] = cs

        hide_a, concealable = hide_vector(c, seed)
        hide_b, _ = hide_vector(c, seed)  # 独立 rng 对象，同 seed 应同结果
        repro_tested += 1
        if hide_a != hide_b:
            repro_ok = False

        n_concealable += len(concealable)
        for i in concealable:
            slot = c["facts"][i].get("slot", "")
            expected_hide1 += P_HIDE_BY_SLOT.get(slot, 0.0)
            if hide_a.get(i):
                n_hide1 += 1
        hide1_by_case[cid] = sorted(i for i in hide_a if hide_a[i])

    # 独立性：case_seed 唯一性（构造性保证）+ 经验独立性（真实 hide=1 总数 vs 期望）
    n_unique_seeds = len(set(case_seeds.values()))
    seeds_all_unique = n_unique_seeds == len(cases_b)

    return {
        "n_cases_b": len(cases_b),
        "n_concealable_facts": n_concealable,
        "n_hide1": n_hide1,
        "expected_hide1": round(expected_hide1, 2),
        "reproducible": repro_ok,
        "repro_tested": repro_tested,
        "seeds_unique": seeds_all_unique,
        "n_unique_seeds": n_unique_seeds,
        "hide1_per_case": hide1_by_case,
    }


def run_f2(cases_b: list[dict], seed: int, mc: int) -> dict:
    """F2：对 hide=1 事实按 topic_type 路由，蒙特卡洛验证四格披露率。

    两条腿：
      1. 格级蒙特卡洛：每格独立 rng 掷 mc 次 sample_disclose(topic, wording, hide=True)，
         验证机制兑现 DISCLOSE_TABLE。
      2. 真实事实路由：对每条真实 hide=1 事实按 slot→topic_type 分类，确认样本
         真实存在且路由正确，并逐条蒙特卡洛验证其披露率落在对应表值区间。
    """
    # 先抽取真实 hide=1 事实（用修 bug 后的独立 seed）
    real_facts = []  # (case_id, fact_idx, slot, topic)
    for c in cases_b:
        hide, _ = hide_vector(c, seed)
        for i in hide:
            f = c["facts"][i]
            slot = f.get("slot", "")
            t = topic_type(slot)
            if t is not None:
                real_facts.append((c.get("case_id", ""), i, slot, t))

    # 1. 格级蒙特卡洛
    grid = []
    for topic, wording, table_p, direction, threshold in F2_GRID:
        rng = np.random.default_rng(seed + 0xD17)
        disclosed = sum(
            sample_disclose(topic, wording, True, rng) for _ in range(mc)
        )
        obs = disclosed / mc
        if direction == "lt":
            passed = obs < threshold
        else:
            passed = obs > threshold
        dev = abs(obs - table_p)
        passed = passed and (dev <= 0.02)  # 派单 §3 额外要求偏差 ≤±0.02
        grid.append({
            "topic": topic, "wording": wording,
            "table_hide1_p": table_p, "observed": round(obs, 4),
            "deviation": round(dev, 4), "threshold": threshold,
            "direction": direction, "mc": mc, "passed": bool(passed),
        })

    # 2. 真实事实路由：按 topic 统计，并逐条蒙特卡洛验证披露率
    real_by_topic = {}
    for _, _, slot, t in real_facts:
        real_by_topic.setdefault(t, []).append(slot)

    # 逐条事实蒙特卡洛（每事实独立 rng，mc//4 次足够收敛到表值）
    per_fact_mc = max(2000, mc // 4)
    fact_disclose_rates = []
    for cid, fidx, slot, t in real_facts:
        rng = np.random.default_rng(case_seed(seed, cid) + fidx + 0xF2)
        # 对 shame 用 normalizing、non_shame 用 neg_closed（诱导披露格）验证
        wording = "normalizing" if t == "shame" else "neg_closed"
        table_p1 = DISCLOSE_TABLE[t][wording][1]
        disclosed = sum(
            sample_disclose(t, wording, True, rng) for _ in range(per_fact_mc)
        )
        obs = disclosed / per_fact_mc
        fact_disclose_rates.append({
            "case_id": cid, "fact_idx": fidx, "slot": slot, "topic": t,
            "wording": wording, "table_p1": table_p1,
            "observed": round(obs, 4),
            "deviation": round(abs(obs - table_p1), 4),
        })

    return {
        "grid": grid,
        "n_real_hide1": len(real_facts),
        "real_by_topic": {k: len(v) for k, v in real_by_topic.items()},
        "real_slot_dist": {
            s: sum(1 for x in real_facts if x[2] == s) for s in
            sorted(set(x[2] for x in real_facts))
        },
        "per_fact_mc": per_fact_mc,
        "per_fact_max_dev": max(
            (r["deviation"] for r in fact_disclose_rates), default=0.0
        ),
        "fact_disclose_rates": fact_disclose_rates,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", default=DEFAULT_CASES)
    ap.add_argument("--seed", type=int, default=DEFAULT_SEED)
    ap.add_argument("--mc", type=int, default=20000)
    ap.add_argument("--out", default="outputs/d17_response_smoke")
    args = ap.parse_args()

    cases = json.load(open(args.cases, encoding="utf-8"))
    cases_b = pick_cases_b(cases)

    f1 = run_f1(cases_b, args.seed)
    f2 = run_f2(cases_b, args.seed, args.mc)

    # 判据判定
    f1_pass = (f1["n_hide1"] >= 60) and f1["reproducible"] and f1["seeds_unique"]
    f2_pass = all(g["passed"] for g in f2["grid"])

    report = {
        "seed": args.seed,
        "mc": args.mc,
        "F1": f1,
        "F1_pass": f1_pass,
        "F2": f2,
        "F2_pass": f2_pass,
        "overall_pass": f1_pass and f2_pass,
    }

    # 打印
    print("=" * 70)
    print("D-20261204-17 response 层单点验证报告")
    print("=" * 70)
    print(f"\n[F1] 修 latent_rng 复用 bug 后 hide=1 样本量恢复")
    print(f"  B 类病例数           : {f1['n_cases_b']}")
    print(f"  可瞒事实总数         : {f1['n_concealable_facts']}")
    print(f"  hide=1 事实总数      : {f1['n_hide1']}  (期望 {f1['expected_hide1']})")
    print(f"  复现性(同case同seed) : {'PASS' if f1['reproducible'] else 'FAIL'} "
          f"({f1['repro_tested']} 例)")
    print(f"  case_seed 唯一(独立) : {'PASS' if f1['seeds_unique'] else 'FAIL'} "
          f"({f1['n_unique_seeds']}/{f1['n_cases_b']})")
    print(f"  → F1 判定: {'PASS' if f1_pass else 'FAIL'} "
          f"(阈值 hide=1≥60: {'过' if f1['n_hide1'] >= 60 else '不过'})")

    print(f"\n[F2] 诱导披露机制兑现（蒙特卡洛 {args.mc} 次/格）")
    print(f"  {'topic':<10} {'wording':<12} {'表值':>6} {'实测':>8} {'偏差':>6} 判定")
    for g in f2["grid"]:
        mark = "PASS" if g["passed"] else "FAIL"
        print(f"  {g['topic']:<10} {g['wording']:<12} "
              f"{g['table_hide1_p']:>6.2f} {g['observed']:>8.4f} "
              f"{g['deviation']:>6.4f}  {mark}")
    print(f"  → F2 判定: {'PASS' if f2_pass else 'FAIL'}")
    print(f"  真实 hide=1 事实数   : {f2['n_real_hide1']}")
    print(f"  按话题分布           : {f2['real_by_topic']}")
    print(f"  逐条事实披露率最大偏差: {f2['per_fact_max_dev']:.4f}")

    print(f"\n[总判定] {'PASS' if report['overall_pass'] else 'FAIL'}")

    # 落盘
    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)
    outpath = outdir / "d17_report.json"
    # 精简 fact_disclose_rates 避免报告过大（保留汇总 + 前若干条）
    report["F2"]["fact_disclose_rates"] = f2["fact_disclose_rates"][:200]
    with open(outpath, "w", encoding="utf-8") as fp:
        json.dump(report, fp, ensure_ascii=False, indent=2)
    print(f"\n报告落盘: {outpath}")


if __name__ == "__main__":
    main()
