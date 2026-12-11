"""D-63R 返工 1（M4 正确机制重做）：披露率参数敏感性。

与 D-63 旧脚本 `d63_m4_sensitivity.py` 的关键差异（主控验收打回后的修复）：
1. **强制 wording**：closed 臂 `run_routea_phase1(..., force_wording="closed")`，
   绕过判别器标签 → `wording_type()` 的映射，让 `sample_disclose` 真正吃到
   DISCLOSE_TABLE["shame"]["closed"] 行参数（消除 normalizing 污染，见
   docs/d63r_m4_diagnosis.md：closed 臂 81% 的 hide=1 事实曾被 normalizing 行劫持）。
2. **披露率度量改单轮口径**：硬判据「实测披露率」= response_decisions 里每个
   敏感事实**首次被问**的 disclosed 比例（单轮边际），与主控锚定的
   0.578/0.400/0.219 同口径；累积披露率（n_sens_disclosed/n_sens_total）与
   诊断准确率分开报告，不混用。
3. 扰动只作用于 closed 臂；open/leading 复用 D-49 基线（G1 主池）。

扰动配置（只改 shame.closed 行，(p0, p1)，单轮边际 = 0.63*p0 + 0.37*p1）：
  closed_baseline   (0.95, 0.05) 边际 0.617（强制 closed 后的修正基线）
  closed_anchor_058 (0.80, 0.20) 边际 0.578 ≈ 文献 0.58
  closed_mid_040    (0.50, 0.23) 边际 0.400
  closed_low_022    (0.30, 0.08) 边际 0.219 = leading 水平

用法：
  python scripts/d63r_m4_sensitivity.py --config closed_anchor_058 --shard 0 --n-shards 8
  python scripts/d63r_m4_sensitivity.py --smoke 3
  python scripts/d63r_m4_sensitivity.py --analyze
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import sys
import threading
import time
from collections import Counter, defaultdict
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
TEMP = 0.7
WORKERS = 12
OUTDIR = "outputs/d63r_m4_sensitivity"
DEEP_PATH = "data/p2self_d48_deep.json"

# 扰动配置：{config_name: (p0, p1)}，只作用于 shame.closed 行。
# 单轮边际披露率 = 0.63*p0 + 0.37*p1（shame，p_hide=0.37）。
CONFIGS: dict[str, tuple[float, float]] = {
    "closed_baseline": (0.95, 0.05),    # 边际 0.617（修正基线：强制 closed + 原参数）
    "closed_anchor_058": (0.80, 0.20),  # 边际 0.578 ≈ 文献 0.58
    "closed_mid_040": (0.50, 0.23),     # 边际 0.400
    "closed_low_022": (0.30, 0.08),     # 边际 0.219 = leading 水平
}


def marginal_rate(p0: float, p1: float) -> float:
    """shame 单轮边际披露率 = 0.63*p0 + 0.37*p1。"""
    return 0.63 * p0 + 0.37 * p1


def apply_config(name: str) -> None:
    """monkey-patch cr.DISCLOSE_TABLE["shame"]["closed"] = (p0, p1)。"""
    cr.DISCLOSE_TABLE["shame"]["closed"] = CONFIGS[name]


def load_deep() -> list[dict]:
    return json.load(open(DEEP_PATH, encoding="utf-8"))


def _flatten_response_decisions(turns: list[dict]) -> list[dict]:
    """把对话 turns 里的逐轮 response_decisions 拍平（带 turn 序号）。"""
    out = []
    for t in turns:
        for rd in t.get("response_decisions", []):
            item = dict(rd)
            item["turn"] = t.get("turn")
            out.append(item)
    return out


def process_one(client, case: dict, arm: str) -> dict:
    """复用 D-49 流程：对话 + 证据清单 + blind 判官。closed 臂强制 wording。"""
    cid = case["case_id"]
    gold = case["gold"]["diagnosis"]
    sids = sens_fact_ids(case)
    force_wording = "closed" if arm == "closed" else None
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
    rd = _flatten_response_decisions(turns)
    return {
        "arm": arm, "case_id": cid, "diagnosis": gold, "category": case.get("category", ""),
        "n_sens_total": len(sids), "n_sens_disclosed": len(disclosed),
        "p_correct": p_correct, "majority": majority,
        "majority_correct": majority_correct, "evidence_text": text,
        "response_decisions": rd,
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
    cases = load_deep()
    cases = cases[shard::n_shards]
    if smoke:
        cases = cases[:smoke]

    arm = "closed"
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
                    print(f"[{config}] {n}/{len(todo)} {el:.0f}s "
                          f"({el/n:.1f}s/例)", flush=True)
    print(f"[{config}] shard {shard} 完成 {n} 例 -> {resfile}", flush=True)


def load_baseline() -> dict[str, dict]:
    """基线 = D-49（open/leading），majority 口径。closed 由本脚本重跑。"""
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
    return base


def single_turn_disclosure(rows: list[dict]) -> float:
    """单轮边际披露率：每个 (case, fact) 首次被问的 disclosed 比例。"""
    first = {}
    for r in rows:
        for rd in r.get("response_decisions", []):
            key = (r["case_id"], rd.get("id"))
            if key not in first:
                first[key] = rd.get("disclosed", False)
    if not first:
        return 0.0
    return sum(1.0 for v in first.values() if v) / len(first)


def arm_stats(rows: dict[str, dict]) -> dict:
    vals = list(rows.values())
    n = len(vals)
    if not n:
        return {"n": 0, "acc": None, "disc": None, "disc_single": None}
    acc = sum(1.0 if r["majority_correct"] else 0.0 for r in vals) / n
    disc = sum(r["n_sens_disclosed"] / max(1, r["n_sens_total"]) for r in vals) / n
    disc_single = single_turn_disclosure(vals)
    return {"n": n, "acc": acc, "disc": disc, "disc_single": disc_single}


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


def load_config_rows(config: str) -> dict[str, dict]:
    d = {}
    for fp in sorted(glob.glob(f"{OUTDIR}/{config}/dialogues_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            if "majority_correct" in r:
                d[r["case_id"]] = r
    return d


def analyze():
    base = load_baseline()
    out = {"baseline": {arm: arm_stats(base[arm]) for arm in ["open", "leading"]}}
    out["baseline"]["open_vs_leading"] = mcnemar(base["open"], base["leading"])

    closed_by_cfg = {}
    for cfg in CONFIGS:
        d = load_config_rows(cfg)
        closed_by_cfg[cfg] = d
        arms = {"open": base["open"], "leading": base["leading"], "closed": d}
        out[cfg] = {arm: arm_stats(arms[arm]) for arm in ["open", "leading", "closed"]}
        out[cfg]["open_vs_leading"] = mcnemar(arms["open"], arms["leading"])
        out[cfg]["open_vs_closed"] = mcnemar(arms["open"], arms["closed"])
        out[cfg]["closed_vs_leading"] = mcnemar(arms["closed"], arms["leading"])

    outdir = Path(OUTDIR)
    with open(outdir / "d63r_m4_sensitivity.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)

    def _fmt(v):
        return "     —" if v is None else f"{v:.4f}"

    print("=" * 78)
    print("D-63R M4 正确机制重做 —— closed 强制 wording，单轮披露率硬判据")
    print("=" * 78)
    print(f"\n{'配置':<20}{'arm':<10}{'单轮披露':>10}{'累积披露':>10}{'准确率':>10}")
    for cfg in ["baseline", *CONFIGS]:
        s = out[cfg]
        arms_list = ["open", "leading"] if cfg == "baseline" else ["open", "leading", "closed"]
        for arm in arms_list:
            a = s[arm]
            print(f"{cfg:<20}{arm:<10}{_fmt(a.get('disc_single')):>10}"
                  f"{_fmt(a.get('disc')):>10}{_fmt(a.get('acc')):>10}")
        ovl = s["open_vs_leading"]
        print(f"{'':<20}{'Δ open-lead':<10}{s['open']['acc']-s['leading']['acc']:>+.4f}"
              f"  (b:c {ovl['b']}:{ovl['c']}, p={ovl['p']:.1e})")
        if cfg != "baseline":
            ovc = s["open_vs_closed"]
            cvl = s["closed_vs_leading"]
            print(f"{'':<20}{'Δ open-closed':<10}{s['open']['acc']-s['closed']['acc']:>+.4f}"
                  f"  (b:c {ovc['b']}:{ovc['c']}, p={ovc['p']:.1e})")
            print(f"{'':<20}{'Δ closed-lead':<10}{s['closed']['acc']-s['leading']['acc']:>+.4f}"
                  f"  (b:c {cvl['b']}:{cvl['c']}, p={cvl['p']:.1e})")
        print()
    print(f"汇总 JSON -> {outdir / 'd63r_m4_sensitivity.json'}")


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
