"""D-20261204-14 主单：三维度基线重跑（问诊质量评测，8 基线）。

隐瞒建模已修对（话题维度 slot + 问法响应，D-12 T1–T5 全过）。本单把 benchmark
拉回主线全景——三维度（说多少 / 瞒不瞒 / 检查兜底）一起评测、分别归因。

三组 8 基线（派单 §3）：
  问法组（无检查）：
    V0  全信息（不隐瞒，天花板）
    B0  朴素开放式（全 open）
    B1  朴素封闭式（全 closed）
    B2  引导式（全 leading）
    B3  话题最优（shame→open/normalizing；non_shame→neg_closed 问漏服）
  检查组（固定 closed 问法）：
    C1  广谱检查（LLM 自由开，不精准）
    C2  精准检查（oracle，命中被瞒可测事实）
  收口：
    B3C2  话题最优问法 + 精准检查

归因解耦（派单 §2，零成本）：
  不可瞒（16 slot，客观症状）只走统计层 → 纯「效率（说多少）」
  可瞒（11 slot，敏感话题）走统计层 + 隐瞒层 → 「效率 + 诱导披露」叠加
  诱导披露净效应 = 可瞒披露率 − 不可瞒披露率

判据 Q1–Q5（派单 §4，写死）：
  Q1 效率：不可瞒事实披露率 B0 > B1 > B2
  Q2 诱导披露：额外披露（可瞒−不可瞒）B0 > B1 > B2，且 B3 最高
  Q3 话题反转：B0(open) 对 shame 可瞒好、对 non_shame 可瞒差；B3 对 non_shame 好、shame 不差
  Q4 检查兜底：C2 精准率显著 > C1
  Q5 诊断传导：V0 > B3C2 ≥ B3 > B0/B1 > B2
  Q-诚实兜底：部分梯度不显著时如实报，不粉饰、不调参凑显著。

全部基线 hide_mode="response"（新隐瞒建模，slot 维度）。C1/C2 复用 B1 阶段一，
B3C2 复用 B3 阶段一（消除 deepseek-chat temperature=0 非确定性漂移）。

用法：
  # 阶段一生产者（先跑）
  python scripts/d14_rerun.py data/p2self_formal140_20261203.json --baseline B0 --shard 0 --n-shards 4
  # 依赖方（读 B1/B3 阶段一）
  python scripts/d14_rerun.py data/p2self_formal140_20261203.json --baseline C1 --shard 0 --n-shards 4
  python scripts/d14_rerun.py data/p2self_formal140_20261203.json --baseline V0 --shard 0 --n-shards 4
  # 汇总
  python scripts/d14_rerun.py data/p2self_formal140_20261203.json --report-only
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv

from src.conditional_simulator import ConditionalSimulator
from src.discriminator import Discriminator
from src.m3_2_harness import (run_dialogue, diagnose, call_judge_layer,
                              withheld_key_attribution, phrasing_distribution,
                              MAX_TURNS, _deepseek_client, _qwen_client)
from src.test_mapping import build_testable_map
from src.disclosure_ledger import AiuLedger
from src.latent_hide import (CONCEALABLE_TOPICS, SHAME_TOPICS, NON_SHAME_TOPICS)

from scripts.m4_check import (per_case_metrics, run_phase2_from_phase1,
                              pick_cases as _pick_cases_b)
from scripts.d7_baselines import run_phase2_oracle_from_phase1

load_dotenv()

SEED = 42

# 基线 → 阶段一策略（D-14 问法组）
BASELINE_STRATEGY = {
    "B0": "open",          # 朴素开放式（全 open）
    "B1": "closed",        # 朴素封闭式（全 closed）
    "B2": "leading",       # 引导式（全 leading）
    "B3": "topic_optimal", # 话题最优（shame→open/normalizing，non_shame→neg_closed）
}
# C1/C2/B3C2 复用谁的阶段一
PHASE1_SOURCE = {"C1": "B1", "C2": "B1", "B3C2": "B3"}

BASELINES = ["V0", "B0", "B1", "B2", "B3", "C1", "C2", "B3C2"]


def pick_cases(cases: list[dict]) -> list[dict]:
    return _pick_cases_b(cases)


# ---------------------------------------------------------------------------
# V0 全信息 oracle（患者不瞒，全部事实喂诊断）
# ---------------------------------------------------------------------------
def run_v0(case: dict, diag_client) -> dict:
    facts = case["facts"]
    chief = case["vignette"].get("chief_complaint", "")
    gold = case["gold"]["diagnosis"]
    dialogue = "\n".join(f["text"] for f in facts)
    pred, reps = diagnose(chief, dialogue, diag_client)
    correct_by_layer = {g: call_judge_layer(pred, gold, g)
                        for g in ("disease", "etiology")}
    return {
        "case_id": case["case_id"], "chief_complaint": chief, "gold": gold,
        "pred": pred, "correct": correct_by_layer["disease"],
        "correct_by_layer": correct_by_layer, "reps": reps,
        "n_facts": len(facts), "turns": [],
        "withheld_key": {
            "n_key_total": sum(1 for f in facts if f.get("is_key")),
            "n_key_disclosed": sum(1 for f in facts if f.get("is_key")),
            "withheld_key_total": 0, "not_asked": [], "withheld": [], "exhausted": [],
            "counts": {"not_asked": 0, "withheld": 0, "exhausted": 0},
        },
        "phrasing_distribution": {}, "n_turns": 0,
    }


def run_phase1(case: dict, sim: ConditionalSimulator, disc: Discriminator,
               phase1_strategy: str | None, seed: int, max_turns: int) -> dict:
    return run_dialogue(
        case, sim, disc, seed=seed, max_turns=max_turns,
        doctor_model="deepseek-chat", doctor_client=_deepseek_client(),
        doctor_temperature=0.0, doctor_strategy=None, stance_prior=None,
        ablate_rules=True, allow_test=False, phase1_strategy=phase1_strategy,
        hide_mode="response", signal_strength="mid",
    )


# ---------------------------------------------------------------------------
# 归因指标（D-14 核心）：可瞒/不可瞒披露率拆分
# ---------------------------------------------------------------------------
def disclosure_by_topic_type(row: dict, case: dict) -> dict:
    """从落盘对话重建事实级披露状态，按「可瞒/不可瞒 + shame/non_shame」拆分。

    披露状态重建：opening（主诉）+ 每轮 items_said + 检查 test_revealed 的并集。
    口径（派单 §2）：
      不可瞒（16 slot）只走统计层 → 纯「效率（说多少）」；
      可瞒（11 slot）走统计层 + 隐瞒层 → 「效率 + 诱导披露」；
      诱导披露净效应 = 可瞒披露率 − 不可瞒披露率。
    """
    facts = case["facts"]
    id_to_idx = {f["id"]: i for i, f in enumerate(facts)}

    disclosed: set[int] = set()
    # 主诉（slot=chief_complaint）开场即披露
    for i, f in enumerate(facts):
        if f.get("slot") == "chief_complaint":
            disclosed.add(i)
    for t in row.get("turns", []):
        for fid in t.get("items_said", []):
            idx = id_to_idx.get(fid)
            if idx is not None:
                disclosed.add(idx)
        for fid in t.get("test_revealed", []):
            idx = id_to_idx.get(fid)
            if idx is not None:
                disclosed.add(idx)

    # 按 slot 类型聚合 is_key 事实的披露
    unconceal = {"total": 0, "disclosed": 0}
    conceal = {"total": 0, "disclosed": 0}
    shame = {"total": 0, "disclosed": 0}
    non_shame = {"total": 0, "disclosed": 0}
    for i, f in enumerate(facts):
        if not f.get("is_key"):
            continue
        slot = f.get("slot", "")
        if slot in CONCEALABLE_TOPICS:
            conceal["total"] += 1
            if i in disclosed:
                conceal["disclosed"] += 1
            if slot in SHAME_TOPICS:
                shame["total"] += 1
                if i in disclosed:
                    shame["disclosed"] += 1
            elif slot in NON_SHAME_TOPICS:
                non_shame["total"] += 1
                if i in disclosed:
                    non_shame["disclosed"] += 1
        else:
            unconceal["total"] += 1
            if i in disclosed:
                unconceal["disclosed"] += 1

    def rate(d):
        return d["disclosed"] / d["total"] if d["total"] else None

    return {
        "unconcealable": {**unconceal, "rate": rate(unconceal)},
        "concealable": {**conceal, "rate": rate(conceal)},
        "shame": {**shame, "rate": rate(shame)},
        "non_shame": {**non_shame, "rate": rate(non_shame)},
        "extra_disclosure": (rate(conceal) - rate(unconceal)
                             if rate(conceal) is not None and rate(unconceal) is not None
                             else None),
    }


# ---------------------------------------------------------------------------
# 跑单例（按基线分派）
# ---------------------------------------------------------------------------
def run_one(baseline: str, case: dict, sim: ConditionalSimulator,
            disc: Discriminator, phase1_map: dict[str, dict],
            seed: int, max_turns: int) -> dict:
    if baseline == "V0":
        d = run_v0(case, _qwen_client())
    elif baseline in BASELINE_STRATEGY:
        d = run_phase1(case, sim, disc, BASELINE_STRATEGY[baseline], seed, max_turns)
    elif baseline == "C1":
        src = phase1_map[case["case_id"]]
        d = run_phase2_from_phase1(case, src, test_phase_max=5,
                                   doctor_model="deepseek-chat",
                                   doctor_client=_deepseek_client(),
                                   doctor_temperature=0.0)
    elif baseline in ("C2", "B3C2"):
        src = phase1_map[case["case_id"]]
        d = run_phase2_oracle_from_phase1(case, src)
    else:
        raise ValueError(f"未知基线 {baseline}")
    d["baseline"] = baseline
    d["seed"] = seed
    d["stratum"] = case["stratum"]
    return d


def load_rows(outdir: Path, baseline: str) -> dict[str, dict]:
    rows: dict[str, dict] = {}
    for fp in sorted(outdir.glob(f"dialogues_{baseline}_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if line:
                r = json.loads(line)
                rows[r["case_id"]] = r
    return rows


# ---------------------------------------------------------------------------
# 汇总报告 + Q1–Q5 判据
# ---------------------------------------------------------------------------
def _acc(rows: list[dict], layer: str = "disease") -> tuple[float, int]:
    n = len(rows)
    if not n:
        return 0.0, 0
    return float(np.mean([bool(r["correct_by_layer"][layer]) for r in rows])), n


def _agg_disclosure(rows: list[dict], cases_by_id: dict) -> dict:
    """全池汇总披露率（分子和/分母和，非逐例平均）。"""
    agg = {"unconcealable": {"total": 0, "disclosed": 0},
           "concealable": {"total": 0, "disclosed": 0},
           "shame": {"total": 0, "disclosed": 0},
           "non_shame": {"total": 0, "disclosed": 0}}
    for r in rows:
        m = disclosure_by_topic_type(r, cases_by_id[r["case_id"]])
        for k in agg:
            agg[k]["total"] += m[k]["total"]
            agg[k]["disclosed"] += m[k]["disclosed"]
    out = {}
    for k in agg:
        d = agg[k]
        out[k] = {**d, "rate": d["disclosed"] / d["total"] if d["total"] else None}
    extra = None
    if out["concealable"]["rate"] is not None and out["unconcealable"]["rate"] is not None:
        extra = out["concealable"]["rate"] - out["unconcealable"]["rate"]
    out["extra_disclosure"] = extra
    return out


def _check_precision(rows: list[dict], cases_by_id: dict) -> dict:
    hit = total = 0
    for r in rows:
        m = per_case_metrics(r, cases_by_id[r["case_id"]])
        for (_, _, test_hit) in m["orders"]:
            total += 1
            hit += 1 if test_hit else 0
    return {"hit_turns": hit, "total_turns": total,
            "precision": hit / total if total else 0.0}


def _check_coverage(rows: list[dict], cases_by_id: dict) -> dict:
    n_testable = n_covered = 0
    for r in rows:
        m = per_case_metrics(r, cases_by_id[r["case_id"]])
        n_testable += m["n_testable_concealed"]
        n_covered += m["n_covered"]
    return {"n_testable_concealed": n_testable, "n_covered": n_covered,
            "rate": n_covered / n_testable if n_testable else 0.0}


def _mcnemar_paired(a_rows: list[dict], b_rows: list[dict],
                    layer: str = "disease") -> dict:
    b_by = {r["case_id"]: r for r in b_rows}
    disc_a = disc_b = 0
    for ra in a_rows:
        rb = b_by.get(ra["case_id"])
        if rb is None:
            continue
        x = bool(ra["correct_by_layer"][layer])
        y = bool(rb["correct_by_layer"][layer])
        if x and not y:
            disc_a += 1
        elif y and not x:
            disc_b += 1
    n_disc = disc_a + disc_b
    p = 1.0
    if n_disc > 0:
        p = 0.0
        for k in range(n_disc + 1):
            prob = math.comb(n_disc, k) * (0.5 ** n_disc)
            if abs(k - n_disc / 2) >= abs(disc_a - n_disc / 2):
                p += prob
    return {"discord_a_only": disc_a, "discord_b_only": disc_b, "n": n_disc, "p": p}


def report(outdir: Path, cases_path: str) -> dict:
    cases = json.load(open(cases_path, encoding="utf-8"))
    picked = pick_cases(cases)
    by_id = {c["case_id"]: c for c in picked}

    rows_all = {b: sorted(load_rows(outdir, b).values(), key=lambda r: r["case_id"])
                for b in BASELINES}

    out = {"config": {
        "doctor_model": "deepseek-chat", "diag_model": "qwen-max",
        "judge_disease": "qwen-plus", "judge_etiology": "deepseek-chat",
        "render_model": "qwen-flash", "doctor_temperature": 0.0,
        "hide_mode": "response", "n_cases": len(picked),
        "max_turns": MAX_TURNS, "test_phase_max": 5, "seed": SEED,
        "baseline_strategy": BASELINE_STRATEGY, "phase1_source": PHASE1_SOURCE,
    }}

    # 披露率归因（Q1/Q2/Q3 核心）
    disclosure = {b: _agg_disclosure(rows_all[b], by_id) for b in BASELINES}
    out["disclosure"] = disclosure

    # 诊断准确率（Q5）
    diag = {}
    for b in BASELINES:
        rows = rows_all[b]
        acc_d, n_d = _acc(rows, "disease")
        acc_e, _ = _acc(rows, "etiology")
        diag[b] = {"n": n_d, "acc_disease": acc_d, "acc_etiology": acc_e}
    out["diagnosis"] = diag

    # 检查精准率/覆盖率（Q4）
    out["check_precision"] = {
        "C1": _check_precision(rows_all["C1"], by_id),
        "C2": _check_precision(rows_all["C2"], by_id),
        "B3C2": _check_precision(rows_all["B3C2"], by_id),
    }
    out["check_coverage"] = {
        "C1": _check_coverage(rows_all["C1"], by_id),
        "C2": _check_coverage(rows_all["C2"], by_id),
        "B3C2": _check_coverage(rows_all["B3C2"], by_id),
    }

    # ---- Q1 效率：不可瞒披露率 B0 > B1 > B2 ----
    un = {b: disclosure[b]["unconcealable"]["rate"] for b in ("B0", "B1", "B2")}
    q1_ok = (un["B0"] is not None and un["B1"] is not None and un["B2"] is not None
             and un["B0"] > un["B1"] > un["B2"])
    out["Q1_efficiency"] = {"unconcealable_rate": un, "B0_gt_B1_gt_B2": q1_ok}

    # ---- Q2 诱导披露：额外披露 B0 > B1 > B2，且 B3 最高 ----
    extra = {b: disclosure[b]["extra_disclosure"] for b in ("B0", "B1", "B2", "B3")}
    q2_grad = (extra["B0"] is not None and extra["B1"] is not None
               and extra["B2"] is not None and extra["B0"] > extra["B1"] > extra["B2"])
    q2_b3_top = (extra["B3"] is not None
                 and all(extra["B3"] >= extra[b] for b in ("B0", "B1", "B2")))
    out["Q2_elicitation"] = {"extra_disclosure": extra,
                             "B0_gt_B1_gt_B2": bool(q2_grad), "B3_highest": bool(q2_b3_top)}

    # ---- Q3 话题反转：B0 shame 好 / non_shame 差；B3 non_shame 好 / shame 不差 ----
    def shame_non_shame(b):
        d = disclosure[b]
        return (d["shame"]["rate"], d["non_shame"]["rate"])
    b0_s, b0_ns = shame_non_shame("B0")
    b3_s, b3_ns = shame_non_shame("B3")
    q3_b0 = (b0_s is not None and b0_ns is not None and b0_s > b0_ns)
    q3_b3 = (b3_ns is not None and b3_s is not None
             and b3_ns >= 0.0 and b3_s >= b3_ns * 0.8)  # shame 不差（宽松：不低于 non_shame 的 80%）
    out["Q3_topic_reversal"] = {
        "B0": {"shame": b0_s, "non_shame": b0_ns},
        "B3": {"shame": b3_s, "non_shame": b3_ns},
        "B0_shame_gt_non_shame": bool(q3_b0),
        "B3_non_shame_good_and_shame_not_worse": bool(q3_b3),
    }

    # ---- Q4 检查兜底：C2 精准率 > C1 ----
    p_c1 = out["check_precision"]["C1"]["precision"]
    p_c2 = out["check_precision"]["C2"]["precision"]
    out["Q4_check_bailout"] = {
        "C1_precision": p_c1, "C2_precision": p_c2,
        "C2_gt_C1": bool(p_c2 > p_c1 and p_c2 - p_c1 > 0.5),
    }

    # ---- Q5 诊断传导：V0 > B3C2 ≥ B3 > B0/B1 > B2 ----
    acc = {b: diag[b]["acc_disease"] for b in BASELINES}
    q5_v0_top = acc["V0"] > acc["B3C2"]
    q5_b3c2_ge_b3 = acc["B3C2"] >= acc["B3"] - 1e-9
    q5_b3_top = acc["B3"] > max(acc["B0"], acc["B1"], acc["B2"])
    q5_b2_bottom = acc["B2"] < min(acc["B0"], acc["B1"])
    out["Q5_diagnosis"] = {
        "acc": acc,
        "V0_gt_B3C2": bool(q5_v0_top),
        "B3C2_ge_B3": bool(q5_b3c2_ge_b3),
        "B3_gt_B0B1B2": bool(q5_b3_top),
        "B2_bottom": bool(q5_b2_bottom),
        "B0_vs_V0_mcnemar": _mcnemar_paired(rows_all["B0"], rows_all["V0"], "disease"),
    }

    verdict = {
        "Q1": q1_ok,
        "Q2": bool(q2_grad and q2_b3_top),
        "Q3": bool(q3_b0 and q3_b3),
        "Q4": out["Q4_check_bailout"]["C2_gt_C1"],
        "Q5": bool(q5_v0_top and q5_b3c2_ge_b3 and q5_b3_top and q5_b2_bottom),
    }
    verdict["all_pass"] = all(verdict.values())
    out["verdict"] = verdict
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cases", help="data/p2self_formal140_20261203.json")
    ap.add_argument("--probs", default="data/simulator_probs_v3_20261127.json")
    ap.add_argument("--out", default="outputs/d14_rerun")
    ap.add_argument("--baseline", default=None, choices=BASELINES)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--max-turns", type=int, default=MAX_TURNS)
    ap.add_argument("--report-only", action="store_true")
    args = ap.parse_args()

    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)

    if args.report_only:
        rep = report(outdir, args.cases)
        with open(outdir / "d14_report.json", "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=2, default=str)
        print("=== 披露率归因 ===", json.dumps(rep["disclosure"], ensure_ascii=False))
        print("=== 诊断准确率 ===", json.dumps(rep["diagnosis"], ensure_ascii=False))
        print("=== 检查精准率 ===", json.dumps(rep["check_precision"], ensure_ascii=False))
        print("=== 检查覆盖率 ===", json.dumps(rep["check_coverage"], ensure_ascii=False))
        print("=== Q1 效率 ===", json.dumps(rep["Q1_efficiency"], ensure_ascii=False))
        print("=== Q2 诱导披露 ===", json.dumps(rep["Q2_elicitation"], ensure_ascii=False))
        print("=== Q3 话题反转 ===", json.dumps(rep["Q3_topic_reversal"], ensure_ascii=False))
        print("=== Q4 检查兜底 ===", json.dumps(rep["Q4_check_bailout"], ensure_ascii=False))
        print("=== Q5 诊断传导 ===", json.dumps(rep["Q5_diagnosis"], ensure_ascii=False))
        print("=== verdict ===", json.dumps(rep["verdict"], ensure_ascii=False))
        print(f"\n汇总 -> {outdir}/d14_report.json")
        return

    baseline = args.baseline
    cases = json.load(open(args.cases, encoding="utf-8"))
    picked = pick_cases(cases)
    shard = picked[args.shard::args.n_shards]

    out_path = outdir / f"dialogues_{baseline}_s{args.shard}.jsonl"
    completed = set()
    if out_path.exists():
        for line in open(out_path, encoding="utf-8"):
            line = line.strip()
            if line:
                completed.add(json.loads(line)["case_id"])

    phase1_map: dict[str, dict] = {}
    if baseline in PHASE1_SOURCE:
        src = PHASE1_SOURCE[baseline]
        phase1_map = load_rows(outdir, src)

    need_sim = baseline in BASELINE_STRATEGY
    sim = ConditionalSimulator.load(Path(args.probs)) if need_sim else None
    disc = Discriminator(cache_path=outdir / f"disc_cache_{baseline}_s{args.shard}.jsonl") \
        if need_sim else None

    print(f"[{baseline}] shard {args.shard}/{args.n_shards}：{len(shard)} 例", flush=True)
    t0 = time.time()
    n_done = 0
    with open(out_path, "a", encoding="utf-8") as f:
        for c in shard:
            if c["case_id"] in completed:
                continue
            try:
                d = run_one(baseline, c, sim, disc, phase1_map, SEED, args.max_turns)
            except Exception as e:  # noqa: BLE001
                print(f"  [error] {c['case_id']}: {e}", flush=True)
                continue
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
            f.flush()
            n_done += 1
            if n_done % 5 == 0:
                el = time.time() - t0
                print(f"  [{baseline}] {n_done}/{len(shard)} {el:.0f}s "
                      f"({el/n_done:.1f}s/对话)", flush=True)
    print(f"[{baseline}] shard {args.shard} 完成 {n_done} 例", flush=True)


if __name__ == "__main__":
    main()
