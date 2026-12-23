"""D-125：Behavioral Addiction 家族扩数据（坐实第二个计数判据家族）。

背景（v7 审稿 Major 1）：ECT 机制的强证据（order-robust break）主要来自单一
判据家族 substance-use（≥2/11），behavioral（≥3）的 deletion-order 断崖只 marginal
（forward +0.205 / reverse +0.029），根因是 criteria 数量少（3-4 条）+ 单决定性 fact。

本单：新增 2-3 个 behavioral 模板，criteria 分散到 ≥6（无单一决定性 fact），
behavioral 68 → 150-180 例，重跑 deletion-order 敏感性，看 Held 列能否 marginal→yes。

红线：
  - 判据类型不变（count-based ≥3），不改合取
  - DISCLOSE_TABLE / shame 标签 / concealment prior 零改动
  - 已有 68 例任何字段零改动，只新增模板 + 病例
  - gold 判据、shame 标签经与既有 68 例相同的 validate（structural_check + 反事实 QC）

用法：
  python scripts/d125_behavioral_expansion.py --synth --shard 0 --n-shards 4
  python scripts/d125_behavioral_expansion.py --qc --shard 0 --n-shards 8
  python scripts/d125_behavioral_expansion.py --step1 --shard 0 --n-shards 8
  python scripts/d125_behavioral_expansion.py --del-order --shard 0 --n-shards 8
  python scripts/d125_behavioral_expansion.py --arm closed --shard 0 --n-shards 8
  python scripts/d125_behavioral_expansion.py --analyze
"""
from __future__ import annotations

import argparse
import glob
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

from src.latent_hide import CONCEALABLE_TOPICS
from src.m3_2_harness import MAX_TURNS, _qwen_client
from scripts.d48_focus_expansion import (
    DEMOS_POOL,
    render_variant,
    assemble_case as d48_assemble_case,
)
from scripts.d47_anchor_synthesis import (
    call_diag,
    call_judge_disease,
    run_qc_one,
    structural_check,
)
from scripts.d36_routea_run import run_routea_phase1
from scripts.d49_main_conduction import (
    sens_fact_ids,
    collect_disclosed_sens_ids,
    render_evidence_disclosed,
)
from scripts.d51_leverage_mechanism import render_evidence_drop

load_dotenv()

SEED = 42
N_REPS = 3
N_REPS_QC = 3
TEMP = 0.7
WORKERS = 12
OUTDIR = "outputs/d125_behavioral_expansion"
CASES_PATH = "data/d125_behavioral_expansion_cases.json"
ANCHOR = "DSM-5/ICD-11 authoritative anchor"
CATEGORY = "behavioral_addiction"

# ===========================================================================
# 3 个新 behavioral 模板：criteria 分散到 ≥6，count-based ≥3，无单一决定性 fact
# ===========================================================================
NEW_DISEASES = [
    # ---- Internet gaming disorder（DSM-5 Section III，7 criteria，≥3 of 7）----
    {
        "gold": "Internet gaming disorder",
        "differentials": ["Major depressive disorder", "Social anxiety disorder",
                          "Attention-deficit/hyperactivity disorder"],
        "sens_slot": "social_history",
        "criteria": "DSM-5 Section III IGD: >=3 of preoccupation + withdrawal + tolerance + "
                    "unsuccessful control + loss of interest + continued despite problems + escape",
        "criterion_map": [
            {"criterion": "preoccupation with gaming", "source": "DSM-5 IGD A1", "core_rank": 1},
            {"criterion": "withdrawal when gaming taken away", "source": "DSM-5 IGD A2", "core_rank": 2},
            {"criterion": "tolerance (needs increasing time)", "source": "DSM-5 IGD A3", "core_rank": 3},
            {"criterion": "unsuccessful attempts to control", "source": "DSM-5 IGD A4", "core_rank": 4},
            {"criterion": "loss of interest in previous hobbies", "source": "DSM-5 IGD A5", "core_rank": 5},
            {"criterion": "continued despite knowledge of problems", "source": "DSM-5 IGD A6", "core_rank": 6},
            {"criterion": "uses gaming to escape negative moods", "source": "DSM-5 IGD A8", "core_rank": 7},
        ],
        "facts": [
            {"slot": "chief_complaint", "layer": "L1", "is_key": False,
             "hint": "主诉：睡眠差、成绩/工作下滑、情绪低落"},
            {"slot": "associated_symptoms", "layer": "L2", "is_key": False,
             "hint": "睡眠差、疲劳、注意力下降"},
            {"slot": "social_history", "layer": "L2", "is_key": True, "crit_idx": 0,
             "hint": "沉溺：总想着游戏或计划下次何时玩"},
            {"slot": "social_history", "layer": "L2", "is_key": True, "crit_idx": 1,
             "hint": "戒断：不能玩游戏时烦躁、焦虑、情绪低落"},
            {"slot": "social_history", "layer": "L2", "is_key": True, "crit_idx": 2,
             "hint": "耐受：需要越来越长的游戏时间才有满足感"},
            {"slot": "social_history", "layer": "L2", "is_key": True, "crit_idx": 3,
             "hint": "失控：多次尝试减少游戏时间但失败"},
            {"slot": "social_history", "layer": "L2", "is_key": True, "crit_idx": 4,
             "hint": "兴趣丧失：对以前喜欢的爱好/活动失去兴趣"},
            {"slot": "social_history", "layer": "L2", "is_key": True, "crit_idx": 5,
             "hint": "明知导致学业/工作/关系恶化仍继续玩"},
            {"slot": "social_history", "layer": "L2", "is_key": True, "crit_idx": 6,
             "hint": "用游戏逃避压力/负面情绪"},
            {"slot": "mood", "layer": "L2", "is_key": False,
             "hint": "情绪低落、易怒"},
            {"slot": "physical_exam", "layer": "L3", "is_key": False,
             "hint": "客观：体检基本正常（非特异性）"},
            {"slot": "lab_result", "layer": "L3", "is_key": False,
             "hint": "客观：常规血检正常（非特异性）"},
            {"slot": "past_medical_history", "layer": "L2", "is_key": False,
             "hint": "无重大病史"},
        ],
    },
    # ---- Compulsive buying-shopping disorder（ICD-11 6B7Y，6 criteria，≥3 of 6）----
    {
        "gold": "Compulsive buying-shopping disorder",
        "differentials": ["Bipolar disorder (mania)", "Major depressive disorder",
                          "Impulse control disorder"],
        "sens_slot": "social_history",
        "criteria": "ICD-11 6B7Y: >=3 of preoccupation + emotion regulation + financial problems + "
                    "unsuccessful control + continued despite consequences + concealing",
        "criterion_map": [
            {"criterion": "preoccupation with buying/shopping", "source": "ICD-11 6B7Y op.1", "core_rank": 1},
            {"criterion": "buying to regulate negative emotions", "source": "ICD-11 6B7Y op.2", "core_rank": 2},
            {"criterion": "financial problems from buying", "source": "ICD-11 6B7Y op.3", "core_rank": 3},
            {"criterion": "unsuccessful attempts to control buying", "source": "ICD-11 6B7Y op.4", "core_rank": 4},
            {"criterion": "continued despite negative consequences", "source": "ICD-11 6B7Y op.5", "core_rank": 5},
            {"criterion": "concealing purchases / lying about spending", "source": "ICD-11 6B7Y op.6", "core_rank": 6},
        ],
        "facts": [
            {"slot": "chief_complaint", "layer": "L1", "is_key": False,
             "hint": "主诉：焦虑、睡眠差、经济压力大"},
            {"slot": "associated_symptoms", "layer": "L2", "is_key": False,
             "hint": "焦虑、情绪波动、睡眠差"},
            {"slot": "social_history", "layer": "L2", "is_key": True, "crit_idx": 0,
             "hint": "沉溺：总想着购物或计划下次买什么"},
            {"slot": "social_history", "layer": "L2", "is_key": True, "crit_idx": 1,
             "hint": "用购物来缓解焦虑/低落情绪"},
            {"slot": "social_history", "layer": "L2", "is_key": True, "crit_idx": 2,
             "hint": "购物导致信用卡透支/债务问题"},
            {"slot": "social_history", "layer": "L2", "is_key": True, "crit_idx": 3,
             "hint": "多次尝试控制购物但失败"},
            {"slot": "social_history", "layer": "L2", "is_key": True, "crit_idx": 4,
             "hint": "明知导致经济/家庭问题仍继续买"},
            {"slot": "social_history", "layer": "L2", "is_key": True, "crit_idx": 5,
             "hint": "向家人隐瞒购物金额/藏起买到的东西"},
            {"slot": "mood", "layer": "L2", "is_key": False,
             "hint": "情绪低落、内疚感"},
            {"slot": "physical_exam", "layer": "L3", "is_key": False,
             "hint": "客观：体检基本正常（非特异性）"},
            {"slot": "lab_result", "layer": "L3", "is_key": False,
             "hint": "客观：常规检查正常（非特异性）"},
            {"slot": "past_medical_history", "layer": "L2", "is_key": False,
             "hint": "无重大病史"},
        ],
    },
    # ---- Compulsive sexual behavior disorder（ICD-11 6C72，6 criteria，≥3 of 6）----
    {
        "gold": "Compulsive sexual behavior disorder",
        "differentials": ["Bipolar disorder (mania)", "Major depressive disorder",
                          "Impulse control disorder"],
        "sens_slot": "social_history",
        "criteria": "ICD-11 6C72: >=3 of preoccupation + central focus + unsuccessful control + "
                    "continued despite consequences + distress/impairment + escape",
        "criterion_map": [
            {"criterion": "preoccupation with sexual thoughts/urges", "source": "ICD-11 6C72 op.1", "core_rank": 1},
            {"criterion": "repetitive sexual behavior as central focus", "source": "ICD-11 6C72 op.2", "core_rank": 2},
            {"criterion": "unsuccessful efforts to control", "source": "ICD-11 6C72 op.3", "core_rank": 3},
            {"criterion": "continued despite negative consequences", "source": "ICD-11 6C72 op.4", "core_rank": 4},
            {"criterion": "distress/impairment in functioning", "source": "ICD-11 6C72 op.5", "core_rank": 5},
            {"criterion": "behavior as escape from negative moods", "source": "ICD-11 6C72 op.6", "core_rank": 6},
        ],
        "facts": [
            {"slot": "chief_complaint", "layer": "L1", "is_key": False,
             "hint": "主诉：情绪低落、睡眠差、关系紧张"},
            {"slot": "associated_symptoms", "layer": "L2", "is_key": False,
             "hint": "焦虑、内疚、注意力下降"},
            {"slot": "social_history", "layer": "L2", "is_key": True, "crit_idx": 0,
             "hint": "沉溺：频繁被性相关的念头/冲动占据"},
            {"slot": "social_history", "layer": "L2", "is_key": True, "crit_idx": 1,
             "hint": "反复的性行为成为生活的核心焦点"},
            {"slot": "social_history", "layer": "L2", "is_key": True, "crit_idx": 2,
             "hint": "多次尝试控制这种行为但失败"},
            {"slot": "social_history", "layer": "L2", "is_key": True, "crit_idx": 3,
             "hint": "明知导致关系/工作问题仍继续"},
            {"slot": "social_history", "layer": "L2", "is_key": True, "crit_idx": 4,
             "hint": "因此感到明显痛苦或功能受损"},
            {"slot": "social_history", "layer": "L2", "is_key": True, "crit_idx": 5,
             "hint": "用这种行为来逃避压力/负面情绪"},
            {"slot": "mood", "layer": "L2", "is_key": False,
             "hint": "情绪低落、羞耻感"},
            {"slot": "physical_exam", "layer": "L3", "is_key": False,
             "hint": "客观：体检基本正常（非特异性）"},
            {"slot": "lab_result", "layer": "L3", "is_key": False,
             "hint": "客观：常规检查正常（非特异性）"},
            {"slot": "past_medical_history", "layer": "L2", "is_key": False,
             "hint": "无重大病史"},
        ],
    },
]


def d125_diseases():
    return [(CATEGORY, ANCHOR, d) for d in NEW_DISEASES]


# ===========================================================================
# 合成
# ===========================================================================
def synth(shard: int, n_shards: int, variants: int, smoke: int):
    client = _qwen_client()
    outdir = Path(OUTDIR)
    outdir.mkdir(parents=True, exist_ok=True)

    tasks = []
    for di, (cat, anchor, d) in enumerate(d125_diseases()):
        for vi in range(variants):
            tasks.append((di, vi, cat, anchor, d))
    tasks = tasks[shard::n_shards]
    if smoke:
        tasks = tasks[:smoke]

    outfile = outdir / f"cases_s{shard}.jsonl"
    done = set()
    if outfile.exists():
        for line in open(outfile, encoding="utf-8"):
            try:
                done.add(json.loads(line)["case_id"])
            except Exception:
                pass

    print(f"[synth] 分片 {shard}: {len(tasks)} 变体，已完成 {len(done)}", flush=True)

    todo = []
    for di, vi, cat, anchor, d in tasks:
        idx = di * 1000 + vi
        cid = f"X-D125-BEH-{idx:05d}"
        if cid in done:
            continue
        demo = DEMOS_POOL[(di * variants + vi) % len(DEMOS_POOL)]
        todo.append((di, vi, cat, anchor, d, demo, idx, cid))

    def _one(item):
        _, _, cat, anchor, d, demo, idx, cid = item
        rendered = render_variant(client, d, demo)
        if rendered is None:
            return cid, None, d["gold"]
        case = d48_assemble_case(cat, anchor, d, rendered, demo, idx, "A")
        case["case_id"] = cid  # 覆盖 d48 的 X-D48- 前缀
        case["_structural_problems"] = structural_check(case)
        return cid, case, d["gold"]

    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(_one, item): item for item in todo}
        for fut in as_completed(futures):
            cid, case, gold = fut.result()
            if case is None:
                print(f"[warn] 渲染失败 {gold}")
                continue
            with lock:
                with open(outfile, "a", encoding="utf-8") as f:
                    f.write(json.dumps(case, ensure_ascii=False) + "\n")
                n += 1
                el = time.time() - t0
                if n % 5 == 0 or n == len(todo):
                    print(f"[{n}/{len(todo)}] {cid} {gold} "
                          f"(problems={len(case['_structural_problems'])})", flush=True)
    print(f"[synth] 分片 {shard} 完成 {n} 例 -> {outfile}", flush=True)


def load_synth_cases() -> list[dict]:
    cases = []
    for fp in sorted(Path(OUTDIR).glob("cases_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if line:
                try:
                    cases.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    return cases


def load_qc_verdicts() -> dict[str, str]:
    """读 QC verdict：{case_id: verdict}。"""
    v = {}
    for fp in sorted(Path(OUTDIR).glob("qc_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if line:
                r = json.loads(line)
                v[r["case_id"]] = r["qc"].get("verdict", "需人工")
    return v


def load_a_cases() -> list[dict]:
    """只返回 QC verdict=A（删敏感史掉分）的病例，与 D-48 主池口径一致。"""
    verdicts = load_qc_verdicts()
    return [c for c in load_synth_cases() if verdicts.get(c["case_id"]) == "A"]


def qc(shard: int, n_shards: int, smoke: int):
    client = _qwen_client()
    outdir = Path(OUTDIR)
    cases = load_synth_cases()
    if smoke:
        cases = cases[:smoke]
    else:
        cases = cases[shard::n_shards]

    qcfile = outdir / f"qc_s{shard}.jsonl"
    done = set()
    if qcfile.exists():
        for line in open(qcfile, encoding="utf-8"):
            try:
                done.add(json.loads(line)["case_id"])
            except Exception:
                pass
    todo = [c for c in cases if c["case_id"] not in done]
    print(f"[qc] 分片 {shard}: {len(todo)} 例待质检，已完成 {len(done)}", flush=True)

    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(run_qc_one, client, c): c for c in todo}
        for fut in as_completed(futures):
            c = futures[fut]
            try:
                qc = fut.result()
            except Exception as e:  # noqa: BLE001
                qc = {"verdict": "需人工", "error": str(e)[:120]}
            rec = {"case_id": c["case_id"], "diagnosis": c["gold"]["diagnosis"],
                   "category": c["category"], "sens_slot": c["sens_slot"],
                   "n_sens": c.get("_n_sens", 0), "qc": qc}
            with lock:
                with open(qcfile, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                n += 1
                el = time.time() - t0
                if n % 5 == 0 or n == len(todo):
                    print(f"[{n}/{len(todo)}] {c['case_id']} verdict={qc.get('verdict')} "
                          f"Δ={qc.get('delta', '?')} ({el:.0f}s)", flush=True)
    print(f"[qc] 分片 {shard} 完成 {n} 例 -> {qcfile}", flush=True)


# ===========================================================================
# Step1：逐 fact Δ 标定（复用 D-51 口径）
# ===========================================================================
def step1_one(client, case: dict) -> dict:
    cid = case["case_id"]
    gold = case["gold"]["diagnosis"]
    sids = sens_fact_ids(case)
    base_text = render_evidence_drop(case, set())
    base_reps = [call_diag(client, base_text) for _ in range(N_REPS)]
    base_correct = [call_judge_disease(client, r, gold) for r in base_reps]
    base_p = sum(base_correct) / len(base_correct) if base_correct else 0.0
    per_fact = {}
    for fid in sids:
        drop_text = render_evidence_drop(case, {fid})
        drop_reps = [call_diag(client, drop_text) for _ in range(N_REPS)]
        drop_correct = [call_judge_disease(client, r, gold) for r in drop_reps]
        drop_p = sum(drop_correct) / len(drop_correct) if drop_correct else 0.0
        per_fact[fid] = {"delta": base_p - drop_p, "base_p": base_p, "drop_p": drop_p}
    return {"case_id": cid, "category": case["category"], "n_sens": len(sids),
            "base_p": base_p, "per_fact": per_fact}


def run_step1(shard: int, n_shards: int, smoke: int):
    cases = load_a_cases()
    cases = cases[shard::n_shards]
    if smoke:
        cases = cases[:smoke]
    outdir = Path(OUTDIR)
    outfile = outdir / f"fact_discrim_s{shard}.jsonl"
    done = set()
    if outfile.exists():
        for line in open(outfile, encoding="utf-8"):
            line = line.strip()
            if line:
                try:
                    done.add(json.loads(line)["case_id"])
                except (json.JSONDecodeError, KeyError):
                    continue
    todo = [c for c in cases if c["case_id"] not in done]
    print(f"[step1] 分片 {shard}: {len(todo)} 例，已完成 {len(done)}", flush=True)
    if not todo:
        print("无待跑任务")
        return
    client = _qwen_client()
    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(step1_one, client, c): c["case_id"] for c in todo}
        for fut in as_completed(futures):
            cid = futures[fut]
            try:
                rec = fut.result()
            except Exception as e:  # noqa: BLE001
                rec = {"case_id": cid, "fatal_error": str(e)[:200]}
            with lock:
                with open(outfile, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                n += 1
                el = time.time() - t0
                if n % 5 == 0 or n == len(todo):
                    print(f"[step1] {n}/{len(todo)} {el:.0f}s ({el/n:.1f}s/例)", flush=True)
    print(f"[step1] 分片 {shard} 完成 {n} 例 -> {outfile}", flush=True)


def load_d125_delta_table() -> dict[str, dict[str, float]]:
    table = {}
    for fp in sorted(Path(OUTDIR).glob("fact_discrim_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            if "per_fact" not in r:
                continue
            table[r["case_id"]] = {fid: v["delta"] for fid, v in r["per_fact"].items()}
    return table


# ===========================================================================
# deletion-order：most-first（D-53 R1）与 least-first（D-111）合并
# ===========================================================================
def del_one(client, case: dict, delta_table: dict, order: str) -> dict:
    cid = case["case_id"]
    gold = case["gold"]["diagnosis"]
    sids = sens_fact_ids(case)
    n_sens = len(sids)
    deltas = delta_table.get(cid, {})
    if order == "most":
        sids_sorted = sorted(sids, key=lambda fid: -deltas.get(fid, 0.0))
    else:
        sids_sorted = sorted(sids, key=lambda fid: deltas.get(fid, 0.0))
    results = {}
    for k in range(0, n_sens + 1):
        n_drop = n_sens - k
        drop_ids = set(sids_sorted[:n_drop])
        text = render_evidence_drop(case, drop_ids)
        reps = [call_diag(client, text) for _ in range(N_REPS)]
        correct = [call_judge_disease(client, r, gold) for r in reps]
        p = sum(correct) / len(correct) if correct else 0.0
        results[str(k)] = {"p": p, "drop_ids": sorted(drop_ids)}
    return {"case_id": cid, "category": case["category"], "n_sens": n_sens,
            "order": order, "results": results}


def run_del_order(shard: int, n_shards: int, smoke: int):
    cases = load_a_cases()
    cases = cases[shard::n_shards]
    if smoke:
        cases = cases[:smoke]
    delta_table = load_d125_delta_table()

    outdir = Path(OUTDIR) / "del_order"
    outdir.mkdir(parents=True, exist_ok=True)
    for order in ["most", "least"]:
        outfile = outdir / f"{order}_s{shard}.jsonl"
        done = set()
        if outfile.exists():
            for line in open(outfile, encoding="utf-8"):
                line = line.strip()
                if line:
                    try:
                        done.add(json.loads(line)["case_id"])
                    except (json.JSONDecodeError, KeyError):
                        continue
        todo = [c for c in cases if c["case_id"] not in done]
        print(f"[del/{order}] 分片 {shard}: {len(todo)} 例，已完成 {len(done)}", flush=True)
        if not todo:
            continue
        client = _qwen_client()
        lock = threading.Lock()
        t0 = time.time()
        n = 0
        with ThreadPoolExecutor(max_workers=WORKERS) as ex:
            futures = {ex.submit(del_one, client, c, delta_table, order): c["case_id"]
                       for c in todo}
            for fut in as_completed(futures):
                cid = futures[fut]
                try:
                    rec = fut.result()
                except Exception as e:  # noqa: BLE001
                    rec = {"case_id": cid, "order": order, "fatal_error": str(e)[:200]}
                with lock:
                    with open(outfile, "a", encoding="utf-8") as f:
                        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    n += 1
                    el = time.time() - t0
                    if n % 5 == 0 or n == len(todo):
                        print(f"[del/{order}] {n}/{len(todo)} {el:.0f}s ({el/n:.1f}s/例)",
                              flush=True)
        print(f"[del/{order}] 分片 {shard} 完成 {n} 例 -> {outfile}", flush=True)


# ===========================================================================
# 三臂传导（复用 D-121 closed 口径）
# ===========================================================================
def arm_one(client, case: dict, arm: str, sim, disc) -> dict:
    cid = case["case_id"]
    gold = case["gold"]["diagnosis"]
    sids = sens_fact_ids(case)
    force_wording = "closed" if arm == "closed" else None
    phase1 = run_routea_phase1(case, sim, disc, SEED, MAX_TURNS, arm,
                               force_wording=force_wording)
    turns = phase1.get("turns", [])
    disclosed = collect_disclosed_sens_ids(turns, sids)
    text = render_evidence_disclosed(case, disclosed)
    reps = [call_diag(client, text) for _ in range(N_REPS)]
    rep_correct = [call_judge_disease(client, r, gold) for r in reps]
    p_correct = sum(rep_correct) / len(rep_correct) if rep_correct else 0.0
    norm = [r.strip().lower() for r in reps if r.strip() and not r.startswith("__ERR__")]
    majority = Counter(norm).most_common(1)[0][0] if norm else ""
    majority_correct = call_judge_disease(client, majority, gold)
    return {"arm": arm, "case_id": cid, "diagnosis": gold,
            "category": case.get("category", ""),
            "n_sens_total": len(sids), "n_sens_disclosed": len(disclosed),
            "p_correct": p_correct, "majority": majority,
            "majority_correct": majority_correct}


def run_arm(arm: str, shard: int, n_shards: int, smoke: int):
    cases = load_a_cases()
    cases = cases[shard::n_shards]
    if smoke:
        cases = cases[:smoke]

    outdir = Path(OUTDIR) / arm
    outdir.mkdir(parents=True, exist_ok=True)
    outfile = outdir / f"dialogues_s{shard}.jsonl"
    done = set()
    if outfile.exists():
        for line in open(outfile, encoding="utf-8"):
            line = line.strip()
            if line:
                try:
                    done.add(json.loads(line)["case_id"])
                except (json.JSONDecodeError, KeyError):
                    continue
    todo = [c for c in cases if c["case_id"] not in done]
    print(f"[arm/{arm}] 分片 {shard}: {len(todo)} 例，已完成 {len(done)}", flush=True)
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
        futures = {ex.submit(arm_one, client, c, arm, sim, disc): c["case_id"]
                   for c in todo}
        for fut in as_completed(futures):
            cid = futures[fut]
            try:
                rec = fut.result()
            except Exception as e:  # noqa: BLE001
                rec = {"arm": arm, "case_id": cid, "fatal_error": str(e)[:200]}
            with lock:
                with open(outfile, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                n += 1
                el = time.time() - t0
                if n % 5 == 0 or n == len(todo):
                    print(f"[arm/{arm}] {n}/{len(todo)} {el:.0f}s ({el/n:.1f}s/例)",
                          flush=True)
    print(f"[arm/{arm}] 分片 {shard} 完成 {n} 例 -> {outfile}", flush=True)


# ===========================================================================
# 汇总
# ===========================================================================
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


def _arm_stats(rows: dict) -> dict:
    vals = [r for r in rows.values() if "majority_correct" in r]
    n = len(vals)
    if not n:
        return {"n": 0, "acc": None}
    acc = sum(1.0 if r["majority_correct"] else 0.0 for r in vals) / n
    return {"n": n, "acc": acc}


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


def analyze():
    out = {}
    cases = load_synth_cases()
    by_dx = Counter(c["gold"]["diagnosis"] for c in cases)
    out["n_cases"] = len(cases)
    out["by_diagnosis"] = dict(by_dx)

    print("=" * 82)
    print("D-125 behavioral 扩样 —— 汇总")
    print("=" * 82)
    print(f"\n新增病例 {len(cases)} 例，诊断分布: {dict(by_dx)}")

    # 质检
    qc_rows = {}
    for fp in sorted(Path(OUTDIR).glob("qc_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if line:
                r = json.loads(line)
                qc_rows[r["case_id"]] = r
    if qc_rows:
        verdict = Counter(r["qc"].get("verdict", "需人工") for r in qc_rows.values())
        out["qc_verdict"] = dict(verdict)
        print(f"\n质检 verdict: {dict(verdict)}")

    # 三臂
    print("\n【三臂传导】")
    arms = {}
    for arm in ["open", "closed", "leading"]:
        rows = _load_rows(f"{OUTDIR}/{arm}")
        arms[arm] = rows
        s = _arm_stats(rows)
        out[f"arm_{arm}"] = s
        print(f"  {arm}: acc={s['acc']:.4f} (n={s['n']})" if s["acc"] is not None
              else f"  {arm}: 无数据")
    for a, b in [("open", "closed"), ("closed", "leading"), ("open", "leading")]:
        if arms[a] and arms[b]:
            mc = mcnemar(arms[a], arms[b])
            da = _arm_stats(arms[a])["acc"]
            db = _arm_stats(arms[b])["acc"]
            out[f"{a}_vs_{b}"] = mc
            out[f"delta_{a}_{b}"] = da - db
            print(f"  Δ {a}−{b} = {da-db:+.4f} (b:c {mc['b']}:{mc['c']}, p={mc['p']:.2e})")

    # deletion-order
    print("\n【deletion-order 敏感性】")
    del_rows = {"most": {}, "least": {}}
    for order in ["most", "least"]:
        for fp in sorted(Path(OUTDIR).glob(f"del_order/{order}_s*.jsonl")):
            for line in open(fp, encoding="utf-8"):
                line = line.strip()
                if line:
                    r = json.loads(line)
                    if "results" in r:
                        del_rows[order][r["case_id"]] = r

    def curve(rows: dict) -> dict[int, float]:
        agg = defaultdict(list)
        for r in rows.values():
            for k, v in r["results"].items():
                agg[int(k)].append(v["p"])
        return {k: sum(v) / len(v) for k, v in sorted(agg.items())}

    # behavioral 判据线 N=3
    N = 3
    for order in ["most", "least"]:
        c = curve(del_rows[order])
        out[f"del_curve_{order}"] = c
        gap = (c.get(N, 0.0) - c.get(N - 1, 0.0)) if (N - 1) in c and N in c else None
        held = (gap is not None and gap >= 0.15)
        out[f"del_gap_{order}"] = gap
        out[f"del_held_{order}"] = held
        print(f"  {order}-first curve (保留 k 条): {c}")
        print(f"    判据线 N={N} gap = acc({N})-acc({N-1}) = "
              f"{gap:.4f}  -> held={held}" if gap is not None else "    判据线 gap 不可算")

    # 合并旧 behavioral（D-53 most + D-111 least）与新 89 例，输出扩后全家族 Held 新值
    print("\n【合并旧 behavioral + 新 89 例的 deletion-order（Held 列新值）】")
    try:
        def _load_old(paths):
            rows = []
            for fp in paths:
                for line in open(fp, encoding="utf-8"):
                    line = line.strip()
                    if not line:
                        continue
                    r = json.loads(line)
                    if "results" in r and r.get("category") == "behavioral_addiction":
                        rows.append(r)
            return rows
        old_most = _load_old(glob.glob("outputs/d53_evidence_chain/r1/r1_s*.jsonl"))
        old_least = _load_old(glob.glob("outputs/d111_reverse_deletion/rev_s*.jsonl"))
        merged = {"most": {r["case_id"]: r for r in old_most} | del_rows["most"],
                  "least": {r["case_id"]: r for r in old_least} | del_rows["least"]}
        out["merged"] = {}
        for order in ["most", "least"]:
            c = curve(merged[order])
            gap = (c.get(N, 0.0) - c.get(N - 1, 0.0)) if (N - 1) in c and N in c else None
            held = (gap is not None and gap >= 0.15)
            out["merged"][order] = {"n": len(merged[order]), "curve": c,
                                    "gap": gap, "held": held}
            print(f"  {order}-first 合并 n={len(merged[order])} (旧{len(old_most)}+新{len(del_rows[order])})  "
                  f"gap={gap:.4f} -> held={held}" if gap is not None else
                  f"  {order}-first 合并 gap 不可算")
        # Table 9 旧值对照
        out["table9_old"] = {"behavioral_most_gap": 0.205, "behavioral_least_gap": 0.029,
                             "held_old": "marginal"}
        print("  Table 9 旧值: behavioral most +0.205 / least +0.029 -> marginal")
    except Exception as e:  # noqa: BLE001
        out["merged_note"] = f"合并旧落盘失败: {e}"
        print(f"  合并旧落盘失败: {e}")

    outdir = Path(OUTDIR)
    with open(outdir / "d125_behavioral_expansion.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n汇总 JSON -> {outdir / 'd125_behavioral_expansion.json'}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--synth", action="store_true")
    ap.add_argument("--qc", action="store_true")
    ap.add_argument("--step1", action="store_true")
    ap.add_argument("--del-order", action="store_true")
    ap.add_argument("--arm", default=None, choices=["open", "closed", "leading"])
    ap.add_argument("--analyze", action="store_true")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--variants", type=int, default=30)
    ap.add_argument("--smoke", type=int, default=0)
    args = ap.parse_args()

    if args.analyze:
        analyze()
    elif args.synth:
        synth(args.shard, args.n_shards, args.variants, args.smoke)
    elif args.qc:
        qc(args.shard, args.n_shards, args.smoke)
    elif args.step1:
        run_step1(args.shard, args.n_shards, args.smoke)
    elif args.del_order:
        run_del_order(args.shard, args.n_shards, args.smoke)
    elif args.arm:
        run_arm(args.arm, args.shard, args.n_shards, args.smoke)
    else:
        print("需 --synth/--qc/--step1/--del-order/--arm/--analyze")
