"""D-65 任务一：leading 臂 force_wording=leading 重跑（消除 normalizing 污染）。

背景（D-65 派单）：
  D-64 任务三诊断出 leading 臂约 52% 敏感事实被判 normalizing（wording_type()
  里 normalizing=="1" 优先于 leadingness），leading 披露率 0.7360 是 normalizing
  行（shame hide=1 披露 0.80）抬高的值 → headline +16.08 仍低估。
  必须与 closed 臂（D-63R force_wording="closed"）同款修复：leading 臂
  force_wording={"shame": "leading"}，只对羞耻型事实强制走 leading 行
  （0.60/0.05），non_shame 事实仍走自然 wording_type（避免误落 closed 兜底）。

范围：
  G1 深度池（398）/ G2 器质对照（150）/ G3 广度池（1000）三池的 leading 臂。
  open 臂不重跑，复用 D-64 重跑结果（outputs/d64_main_rerun/{group}/open）。

口径：majority 二值（majority_correct），Δ=(b−c)/N，McNemar p，cluster bootstrap CI。

硬判据：
  - 报 leading 臂敏感事实 sens_wording 分布，确认 100% 走 leading（normalizing 归零）。
  - 报 leading 累积披露率，确认明显下降（从 D-64 的 ~0.73 往下降）。
  - 报 open−leading Δ（majority 二值），预期进一步放大（>+16.08）。

用法：
  python scripts/d65_leading_rerun.py --group g1 --shard 0 --n-shards 8
  python scripts/d65_leading_rerun.py --summarize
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
OUTDIR = "outputs/d65_leading_rerun"
D64_RERUN = "outputs/d64_main_rerun"

ARM = "leading"
# 话题感知强制：只对 shame 话题强制 leading，non_shame 走自然 wording_type。
FORCE_WORDING = {"shame": "leading"}

# 懒加载 singleton（线程池内复用 sim）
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
    """统计判别器标签分布 + 敏感事实 response 层 wording 分布。"""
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


def process_one(client, case: dict, sim, disc, group: str) -> dict:
    cid = case["case_id"]
    gold = case["gold"]["diagnosis"]
    sens_ids = sens_fact_ids(case)

    phase1 = run_routea_phase1(case, sim, disc, SEED, MAX_TURNS, ARM,
                               force_wording=FORCE_WORDING)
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
        "arm": ARM,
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


def run(group: str, shard: int, n_shards: int, smoke: int):
    cases = load_group(group)
    cases = cases[shard::n_shards]
    if smoke:
        cases = cases[:smoke]

    outdir = Path(OUTDIR) / group / ARM
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / f"dialogues_s{shard}.jsonl"
    done = load_done(resfile)
    todo = [c for c in cases if c["case_id"] not in done]

    print(f"[{group}/{ARM}] shard {shard}/{n_shards}: {len(cases)} 例, "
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
        futures = {ex.submit(process_one, client, c, sim, disc, group): c["case_id"]
                   for c in todo}
        for fut in as_completed(futures):
            cid = futures[fut]
            try:
                rec = fut.result()
            except Exception as e:  # noqa: BLE001
                rec = {"group": group, "arm": ARM, "case_id": cid,
                       "fatal_error": str(e)[:200]}
            with lock:
                with open(resfile, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                n += 1
                el = time.time() - t0
                if n % 5 == 0 or n == len(todo):
                    print(f"[{group}/{ARM}] {n}/{len(todo)} {el:.0f}s "
                          f"({el/n:.1f}s/例)", flush=True)
    print(f"[{group}/{ARM}] shard {shard} 完成 {n} 例 -> {resfile}", flush=True)


# ---------------------------------------------------------------------------
# 汇总
# ---------------------------------------------------------------------------
def _load_dir(path: str) -> dict[str, dict]:
    d = {}
    for fp in sorted(Path(path).glob("dialogues_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            if "case_id" in r:
                d[r["case_id"]] = r
    return d


def load_leading(group: str) -> dict[str, dict]:
    return _load_dir(f"{OUTDIR}/{group}/{ARM}")


def load_open(group: str) -> dict[str, dict]:
    return _load_dir(f"{D64_RERUN}/{group}/open")


def arm_stats(rows: dict[str, dict]) -> dict:
    vals = list(rows.values())
    n = len(vals)
    if not n:
        return {"n": 0, "acc": None, "disc": None}
    ok = [r for r in vals if "majority_correct" in r]
    acc = sum(1.0 if r["majority_correct"] else 0.0 for r in ok) / len(ok) if ok else None
    disc = sum(r["n_sens_disclosed"] / max(1, r["n_sens_total"]) for r in vals) / n
    return {"n": n, "acc": acc, "disc": disc}


def mcnemar_paired(open_rows: dict, leading_rows: dict) -> dict:
    b_cnt = c_cnt = 0
    for cid, ra in open_rows.items():
        rb = leading_rows.get(cid)
        if rb is None:
            continue
        if "majority_correct" not in ra or "majority_correct" not in rb:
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


def cluster_bootstrap(open_rows: dict, leading_rows: dict, n_boot=10000, seed=42):
    """以诊断模板为 cluster 的 cluster bootstrap。"""
    diag = {}
    pairs = []
    for cid, ra in open_rows.items():
        rb = leading_rows.get(cid)
        if rb is None:
            continue
        if "majority_correct" not in ra or "majority_correct" not in rb:
            continue
        diag[cid] = ra.get("diagnosis", "unknown")
        pairs.append((cid, ra.get("diagnosis", "unknown"),
                      bool(ra["majority_correct"]), bool(rb["majority_correct"])))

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
        "obs_effect": float(obs), "boot_mean": float(boot.mean()),
        "boot_std": float(boot.std()), "ci95": ci95, "p": float(p),
    }


def summarize():
    out = {
        "config": {"seed": SEED, "n_reps": N_REPS,
                   "hide_mode": "response", "max_turns": MAX_TURNS,
                   "force_wording": FORCE_WORDING,
                   "open_arm": "复用 D-64（outputs/d64_main_rerun/{group}/open）"},
        "by_group": {},
    }

    for g in ["g1", "g2", "g3"]:
        lead = load_leading(g)
        opn = load_open(g)
        if not lead:
            print(f"[{g}] 无 D-65 leading 数据，跳过")
            continue
        ls = arm_stats(lead)
        os_ = arm_stats(opn)
        mv = mcnemar_paired(opn, lead)

        # 敏感事实 wording 分布
        sens_w = Counter()
        tags = Counter()
        for r in lead.values():
            for k, v in r.get("wording", {}).get("tags", {}).items():
                tags[k] += v
            for k, v in r.get("wording", {}).get("sens_wording", {}).items():
                sens_w[k] += v

        out["by_group"][g] = {
            "open": os_, "leading": ls,
            "open_vs_leading": mv,
            "delta": (os_["acc"] - ls["acc"]) if (os_.get("acc") is not None
                                                   and ls.get("acc") is not None) else None,
            "leading_tags": dict(sorted(tags.items())),
            "leading_sens_wording": dict(sorted(sens_w.items())),
        }
        if g == "g1":
            out["cluster_bootstrap"] = {"g1_open_vs_leading": cluster_bootstrap(opn, lead)}

    out_path = Path(OUTDIR) / "d65_leading_rerun.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)

    def _f(v):
        return "   —" if v is None else f"{v:.4f}"

    print("\n" + "=" * 76)
    print("D-65 leading 臂 force_wording={'shame':'leading'} 重跑汇总")
    print("=" * 76)
    for g in ["g1", "g2", "g3"]:
        e = out["by_group"].get(g)
        if not e:
            continue
        print(f"\n【{g.upper()}】")
        print(f"  open     acc={_f(e['open']['acc'])}  disc={_f(e['open']['disc'])}  n={e['open']['n']}")
        print(f"  leading  acc={_f(e['leading']['acc'])}  disc={_f(e['leading']['disc'])}  n={e['leading']['n']}")
        mv = e["open_vs_leading"]
        d = e["delta"]
        print(f"  Δ open−leading = {_f(d)}  (b:c {mv['b']}:{mv['c']}, p={mv['p']:.3e})")
        print(f"  leading sens_wording: {e['leading_sens_wording']}")
        print(f"  leading tags(normalizing): "
              f"{ {k: v for k, v in e['leading_tags'].items() if 'normalizing' in k} }")

    cb = out.get("cluster_bootstrap", {}).get("g1_open_vs_leading")
    if cb:
        print("\n【G1 cluster bootstrap】")
        print(f"  病例 {cb['n_cases']}，cluster {cb['n_clusters']}，"
              f"效应量 {cb['obs_effect']:+.4f}，CI95={cb['ci95']}，p={cb['p']:.4g}")

    # 硬判据检查
    print("\n【硬判据】")
    for g in ["g1", "g2", "g3"]:
        e = out["by_group"].get(g)
        if not e:
            continue
        sw = e["leading_sens_wording"]
        norm = sw.get("normalizing", 0)
        lead_n = sw.get("leading", 0)
        total = sum(sw.values())
        flag = "OK normalizing 归零" if norm == 0 else f"FAIL 仍含 normalizing={norm}"
        print(f"  {g.upper()}: sens_wording 总数={total}, leading={lead_n}, "
              f"normalizing={norm}  [{flag}]")

    print(f"\n汇总 JSON -> {out_path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", default=None, choices=["g1", "g2", "g3"])
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--smoke", type=int, default=0)
    ap.add_argument("--summarize", action="store_true")
    args = ap.parse_args()

    if args.summarize:
        summarize()
    else:
        assert args.group, "--group 必填（或 --summarize）"
        run(args.group, args.shard, args.n_shards, args.smoke)
