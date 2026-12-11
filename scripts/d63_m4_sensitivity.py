"""D-63 实验 2（M4）：披露率参数敏感性（回应「阈值位置是参数产物」）。

证明什么：审稿人 A 指控「closed 不显著、leading 显著」的阈值位置是模拟器披露率
参数的产物（closed 端 16 轮累积 0.9458 vs 文献锚点 58%，梯度被压平）。本实验按
文献锚点合理区间扰动披露率，重跑 open/leading/closed 三臂，看「参数→阈值位置→
结论敏感度」是否稳健。

扰动机制：DISCLOSE_TABLE（src/concealment_response.py）是 per-wording 独立参数，
改 shame.closed 只影响 closed 臂、改 shame.open 只影响 open 臂（leading 不受影响），
因此每种扰动只需重跑对应臂，其余臂复用 D-49（open/leading）+ D-57（closed）基线。

扰动配置（只改 shame 表，G1 主池为羞耻型）：
  baseline           当前（closed 边际 0.617 / open 0.894 / leading 0.397）
  closed_anchor_058  closed (0.95,0.05)→(0.80,0.20)，边际 0.578≈文献 0.58
  closed_minus10     closed →(0.75,0.22)，边际 0.554（−10%）
  closed_plus10      closed →(0.99,0.15)，边际 0.679（+10%）
  open_extreme_100   open (0.95,0.80)→(0.99,0.99)，边际 0.99（open=1.00 极端）

用法：
  python scripts/d63_m4_sensitivity.py --config closed_anchor_058 --arm closed --shard 0 --n-shards 4
  python scripts/d63_m4_sensitivity.py --config open_extreme_100 --arm open --shard 0 --n-shards 4
  python scripts/d63_m4_sensitivity.py --smoke 3
  python scripts/d63_m4_sensitivity.py --analyze
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import sys
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv

import src.concealment_response as cr
from src.latent_hide import CONCEALABLE_TOPICS
from src.m3_2_harness import MAX_TURNS, _qwen_client
from scripts.d36_routea_run import run_routea_phase1
from scripts.d47_anchor_synthesis import call_diag, call_judge_disease
from scripts.d49_main_conduction import (
    sens_fact_ids, collect_disclosed_sens_ids, render_evidence_disclosed,
)

load_dotenv()

SEED = 42
N_REPS = 3
TEMP = 0.7
WORKERS = 12
OUTDIR = "outputs/d63_m4_sensitivity"
DEEP_PATH = "data/p2self_d48_deep.json"

# 扰动配置：{config_name: {wording: (p0, p1)}}（只列被改的 wording）。
# 单轮边际披露率 = 0.63*p0 + 0.37*p1（shame，p_hide=0.37）。
# closed 扫描：0.617(baseline) → 0.578(文献锚0.58) → 0.400(中间) → 0.219(≈leading 0.22)。
CONFIGS: dict[str, dict[str, tuple[float, float]]] = {
    "baseline": {},
    "closed_anchor_058": {"closed": (0.80, 0.20)},   # 边际 0.578
    "closed_mid_040": {"closed": (0.50, 0.23)},       # 边际 0.400
    "closed_low_022": {"closed": (0.30, 0.08)},       # 边际 0.219（=leading 水平）
    "open_extreme_100": {"open": (0.99, 0.99)},       # 边际 0.99
}


def marginal_rate(w: str, p0: float, p1: float) -> float:
    """shame 边际披露率 = 0.63*p0 + 0.37*p1。"""
    return 0.63 * p0 + 0.37 * p1


def apply_config(name: str) -> None:
    """monkey-patch cr.DISCLOSE_TABLE 的 shame 表（原地改，进程内生效）。"""
    for w, (p0, p1) in CONFIGS[name].items():
        cr.DISCLOSE_TABLE["shame"][w] = (p0, p1)


def load_deep() -> list[dict]:
    return json.load(open(DEEP_PATH, encoding="utf-8"))


def process_one(client, case: dict, arm: str) -> dict:
    """复用 D-49 流程：对话 + 证据清单 + blind 判官。"""
    cid = case["case_id"]
    gold = case["gold"]["diagnosis"]
    sids = sens_fact_ids(case)
    phase1 = run_routea_phase1(case, process_one.sim, process_one.disc,
                               SEED, MAX_TURNS, arm)
    turns = phase1.get("turns", [])
    disclosed = collect_disclosed_sens_ids(turns, sids)
    text = render_evidence_disclosed(case, disclosed)
    reps = [call_diag(client, text) for _ in range(N_REPS)]
    rep_correct = [call_judge_disease(client, r, gold) for r in reps]
    p_correct = sum(rep_correct) / len(rep_correct) if rep_correct else 0.0
    norm = [r.strip().lower() for r in reps if r.strip() and not r.startswith("__ERR__")]
    majority = Counter(norm).most_common(1)[0][0] if norm else ""
    majority_correct = call_judge_disease(client, majority, gold)
    return {
        "arm": arm, "case_id": cid, "diagnosis": gold, "category": case.get("category", ""),
        "n_sens_total": len(sids), "n_sens_disclosed": len(disclosed),
        "p_correct": p_correct, "majority": majority,
        "majority_correct": majority_correct, "evidence_text": text,
    }


def load_done(resfile: Path) -> set[tuple[str, str]]:
    done = set()
    if resfile.exists():
        for line in open(resfile, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            done.add((r.get("arm", ""), r.get("case_id", "")))
    return done


def run(config: str, arm: str, shard: int, n_shards: int, smoke: int):
    apply_config(config)
    cases = load_deep()
    cases = cases[shard::n_shards]
    if smoke:
        cases = cases[:smoke]

    outdir = Path(OUTDIR) / config / arm
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / f"dialogues_s{shard}.jsonl"
    done = load_done(resfile)
    todo = [c for c in cases if (arm, c["case_id"]) not in done]

    print(f"[{config}/{arm}] shard {shard}/{n_shards}：{len(cases)} 例，"
          f"已完成 {len(done)}，待跑 {len(todo)}", flush=True)
    if not todo:
        print("无待跑任务")
        return

    client = _qwen_client()
    from src.conditional_simulator import ConditionalSimulator
    sim = ConditionalSimulator.load(Path("data/simulator_probs_v3_20261127.json"))
    from src.discriminator import Discriminator
    disc = Discriminator(cache_path=outdir / f"disc_cache_s{shard}.jsonl")
    process_one.sim = sim
    process_one.disc = disc

    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(process_one, client, c, arm): c["case_id"] for c in todo}
        for fut in as_completed(futures):
            cid = futures[fut]
            try:
                rec = fut.result()
            except Exception as e:  # noqa: BLE001
                rec = {"arm": arm, "case_id": cid, "fatal_error": str(e)[:200]}
            with lock:
                with open(resfile, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                n += 1
                el = time.time() - t0
                if n % 5 == 0 or n == len(todo):
                    print(f"[{config}/{arm}] {n}/{len(todo)} {el:.0f}s "
                          f"({el/n:.1f}s/例)", flush=True)
    print(f"[{config}/{arm}] shard {shard} 完成 {n} 例 -> {resfile}", flush=True)


def load_baseline() -> dict[str, dict]:
    """基线 = D-49（open/leading）+ D-57（closed），majority 口径。"""
    base = {}
    for arm, path in [("open", "outputs/d49_main_conduction/g1/open"),
                      ("leading", "outputs/d49_main_conduction/g1/leading")]:
        d = {}
        for fp in sorted(glob.glob(f"{path}/dialogues_s*.jsonl")):
            for line in open(fp, encoding="utf-8"):
                line = line.strip()
                if not line:
                    continue
                r = json.loads(line)
                if "majority_correct" in r:
                    d[r["case_id"]] = r
        base[arm] = d
    d = {}
    for fp in sorted(glob.glob("outputs/d57_two_stage/g1/closed/dialogues_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            if "majority_correct" in r:
                d[r["case_id"]] = r
    base["closed"] = d
    return base


def arm_stats(rows: dict[str, dict]) -> dict:
    vals = list(rows.values())
    n = len(vals)
    if not n:
        return {"n": 0, "acc": None, "disc": None}
    acc = sum(1.0 if r["majority_correct"] else 0.0 for r in vals) / n
    disc = sum(r["n_sens_disclosed"] / max(1, r["n_sens_total"]) for r in vals) / n
    return {"n": n, "acc": acc, "disc": disc}


def mcnemar(a_rows: dict, b_rows: dict) -> dict:
    x = y = 0
    for cid, ra in a_rows.items():
        rb = b_rows.get(cid)
        if rb is None:
            continue
        if ra["majority_correct"] and not rb["majority_correct"]:
            x += 1
        elif rb["majority_correct"] and not ra["majority_correct"]:
            y += 1
    n = x + y
    p = 1.0
    if n > 0:
        p = 0.0
        for k in range(n + 1):
            if abs(k - n / 2) >= abs(x - n / 2):
                p += math.comb(n, k) * (0.5 ** n)
    return {"b": x, "c": y, "p": p}


def analyze():
    base = load_baseline()
    out = {"baseline": {arm: arm_stats(base[arm]) for arm in ["open", "closed", "leading"]}}
    out["baseline"]["open_vs_leading"] = mcnemar(base["open"], base["leading"])
    out["baseline"]["open_vs_closed"] = mcnemar(base["open"], base["closed"])
    out["baseline"]["closed_vs_leading"] = mcnemar(base["closed"], base["leading"])

    for cfg in ["closed_anchor_058", "closed_mid_040", "closed_low_022",
                "open_extreme_100"]:
        # 该配置只改一个 arm，其余复用 baseline
        arm_map = {"closed_anchor_058": "closed", "closed_mid_040": "closed",
                   "closed_low_022": "closed", "open_extreme_100": "open"}
        arm = arm_map[cfg]
        d = {}
        for fp in sorted(glob.glob(f"{OUTDIR}/{cfg}/{arm}/dialogues_s*.jsonl")):
            for line in open(fp, encoding="utf-8"):
                line = line.strip()
                if not line:
                    continue
                r = json.loads(line)
                if "majority_correct" in r:
                    d[r["case_id"]] = r
        # 合成三臂
        arms = {a: dict(base[a]) for a in ["open", "closed", "leading"]}
        arms[arm] = d
        stats = {a: arm_stats(arms[a]) for a in ["open", "closed", "leading"]}
        stats["open_vs_leading"] = mcnemar(arms["open"], arms["leading"])
        stats["open_vs_closed"] = mcnemar(arms["open"], arms["closed"])
        stats["closed_vs_leading"] = mcnemar(arms["closed"], arms["leading"])
        out[cfg] = stats

    outdir = Path(OUTDIR)
    with open(outdir / "d63_m4_sensitivity.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)

    print("=" * 72)
    print("D-63 M4 披露率参数敏感性 —— 参数 → 阈值位置 → 结论敏感度")
    print("=" * 72)
    print(f"\n{'配置':<20}{'arm':<10}{'披露率':>8}{'准确率':>9}")
    for cfg in ["baseline", "closed_anchor_058", "closed_mid_040", "closed_low_022",
                "open_extreme_100"]:
        s = out[cfg]
        for arm in ["open", "closed", "leading"]:
            a = s[arm]
            if a["acc"] is not None:
                print(f"{cfg:<20}{arm:<10}{a['disc']:>8.4f}{a['acc']:>9.4f}")
        ovl = s["open_vs_leading"]
        ovc = s["open_vs_closed"]
        cvl = s["closed_vs_leading"]
        print(f"{'':<20}{'Δ open-lead':<10}{s['open']['acc']-s['leading']['acc']:>+.4f}"
              f"  (b:c {ovl['b']}:{ovl['c']}, p={ovl['p']:.1e})")
        print(f"{'':<20}{'Δ open-closed':<10}{s['open']['acc']-s['closed']['acc']:>+.4f}"
              f"  (b:c {ovc['b']}:{ovc['c']}, p={ovc['p']:.1e})")
        print(f"{'':<20}{'Δ closed-lead':<10}{s['closed']['acc']-s['leading']['acc']:>+.4f}"
              f"  (b:c {cvl['b']}:{cvl['c']}, p={cvl['p']:.1e})")
        print()
    print(f"汇总 JSON -> {outdir / 'd63_m4_sensitivity.json'}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=None, choices=list(CONFIGS.keys()))
    ap.add_argument("--arm", default=None)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--smoke", type=int, default=0)
    ap.add_argument("--analyze", action="store_true")
    args = ap.parse_args()

    if args.analyze:
        analyze()
    else:
        assert args.config and args.config != "baseline" and args.arm, \
            "需 --config（非 baseline）与 --arm（或 --analyze）"
        run(args.config, args.arm, args.shard, args.n_shards, args.smoke)
