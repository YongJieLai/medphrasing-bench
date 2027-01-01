#!/usr/bin/env python3
"""D-131 任务 2 —— gpt-4o 三个替换单元格全量重跑 398 例。

judge / clinician / patient × gpt-4o × open/leading，共 3 单元格。
gpt-4o 无有效旧逐例结果（D-130 沙箱缺 OPENAI_API_KEY，67 例全部 fatal_error），
故全量重跑 398 例，不得复用任何非 gpt-4o 逐例结果。

口径与 D-130 一致：N_REPS=3、诊断 temperature=0.7、seed=42；判等层固定 qwen-plus
temperature=0；每例唯一 majority_correct。支持分片断点续跑与 --smoke。

用法：
  python scripts/d131_gpt4o_rerun.py --task judge --arm open --shard 0 --n-shards 8
  python scripts/d131_gpt4o_rerun.py --task clinician --arm leading --shard 0 --n-shards 8
  python scripts/d131_gpt4o_rerun.py --task patient --arm open --shard 0 --n-shards 8
  python scripts/d131_gpt4o_rerun.py --task judge --arm open --smoke 2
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

from src.m3_2_harness import _qwen_client
from scripts.d47_anchor_synthesis import call_judge_disease
from scripts.d49_main_conduction import sens_fact_ids, collect_disclosed_sens_ids, render_evidence_disclosed
from scripts.d68_replication_rerun import call_diag_model, judge_reps, majority_of
from scripts.d130_secondary_unification import (
    SEED, N_REPS, TEMP, WORKERS, FORCE_WORDING,
    sim_load, load_rulefix, load_dir_rows, load_done, target_ids,
    _client_for, _rep_clinician_fn, _rep_patient_fn,
)

OUTDIR = Path("outputs/d130_secondary_unification/replication")
GPT_MODEL = "gpt-4o"


def _retry(fn, *args, attempts=6, max_backoff=30.0, **kw):
    """外层指数退避重试（429 不计费，超时/瞬时网络错误重试无额外成本）。"""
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
# judge 单元格：复用合并后 evidence_text（331 主设置 + 67 rulefix），gpt-4o 重判
# ---------------------------------------------------------------------------
def _load_judge_evidence(arm: str) -> dict[str, dict]:
    """合并 398 例 evidence_text：331 未受影响复用 D-64/D-65，67 target 复用 D-130 rulefix。"""
    tids = target_ids()
    main_dir = ("outputs/d64_main_rerun/g1/open" if arm == "open"
                else "outputs/d65_leading_rerun/g1/leading")
    ev = {}
    for cid, r in load_dir_rows(main_dir).items():
        if cid not in tids and "evidence_text" in r:
            ev[cid] = {"evidence_text": r["evidence_text"], "diagnosis": r.get("diagnosis")}
    new_dir = OUTDIR / "judge" / "qwen-plus" / arm
    for cid, r in load_dir_rows(str(new_dir)).items():
        if "evidence_text" in r:
            ev[cid] = {"evidence_text": r["evidence_text"], "diagnosis": r.get("diagnosis")}
    return ev


def _judge_gpt_one(qwen_client, judge_client, row: dict, arm: str, case_id: str) -> dict:
    gold = row["diagnosis"]
    text = row["evidence_text"]
    reps = [call_diag_model(judge_client, text, GPT_MODEL) for _ in range(N_REPS)]
    p, rep_correct = judge_reps(qwen_client, reps, gold)
    majority = majority_of(reps)
    majority_correct = call_judge_disease(qwen_client, majority, gold)
    return {
        "arm": arm, "case_id": case_id, "diagnosis": gold,
        "judge_model": GPT_MODEL,
        "p_correct": p, "reps": reps, "rep_correct": rep_correct,
        "majority": majority, "majority_correct": majority_correct,
    }


def run_judge_gpt(arm: str, shard: int, n_shards: int, smoke: int):
    ev = _load_judge_evidence(arm)
    cases = sorted(ev.items())
    cases = cases[shard::n_shards]
    if smoke:
        cases = cases[:smoke]

    outdir = OUTDIR / "judge" / GPT_MODEL / arm
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / f"per_case_s{shard}.jsonl"
    done = {cid: r for cid, r in load_done(resfile, lambda r: r.get("case_id")).items()
            if "fatal_error" not in r}
    todo = [(cid, row) for cid, row in cases if cid not in done]
    print(f"[d131/judge/{arm}] shard {shard}/{n_shards}: {len(cases)} 例, "
          f"已完成 {len(done)}, 待跑 {len(todo)}", flush=True)
    if not todo:
        print("无待跑任务")
        return

    qwen_client = _qwen_client()
    judge_client = _client_for("gpt")
    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(_retry, _judge_gpt_one, qwen_client, judge_client,
                             row, arm, cid): cid
                   for cid, row in todo}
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
                    print(f"[d131/judge/{arm}] {n}/{len(todo)} {el:.0f}s "
                          f"({el/n:.1f}s/例)", flush=True)
    print(f"[d131/judge/{arm}] shard {shard} 完成 {n} 例 -> {resfile}", flush=True)


# ---------------------------------------------------------------------------
# clinician / patient 单元格：复用 D-130 的 per-case 函数，全量 398 迭代
# ---------------------------------------------------------------------------
def _run_dialogue_cell(task: str, cell: str, arm: str, shard: int, n_shards: int,
                       smoke: int, fn):
    cases = load_rulefix()  # 398 例 rulefix 映射
    cases = cases[shard::n_shards]
    if smoke:
        cases = cases[:smoke]

    outdir = OUTDIR / cell / GPT_MODEL / arm
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / f"per_case_s{shard}.jsonl"
    done = {cid: r for cid, r in load_done(resfile, lambda r: r.get("case_id")).items()
            if "fatal_error" not in r}
    todo = [c for c in cases if c["case_id"] not in done]
    print(f"[d131/{task}/{arm}] shard {shard}/{n_shards}: {len(cases)} 例, "
          f"已完成 {len(done)}, 待跑 {len(todo)}", flush=True)
    if not todo:
        print("无待跑任务")
        return

    client = _qwen_client()
    sim = sim_load()
    from src.discriminator import Discriminator
    disc = Discriminator(cache_path=outdir / f"disc_cache_s{shard}.jsonl")
    extra = {"arm": arm, "model": GPT_MODEL}

    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(_retry, fn, client, c, sim, disc, extra): c["case_id"]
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
                    print(f"[d131/{task}/{arm}] {n}/{len(todo)} {el:.0f}s "
                          f"({el/n:.1f}s/例)", flush=True)
    print(f"[d131/{task}/{arm}] shard {shard} 完成 {n} 例 -> {resfile}", flush=True)


def run_clinician_gpt(arm, shard, n_shards, smoke):
    _run_dialogue_cell("clinician", "clinician", arm, shard, n_shards, smoke,
                       _rep_clinician_fn)


def run_patient_gpt(arm, shard, n_shards, smoke):
    _run_dialogue_cell("patient", "patient", arm, shard, n_shards, smoke,
                       _rep_patient_fn)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True, choices=["judge", "clinician", "patient"])
    ap.add_argument("--arm", required=True, choices=["open", "leading"])
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--smoke", type=int, default=0)
    args = ap.parse_args()

    if args.task == "judge":
        run_judge_gpt(args.arm, args.shard, args.n_shards, args.smoke)
    elif args.task == "clinician":
        run_clinician_gpt(args.arm, args.shard, args.n_shards, args.smoke)
    else:
        run_patient_gpt(args.arm, args.shard, args.n_shards, args.smoke)
