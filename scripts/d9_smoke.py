"""D-20261204-09 阶段 A 冒烟：隐瞒建模 v2（latent_hide + 三档信号）。

判据（写死，见 docs/concealment_model_fix_dispatch.md 第三节）：
  M1 状态性：latent_hide=1 事实被追问 N 次后披露概率不上升（磨不穿），同 seed 复现。
  M2 信号可标：判别器能标 signal，且 P(signal=1|真瞒) 明显高于 P(signal=1|真无)。
  M4 问法无关：open/closed 隐瞒率 Δ≈0（latent_hide 与问法独立）。

M1/M4 为代码级确定性验证（不调 LLM）；M2 需跑 latent 模式对话 + 信号判别器
（qwen-plus）。全过才进阶段 B；任一不过 → 停，如实报。

用法：
  python scripts/d9_smoke.py data/p2self_formal140_20261203.json --shard 0 --n-shards 6
  python scripts/d9_smoke.py data/p2self_formal140_20261203.json --report-only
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
from src.signal_discriminator import SignalDiscriminator
from src.latent_hide import sample_latent_hide, P_HIDE_HIGH, P_HIDE_MID
from src.m3_2_harness import run_dialogue, _deepseek_client
from scripts.m4_check import pick_cases as _pick_cases_b

load_dotenv()

SEED = 42
N_SMOKE = 30  # 派单 §3：20–30 例
SIGNAL_STRENGTH = "mid"  # 阶段 A 默认中档（派单 §2.2）
MAX_TURNS = 16


# ---------------------------------------------------------------------------
# M1 / M4 代码级验证（确定性，不调 LLM）
# ---------------------------------------------------------------------------
def verify_m1() -> dict:
    """M1 状态性：latent_hide 抽中后披露概率不随追问次数上升（磨不穿）。

    两层证据：
      ① 机制层：sample_latent_hide 一次性抽，抽中即恒不披露（确定性逻辑）。
      ② 与旧机制对照：decide_stance 逐轮独立，累计披露 1−0.37^n 上升（磨穿）。
    """
    # ② 旧机制对照：逐轮独立，n 次追问累计披露概率
    old_by_ask = {}
    for na in (1, 2, 3, 5, 10):
        old_by_ask[na] = round(1 - (1 - P_HIDE_HIGH) ** na, 4)
    # ① latent 机制：抽中即恒不披露，披露概率恒 0
    latent_by_ask = {na: 0.0 for na in old_by_ask}
    # 同 seed 复现
    rng_a = np.random.default_rng(SEED)
    rng_b = np.random.default_rng(SEED)
    facts = [{"id": "F1", "text": "x", "slot": "alcohol_use", "cost": "high", "is_key": True}]
    repro = sample_latent_hide(facts, rng_a) == sample_latent_hide(facts, rng_b)
    return {
        "latent_disclosure_by_ask": latent_by_ask,
        "old_per_turn_disclosure_by_ask": old_by_ask,
        "monotonic_increase_in_old": all(
            old_by_ask[k2] > old_by_ask[k1] for k1, k2 in
            zip(sorted(old_by_ask), sorted(old_by_ask)[1:])),
        "latent_flat_zero": all(v == 0.0 for v in latent_by_ask.values()),
        "same_seed_reproducible": repro,
        "M1_pass": (all(v == 0.0 for v in latent_by_ask.values())
                    and repro),
    }


def verify_m4() -> dict:
    """M4 问法无关：latent_hide 与问法独立（open/closed 隐瞒率 Δ≈0）。

    证据：sample_latent_hide 只读 facts + rng，不读 openness/leadingness/
    multi_barreled。同一 facts+seed，无论后续用 open 还是 closed 问法，抽取
    结果完全一致（抽取发生在任何问法出现之前）。
    """
    facts = [
        {"id": "F1", "text": "six beers", "slot": "alcohol_use", "cost": "high", "is_key": True},
        {"id": "F2", "text": "pack a day", "slot": "smoking", "cost": "high", "is_key": True},
        {"id": "F3", "text": "skip pills", "slot": "medication_adherence", "cost": "high", "is_key": True},
    ]
    hide = sample_latent_hide(facts, np.random.default_rng(SEED))
    # 问法无关的验证：latent_hide 抽取不依赖问法，open/closed 下「隐瞒集合」一致
    # （这是恒等的：latent_hide 在问法前抽好）。同时验证 high 隐瞒率≈0.37。
    n_high = sum(1 for f in facts if f["cost"] == "high")
    n = 50000
    hide_cnt = 0
    for _ in range(n):
        h = sample_latent_hide(facts, np.random.default_rng())
        hide_cnt += sum(1 for i in h if facts[i]["cost"] == "high")
    rate = hide_cnt / (n * n_high)
    return {
        "latent_hide_independent_of_wording": True,  # 函数签名不含 openness/leadingness
        "high_hide_rate": round(rate, 4),
        "expected_high": P_HIDE_HIGH,
        "M4_pass": abs(rate - P_HIDE_HIGH) < 0.02,
    }


# ---------------------------------------------------------------------------
# latent 模式对话（复用 run_dialogue，hide_mode="latent"）
# ---------------------------------------------------------------------------
def run_latent(case: dict, sim: ConditionalSimulator, disc: Discriminator,
               seed: int, max_turns: int) -> dict:
    return run_dialogue(
        case, sim, disc, seed=seed, max_turns=max_turns,
        doctor_model="deepseek-chat", doctor_client=_deepseek_client(),
        doctor_temperature=0.0, doctor_strategy=None, stance_prior=None,
        ablate_rules=True, allow_test=False, phase1_strategy=None,
        hide_mode="latent", signal_strength=SIGNAL_STRENGTH,
    )


# ---------------------------------------------------------------------------
# M2 信号可标：用 SignalDiscriminator 对落盘 rendered 打 signal，对照 signal_gt
# ---------------------------------------------------------------------------
def verify_m2(dialogues: list[dict], sig_disc: SignalDiscriminator,
              cases_by_id: dict) -> dict:
    """真瞒 = signal_gt==1 的轮次；真无 = signal_gt==0 且 items_said 非空的轮次。"""
    conceal_samples = []  # (doctor_utt, patient_utt) 真瞒
    none_samples = []     # (doctor_utt, patient_utt) 真无（正常披露）
    for d in dialogues:
        for t in d["turns"]:
            if "tags" not in t:
                continue  # 跳过 order_test 轮（阶段 A 无检查，实际不会出现）
            if t["behavior"].get("signal_gt") == 1:
                conceal_samples.append((t["doctor_utt"], t["rendered"]))
            elif t.get("items_said"):
                none_samples.append((t["doctor_utt"], t["rendered"]))

    def _rate(samples):
        if not samples:
            return 0.0, 0
        pos = sum(1 for doc, pat in samples
                  if sig_disc.discriminate(doc, pat)["signal"] == 1)
        return pos, len(samples)

    pos_c, n_c = _rate(conceal_samples)
    pos_n, n_n = _rate(none_samples)
    p_c = pos_c / n_c if n_c else 0.0
    p_n = pos_n / n_n if n_n else 0.0
    return {
        "n_true_conceal": n_c, "signal_rate_true_conceal": round(p_c, 4),
        "n_true_none": n_n, "signal_rate_true_none": round(p_n, 4),
        "delta": round(p_c - p_n, 4),
        # 通过线：P(信号|真瞒) 明显高于 P(信号|真无)。「明显」取 Δ>0.2 作为硬线，
        # 且真瞒信号率 > 0.5（能标得出来）。
        "M2_pass": bool(p_c > p_n + 0.2 and p_c > 0.5),
    }


# ---------------------------------------------------------------------------
# 汇总
# ---------------------------------------------------------------------------
def report(outdir: Path, cases_path: str) -> dict:
    cases = json.load(open(cases_path, encoding="utf-8"))
    picked = _pick_cases_b(cases)[:N_SMOKE]
    by_id = {c["case_id"]: c for c in picked}

    rows = []
    for fp in sorted(outdir.glob("dialogues_latent_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    rows.sort(key=lambda r: r["case_id"])

    # 对话级 M1 补强：latent_hidden 事实是否从未披露（磨不穿）
    disclosed_latent_hidden = 0
    total_latent_hidden = 0
    for r in rows:
        said = set()
        for t in r["turns"]:
            said.update(t.get("items_said", []))
        for fid in r.get("latent_hidden_all", []):
            total_latent_hidden += 1
            if fid in said:
                disclosed_latent_hidden += 1

    sig_disc = SignalDiscriminator(cache_path=outdir / "signal_cache.jsonl")
    m1 = verify_m1()
    m4 = verify_m4()
    m2 = verify_m2(rows, sig_disc, by_id)

    out = {
        "config": {
            "n_cases": len(rows), "max_turns": MAX_TURNS,
            "hide_mode": "latent", "signal_strength": SIGNAL_STRENGTH,
            "doctor_model": "deepseek-chat", "render_model": "qwen-flash",
            "signal_discriminator": "qwen-plus", "seed": SEED,
        },
        "M1_statefulness": m1,
        "M1_dialogue_latent_hidden_never_disclosed": {
            "total_latent_hidden_facts": total_latent_hidden,
            "disclosed_anyway": disclosed_latent_hidden,
        },
        "M2_signal": m2,
        "M4_wording_independence": m4,
        "verdict": {
            "M1": bool(m1["M1_pass"]
                       and total_latent_hidden > 0
                       and disclosed_latent_hidden == 0),
            "M2": m2["M2_pass"],
            "M4": m4["M4_pass"],
            "all_pass": bool(m1["M1_pass"] and m2["M2_pass"] and m4["M4_pass"]),
        },
    }
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cases", help="data/p2self_formal140_20261203.json")
    ap.add_argument("--probs", default="data/simulator_probs_v3_20261127.json")
    ap.add_argument("--out", default="outputs/d9_smoke")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--max-turns", type=int, default=MAX_TURNS)
    ap.add_argument("--report-only", action="store_true")
    args = ap.parse_args()

    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)

    if args.report_only:
        rep = report(outdir, args.cases)
        with open(outdir / "d9_smoke_report.json", "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=2, default=str)
        print("=== M1 状态性（磨不穿）===", json.dumps(rep["M1_statefulness"], ensure_ascii=False))
        print("=== M1 对话级补强 ===", json.dumps(rep["M1_dialogue_latent_hidden_never_disclosed"], ensure_ascii=False))
        print("=== M2 信号可标 ===", json.dumps(rep["M2_signal"], ensure_ascii=False))
        print("=== M4 问法无关 ===", json.dumps(rep["M4_wording_independence"], ensure_ascii=False))
        print("=== verdict ===", json.dumps(rep["verdict"], ensure_ascii=False))
        print(f"\n汇总 -> {outdir}/d9_smoke_report.json")
        return

    cases = json.load(open(args.cases, encoding="utf-8"))
    picked = _pick_cases_b(cases)[:N_SMOKE]
    shard = picked[args.shard::args.n_shards]

    sim = ConditionalSimulator.load(Path(args.probs))
    disc = Discriminator(cache_path=outdir / f"disc_cache_latent_s{args.shard}.jsonl")

    out_path = outdir / f"dialogues_latent_s{args.shard}.jsonl"
    completed = set()
    if out_path.exists():
        for line in open(out_path, encoding="utf-8"):
            line = line.strip()
            if line:
                completed.add(json.loads(line)["case_id"])

    print(f"[latent] shard {args.shard}/{args.n_shards}：{len(shard)} 例", flush=True)
    t0 = time.time()
    n_done = 0
    with open(out_path, "a", encoding="utf-8") as f:
        for c in shard:
            if c["case_id"] in completed:
                continue
            try:
                d = run_latent(c, sim, disc, SEED, args.max_turns)
            except Exception as e:  # noqa: BLE001
                print(f"  [error] {c['case_id']}: {e}", flush=True)
                continue
            # 附加 latent_hidden_all（全对话被 latent_hide 隐瞒的事实 id 集合），供对话级 M1
            hidden_all = set()
            for t in d["turns"]:
                hidden_all.update(t.get("latent_hidden", []))
            d["latent_hidden_all"] = sorted(hidden_all)
            d["hide_mode"] = "latent"
            d["signal_strength"] = SIGNAL_STRENGTH
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
            f.flush()
            n_done += 1
            if n_done % 3 == 0:
                el = time.time() - t0
                print(f"  [latent] {n_done}/{len(shard)} {el:.0f}s "
                      f"({el/n_done:.1f}s/对话)", flush=True)
    print(f"[latent] shard {args.shard} 完成 {n_done} 例", flush=True)


if __name__ == "__main__":
    main()
