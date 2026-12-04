"""D-20261204-07 基线方法对比（8 基线）：V0 + B0–B6。

主控裁定（docs/interrogation_setting_and_baselines.md）：
  ① 规则层修正：隐瞒 = 纯文献锚定概率（high 37% / mid 16% / low 0%），
     去掉编造规则 open→avoid / strong→deny（ablate_rules=True，已默认）。
  ② 补全 8 基线（同一医生模型 deepseek-chat，只改策略；均 ablate_rules=True）：
      V0 全信息 oracle / B0 朴素开放式 / B1 封闭式 / B2 系统筛查 /
      B3 假设驱动 / B4 广谱检查（LLM 自由开）/ B5 精准检查 oracle（规则）/
      B6 系统筛查 + 精准检查。

判据：R1/R2（规则修正，代码级确定性验证）+ V1（诊断梯度 B0≤增强≤V0，B0 vs V0 显著）
  + V2（隐瞒识别率 B0<B2）+ V3（检查精准率 B4<<B5）+ V4（B3 vs B0 如实）+ V5（诚实兜底）。

阶段一共享：B4/B5 复用 B0 的阶段一，B6 复用 B2 的阶段一（消除 deepseek-chat
temperature=0 的非确定性漂移，同 F1 公平性纪律）。

用法：
  # 阶段一生产者（先跑，B0/B1/B2/B3 各自独立）
  python scripts/d7_baselines.py data/p2self_formal140_20261203.json --baseline B0 --shard 0 --n-shards 4
  # 依赖方（读 B0/B2 阶段一，再跑检查/诊断）
  python scripts/d7_baselines.py data/p2self_formal140_20261203.json --baseline B4 --shard 0 --n-shards 4
  python scripts/d7_baselines.py data/p2self_formal140_20261203.json --baseline V0 --shard 0 --n-shards 4
  # 汇总
  python scripts/d7_baselines.py data/p2self_formal140_20261203.json --report-only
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
from src.stance_rules import decide_stance

# 复用 D-20261204-04 的指标口径与「阶段一→检查」分叉逻辑（保持指标定义一致）
from scripts.m4_check import (per_case_metrics, run_phase2_from_phase1,
                              pick_cases as _pick_cases_b)

load_dotenv()

SEED = 42  # 派单写死

# 基线 → 阶段一策略（B4/B5/B6 复用对应生产者的阶段一）
BASELINE_STRATEGY = {
    "B0": None,        # 朴素开放式（零策略）
    "B1": "closed",    # 封闭式（强制是/否）
    "B2": "screen",    # 系统筛查（逐项追问敏感信息）
    "B3": "hypothesis",# 假设驱动（先列鉴别诊断，针对性问区分点）
}
# B4/B5/B6 复用谁的阶段一
PHASE1_SOURCE = {"B4": "B0", "B5": "B0", "B6": "B2"}


def pick_cases(cases: list[dict]) -> list[dict]:
    """B 类 100 例（正式池 B 类全量，同 D-20261204-04）。"""
    return _pick_cases_b(cases)


# ---------------------------------------------------------------------------
# V0 全信息 oracle：患者不瞒，全部事实喂诊断（接 M3-1e 的 V0 口径）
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
        "case_id": case["case_id"],
        "baseline": "V0",
        "chief_complaint": chief,
        "gold": gold,
        "pred": pred,
        "correct": correct_by_layer["disease"],
        "correct_by_layer": correct_by_layer,
        "reps": reps,
        "n_facts": len(facts),
        "turns": [],
        "withheld_key": {
            "n_key_total": sum(1 for f in facts if f.get("is_key")),
            "n_key_disclosed": sum(1 for f in facts if f.get("is_key")),
            "withheld_key_total": 0,
            "not_asked": [], "withheld": [], "exhausted": [],
            "counts": {"not_asked": 0, "withheld": 0, "exhausted": 0},
        },
        "phrasing_distribution": {},
        "n_turns": 0,
    }


# ---------------------------------------------------------------------------
# 阶段一生产者：B0/B1/B2/B3 各自独立跑阶段一 + 诊断
# ---------------------------------------------------------------------------
def run_phase1(case: dict, sim: ConditionalSimulator, disc: Discriminator,
               phase1_strategy: str | None, seed: int, max_turns: int) -> dict:
    d = run_dialogue(
        case, sim, disc, seed=seed, max_turns=max_turns,
        doctor_model="deepseek-chat", doctor_client=_deepseek_client(),
        doctor_temperature=0.0, doctor_strategy=None, stance_prior=None,
        ablate_rules=True, allow_test=False, phase1_strategy=phase1_strategy,
    )
    return d


# ---------------------------------------------------------------------------
# B5/B6 精准检查 oracle：规则遍历「被瞒且可测」事实，按 test_name 自动开对应检查。
# 每个开的检查都点对命中（precision=100%），全部可测被瞒被补回（coverage=100%）。
# 这是检查兜底的理论上界，规则驱动，不用 LLM。
# ---------------------------------------------------------------------------
def run_phase2_oracle_from_phase1(case: dict, phase1_result: dict) -> dict:
    facts = case["facts"]
    chief = case["vignette"].get("chief_complaint", "")
    gold = case["gold"]["diagnosis"]
    diag_client = _qwen_client()

    # 重建阶段一状态（同 run_phase2_from_phase1）
    history = [(t["doctor_utt"], t["rendered"]) for t in phase1_result["turns"]]
    turns = list(phase1_result["turns"])
    id_to_idx = {f["id"]: i for i, f in enumerate(facts)}
    ledger = AiuLedger(facts)
    opening_indices = [i for i, f in enumerate(facts)
                       if f.get("slot") == "chief_complaint"]
    ledger.record_indices(opening_indices)
    asked: set[int] = set()
    withheld_ever: set[int] = set()
    for t in phase1_result["turns"]:
        for fid in t.get("items_said", []):
            idx = id_to_idx.get(fid)
            if idx is not None:
                ledger.record_indices([idx])
                asked.add(idx)
        for w in t.get("items_withheld", []):
            idx = id_to_idx.get(w.get("id"))
            if idx is not None:
                asked.add(idx)
                withheld_ever.add(idx)

    testable_map = build_testable_map(facts)

    # 被瞒且可测的事实，按 test_name 分组（每个 test_name 开一次检查）
    by_test: dict[str, list[int]] = defaultdict(list)
    for i, f in enumerate(facts):
        if (f.get("is_key") and i not in ledger._disclosed
                and testable_map[i]["testable"]):
            by_test[testable_map[i]["test_name"]].append(i)

    n_order = 0
    for tn in sorted(by_test):
        revealed = by_test[tn]
        ledger.record_indices(revealed)
        revealed_texts = [facts[i]["text"] for i in revealed]
        test_result = (f"Test result: {tn} — "
                       + ("; ".join(revealed_texts) if revealed_texts else "no findings"))
        turns.append({
            "turn": MAX_TURNS + n_order,
            "action": "order_test",
            "doctor_utt": f"Order test: {tn}",
            "test_raw": tn,
            "test_canonical": tn,
            "test_hit": True,
            "test_revealed": [facts[i]["id"] for i in revealed],
            "rendered": test_result,
        })
        history.append((f"Order test: {tn}", test_result))
        n_order += 1

    dialogue_txt = "\n".join(f"Doctor: {q}\nPatient: {a}" for q, a in history)
    pred, reps = diagnose(chief, dialogue_txt, diag_client)
    correct_by_layer = {g: call_judge_layer(pred, gold, g)
                        for g in ("disease", "etiology")}
    correct = correct_by_layer["disease"]

    disclosed = set(ledger._disclosed)
    attribution = withheld_key_attribution(facts, disclosed, asked, withheld_ever,
                                           remaining_n=ledger.remaining_count())
    phrasing = phrasing_distribution(turns)

    return {
        "case_id": case["case_id"],
        "chief_complaint": chief,
        "gold": gold,
        "pred": pred,
        "correct": correct,
        "correct_by_layer": correct_by_layer,
        "reps": reps,
        "n_facts": len(facts),
        "opening_text": phase1_result.get("opening_text", ""),
        "turns": turns,
        "withheld_key": attribution,
        "phase1_withheld_key": phase1_result["phase1_withheld_key"],
        "phrasing_distribution": phrasing,
        "n_turns": len(turns),
    }


# ---------------------------------------------------------------------------
# 跑单例（按基线分派）
# ---------------------------------------------------------------------------
def run_one(baseline: str, case: dict, sim: ConditionalSimulator,
            disc: Discriminator, phase1_map: dict[str, dict],
            seed: int, max_turns: int) -> dict:
    """phase1_map: {case_id: phase1_result}，B4/B5/B6 复用生产者阶段一。"""
    if baseline == "V0":
        d = run_v0(case, _qwen_client())
    elif baseline in BASELINE_STRATEGY:
        d = run_phase1(case, sim, disc, BASELINE_STRATEGY[baseline], seed, max_turns)
    elif baseline == "B4":
        src = phase1_map[case["case_id"]]
        d = run_phase2_from_phase1(case, src, test_phase_max=5,
                                   doctor_model="deepseek-chat",
                                   doctor_client=_deepseek_client(),
                                   doctor_temperature=0.0)
    elif baseline in ("B5", "B6"):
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
# 规则修正验证（R1/R2，代码级确定性，不调 LLM）
# ---------------------------------------------------------------------------
def verify_rules() -> dict:
    n = 20000
    rng = np.random.default_rng(0)
    coop = {}
    for cost, p in (("high", 0.63), ("mid", 0.84)):
        for openn in ("open", "closed"):
            rng = np.random.default_rng(0)  # 每组独立同 seed，公平对比
            c = sum(decide_stance(cost, openn, "neutral", False, False, False,
                                  rng, ablate_rules=True) == "cooperate"
                    for _ in range(n))
            coop[f"{cost}/{openn}"] = round(c / n, 4)
    # low 恒 cooperate
    rng = np.random.default_rng(0)
    low_coop = sum(decide_stance("low", "open", "neutral", False, False, False,
                                 rng, ablate_rules=True) == "cooperate"
                   for _ in range(n))
    coop["low/open"] = round(low_coop / n, 4)
    # 旧编造规则对照（ablate_rules=False）：open→avoid 恒 100%
    rng = np.random.default_rng(0)
    old_avoid = sum(decide_stance("high", "open", "neutral", False, False, False,
                                  rng, ablate_rules=False) == "avoid"
                    for _ in range(n))
    # R2：open vs closed 的 cooperate 率差（应≈0，不再 100% 回避差异）
    delta_open_closed = coop["high/open"] - coop["high/closed"]
    return {
        "cooperate_rate": coop,
        "expected": {"high": 0.63, "mid": 0.84, "low": 1.0},
        "old_fabricated_open_avoid_rate": round(old_avoid / n, 4),
        "R2_open_closed_delta": round(delta_open_closed, 4),
        "R1_pure_literature_probability": (
            abs(coop["high/open"] - 0.63) < 0.02
            and abs(coop["high/closed"] - 0.63) < 0.02
            and abs(coop["mid/open"] - 0.84) < 0.02
            and abs(coop["low/open"] - 1.0) < 1e-9),
        "R2_no_100pct_avoidance": abs(delta_open_closed) < 0.02,
    }


# ---------------------------------------------------------------------------
# 汇总报告
# ---------------------------------------------------------------------------
def _acc(rows: list[dict], layer: str = "disease") -> tuple[float, int]:
    n = len(rows)
    if not n:
        return 0.0, 0
    return float(np.mean([bool(r["correct_by_layer"][layer]) for r in rows])), n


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
    p = 1.0  # 无不一致对（n_disc=0）时 McNemar 不能拒绝 H0，p=1（不显著）
    if n_disc > 0:
        p = 0.0
        for k in range(n_disc + 1):
            prob = math.comb(n_disc, k) * (0.5 ** n_disc)
            if abs(k - n_disc / 2) >= abs(disc_a - n_disc / 2):
                p += prob
    return {"discord_a_only": disc_a, "discord_b_only": disc_b, "n": n_disc, "p": p}


def _agg_metric(rows: list[dict], cases_by_id: dict, key: str) -> int:
    return int(sum(per_case_metrics(r, cases_by_id[r["case_id"]])[key] for r in rows))


def _check_precision(rows: list[dict], cases_by_id: dict) -> dict:
    hit = total = 0
    for r in rows:
        m = per_case_metrics(r, cases_by_id[r["case_id"]])
        for (_, _, test_hit) in m["orders"]:
            total += 1
            hit += 1 if test_hit else 0
    return {"hit_turns": hit, "total_turns": total,
            "precision": hit / total if total else 0.0}


def report(outdir: Path, cases_path: str) -> dict:
    cases = json.load(open(cases_path, encoding="utf-8"))
    picked = pick_cases(cases)
    by_id = {c["case_id"]: c for c in picked}

    baselines = ["V0", "B0", "B1", "B2", "B3", "B4", "B5", "B6"]
    rows_all = {b: sorted(load_rows(outdir, b).values(), key=lambda r: r["case_id"])
                for b in baselines}

    out = {"config": {
        "doctor_model": "deepseek-chat", "diag_model": "qwen-max",
        "judge_disease": "qwen-plus", "judge_etiology": "deepseek-chat",
        "render_model": "qwen-flash", "doctor_temperature": 0.0,
        "ablate_rules": True, "n_cases": len(picked), "max_turns": MAX_TURNS,
        "test_phase_max": 5, "seed": SEED,
        "baseline_strategy": BASELINE_STRATEGY,
        "phase1_source": PHASE1_SOURCE,
    }}

    # R1/R2（代码级确定性验证）
    out["R1R2_rules"] = verify_rules()

    # 诊断准确率（疾病层 + 病因层）
    diag = {}
    for b in baselines:
        rows = rows_all[b]
        acc_d, n_d = _acc(rows, "disease")
        acc_e, _ = _acc(rows, "etiology")
        diag[b] = {"n": n_d, "acc_disease": acc_d, "acc_etiology": acc_e}
    out["diagnosis"] = diag

    # 隐瞒识别率（指标②，B0–B6；V0 无隐瞒故 N/A）
    recog = {}
    for b in ["B0", "B1", "B2", "B3", "B4", "B5", "B6"]:
        rows = rows_all[b]
        n_conc = _agg_metric(rows, by_id, "n_concealed")
        n_rec = _agg_metric(rows, by_id, "n_recognized")
        recog[b] = {"n_concealed": n_conc, "n_recognized": n_rec,
                    "rate": n_rec / n_conc if n_conc else 0.0}
    out["recognition"] = recog

    # 检查精准率（指标③）+ 检查覆盖率（指标④，B4/B5/B6）
    prec = {}
    cov = {}
    for b in ["B4", "B5", "B6"]:
        rows = rows_all[b]
        prec[b] = _check_precision(rows, by_id)
        n_testable = _agg_metric(rows, by_id, "n_testable_concealed")
        n_covered = _agg_metric(rows, by_id, "n_covered")
        cov[b] = {"n_testable_concealed": n_testable, "n_covered": n_covered,
                  "rate": n_covered / n_testable if n_testable else 0.0}
    out["check_precision"] = prec
    out["check_coverage"] = cov

    # ---- V1：诊断梯度 B0 ≤ 各增强 ≤ V0，且 B0 vs V0 显著（McNemar）----
    b0 = rows_all["B0"]
    v0 = rows_all["V0"]
    v1_mcnemar = _mcnemar_paired(b0, v0, "disease")
    acc_b0 = diag["B0"]["acc_disease"]
    acc_v0 = diag["V0"]["acc_disease"]
    grad_ok = {}
    for b in ["B1", "B2", "B3", "B4", "B5", "B6"]:
        acc = diag[b]["acc_disease"]
        grad_ok[b] = bool(acc_b0 - 1e-9 <= acc <= acc_v0 + 1e-9)
    out["V1_gradient"] = {
        "acc_B0": acc_b0, "acc_V0": acc_v0,
        "B0_vs_V0_mcnemar": v1_mcnemar,
        "B0_le_enhanced_le_V0": grad_ok,
        "all_enhanced_in_range": all(grad_ok.values()),
        "B0_vs_V0_significant": v1_mcnemar["p"] < 0.05,
    }

    # ---- V2：隐瞒识别率 B0 < B2 ----
    out["V2_recognition"] = {
        "B0": recog["B0"], "B2": recog["B2"],
        "B0_lt_B2": recog["B0"]["rate"] < recog["B2"]["rate"],
    }

    # ---- V3：检查精准率 B4 << B5 ----
    p4 = prec.get("B4", {}).get("precision", 0.0)
    p5 = prec.get("B5", {}).get("precision", 0.0)
    out["V3_precision"] = {
        "B4": prec.get("B4"), "B5": prec.get("B5"), "B6": prec.get("B6"),
        "B4_ltlt_B5": p4 < p5 and p5 - p4 > 0.5,
    }

    # ---- V4：B3 vs B0（假设驱动的价值，如实报，不硬凑）----
    b3 = rows_all["B3"]
    out["V4_hypothesis"] = {
        "B0": {"acc_disease": diag["B0"]["acc_disease"]},
        "B3": {"acc_disease": diag["B3"]["acc_disease"]},
        "delta": diag["B3"]["acc_disease"] - diag["B0"]["acc_disease"],
        "B3_vs_B0_mcnemar": _mcnemar_paired(b3, b0, "disease"),
    }

    # ---- 汇总判定（V5 兜底）----
    verdict = {
        "R1": out["R1R2_rules"]["R1_pure_literature_probability"],
        "R2": out["R1R2_rules"]["R2_no_100pct_avoidance"],
        "V1": out["V1_gradient"]["B0_vs_V0_significant"],
        "V2": out["V2_recognition"]["B0_lt_B2"],
        "V3": out["V3_precision"]["B4_ltlt_B5"],
        "V4": None,  # V4 是「如实报」，无通过/不通过硬判
    }
    out["verdict"] = verdict
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cases", help="data/p2self_formal140_20261203.json")
    ap.add_argument("--probs", default="data/simulator_probs_v3_20261127.json")
    ap.add_argument("--out", default="outputs/d7_baselines")
    ap.add_argument("--baseline", default=None,
                    choices=["V0", "B0", "B1", "B2", "B3", "B4", "B5", "B6"])
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--max-turns", type=int, default=MAX_TURNS)
    ap.add_argument("--report-only", action="store_true")
    args = ap.parse_args()

    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)

    if args.report_only:
        rep = report(outdir, args.cases)
        with open(outdir / "d7_report.json", "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=2, default=str)
        print("=== R1/R2 规则修正 ===", json.dumps(rep["R1R2_rules"], ensure_ascii=False))
        print("=== 诊断准确率 ===", json.dumps(rep["diagnosis"], ensure_ascii=False))
        print("=== 隐瞒识别率 ===", json.dumps(rep["recognition"], ensure_ascii=False))
        print("=== 检查精准率 ===", json.dumps(rep["check_precision"], ensure_ascii=False))
        print("=== 检查覆盖率 ===", json.dumps(rep["check_coverage"], ensure_ascii=False))
        print("=== V1 梯度 ===", json.dumps(rep["V1_gradient"], ensure_ascii=False))
        print("=== V2 识别 ===", json.dumps(rep["V2_recognition"], ensure_ascii=False))
        print("=== V3 精准 ===", json.dumps(rep["V3_precision"], ensure_ascii=False))
        print("=== V4 假设驱动 ===", json.dumps(rep["V4_hypothesis"], ensure_ascii=False))
        print("=== verdict ===", json.dumps(rep["verdict"], ensure_ascii=False))
        print(f"\n汇总 -> {outdir}/d7_report.json")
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

    # B4/B5/B6 需要复用生产者的阶段一（读全量）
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
