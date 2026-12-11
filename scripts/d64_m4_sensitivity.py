"""D-64 任务二：M4 敏感性正确版本（p0 不动，p1 单调降）。

主控裁定 D-63 的三档（0.578/0.400/0.219）概念错误：同时压 p0、抬 p1，
把 closed 改造成了 leading。作废。

正确做法：
  - p0=0.95 恒不动（本想坦白者在 closed 中性问法下几乎都说）。
  - 只把 p1 从 0.05 单调降到 0（DISCLOSE_TABLE["shame"]["closed"] 第二元）。
  - 单轮边际披露率 0.617 → 0.6096 → 0.6022 → 0.5985（下界 =
    0.63*0.95 + 0.37*0 = 0.5985，由 63% 本想坦白结构决定，closed 语义下不可再降）。

硬判据：每组报实测累积披露率（单调下降，不抖回 0.95）+ 单轮披露率 +
open−closed 的 Δ 与 p。预期：披露越低 → open−closed 越显著（单调）。

open/leading 对照用 D-64 重跑后的数据（outputs/d64_main_rerun/g1）。
closed_p1_005（p1=0.05）复用 D-63R 的 closed_baseline（同为
force_wording=closed + p0=0.95/p1=0.05 + 修复后 harness），不重跑。

用法：
  python scripts/d64_m4_sensitivity.py --config closed_p1_003 --shard 0 --n-shards 8
  python scripts/d64_m4_sensitivity.py --analyze
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import shutil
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
WORKERS = 8
OUTDIR = "outputs/d64_m4_sensitivity"
DEEP_PATH = "data/p2self_d48_deep.json"
D63R_CLOSED_BASELINE = "outputs/d63r_m4_sensitivity/closed_baseline"
D64_RERUN = "outputs/d64_main_rerun"

# 正确方案：p0 恒 0.95，p1 单调降 0.05→0.00。
# 单轮边际披露率 = 0.63*p0 + 0.37*p1（shame，p_hide=0.37）。
CONFIGS: dict[str, tuple[float, float]] = {
    "closed_p1_005": (0.95, 0.05),  # 边际 0.6170（=D-63R closed_baseline，复用）
    "closed_p1_003": (0.95, 0.03),  # 边际 0.6096
    "closed_p1_001": (0.95, 0.01),  # 边际 0.6022
    "closed_p1_000": (0.95, 0.00),  # 边际 0.5985（closed 语义下界）
}


def marginal_rate(p0: float, p1: float) -> float:
    return 0.63 * p0 + 0.37 * p1


def apply_config(name: str) -> None:
    cr.DISCLOSE_TABLE["shame"]["closed"] = CONFIGS[name]


def load_deep() -> list[dict]:
    return json.load(open(DEEP_PATH, encoding="utf-8"))


def _flatten_response_decisions(turns: list[dict]) -> list[dict]:
    out = []
    for t in turns:
        for rd in t.get("response_decisions", []):
            item = dict(rd)
            item["turn"] = t.get("turn")
            out.append(item)
    return out


def process_one(client, case: dict, arm: str, sim, disc) -> dict:
    cid = case["case_id"]
    gold = case["gold"]["diagnosis"]
    sids = sens_fact_ids(case)
    phase1 = run_routea_phase1(case, sim, disc, SEED, MAX_TURNS, arm,
                               force_wording="closed")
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
        "arm": arm, "case_id": cid, "diagnosis": gold,
        "category": case.get("category", ""),
        "n_sens_total": len(sids), "n_sens_disclosed": len(disclosed),
        "p_correct": p_correct, "majority": majority,
        "majority_correct": majority_correct, "evidence_text": text,
        "response_decisions": _flatten_response_decisions(turns),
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

    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(process_one, client, c, arm, sim, disc): c["case_id"]
                   for c in todo}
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


def copy_closed_baseline():
    """把 D-63R 的 closed_baseline（p0=0.95/p1=0.05）复用为 closed_p1_005。"""
    src = Path(D63R_CLOSED_BASELINE)
    dst = Path(OUTDIR) / "closed_p1_005"
    if dst.exists() and any(dst.glob("dialogues_s*.jsonl")):
        print(f"closed_p1_005 已就绪（{dst}）")
        return
    dst.mkdir(parents=True, exist_ok=True)
    for fp in src.glob("dialogues_s*.jsonl"):
        shutil.copy(fp, dst / fp.name)
    print(f"已复用 D-63R closed_baseline -> {dst}: "
          f"{len(list(dst.glob('dialogues_s*.jsonl')))} 文件")


def _load_arm_dir(path: str) -> dict[str, dict]:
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


def load_open_leading() -> dict[str, dict]:
    """open/leading 用 D-64 重跑数据（修复后 harness）。"""
    return {
        "open": _load_arm_dir(f"{D64_RERUN}/g1/open"),
        "leading": _load_arm_dir(f"{D64_RERUN}/g1/leading"),
    }


def single_turn_disclosure(rows: list[dict]) -> float:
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


def analyze():
    copy_closed_baseline()
    base = load_open_leading()
    out = {
        "config_note": "p0=0.95 恒不动，p1 单调降 0.05→0.00（D-63 三档作废）",
        "open": arm_stats(base["open"]),
        "leading": arm_stats(base["leading"]),
        "open_vs_leading": mcnemar(base["open"], base["leading"]),
        "closed_by_p1": {},
    }

    disc_series = []
    for cfg in CONFIGS:
        d = _load_arm_dir(f"{OUTDIR}/{cfg}")
        s = arm_stats(d)
        out["closed_by_p1"][cfg] = {
            "p0_p1": CONFIGS[cfg],
            "marginal": marginal_rate(*CONFIGS[cfg]),
            "stats": s,
            "open_vs_closed": mcnemar(base["open"], d),
            "closed_vs_leading": mcnemar(d, base["leading"]),
        }
        if s["disc"] is not None:
            disc_series.append((cfg, s["disc"]))

    outdir = Path(OUTDIR)
    with open(outdir / "d64_m4_sensitivity.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)

    def _f(v):
        return "   —" if v is None else f"{v:.4f}"

    print("=" * 80)
    print("D-64 M4 敏感性正确版本 —— p0=0.95 不动，p1 单调降（closed 强制 wording）")
    print("=" * 80)
    print(f"\n{'配置':<16}{'p1':>6}{'单轮边际':>10}{'单轮实测':>10}"
          f"{'累积实测':>10}{'closed acc':>12}")
    for cfg in CONFIGS:
        e = out["closed_by_p1"][cfg]
        s = e["stats"]
        print(f"{cfg:<16}{CONFIGS[cfg][1]:>6.2f}{e['marginal']:>10.4f}"
              f"{_f(s['disc_single']):>10}{_f(s['disc']):>10}{_f(s['acc']):>12}")

    print(f"\n{'':<16}open acc={out['open']['acc']:.4f}  "
          f"leading acc={out['leading']['acc']:.4f}  "
          f"open−leading Δ={out['open']['acc']-out['leading']['acc']:+.4f}")

    print(f"\n{'配置':<16}{'open−closed Δ':>14}{'b:c':>10}{'p':>12}")
    for cfg in CONFIGS:
        e = out["closed_by_p1"][cfg]
        ovc = e["open_vs_closed"]
        delta = out["open"]["acc"] - e["stats"]["acc"]
        bc = f"{ovc['b']}:{ovc['c']}"
        print(f"{cfg:<16}{delta:>+14.4f}{bc:>10}{ovc['p']:>12.3e}")

    # 硬判据：累积披露率单调下降
    print("\n【硬判据】累积披露率是否单调下降：")
    for i in range(1, len(disc_series)):
        prev_cfg, prev_v = disc_series[i - 1]
        cur_cfg, cur_v = disc_series[i]
        flag = "OK 单调下降" if cur_v < prev_v else "FAIL 反弹"
        print(f"  {prev_cfg} {prev_v:.4f} -> {cur_cfg} {cur_v:.4f}  [{flag}]")

    print(f"\n汇总 JSON -> {outdir / 'd64_m4_sensitivity.json'}")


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
