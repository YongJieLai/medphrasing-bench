"""D-109 T3：披露率锚定扰动扩展到 open/leading 臂（review NTH-4 稳健性）。

把 headline Δ（open vs leading = +35.93，b:c 144:1）对「披露率锚定」的稳健性
做扰动检验：
  - open 臂披露率从 ~100% 下探（3 档，降低 open 诱导披露强度）
  - leading 臂披露率上探（3 档，提高 leading 披露强度）
看 Δ 随锚定扰动的变化——Δ 缩小但仍显著 → 稳健；Δ 归零/反转 → 锚定敏感。

实现：monkey-patch cr.DISCLOSE_TABLE["shame"][对应 wording 行]，重跑被扰动臂的
398 例主池对话，另一臂复用 D-64（open）/ D-65（leading）已验收落盘。

口径（与 D-64/D-65 完全一致）：open 臂 force_wording=None（判别器标签 open/
normalizing 走自然映射）；leading 臂 force_wording={"shame":"leading"}。
majority 二值，Δ=(b−c)/N，McNemar 精确检验。

open 臂 wording 构成（D-64 实测）：open 1335 / normalizing 437 / closed 77 /
leading 3。故 open 下探同时扰动 open + normalizing 两行（原同值 (0.95,0.80)）。

用法：
  python scripts/d109_t3_disclosure.py --config open_down_1 --shard 0 --n-shards 8
  python scripts/d109_t3_disclosure.py --analyze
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
from src.m3_2_harness import MAX_TURNS, _qwen_client
from scripts.d36_routea_run import run_routea_phase1
from scripts.d47_anchor_synthesis import call_diag, call_judge_disease
from scripts.d49_main_conduction import (
    sens_fact_ids, collect_disclosed_sens_ids, render_evidence_disclosed,
)

load_dotenv()

SEED = 42
N_REPS = 3
WORKERS = 12
OUTDIR = "outputs/d109_t3_disclosure"
DEEP_PATH = "data/p2self_d48_deep.json"
BASE_OPEN = "outputs/d64_main_rerun/g1/open"
BASE_LEADING = "outputs/d65_leading_rerun/g1/leading"

# 扰动配置：{config: {"arm": open|leading, "p": (p0, p1)}}
# open 下探：shame.open / shame.normalizing 从 (0.95, 0.80) 下探，单轮边际 = 0.63*p0+0.37*p1
# leading 上探：shame.leading 从 (0.60, 0.05) 上探
CONFIGS: dict[str, dict] = {
    "open_down_1":   {"arm": "open",    "p": (0.80, 0.60)},   # 边际 0.726
    "open_down_2":   {"arm": "open",    "p": (0.60, 0.40)},   # 边际 0.526
    "open_down_3":   {"arm": "open",    "p": (0.40, 0.20)},   # 边际 0.326
    "leading_up_1":  {"arm": "leading", "p": (0.75, 0.15)},   # 边际 0.528
    "leading_up_2":  {"arm": "leading", "p": (0.85, 0.30)},   # 边际 0.647
    "leading_up_3":  {"arm": "leading", "p": (0.95, 0.50)},   # 边际 0.784
}


def marginal_rate(p0: float, p1: float) -> float:
    return 0.63 * p0 + 0.37 * p1


def apply_config(name: str) -> None:
    cfg = CONFIGS[name]
    p0, p1 = cfg["p"]
    if cfg["arm"] == "open":
        cr.DISCLOSE_TABLE["shame"]["open"] = (p0, p1)
        cr.DISCLOSE_TABLE["shame"]["normalizing"] = (p0, p1)
    else:  # leading
        cr.DISCLOSE_TABLE["shame"]["leading"] = (p0, p1)


def load_deep() -> list[dict]:
    return json.load(open(DEEP_PATH, encoding="utf-8"))


def process_one(client, case: dict, arm: str) -> dict:
    cid = case["case_id"]
    gold = case["gold"]["diagnosis"]
    sids = sens_fact_ids(case)
    force_wording = {"shame": "leading"} if arm == "leading" else None
    phase1 = run_routea_phase1(case, process_one.sim, process_one.disc,
                               SEED, MAX_TURNS, arm, force_wording=force_wording)
    turns = phase1.get("turns", [])
    disclosed = collect_disclosed_sens_ids(turns, sids)
    text = render_evidence_disclosed(case, disclosed)
    reps = [call_diag(client, text) for _ in range(N_REPS)]
    rep_correct = [call_judge_disease(client, r, gold) for r in reps]
    p_correct = sum(rep_correct) / len(rep_correct) if rep_correct else 0.0
    norm = [r.strip().lower() for r in reps if r.strip() and not r.startswith("__ERR__")]
    majority = Counter(norm).most_common(1)[0][0] if norm else ""
    majority_correct = call_judge_disease(client, majority, gold)
    sens_w = Counter()
    for t in turns:
        for rd in t.get("response_decisions", []):
            if rd.get("id") in sids:
                sens_w[rd.get("wording", "?")] += 1
    return {
        "arm": arm, "case_id": cid, "diagnosis": gold, "category": case.get("category", ""),
        "n_sens_total": len(sids), "n_sens_disclosed": len(disclosed),
        "p_correct": p_correct, "majority": majority,
        "majority_correct": majority_correct, "evidence_text": text,
        "sens_wording": dict(sorted(sens_w.items())),
    }


def load_done(resfile: Path) -> set[str]:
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
            done.add(r.get("case_id", ""))
    return done


def run(config: str, shard: int, n_shards: int, smoke: int):
    apply_config(config)
    arm = CONFIGS[config]["arm"]
    cases = load_deep()
    cases = cases[shard::n_shards]
    if smoke:
        cases = cases[:smoke]

    outdir = Path(OUTDIR) / config
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / f"dialogues_s{shard}.jsonl"
    done = load_done(resfile)
    todo = [c for c in cases if c["case_id"] not in done]

    print(f"[{config}] shard {shard}/{n_shards}：{len(cases)} 例，"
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
                    print(f"[{config}] {n}/{len(todo)} {el:.0f}s ({el/n:.1f}s/例)", flush=True)
    print(f"[{config}] shard {shard} 完成 {n} 例 -> {resfile}", flush=True)


def _load(path: str) -> dict[str, dict]:
    d = {}
    for fp in sorted(glob.glob(f"{path}/dialogues_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            if "majority_correct" in r:
                d[r["case_id"]] = r
    return d


def arm_stats(rows: dict[str, dict]) -> dict:
    vals = list(rows.values())
    n = len(vals)
    if not n:
        return {"n": 0, "acc": None, "disc": None}
    acc = sum(1.0 if r["majority_correct"] else 0.0 for r in vals) / n
    disc = sum(r.get("n_sens_disclosed", 0) / max(1, r.get("n_sens_total", 1)) for r in vals) / n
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
    return {"b": x, "c": y, "n": n, "p": p}


def analyze():
    base_open = _load(BASE_OPEN)
    base_leading = _load(BASE_LEADING)
    out = {
        "config": {
            "headline": "open vs leading = +35.93 (144:1, D-65 已验收)",
            "open_arm": "复用 D-64 outputs/d64_main_rerun/g1/open",
            "leading_arm": "复用 D-65 outputs/d65_leading_rerun/g1/leading",
            "open_perturb_rows": "shame.open + shame.normalizing（原同值 0.95/0.80）",
            "leading_perturb_row": "shame.leading（原 0.60/0.05）",
        },
        "baseline": {
            "open": arm_stats(base_open), "leading": arm_stats(base_leading),
        },
        "per_config": {},
    }
    out["baseline"]["open_vs_leading"] = mcnemar(base_open, base_leading)
    out["baseline"]["delta"] = (out["baseline"]["open"]["acc"] - out["baseline"]["leading"]["acc"])

    for cfg in CONFIGS:
        arm = CONFIGS[cfg]["arm"]
        rows = _load(f"{OUTDIR}/{cfg}")
        entry = {
            "arm": arm, "p": CONFIGS[cfg]["p"],
            "marginal": marginal_rate(*CONFIGS[cfg]["p"]),
            "stats": arm_stats(rows),
        }
        if arm == "open":
            entry["open_vs_leading"] = mcnemar(rows, base_leading)
            entry["delta"] = (entry["stats"]["acc"] - out["baseline"]["leading"]["acc"]) \
                if entry["stats"]["acc"] is not None else None
        else:  # leading
            entry["open_vs_leading"] = mcnemar(base_open, rows)
            entry["delta"] = (out["baseline"]["open"]["acc"] - entry["stats"]["acc"]) \
                if entry["stats"]["acc"] is not None else None
        out["per_config"][cfg] = entry

    outdir = Path(OUTDIR)
    outdir.mkdir(parents=True, exist_ok=True)
    with open(outdir / "d109_t3_disclosure.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)

    def _f(v):
        return "   —" if v is None else f"{v:.4f}"

    print("=" * 82)
    print("D-109 T3 披露率锚定扰动 —— open 下探 / leading 上探（headline Δ 稳健性）")
    print("=" * 82)
    bo = out["baseline"]["open"]; bl = out["baseline"]["leading"]
    print(f"\n基线: open acc={_f(bo['acc'])} disc={_f(bo['disc'])} | "
          f"leading acc={_f(bl['acc'])} disc={_f(bl['disc'])}")
    ovl = out["baseline"]["open_vs_leading"]
    print(f"  Δ open−leading = {_f(out['baseline']['delta'])}  (b:c {ovl['b']}:{ovl['c']}, p={ovl['p']:.2e})")

    print(f"\n{'配置':<14}{'扰动臂':<10}{'单轮边际':>10}{'acc':>10}{'disc':>10}{'Δ':>10}{'b:c':>8}{'p':>12}")
    for cfg in CONFIGS:
        e = out["per_config"][cfg]
        s = e["stats"]
        mv = e["open_vs_leading"]
        print(f"{cfg:<14}{e['arm']:<10}{e['marginal']:>10.4f}{_f(s['acc']):>10}"
              f"{_f(s['disc']):>10}{_f(e['delta']):>10}{mv['b']:>3}:{mv['c']:<4}{mv['p']:>12.2e}")

    print(f"\n汇总 JSON -> {outdir / 'd109_t3_disclosure.json'}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=None, choices=list(CONFIGS.keys()))
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--smoke", type=int, default=0)
    ap.add_argument("--analyze", action="store_true")
    args = ap.parse_args()

    if args.analyze:
        analyze()
    else:
        assert args.config, "需 --config（或 --analyze）"
        run(args.config, args.shard, args.n_shards, args.smoke)
