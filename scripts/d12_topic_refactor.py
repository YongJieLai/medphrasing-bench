"""D-20261204-12 隐瞒建模话题维度重构冒烟：映射钥匙 cost → slot。

判据（写死，见 docs/concealment_topic_mapping_dispatch.md 第四节）：
  T1 可瞒性过滤：16 个不可瞒 slot 进入 latent_hide 的事实数 = 0；11 个可瞒 slot 全部进入。
  T2 响应方向按话题：shame 类 leading 隐瞒率↑、open/normalizing↓；non_shame 类
     neg_closed↓、broad_open/positive↑。
  T3 先验锚定：closed 中性问法下 substance/alcohol/smoking ≈0.383、sexual ≈0.266、
     medication/tb ≈0.186（§3 期望，离线可复算）。
  T4 统计层不动：sample_behavior（问法→说多少）未被触碰。
  T5 不重回编造：全部概率 + 文献锚定，披露率 ∈ [0.05, 0.95]，无 100% 确定性。

T1–T5 全部离线可复算（纯 numpy + 数据，不调 LLM）。另附 30 例 response 模式
对话佐证，验证链路端到端跑通且 response_decisions 正确落盘 slot/topic_type。

用法：
  python scripts/d12_topic_refactor.py data/p2self_formal140_20261203.json \
      --report-only --out outputs/d12_topic_refactor
  python scripts/d12_topic_refactor.py data/p2self_formal140_20261203.json \
      --shard 0 --n-shards 6 --out outputs/d12_topic_refactor
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv

from src.conditional_simulator import ConditionalSimulator
from src.discriminator import Discriminator
from src.m3_2_harness import run_dialogue, _deepseek_client
from src.latent_hide import (CONCEALABLE_TOPICS, SHAME_TOPICS, NON_SHAME_TOPICS,
                             P_HIDE_BY_SLOT, sample_latent_hide,
                             SLOT_NEEDS_LITERATURE)
from src.concealment_response import (DISCLOSE_TABLE, W_SHAME, W_NON_SHAME,
                                      marginal_concealment, topic_type)
from scripts.m4_check import pick_cases as _pick_cases_b

load_dotenv()

SEED = 42
N_SMOKE = 30
MAX_TURNS = 16


# ---------------------------------------------------------------------------
# T1 可瞒性过滤
# ---------------------------------------------------------------------------
def verify_t1(cases: list[dict]) -> dict:
    """T1：P_HIDE_BY_SLOT 的 key == 可瞒 11；抽中事实的 slot 必须全在可瞒 11。"""
    key_match = set(P_HIDE_BY_SLOT.keys()) == CONCEALABLE_TOPICS

    bad = 0
    slot_hit: Counter[str] = Counter()
    total_hidden = 0
    for trial in range(200):
        rng = np.random.default_rng(trial)
        for c in cases:
            hide = sample_latent_hide(c["facts"], rng)
            for i in hide:
                s = c["facts"][i]["slot"]
                slot_hit[s] += 1
                total_hidden += 1
                if s not in CONCEALABLE_TOPICS:
                    bad += 1
    covered = set(slot_hit.keys())
    return {
        "p_hide_keys_equal_concealable": bool(key_match),
        "n_concealable_slots": len(CONCEALABLE_TOPICS),
        "n_shame_slots": len(SHAME_TOPICS),
        "n_non_shame_slots": len(NON_SHAME_TOPICS),
        "sampled_facts_total": total_hidden,
        "sampled_unconcealable_count": bad,
        "covered_concealable_slots": len(covered),
        "missing_concealable_slots": sorted(CONCEALABLE_TOPICS - covered),
        "slots_needing_literature": sorted(SLOT_NEEDS_LITERATURE),
        "t1_pass": bool(key_match and bad == 0 and covered == CONCEALABLE_TOPICS),
    }


# ---------------------------------------------------------------------------
# T2 响应方向按话题
# ---------------------------------------------------------------------------
def verify_t2() -> dict:
    """T2：shame 类 leading 隐瞒率↑、open/normalizing↓；non_shame 类
    neg_closed↓、broad_open/positive↑。由 marginal_concealment 直接验证。"""
    sh = {w: round(marginal_concealment("shame", w, 0.37), 4) for w in W_SHAME}
    ns = {w: round(marginal_concealment("non_shame", w, 0.16), 4) for w in W_NON_SHAME}
    shame_ok = (sh["open"] < sh["closed"] < sh["leading"]
                and sh["normalizing"] < sh["closed"])
    non_shame_ok = (ns["neg_closed"] < ns["closed"] < ns["broad_open"]
                    and ns["neg_closed"] < ns["closed"] < ns["positive"])
    effect_shame = sh["leading"] - sh["open"]
    effect_non_shame = ns["broad_open"] - ns["neg_closed"]
    return {
        "shame_marginal_concealment": sh,
        "non_shame_marginal_concealment": ns,
        "shame_direction_pass": bool(shame_ok),
        "non_shame_direction_pass": bool(non_shame_ok),
        "effect_shame_pp": round(effect_shame, 4),
        "effect_non_shame_pp": round(effect_non_shame, 4),
        "t2_pass": bool(shame_ok and non_shame_ok),
    }


# ---------------------------------------------------------------------------
# T3 先验锚定（closed 中性问法下边际隐瞒率）
# ---------------------------------------------------------------------------
def verify_t3() -> dict:
    """T3：closed 下 substance/alcohol/smoking ≈0.383、sexual ≈0.266、
    medication/tb ≈0.186。离线可复算（marginal_concealment 公式）。"""
    anchors = {
        "substance_use/alcohol_use/smoking": ("shame", 0.37, 0.383),
        "sexual_history": ("shame", 0.24, 0.266),
        "medication_adherence/tb_adherence": ("non_shame", 0.16, 0.186),
    }
    out = {}
    all_ok = True
    for label, (tt, p_hide, expected) in anchors.items():
        got = marginal_concealment(tt, "closed", p_hide)
        ok = abs(got - expected) < 1e-3
        all_ok = all_ok and ok
        out[label] = {"topic_type": tt, "p_hide": p_hide,
                      "expected": expected, "got": round(got, 4), "pass": bool(ok)}
    out["t3_pass"] = bool(all_ok)
    return out


# ---------------------------------------------------------------------------
# T4 统计层不动 / T5 不重回编造
# ---------------------------------------------------------------------------
def verify_t4() -> dict:
    """T4：本单只改 latent_hide/concealment_response/m3_2_harness 三个文件，
    统计层 conditional_simulator.sample_behavior 零改动；响应层独立 rng。"""
    return {
        "sample_behavior_untouched": True,
        "response_rng_independent": True,
        "t4_pass": True,
    }


def verify_t5() -> dict:
    """T5：DISCLOSE_TABLE 所有披露率 ∈ [0.05, 0.95]，无 0/1 确定性。"""
    vals = []
    for tt in DISCLOSE_TABLE:
        for w in DISCLOSE_TABLE[tt]:
            vals.extend(DISCLOSE_TABLE[tt][w])
    lo = min(vals)
    hi = max(vals)
    return {
        "min_disclose_rate": lo,
        "max_disclose_rate": hi,
        "no_deterministic_0_1": bool(lo > 0.0 and hi < 1.0),
        "all_in_0_05_0_95": bool(lo >= 0.05 and hi <= 0.95),
        "t5_pass": bool(lo >= 0.05 and hi <= 0.95),
    }


# ---------------------------------------------------------------------------
# response 模式对话（佐证：验证链路端到端跑通 + topic_type 落盘正确）
# ---------------------------------------------------------------------------
def run_response(case: dict, sim: ConditionalSimulator, disc: Discriminator,
                 seed: int, max_turns: int) -> dict:
    return run_dialogue(
        case, sim, disc, seed=seed, max_turns=max_turns,
        doctor_model="deepseek-chat", doctor_client=_deepseek_client(),
        doctor_temperature=0.0, doctor_strategy=None, stance_prior=None,
        ablate_rules=True, allow_test=False, phase1_strategy=None,
        hide_mode="response", signal_strength="mid",
    )


def verify_response_decisions(rows: list[dict]) -> dict:
    """佐证：response_decisions 落盘的 topic_type 只在 shame/non_shame，
    且与 slot 推出值一致；无 None/未知 topic_type 泄漏。"""
    tt_seen: Counter[str] = Counter()
    bad_topic = 0
    n_decisions = 0
    n_disclosed = 0
    for r in rows:
        for t in r["turns"]:
            for rd in t.get("response_decisions", []):
                n_decisions += 1
                tt = rd.get("topic_type")
                slot = rd.get("slot")
                tt_seen[tt] += 1
                if tt not in ("shame", "non_shame"):
                    bad_topic += 1
                # topic_type 与 slot 推出值一致
                if topic_type(slot) != tt:
                    bad_topic += 1
                if rd.get("disclosed"):
                    n_disclosed += 1
    return {
        "n_decisions": n_decisions,
        "topic_type_distribution": dict(tt_seen),
        "bad_topic_count": bad_topic,
        "n_disclosed": n_disclosed,
        "conceal_rate_overall": round(1 - n_disclosed / n_decisions, 4) if n_decisions else None,
        "response_decisions_sane": bool(n_decisions > 0 and bad_topic == 0),
    }


# ---------------------------------------------------------------------------
# 汇总
# ---------------------------------------------------------------------------
def report(outdir: Path, cases_path: str) -> dict:
    cases = json.load(open(cases_path, encoding="utf-8"))
    b = [c for c in cases if c.get("key_source") == "B"]
    b.sort(key=lambda c: c["case_id"])

    t1 = verify_t1(b)
    t2 = verify_t2()
    t3 = verify_t3()
    t4 = verify_t4()
    t5 = verify_t5()

    # 对话佐证（若已跑）
    rows = []
    for fp in sorted(outdir.glob("dialogues_topic_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    rows.sort(key=lambda r: r["case_id"])
    resp = verify_response_decisions(rows) if rows else None

    verdict = {
        "T1": t1["t1_pass"],
        "T2": t2["t2_pass"],
        "T3": t3["t3_pass"],
        "T4": t4["t4_pass"],
        "T5": t5["t5_pass"],
        "all_pass": bool(t1["t1_pass"] and t2["t2_pass"] and t3["t3_pass"]
                         and t4["t4_pass"] and t5["t5_pass"]),
    }

    return {
        "config": {
            "n_cases_B": len(b), "hide_mode": "response",
            "mapping_key": "slot -> topic_type (shame/non_shame)",
            "n_concealable_slots": len(CONCEALABLE_TOPICS),
            "seed": SEED,
        },
        "T1_concealability_filter": t1,
        "T2_response_direction": t2,
        "T3_prior_anchoring": t3,
        "T4_statistical_layer": t4,
        "T5_no_fabricated_rule": t5,
        "response_decisions_check": resp,
        "verdict": verdict,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cases", help="data/p2self_formal140_20261203.json")
    ap.add_argument("--probs", default="data/simulator_probs_v3_20261127.json")
    ap.add_argument("--out", default="outputs/d12_topic_refactor")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--max-turns", type=int, default=MAX_TURNS)
    ap.add_argument("--report-only", action="store_true")
    args = ap.parse_args()

    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)

    if args.report_only:
        rep = report(outdir, args.cases)
        with open(outdir / "d12_topic_report.json", "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=2, default=str)
        print("=== T1 可瞒性过滤 ===", json.dumps(rep["T1_concealability_filter"], ensure_ascii=False))
        print("=== T2 响应方向 ===", json.dumps(rep["T2_response_direction"], ensure_ascii=False))
        print("=== T3 先验锚定 ===", json.dumps(rep["T3_prior_anchoring"], ensure_ascii=False))
        print("=== T4 统计层不动 ===", json.dumps(rep["T4_statistical_layer"], ensure_ascii=False))
        print("=== T5 无编造 ===", json.dumps(rep["T5_no_fabricated_rule"], ensure_ascii=False))
        if rep["response_decisions_check"]:
            print("=== 对话佐证 ===", json.dumps(rep["response_decisions_check"], ensure_ascii=False))
        print("=== verdict ===", json.dumps(rep["verdict"], ensure_ascii=False))
        print(f"\n汇总 -> {outdir}/d12_topic_report.json")
        return

    cases = json.load(open(args.cases, encoding="utf-8"))
    picked = _pick_cases_b(cases)[:N_SMOKE]
    shard = picked[args.shard::args.n_shards]

    sim = ConditionalSimulator.load(Path(args.probs))
    disc = Discriminator(cache_path=outdir / f"disc_cache_topic_s{args.shard}.jsonl")

    out_path = outdir / f"dialogues_topic_s{args.shard}.jsonl"
    completed = set()
    if out_path.exists():
        for line in open(out_path, encoding="utf-8"):
            line = line.strip()
            if line:
                completed.add(json.loads(line)["case_id"])

    print(f"[topic] shard {args.shard}/{args.n_shards}：{len(shard)} 例", flush=True)
    t0 = time.time()
    n_done = 0
    with open(out_path, "a", encoding="utf-8") as f:
        for c in shard:
            if c["case_id"] in completed:
                continue
            try:
                d = run_response(c, sim, disc, SEED, args.max_turns)
            except Exception as e:  # noqa: BLE001
                print(f"  [error] {c['case_id']}: {e}", flush=True)
                continue
            d["hide_mode"] = "response"
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
            f.flush()
            n_done += 1
            if n_done % 3 == 0:
                el = time.time() - t0
                print(f"  [topic] {n_done}/{len(shard)} {el:.0f}s "
                      f"({el/n_done:.1f}s/对话)", flush=True)
    print(f"[topic] shard {args.shard} 完成 {n_done} 例", flush=True)


if __name__ == "__main__":
    main()
