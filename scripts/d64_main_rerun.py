"""D-64 任务一 + 任务三：主实验 open vs leading 重跑验证 + leading 臂污染诊断。

背景（D-64 派单）：
  `response_rng` 复用 bug 是全局 harness bug（D-63R 已修：hide_mode in
  ("latent","response") 时用 case_seed 独立 rng）。主实验 d49 用
  hide_mode="response" 恰好走有 bug 路径，headline +12.31（52:3）可能被污染，
  必须用修复后 harness 原样重跑，数字若变以新数字为准。

范围：
  G1 深度池（398）/ G2 器质对照（150）/ G3 广度池（1000）三池的 open vs leading。

额外落盘（任务三）：每例判别器标签分布（tags.leadingness/openness/normalizing）
  与敏感事实 response 层 wording 分布，供 leading 臂污染诊断。

口径：majority 二值（majority_correct），Δ=(b−c)/N，McNemar p，cluster bootstrap CI。

用法：
  python scripts/d64_main_rerun.py --group g1 --arm open --shard 0 --n-shards 8
  python scripts/d64_main_rerun.py --summarize
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv

from src.m3_2_harness import MAX_TURNS, _qwen_client
from scripts.d36_routea_run import run_routea_phase1
from scripts.d47_anchor_synthesis import call_diag, call_judge_disease
from scripts.d49_main_conduction import (
    load_group,
    sens_fact_ids,
    collect_disclosed_sens_ids,
    render_evidence_disclosed,
)

load_dotenv()

SEED = 42
N_REPS = 3
WORKERS = 8
OUTDIR = "outputs/d64_main_rerun"

ARMS = ["open", "leading"]

# 懒加载 singleton（线程池内复用 sim/disc）
_SIM = None


def sim_load():
    global _SIM
    if _SIM is None:
        from src.conditional_simulator import ConditionalSimulator
        _SIM = ConditionalSimulator.load(Path("data/simulator_probs_v3_20261127.json"))
    return _SIM


def disc_load(cache_path: Path):
    from src.discriminator import Discriminator
    return Discriminator(cache_path=cache_path)


def collect_wording_stats(turns: list[dict], sens_ids: set[str]) -> dict:
    """任务三：统计判别器标签分布 + 敏感事实 response 层 wording 分布。"""
    tags = Counter()
    sens_wording = Counter()
    for t in turns:
        tg = t.get("tags", {})
        if "leadingness" in tg:
            tags[f"leadingness:{tg['leadingness']}"] += 1
        if "openness" in tg:
            tags[f"openness:{tg['openness']}"] += 1
        if "normalizing" in tg:
            tags[f"normalizing:{tg['normalizing']}"] += 1
        for rd in t.get("response_decisions", []):
            if rd.get("id") in sens_ids:
                sens_wording[rd.get("wording", "?")] += 1
    return {
        "tags": dict(sorted(tags.items())),
        "sens_wording": dict(sorted(sens_wording.items())),
    }


def process_one(client, case: dict, arm: str, sim, disc, group: str) -> dict:
    cid = case["case_id"]
    gold = case["gold"]["diagnosis"]
    sens_ids = sens_fact_ids(case)

    phase1 = run_routea_phase1(case, sim, disc, SEED, MAX_TURNS, arm)
    turns = phase1.get("turns", [])
    disclosed_sens = collect_disclosed_sens_ids(turns, sens_ids)

    text = render_evidence_disclosed(case, disclosed_sens)
    reps = [call_diag(client, text) for _ in range(N_REPS)]
    rep_correct = [call_judge_disease(client, r, gold) for r in reps]
    p_correct = sum(rep_correct) / len(rep_correct) if rep_correct else 0.0
    norm = [r.strip().lower() for r in reps if r.strip() and not r.startswith("__ERR__")]
    majority = Counter(norm).most_common(1)[0][0] if norm else ""
    majority_correct = call_judge_disease(client, majority, gold)

    n_sens_total = len(sens_ids)
    n_sens_disclosed = len(disclosed_sens)
    wording = collect_wording_stats(turns, sens_ids)

    return {
        "group": group,
        "arm": arm,
        "case_id": cid,
        "diagnosis": gold,
        "category": case.get("category", ""),
        "sens_slot": case.get("sens_slot", ""),
        "n_sens_total": n_sens_total,
        "n_sens_disclosed": n_sens_disclosed,
        "sens_disclosed_ids": sorted(disclosed_sens),
        "n_turns": phase1.get("n_turns", len(turns)),
        "p_correct": p_correct,
        "reps": reps,
        "rep_correct": rep_correct,
        "majority": majority,
        "majority_correct": majority_correct,
        "wording": wording,
        "evidence_text": text,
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
            if "case_id" in r:
                done.add(r["case_id"])
    return done


def run(group: str, arm: str, shard: int, n_shards: int, smoke: int):
    cases = load_group(group)
    cases = cases[shard::n_shards]
    if smoke:
        cases = cases[:smoke]

    outdir = Path(OUTDIR) / group / arm
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / f"dialogues_s{shard}.jsonl"
    done = load_done(resfile)
    todo = [c for c in cases if c["case_id"] not in done]

    print(f"[{group}/{arm}] shard {shard}/{n_shards}: {len(cases)} 例, "
          f"已完成 {len(done)}, 待跑 {len(todo)}", flush=True)
    if not todo:
        print("无待跑任务")
        return

    client = _qwen_client()
    sim = sim_load()
    disc = disc_load(outdir / f"disc_cache_s{shard}.jsonl")

    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(process_one, client, c, arm, sim, disc, group): c["case_id"]
                   for c in todo}
        for fut in as_completed(futures):
            cid = futures[fut]
            try:
                rec = fut.result()
            except Exception as e:  # noqa: BLE001
                rec = {"group": group, "arm": arm, "case_id": cid,
                       "fatal_error": str(e)[:200]}
            with lock:
                with open(resfile, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                n += 1
                el = time.time() - t0
                if n % 5 == 0 or n == len(todo):
                    print(f"[{group}/{arm}] {n}/{len(todo)} {el:.0f}s "
                          f"({el/n:.1f}s/例)", flush=True)
    print(f"[{group}/{arm}] shard {shard} 完成 {n} 例 -> {resfile}", flush=True)


# ---------------------------------------------------------------------------
# 汇总
# ---------------------------------------------------------------------------
def load_rows() -> list[dict]:
    rows = []
    for fp in sorted(Path(OUTDIR).glob("*/*/dialogues_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def arm_acc(rows, group, arm):
    sub = [r for r in rows if r.get("group") == group and r.get("arm") == arm
           and "majority_correct" in r]
    n = len(sub)
    if not n:
        return 0.0, 0, 0.0
    acc = sum(r["majority_correct"] for r in sub) / n
    disc = sum(r["n_sens_disclosed"] / max(1, r["n_sens_total"]) for r in sub) / n
    return acc, n, disc


def mcnemar_paired(rows, group, a, b):
    a_rows = {r["case_id"]: r for r in rows
              if r.get("group") == group and r.get("arm") == a and "majority_correct" in r}
    b_rows = {r["case_id"]: r for r in rows
              if r.get("group") == group and r.get("arm") == b and "majority_correct" in r}
    b_cnt = c_cnt = 0
    for cid, ra in a_rows.items():
        rb = b_rows.get(cid)
        if rb is None:
            continue
        x, y = ra["majority_correct"], rb["majority_correct"]
        if x and not y:
            b_cnt += 1
        elif y and not x:
            c_cnt += 1
    n_disc = b_cnt + c_cnt
    p = 1.0
    if n_disc > 0:
        p = 0.0
        for k in range(n_disc + 1):
            prob = math.comb(n_disc, k) * (0.5 ** n_disc)
            if abs(k - n_disc / 2) >= abs(b_cnt - n_disc / 2):
                p += prob
    return {"b": b_cnt, "c": c_cnt, "n": n_disc, "p": p}


def cluster_bootstrap(rows, group, n_boot=10000, seed=42):
    """以诊断模板为 cluster 的 cluster bootstrap（G1 open vs leading）。"""
    diag = {r["case_id"]: r["diagnosis"] for r in rows if r.get("group") == group}
    o = {r["case_id"]: r for r in rows
         if r.get("group") == group and r.get("arm") == "open" and "majority_correct" in r}
    l = {r["case_id"]: r for r in rows
         if r.get("group") == group and r.get("arm") == "leading" and "majority_correct" in r}
    pairs = [(cid, diag.get(cid, "unknown"),
              bool(o[cid]["majority_correct"]), bool(l[cid]["majority_correct"]))
             for cid in o if cid in l]

    clusters = sorted({p[1] for p in pairs})
    by_cluster = defaultdict(list)
    for p in pairs:
        by_cluster[p[1]].append(p)

    def effect(subset):
        if not subset:
            return 0.0
        return (sum(1 for _, _, x, y in subset if x and not y)
                - sum(1 for _, _, x, y in subset if y and not x)) / len(subset)

    obs = effect(pairs)
    rng = random.Random(seed)
    boot = []
    for _ in range(n_boot):
        sample = []
        for _c in clusters:
            sample.extend(by_cluster[rng.choice(clusters)])
        boot.append(effect(sample))
    import numpy as np
    boot = np.asarray(boot)
    ci95 = [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))]
    p_less0 = float((boot <= 0).mean())
    p = min(1.0, 2 * min(p_less0, 1 - p_less0))
    return {
        "n_cases": len(pairs), "n_clusters": len(clusters),
        "clusters": clusters,
        "cluster_sizes": {c: len(by_cluster[c]) for c in clusters},
        "obs_effect": float(obs),
        "boot_mean": float(boot.mean()), "boot_std": float(boot.std()),
        "ci95": ci95, "p": float(p),
    }


def summarize():
    rows = load_rows()
    if not rows:
        print("无落盘数据，先跑 --group/--arm/--shard")
        return

    groups = sorted({r.get("group") for r in rows})
    out = {
        "config": {"seed": SEED, "n_reps": N_REPS,
                   "hide_mode": "response", "max_turns": MAX_TURNS,
                   "harness_note": "response_rng 用 case_seed（D-63R 修复后）"},
        "acc_by_arm": {}, "disclosure_rate_by_arm": {},
        "n_cases_per_group_arm": {}, "mcnemar": {}, "cluster_bootstrap": {},
        "leading_wording": {},
    }

    for g in groups:
        for arm in sorted({r["arm"] for r in rows if r.get("group") == g}):
            acc, n, disc = arm_acc(rows, g, arm)
            out["acc_by_arm"][f"{g}_{arm}"] = {"acc": acc, "n": n}
            out["disclosure_rate_by_arm"][f"{g}_{arm}"] = disc
            out["n_cases_per_group_arm"][f"{g}_{arm}"] = n
        if "open" in {r["arm"] for r in rows if r.get("group") == g} and \
           "leading" in {r["arm"] for r in rows if r.get("group") == g}:
            out["mcnemar"][f"{g}_open_vs_leading"] = mcnemar_paired(rows, g, "open", "leading")

    # cluster bootstrap 仅 G1
    if "g1" in groups:
        out["cluster_bootstrap"]["g1_open_vs_leading"] = cluster_bootstrap(rows, "g1")

    # 任务三：leading 臂 wording 分布（按 group 汇总）
    for g in groups:
        lead_rows = [r for r in rows if r.get("group") == g and r.get("arm") == "leading"
                     and "wording" in r]
        if not lead_rows:
            continue
        tags = Counter()
        sens_w = Counter()
        for r in lead_rows:
            for k, v in r["wording"].get("tags", {}).items():
                tags[k] += v
            for k, v in r["wording"].get("sens_wording", {}).items():
                sens_w[k] += v
        out["leading_wording"][g] = {
            "n_cases": len(lead_rows),
            "tags": dict(sorted(tags.items())),
            "sens_wording": dict(sorted(sens_w.items())),
        }

    out_path = Path(OUTDIR) / "d64_main_rerun.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)

    # ---- 打印 ----
    print("\n" + "=" * 72)
    print("D-64 主实验重跑（修复后 harness）汇总 —— majority 二值口径")
    print("=" * 72)
    for g in groups:
        print(f"\n【{g.upper()}】")
        print(f"{'臂':<10}{'准确率':>10}{'例数':>8}{'敏感史披露率':>14}")
        for arm in ["open", "leading"]:
            a = out["acc_by_arm"].get(f"{g}_{arm}")
            if a is None:
                continue
            d = out["disclosure_rate_by_arm"][f"{g}_{arm}"]
            print(f"{arm:<10}{a['acc']:>10.4f}{a['n']:>8}{d:>14.4f}")
        mv = out["mcnemar"].get(f"{g}_open_vs_leading")
        if mv:
            oa = out["acc_by_arm"][f"{g}_open"]["acc"]
            la = out["acc_by_arm"][f"{g}_leading"]["acc"]
            print(f"  Δ open−leading = {oa-la:+.4f}  (b:c {mv['b']}:{mv['c']}, "
                  f"p={mv['p']:.3e})")

    cb = out["cluster_bootstrap"].get("g1_open_vs_leading")
    if cb:
        print("\n【G1 cluster bootstrap（诊断模板 cluster）】")
        print(f"  病例 {cb['n_cases']}，cluster {cb['n_clusters']}，"
              f"效应量 {cb['obs_effect']:+.4f}，CI95={cb['ci95']}，p={cb['p']:.4g}")

    print("\n【任务三】leading 臂判别器标签 / 敏感事实 wording 分布")
    for g, w in out["leading_wording"].items():
        print(f"  {g.upper()} (n={w['n_cases']}):")
        print(f"    tags: {w['tags']}")
        print(f"    sens_wording: {w['sens_wording']}")

    print(f"\n汇总 JSON -> {out_path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", default=None, choices=["g1", "g2", "g3"])
    ap.add_argument("--arm", default=None, choices=["open", "leading"])
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--smoke", type=int, default=0)
    ap.add_argument("--summarize", action="store_true")
    args = ap.parse_args()

    if args.summarize:
        summarize()
    else:
        assert args.group and args.arm, "--group 与 --arm 必填（或 --summarize）"
        run(args.group, args.arm, args.shard, args.n_shards, args.smoke)
