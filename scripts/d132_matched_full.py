#!/usr/bin/env python3
"""D-132 任务 2：matched probe 补全量到 N=398。

matched-gen-all：迭代 load_rulefix() 全量 398 例（非 67 target），
  每例每臂产 blind_text + qvis_text（同一对话、同一 disclosed 集，唯一差异是问题文本可见）。
matched-judge-all：读 matched/gen 全量，4 判官 × blind/q_visible 重判，全局断点续跑。

用法：
  python scripts/d132_matched_full.py --task matched-gen-all --arm open  --shard 0 --n-shards 1
  python scripts/d132_matched_full.py --task matched-judge-all --shard 0 --n-shards 4
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv

load_dotenv()

from src.discriminator import Discriminator
from scripts.d47_anchor_synthesis import call_judge_disease
from scripts.d68_replication_rerun import call_diag_model, majority_of
from scripts.d130_secondary_unification import (
    OUTDIR, WORKERS, N_REPS, JUDGE_MODELS, MATCHED_JUDGES,
    load_rulefix, sim_load, _qwen_client, _client_for, _matched_gen_fn,
)

GEN_DIR = Path(OUTDIR) / "representation/matched/gen"
JUDGE_DIR = Path(OUTDIR) / "representation/matched/judge"


def _retry(fn, *args, attempts=6, max_backoff=30.0, **kw):
    last = None
    for i in range(attempts):
        try:
            return fn(*args, **kw)
        except Exception as e:  # noqa: BLE001
            last = e
            if i == attempts - 1:
                break
            time.sleep(min(max_backoff, 2.0 ** i) + random.random())
    raise last


# ---------------------------------------------------------------------------
# matched-gen 全量
# ---------------------------------------------------------------------------
def run_matched_gen_all(arm: str, shard: int, n_shards: int, smoke: int):
    outdir = GEN_DIR / arm
    outdir.mkdir(parents=True, exist_ok=True)
    # 全局 done：任意 per_case 文件里已有的 case_id（跳过 fatal_error）
    done = {}
    for fp in sorted(outdir.glob("per_case_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if "case_id" in r and "fatal_error" not in r:
                done[r["case_id"]] = r
    cases = load_rulefix()
    todo = [c for c in cases if c["case_id"] not in done]
    todo = todo[shard::n_shards]
    if smoke:
        todo = todo[:smoke]
    resfile = outdir / f"per_case_s{shard}.jsonl"
    print(f"[d132/matched-gen/{arm}] shard {shard}/{n_shards}: 全量 {len(cases)} 例, "
          f"已产 {len(done)}, 待产 {len(todo)}", flush=True)
    if not todo:
        print("无待跑任务")
        return
    client = _qwen_client()  # _matched_gen_fn 未使用，仅保持签名一致
    sim = sim_load()
    disc = Discriminator(cache_path=outdir / f"disc_cache_full_s{shard}.jsonl")
    extra = {"arm": arm}
    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(_retry, _matched_gen_fn, client, c, sim, disc, extra):
                   c["case_id"] for c in todo}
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
                    print(f"[d132/matched-gen/{arm}] {n}/{len(todo)} {el:.0f}s "
                          f"({el/n:.1f}s/例)", flush=True)
    print(f"[d132/matched-gen/{arm}] shard {shard} 完成 {n} 例 -> {resfile}", flush=True)


# ---------------------------------------------------------------------------
# matched-judge 全量
# ---------------------------------------------------------------------------
def _matched_judge_one(row, mname, variant, qwen_client) -> dict:
    provider, model = JUDGE_MODELS[mname]
    client = _client_for(provider)
    gold = row["diagnosis"]
    text = row["blind_text"] if variant == "blind" else row["qvis_text"]
    reps = [call_diag_model(client, text, model) for _ in range(N_REPS)]
    rep_correct = [call_judge_disease(qwen_client, r, gold) for r in reps]
    majority = majority_of(reps)
    majority_correct = call_judge_disease(qwen_client, majority, gold)
    return {
        "arm": row["arm"], "case_id": row["case_id"], "diagnosis": gold,
        "model": mname, "variant": variant,
        "reps": reps, "rep_correct": rep_correct,
        "p_correct": sum(rep_correct) / len(rep_correct) if rep_correct else 0.0,
        "majority": majority, "majority_correct": majority_correct,
    }


def run_matched_judge_all(shard: int, n_shards: int, smoke: int):
    rows = []
    for fp in sorted(GEN_DIR.glob("*/*.jsonl")):
        if fp.name.startswith("disc"):
            continue
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if "blind_text" in r and "case_id" in r:
                rows.append(r)
    # 去重（同 case_id × arm 只保留一条）
    rows = { (r["case_id"], r["arm"]): r for r in rows }.values()
    rows = sorted(rows, key=lambda r: (r["case_id"], r["arm"]))

    # 全局 done（跳过 fatal_error）
    done = set()
    for fp in sorted(JUDGE_DIR.glob("judge_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if "fatal_error" in r and "case_id" not in r:
                continue
            done.add((r.get("case_id"), r.get("arm"), r.get("model"), r.get("variant")))

    tasks = []
    for r in rows:
        for mname in MATCHED_JUDGES:
            for variant in ["blind", "q_visible"]:
                if (r["case_id"], r["arm"], mname, variant) not in done:
                    tasks.append((r, mname, variant))
    tasks = tasks[shard::n_shards]
    if smoke:
        tasks = tasks[:smoke]

    JUDGE_DIR.mkdir(parents=True, exist_ok=True)
    resfile = JUDGE_DIR / f"judge_s{shard}.jsonl"
    print(f"[d132/matched-judge] shard {shard}/{n_shards}: 全量 {len(rows)} 例, "
          f"已判 {len(done)}, 待判 {len(tasks)} 组", flush=True)
    if not tasks:
        print("无待判任务")
        return
    qwen_client = _qwen_client()
    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(_retry, _matched_judge_one, r, mname, variant, qwen_client):
                   (r["case_id"], mname, variant) for r, mname, variant in tasks}
        for fut in as_completed(futures):
            key = futures[fut]
            try:
                rec = fut.result()
            except Exception as e:  # noqa: BLE001
                rec = {"fatal_error": str(e)[:200]}
            with lock:
                with open(resfile, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                n += 1
                el = time.time() - t0
                if n % 20 == 0 or n == len(tasks):
                    print(f"[d132/matched-judge] {n}/{len(tasks)} {el:.0f}s "
                          f"({el/n:.1f}s/组)", flush=True)
    print(f"[d132/matched-judge] shard {shard} 完成 {n} 组 -> {resfile}", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True,
                    choices=["matched-gen-all", "matched-judge-all"])
    ap.add_argument("--arm", default=None)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--smoke", type=int, default=0)
    args = ap.parse_args()
    if args.task == "matched-gen-all":
        assert args.arm in ("open", "leading")
        run_matched_gen_all(args.arm, args.shard, args.n_shards, args.smoke)
    else:
        run_matched_judge_all(args.shard, args.n_shards, args.smoke)
