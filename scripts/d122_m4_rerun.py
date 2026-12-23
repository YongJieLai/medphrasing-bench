"""D-122：M4 披露率敏感性重跑（附录 E 基线对齐 D-64/D-65 + D-121 closed）。

背景：附录 E `tab:m4_sensitivity` 当前「新旧基线混搭」——
  - open/leading 已换成 D-64/D-65（0.9950 / 0.6357）
  - closed 列仍是 D-63R 旧值（D-49 基线 + 疑似 normalizing 残留，0.9271）
  主表 D-121 已用正确传导（force_wording="closed"，硬判据 normalizing 残留=0）
  重跑 G1 closed_baseline 得 0.9146，与附录 0.9271 矛盾。

本单把整张表对齐到同一套基线（D-64/D-65）+ 同一套 closed 传导（D-121）：
  - open/leading 复用已验收落盘（零重跑）
  - closed_baseline 复用 D-121 的 `outputs/d121_closed_full/g1/closed`（零重跑）
  - 其余 3 配置（anchor_058 / mid_040 / low_022）monkey-patch
    `cr.DISCLOSE_TABLE["shame"]["closed"]` 行的 (p0, p1) 后重跑，force_wording="closed"

扰动配置（只改 shame.closed 行，(p0, p1)，单轮边际 = 0.63*p0 + 0.37*p1）：
  closed_baseline   (0.95, 0.05) 边际 0.617（复用 D-121，不重跑）
  closed_anchor_058 (0.80, 0.20) 边际 0.578 ≈ 文献 0.58
  closed_mid_040    (0.50, 0.23) 边际 0.400
  closed_low_022    (0.30, 0.08) 边际 0.219 = leading 水平

口径（与 D-121 / D-63R 一致）：
  - 诊断准确率：majority_correct 二值（majority-vote 三重复，SEED=42）
  - 披露率：per-case 平均（累积）+ 单轮边际（首次被问）
  - Δ / b:c / McNemar 精确双侧 p
  - 硬判据：closed 臂敏感事实 wording 100% closed（normalizing 残留 0）

用法：
  python scripts/d122_m4_rerun.py --config closed_anchor_058 --shard 0 --n-shards 8
  python scripts/d122_m4_rerun.py --smoke 3 --config closed_mid_040
  python scripts/d122_m4_rerun.py --analyze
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
    load_g1,
    sens_fact_ids,
    collect_disclosed_sens_ids,
    render_evidence_disclosed,
)

load_dotenv()

SEED = 42
N_REPS = 3
TEMP = 0.7
WORKERS = 12
OUTDIR = "outputs/d122_m4_rerun"

# 基线（已验收，零重跑）：open=D-64、leading=D-65（G1 深度池）
BASELINE = {
    "open": "outputs/d64_main_rerun/g1/open",
    "leading": "outputs/d65_leading_rerun/g1/leading",
}
# closed_baseline 复用 D-121 已验收结果（G1 closed），零重跑
CLOSED_BASELINE_PATH = "outputs/d121_closed_full/g1/closed"

# 扰动配置：{config_name: (p0, p1)}，只作用于 shame.closed 行。
# 单轮边际披露率 = 0.63*p0 + 0.37*p1（shame，p_hide=0.37）。
CONFIGS: dict[str, tuple[float, float]] = {
    "closed_baseline": (0.95, 0.05),    # 边际 0.617（复用 D-121，不重跑）
    "closed_anchor_058": (0.80, 0.20),  # 边际 0.578 ≈ 文献 0.58
    "closed_mid_040": (0.50, 0.23),     # 边际 0.400
    "closed_low_022": (0.30, 0.08),     # 边际 0.219 = leading 水平
}
# 需要重跑的配置（closed_baseline 复用 D-121）
RERUN_CONFIGS = ["closed_anchor_058", "closed_mid_040", "closed_low_022"]


def marginal_rate(p0: float, p1: float) -> float:
    """shame 单轮边际披露率 = 0.63*p0 + 0.37*p1。"""
    return 0.63 * p0 + 0.37 * p1


def apply_config(name: str) -> None:
    """monkey-patch cr.DISCLOSE_TABLE["shame"]["closed"] = (p0, p1)。"""
    cr.DISCLOSE_TABLE["shame"]["closed"] = CONFIGS[name]


def _flatten_response_decisions(turns: list[dict]) -> list[dict]:
    out = []
    for t in turns:
        for rd in t.get("response_decisions", []):
            item = dict(rd)
            item["turn"] = t.get("turn")
            out.append(item)
    return out


def process_one(client, case: dict, arm: str) -> dict:
    """复用 D-63R/D-121 closed 传导：force_wording="closed"，phase1_strategy="closed"。"""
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
        "sens_ids": sorted(sids),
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
    cases = load_g1()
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


# ---------------------------------------------------------------------------
# 汇总
# ---------------------------------------------------------------------------
def _load_rows(path: str) -> dict[str, dict]:
    d = {}
    for fp in sorted(glob.glob(f"{path}/dialogues_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            if "case_id" in r:
                d[r["case_id"]] = r
    return d


def single_turn_disclosure(rows: list[dict]) -> float:
    """单轮边际披露率：每个 (case, fact) 首次被问的 disclosed 比例。"""
    first: dict[tuple, bool] = {}
    for r in rows:
        for rd in r.get("response_decisions", []):
            key = (r["case_id"], rd.get("id"))
            if key not in first:
                first[key] = rd.get("disclosed", False)
    if not first:
        return 0.0
    return sum(1.0 for v in first.values() if v) / len(first)


def arm_stats(rows: dict[str, dict]) -> dict:
    vals = [r for r in rows.values() if "majority_correct" in r]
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
        if "majority_correct" not in ra or "majority_correct" not in rb:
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


def load_closed_rows(config: str) -> dict[str, dict]:
    if config == "closed_baseline":
        return _load_rows(CLOSED_BASELINE_PATH)
    return _load_rows(f"{OUTDIR}/{config}")


def _fmt(v, nd=4):
    return "     —" if v is None else f"{v:.{nd}f}"


def analyze():
    open_rows = _load_rows(BASELINE["open"])
    lead_rows = _load_rows(BASELINE["leading"])
    open_stat = arm_stats(open_rows)
    lead_stat = arm_stats(lead_rows)
    open_vs_leading = mcnemar(open_rows, lead_rows)

    out = {
        "config": {
            "seed": SEED, "n_reps": N_REPS,
            "baseline": {"open": BASELINE["open"], "leading": BASELINE["leading"],
                         "closed_baseline": CLOSED_BASELINE_PATH},
        },
        "open": open_stat,
        "leading": lead_stat,
        "open_vs_leading": open_vs_leading,
        "by_config": {},
    }

    print("=" * 82)
    print("D-122 M4 披露率敏感性重跑（附录 E 基线对齐 D-64/D-65 + D-121 closed）")
    print("=" * 82)
    print(f"\nopen   acc={_fmt(open_stat['acc'])}  disc(单轮)={_fmt(open_stat['disc_single'])}  "
          f"disc(累积)={_fmt(open_stat['disc'])}  (n={open_stat['n']})")
    print(f"leading acc={_fmt(lead_stat['acc'])}  disc(单轮)={_fmt(lead_stat['disc_single'])}  "
          f"disc(累积)={_fmt(lead_stat['disc'])}  (n={lead_stat['n']})")
    print(f"Δ open−leading = {_fmt(open_stat['acc'] - lead_stat['acc'])}  "
          f"(b:c {open_vs_leading['b']}:{open_vs_leading['c']}, p={open_vs_leading['p']:.2e})")

    # 附录 E 四行表
    print("\n" + "=" * 82)
    print("【附录 E tab:m4_sensitivity 对齐后四行】")
    print(f"{'Configuration':<20}{'1-turn':>8}{'Cum.':>10}{'Closed':>10}{'o−c':>14}{'p':>14}")
    for cfg in ["closed_baseline", "closed_anchor_058", "closed_mid_040", "closed_low_022"]:
        closed_rows = load_closed_rows(cfg)
        cs = arm_stats(closed_rows)
        ovc = mcnemar(open_rows, closed_rows)
        cvl = mcnemar(closed_rows, lead_rows)
        delta_oc = open_stat["acc"] - cs["acc"] if cs.get("acc") is not None else None
        delta_cl = cs["acc"] - lead_stat["acc"] if cs.get("acc") is not None else None
        entry = {
            "1turn": cs["disc_single"], "cum": cs["disc"], "closed_acc": cs["acc"],
            "n": cs["n"],
            "delta_open_closed": delta_oc,
            "open_vs_closed": ovc, "closed_vs_leading": cvl,
            "delta_closed_leading": delta_cl,
        }
        out["by_config"][cfg] = entry

        o_c_str = "     —"
        if delta_oc is not None:
            o_c_str = f"{delta_oc*100:+.2f} ({ovc['b']}:{ovc['c']})"
        p_str = f"{ovc['p']:.2e}"
        print(f"{cfg:<20}{_fmt(cs['disc_single'],3):>8}{_fmt(cs['disc'],4):>10}"
              f"{_fmt(cs['acc'],4):>10}{o_c_str:>14}{p_str:>14}")

    # 硬判据：closed 臂敏感事实 wording 分布（应 100% closed，normalizing 残留 0）
    print("\n【硬判据】closed 臂敏感事实 wording 分布（应 100% closed，normalizing 残留 0）")
    hard_ok = True
    for cfg in ["closed_baseline", "closed_anchor_058", "closed_mid_040", "closed_low_022"]:
        closed_rows = load_closed_rows(cfg)
        if not closed_rows:
            continue
        w = Counter()
        for r in closed_rows.values():
            sids = set(r.get("sens_ids", []))
            for rd in r.get("response_decisions", []):
                if rd.get("id") in sids:
                    w[rd.get("wording", "?")] += 1
        total = sum(w.values())
        norm_resid = w.get("normalizing", 0)
        if norm_resid > 0:
            hard_ok = False
        closed_pct = w.get("closed", 0) / total if total else 0.0
        print(f"  {cfg:<20} 敏感事实 total={total}  wording={dict(sorted(w.items()))}  "
              f"closed占比={closed_pct:.4f}  normalizing残留={norm_resid}")
    print(f"  >> 硬判据{'通过' if hard_ok else '未通过'}: closed 臂 normalizing 残留应为 0")

    outdir = Path(OUTDIR)
    with open(outdir / "d122_m4_rerun.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n汇总 JSON -> {outdir / 'd122_m4_rerun.json'}")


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
        assert args.config in RERUN_CONFIGS, (
            f"closed_baseline 复用 D-121 不重跑，请从 {RERUN_CONFIGS} 中选择")
        run(args.config, args.shard, args.n_shards, args.smoke)
