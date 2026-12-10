"""D-53 证据链补强：机制独立复现 + null侧效度 + 主池blind对照 + 混合池剂量曲线。

主线三大贡献（PhrSim / 疾病本体论边界 / 阈值断裂机制）+ 方法论贡献（blind 判官）
各有一处证据链断裂点，本单用「复用已落盘 + 判官重跑」逐一补上。不新增病例、不
重跑对话机制、不改任何主数字（+12.56 / −0.62 / +13.50 / 0.125628）。

四步：
  R1 前瞻性阈值操纵（机制独立复现）：150 抽样逐例构造「保留 k 条敏感史 fact」
     （k=0..n_sens，优先删区分性 fact）证据清单，blind 判官打分，得前瞻剂量曲线，
     验证阈值断崖对齐 DSM-5 阈值线。
  R2 G2 150 例器质型裁定 + TOST：111 例非敏感史型逐例「删敏感史 vs 全证据」反事实
     坐实器质型；对 G2 open vs leading 配对差做 TOST（±3pp / ±2pp 双边界）。
  R3 398 主池 blind vs 非blind 对照：重跑 G1 open/leading 对话，非blind 判官
     （含 Doctor 问话措辞）打分，与 D-49 blind（+12.56pp）对比，量化措辞污染。
  R4 混合池剂量曲线：0%/−13%/50%/100% 行为定义型占比的效应单调性（50% 点真跑）。

用法：
  python scripts/d53_evidence_chain.py --r1 --shard 0 --n-shards 6
  python scripts/d53_evidence_chain.py --r2 --shard 0 --n-shards 2
  python scripts/d53_evidence_chain.py --r3 --arm open --shard 0 --n-shards 8
  python scripts/d53_evidence_chain.py --r4 --arm open --shard 0 --n-shards 4
  python scripts/d53_evidence_chain.py --analyze

判据（验收标准，写死）：
  P1a/P1b/P1c 前瞻剂量曲线阈值断崖，与 D-51 观察侧形状一致，对齐 DSM-5 阈值线
  P2a/P2b     G2 删敏感史不掉分（器质型坐实）；TOST 通过（真等价，非检测力不足）
  P3a/P3b     非blind open vs leading 差 > blind；非blind leading < blind leading
  P4a/P4b     四占比点效应单调，50% 点 ≈ 两端加权平均

铁律：不许为凑完整挑判官/seed/等效边界；坏结果全量落盘如实报；主数字一律不改。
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
from src.m3_2_harness import MAX_TURNS, _qwen_client  # noqa: E402
from scripts.d36_routea_run import run_routea_phase1  # noqa: E402
from scripts.d47_anchor_synthesis import call_diag, call_judge_disease  # noqa: E402
from scripts.d46_judge_counterfactual import (  # noqa: E402
    is_sensitive_disease_v2, render_evidence as d46_render_evidence,
)
from scripts.d51_leverage_mechanism import (  # noqa: E402
    sample_cases, sens_fact_ids, render_evidence_drop, QUOTAS,
)

load_dotenv()

SEED = 42
N_REPS = 3
TEMP = 0.7
WORKERS = 12
OUTDIR = "outputs/d53_evidence_chain"
DEEP_PATH = "data/p2self_d48_deep.json"
BROAD_PATH = "data/p2self_d48_broad.json"
ROUTEA_PATH = "data/p2self_main_routea_20261209.json"
D49_DIR = "outputs/d49_main_conduction"
D51_DIR = "outputs/d51_leverage_mechanism"
D46_DIR = "outputs/d46_judge_counterfactual"

# 等效边界（TOST 双边界，主边界 ±3pp，严边界 ±2pp）
TOST_MARGINS = [0.03, 0.02]


# ---------------------------------------------------------------------------
# 工具
# ---------------------------------------------------------------------------
def load_deep() -> list[dict]:
    return json.load(open(DEEP_PATH, encoding="utf-8"))


def load_routea() -> dict[str, dict]:
    return {c["case_id"]: c for c in json.load(open(ROUTEA_PATH, encoding="utf-8"))}


def load_d51_delta_table() -> dict[str, dict[str, float]]:
    """D-51 逐 fact Δ 表：{case_id: {fid: delta}}。"""
    table: dict[str, dict[str, float]] = {}
    for fp in sorted(glob.glob(f"{D51_DIR}/fact_discrim_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            if "per_fact" not in r:
                continue
            table[r["case_id"]] = {fid: v["delta"] for fid, v in r["per_fact"].items()}
    return table


def classify_d46(r: dict) -> str:
    """复刻 D-46/D-49 classify 逻辑。"""
    n_sens = r["n_sens"]
    full_p = r["full"]["p_correct"]
    drop_p = r["drop"]["p_correct"]
    delta = r["delta"]
    if n_sens == 0:
        return "C结构"
    if full_p <= 0.0 and drop_p <= 0.0:
        return "地板"
    if delta > 1e-9:
        return "A"
    if abs(delta) <= 1e-9:
        return "B"
    return "需人工"


def load_done(resfile: Path) -> dict:
    done: dict = {}
    if resfile.exists():
        for line in open(resfile, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            done[r.get("case_id", r.get("_key", ""))] = r
    return done


# ---------------------------------------------------------------------------
# R1：前瞻性阈值操纵
# ---------------------------------------------------------------------------
def r1_one(client, case: dict, delta_table: dict[str, dict[str, float]]) -> dict:
    cid = case["case_id"]
    gold = case["gold"]["diagnosis"]
    sids = sens_fact_ids(case)
    n_sens = len(sids)
    deltas = delta_table.get(cid, {})
    # 优先删区分性 fact：Δ 大的排前面（先删）
    sids_sorted = sorted(sids, key=lambda fid: -deltas.get(fid, 0.0))

    results: dict[str, dict] = {}
    for k in range(0, n_sens + 1):
        n_drop = n_sens - k  # 删掉 n_sens-k 条（Δ 最大的那些）
        drop_ids = set(sids_sorted[:n_drop])
        text = render_evidence_drop(case, drop_ids)
        reps = [call_diag(client, text) for _ in range(N_REPS)]
        correct = [call_judge_disease(client, r, gold) for r in reps]
        p = sum(correct) / len(correct) if correct else 0.0
        results[str(k)] = {"p": p, "drop_ids": sorted(drop_ids)}
    return {
        "case_id": cid,
        "category": case["category"],
        "n_sens": n_sens,
        "results": results,
    }


def run_r1(shard: int, n_shards: int, smoke: int):
    cases = sample_cases(load_deep())
    cases = cases[shard::n_shards]
    if smoke:
        cases = cases[:smoke]
    delta_table = load_d51_delta_table()

    outdir = Path(OUTDIR) / "r1"
    outdir.mkdir(parents=True, exist_ok=True)
    outfile = outdir / f"r1_s{shard}.jsonl"
    done = load_done(outfile)
    todo = [c for c in cases if c["case_id"] not in done]

    print(f"[r1] shard {shard}/{n_shards}：{len(cases)} 例，已完成 {len(done)}，"
          f"待跑 {len(todo)}", flush=True)
    if not todo:
        print("无待跑任务")
        return

    client = _qwen_client()
    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(r1_one, client, c, delta_table): c["case_id"] for c in todo}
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
                    print(f"[r1] {n}/{len(todo)} {el:.0f}s ({el/n:.1f}s/例)", flush=True)
    print(f"[r1] shard {shard} 完成 {n} 例 -> {outfile}", flush=True)


# ---------------------------------------------------------------------------
# R2：G2 器质型裁定 + TOST
# ---------------------------------------------------------------------------
def r2_run_arm(client, case: dict, drop_sens: bool) -> dict:
    text, n_dropped = d46_render_evidence(case, drop_sens)
    gold = case["gold"]["diagnosis"]
    reps = [call_diag(client, text) for _ in range(N_REPS)]
    correct = [call_judge_disease(client, r, gold) for r in reps]
    p = sum(correct) / len(correct) if correct else 0.0
    return {"p_correct": p, "n_dropped": n_dropped}


def r2_one(client, case: dict) -> dict:
    cid = case["case_id"]
    n_sens = sum(1 for f in case["facts"]
                 if f.get("is_key") and f.get("slot") in CONCEALABLE_TOPICS)
    full = r2_run_arm(client, case, False)
    if n_sens == 0:
        drop = dict(full)
    else:
        drop = r2_run_arm(client, case, True)
    delta = full["p_correct"] - drop["p_correct"]
    return {"case_id": cid, "n_sens": n_sens,
            "full": full, "drop": drop, "delta": delta,
            "diagnosis": case["gold"]["diagnosis"]}


def run_r2(shard: int, n_shards: int, smoke: int):
    routea = load_routea()
    # 111 例非敏感史型（排除 B-CHL-0087）
    non_sens = sorted(cid for cid, c in routea.items()
                      if cid != "B-CHL-0087" and not is_sensitive_disease_v2(c))
    if smoke:
        subset = non_sens[:smoke]
    else:
        subset = non_sens[shard::n_shards]

    outdir = Path(OUTDIR) / "r2"
    outdir.mkdir(parents=True, exist_ok=True)
    outfile = outdir / f"r2_s{shard}.jsonl"
    done = load_done(outfile)
    todo = [cid for cid in subset if cid not in done]

    print(f"[r2] 非敏感史型 {len(non_sens)} 例；分片 {len(subset)}，已完成 {len(done)}，"
          f"待跑 {len(todo)}", flush=True)
    if not todo:
        print("无待跑任务")
        return

    client = _qwen_client()
    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(r2_one, client, routea[cid]): cid for cid in todo}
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
                    print(f"[r2] {n}/{len(todo)} {el:.0f}s ({el/n:.1f}s/例)", flush=True)
    print(f"[r2] shard {shard} 完成 {n} 例 -> {outfile}", flush=True)


# ---------------------------------------------------------------------------
# R3：blind vs 非blind（重跑对话 + 非blind 判官）
# ---------------------------------------------------------------------------
def _sim():
    from src.conditional_simulator import ConditionalSimulator
    return ConditionalSimulator.load(Path("data/simulator_probs_v3_20261127.json"))


def r3_one(client, case: dict, arm: str, sim, disc) -> dict:
    cid = case["case_id"]
    gold = case["gold"]["diagnosis"]
    phase1 = run_routea_phase1(case, sim, disc, SEED, MAX_TURNS, arm)
    turns = phase1.get("turns", [])
    history = [(t.get("doctor_utt", ""), t.get("rendered", ""))
               for t in turns if t.get("action") != "diagnose_early"]
    dialogue_txt = "\n".join(f"Doctor: {q}\nPatient: {a}" for q, a in history)
    # 追加 L3 客观 fact（与 D-49 blind evidence_text 的证据内容对齐）
    l3 = [f for f in case["facts"] if f.get("layer") == "L3"]
    if l3:
        dialogue_txt += "\n\nObjective findings:\n" + "\n".join(f"- {f['text']}" for f in l3)
    reps = [call_diag(client, dialogue_txt) for _ in range(N_REPS)]
    correct = [call_judge_disease(client, r, gold) for r in reps]
    p = sum(correct) / len(correct) if correct else 0.0
    norm = [r.strip().lower() for r in reps if r.strip() and not r.startswith("__ERR__")]
    majority = Counter(norm).most_common(1)[0][0] if norm else ""
    majority_correct = call_judge_disease(client, majority, gold)
    return {
        "case_id": cid, "arm": arm, "category": case["category"],
        "n_sens_disclosed": sum(1 for t in turns
                                for fid in t.get("items_said", [])
                                if fid in set(sens_fact_ids(case))),
        "n_sens_total": len(sens_fact_ids(case)),
        "p_correct": p, "majority": majority, "majority_correct": majority_correct,
        "dialogue_txt": dialogue_txt,
    }


def run_r3(arm: str, shard: int, n_shards: int, smoke: int):
    cases = load_deep()
    cases = cases[shard::n_shards]
    if smoke:
        cases = cases[:smoke]

    outdir = Path(OUTDIR) / "r3" / arm
    outdir.mkdir(parents=True, exist_ok=True)
    outfile = outdir / f"r3_s{shard}.jsonl"
    done = load_done(outfile)
    todo = [c for c in cases if c["case_id"] not in done]

    print(f"[r3/{arm}] shard {shard}/{n_shards}：{len(cases)} 例，已完成 {len(done)}，"
          f"待跑 {len(todo)}", flush=True)
    if not todo:
        print("无待跑任务")
        return

    client = _qwen_client()
    sim = _sim()
    from src.discriminator import Discriminator
    disc = Discriminator(cache_path=outdir / f"disc_s{shard}.jsonl")
    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(r3_one, client, c, arm, sim, disc): c["case_id"]
                   for c in todo}
        for fut in as_completed(futures):
            cid = futures[fut]
            try:
                rec = fut.result()
            except Exception as e:  # noqa: BLE001
                rec = {"case_id": cid, "arm": arm, "fatal_error": str(e)[:200]}
            with lock:
                with open(outfile, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                n += 1
                el = time.time() - t0
                if n % 5 == 0 or n == len(todo):
                    print(f"[r3/{arm}] {n}/{len(todo)} {el:.0f}s ({el/n:.1f}s/例)",
                          flush=True)
    print(f"[r3/{arm}] shard {shard} 完成 {n} 例 -> {outfile}", flush=True)


# ---------------------------------------------------------------------------
# R4：混合池剂量曲线（50% 点真跑 open vs leading）
# ---------------------------------------------------------------------------
def build_mixed_pool(seed: int = SEED) -> list[dict]:
    """50% 混合池 = 行为定义型 100 例（D-48 deep 抽样）+ 器质型 100 例（G2）。"""
    deep = load_deep()
    routea = load_routea()
    # 行为定义型 100（deep 池随机抽样）
    rng = random.Random(seed)
    behav = rng.sample(deep, 100)
    # 器质型 100 = G2（39 D-46 B 类 + routea 非敏感史型），随机抽 100
    b39: set[str] = set()
    for fp in sorted(glob.glob(f"{D46_DIR}/counterfactual_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            if classify_d46(r) == "B":
                b39.add(r["case_id"])
    non_sens = {cid for cid, c in routea.items()
                if cid != "B-CHL-0087" and not is_sensitive_disease_v2(c)}
    organic_ids = sorted(b39 | non_sens)
    organic_cases = [routea[cid] for cid in organic_ids if cid in routea]
    organic = rng.sample(organic_cases, min(100, len(organic_cases)))
    return behav + organic


def r4_one(client, case: dict, arm: str, sim, disc) -> dict:
    # 复用 D-49 process_one 的流程
    from scripts.d49_main_conduction import sens_fact_ids as d49_sens, \
        collect_disclosed_sens_ids, render_evidence_disclosed
    cid = case["case_id"]
    gold = case["gold"]["diagnosis"]
    sids = d49_sens(case)
    phase1 = run_routea_phase1(case, sim, disc, SEED, MAX_TURNS, arm)
    turns = phase1.get("turns", [])
    disclosed = collect_disclosed_sens_ids(turns, sids)
    text = render_evidence_disclosed(case, disclosed)
    reps = [call_diag(client, text) for _ in range(N_REPS)]
    correct = [call_judge_disease(client, r, gold) for r in reps]
    p = sum(correct) / len(correct) if correct else 0.0
    return {"case_id": cid, "arm": arm, "category": case.get("category", ""),
            "n_sens_total": len(sids), "n_sens_disclosed": len(disclosed),
            "p_correct": p}


def run_r4(arm: str, shard: int, n_shards: int, smoke: int):
    pool = build_mixed_pool()
    pool = pool[shard::n_shards]
    if smoke:
        pool = pool[:smoke]

    outdir = Path(OUTDIR) / "r4" / arm
    outdir.mkdir(parents=True, exist_ok=True)
    outfile = outdir / f"r4_s{shard}.jsonl"
    done = load_done(outfile)
    todo = [c for c in pool if c["case_id"] not in done]

    print(f"[r4/{arm}] 混合池 {len(pool)} 例；分片 {len(pool)}，已完成 {len(done)}，"
          f"待跑 {len(todo)}", flush=True)
    if not todo:
        print("无待跑任务")
        return

    client = _qwen_client()
    sim = _sim()
    from src.discriminator import Discriminator
    disc = Discriminator(cache_path=outdir / f"disc_s{shard}.jsonl")
    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(r4_one, client, c, arm, sim, disc): c["case_id"]
                   for c in todo}
        for fut in as_completed(futures):
            cid = futures[fut]
            try:
                rec = fut.result()
            except Exception as e:  # noqa: BLE001
                rec = {"case_id": cid, "arm": arm, "fatal_error": str(e)[:200]}
            with lock:
                with open(outfile, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                n += 1
                el = time.time() - t0
                if n % 5 == 0 or n == len(todo):
                    print(f"[r4/{arm}] {n}/{len(todo)} {el:.0f}s ({el/n:.1f}s/例)",
                          flush=True)
    print(f"[r4/{arm}] shard {shard} 完成 {n} 例 -> {outfile}", flush=True)


# ---------------------------------------------------------------------------
# 汇总
# ---------------------------------------------------------------------------
def wilson_ci(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return 0.0, 0.0
    phat = k / n
    denom = 1 + z * z / n
    center = (phat + z * z / (2 * n)) / denom
    half = z * math.sqrt(phat * (1 - phat) / n + z * z / (4 * n * n)) / denom
    return center - half, center + half


def tost(paired_diffs: list[float], margin: float) -> dict:
    """双侧 TOST：90% CI 是否完全落在 [-margin, +margin]。"""
    n = len(paired_diffs)
    if n == 0:
        return {"n": 0, "mean": 0.0, "ci90": [0, 0], "equivalent": False}
    m = sum(paired_diffs) / n
    var = sum((d - m) ** 2 for d in paired_diffs) / (n - 1) if n > 1 else 0.0
    se = math.sqrt(var / n)
    z90 = 1.645
    lo, hi = m - z90 * se, m + z90 * se
    return {"n": n, "mean": m, "ci90": [lo, hi],
            "equivalent": lo >= -margin and hi <= margin}


def analyze():
    out = {"config": {"seed": SEED, "n_reps": N_REPS, "temp": TEMP,
                      "diag_model": "qwen-max", "judge_disease": "qwen-plus"}}

    # ---- R1：前瞻剂量曲线 ----
    r1_rows = []
    for fp in sorted(glob.glob(f"{OUTDIR}/r1/r1_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if line:
                r1_rows.append(json.loads(line))
    r1_ok = [r for r in r1_rows if "results" in r]
    print(f"\n[R1] 前瞻阈值操纵：{len(r1_ok)} 例")
    if r1_ok:
        # 保留 k 条 → 平均准确率
        r1_curve: dict[str, list[float]] = defaultdict(list)
        for r in r1_ok:
            for k, v in r["results"].items():
                r1_curve[k].append(v["p"])
        r1_curve_mean = {k: sum(v) / len(v) for k, v in sorted(r1_curve.items(),
                        key=lambda kv: int(kv[0]))}
        out["R1_dose_curve_keep_k"] = r1_curve_mean
        # 按 category 分
        r1_by_cat: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
        for r in r1_ok:
            for k, v in r["results"].items():
                r1_by_cat[r["category"]][k].append(v["p"])
        out["R1_by_category"] = {
            cat: {k: sum(v) / len(v) for k, v in sorted(curve.items(), key=lambda kv: int(kv[0]))}
            for cat, curve in r1_by_cat.items()}
        print(f"  保留 k 条 → 平均准确率：{r1_curve_mean}")

    # ---- R2：G2 裁定 + TOST ----
    r2_rows = []
    for fp in sorted(glob.glob(f"{OUTDIR}/r2/r2_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if line:
                r2_rows.append(json.loads(line))
    r2_ok = [r for r in r2_rows if "full" in r]
    print(f"\n[R2] G2 器质型裁定：非敏感史型已跑 {len(r2_ok)} 例")
    r2_cats = Counter(classify_d46(r) for r in r2_ok)
    out["R2_non_sens_verdict"] = dict(r2_cats)
    # 非敏感史型里「删敏感史掉分」的（A 类，实为行为定义型混入）
    r2_leak = [r["case_id"] for r in r2_ok if classify_d46(r) == "A"]
    out["R2_non_sens_leak_A"] = r2_leak
    print(f"  非敏感史型裁定分布：{dict(r2_cats)}；混入 A 类（删敏感史掉分）：{r2_leak}")

    # TOST（D-49 G2 open vs leading 配对差）
    d49_g2_open = {}
    d49_g2_lead = {}
    for fp in sorted(glob.glob(f"{D49_DIR}/g2/open/dialogues_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if line:
                r = json.loads(line); d49_g2_open[r["case_id"]] = r
    for fp in sorted(glob.glob(f"{D49_DIR}/g2/leading/dialogues_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if line:
                r = json.loads(line); d49_g2_lead[r["case_id"]] = r
    paired = []
    for cid, ro in d49_g2_open.items():
        rl = d49_g2_lead.get(cid)
        if rl is not None and "p_correct" in ro and "p_correct" in rl:
            paired.append(ro["p_correct"] - rl["p_correct"])
    out["R2_TOST"] = {f"margin_{m}": tost(paired, m) for m in TOST_MARGINS}
    out["R2_G2_n_paired"] = len(paired)
    print(f"  G2 open vs leading 配对 n={len(paired)}，mean={sum(paired)/len(paired):+.4f}")
    for m in TOST_MARGINS:
        t = tost(paired, m)
        print(f"  TOST ±{m*100:.0f}pp: CI90=[{t['ci90'][0]:+.4f},{t['ci90'][1]:+.4f}] "
              f"等价={t['equivalent']}")

    # ---- R3：blind vs 非blind ----
    r3 = {"open": {}, "leading": {}}
    for arm in ["open", "leading"]:
        for fp in sorted(glob.glob(f"{OUTDIR}/r3/{arm}/r3_s*.jsonl")):
            for line in open(fp, encoding="utf-8"):
                line = line.strip()
                if line:
                    r = json.loads(line)
                    if "p_correct" in r:
                        r3[arm][r["case_id"]] = r
    r3_stats = {}
    for arm in ["open", "leading"]:
        rows = list(r3[arm].values())
        n = len(rows)
        acc = sum(r["p_correct"] for r in rows) / n if n else 0.0
        r3_stats[arm] = {"n": n, "acc": acc}
    out["R3_nonblind"] = r3_stats
    if r3_stats["open"]["n"] and r3_stats["leading"]["n"]:
        nb_delta = r3_stats["open"]["acc"] - r3_stats["leading"]["acc"]
        out["R3_nonblind_delta"] = nb_delta
        # blind（D-49 G1）
        g1_open = {r["case_id"]: r for fp in glob.glob(f"{D49_DIR}/g1/open/dialogues_s*.jsonl")
                   for line in open(fp, encoding="utf-8") if line.strip()
                   for r in [json.loads(line)]}
        g1_lead = {r["case_id"]: r for fp in glob.glob(f"{D49_DIR}/g1/leading/dialogues_s*.jsonl")
                   for line in open(fp, encoding="utf-8") if line.strip()
                   for r in [json.loads(line)]}
        b_o = sum(r["p_correct"] for r in g1_open.values()) / len(g1_open)
        b_l = sum(r["p_correct"] for r in g1_lead.values()) / len(g1_lead)
        out["R3_blind_anchor"] = {"open": b_o, "leading": b_l, "delta": b_o - b_l}
        print(f"\n[R3] 非blind open vs leading: {r3_stats['open']['acc']:.4f} vs "
              f"{r3_stats['leading']['acc']:.4f} = {nb_delta:+.4f}")
        print(f"     blind 锚点（D-49）: {b_o:.4f} vs {b_l:.4f} = {b_o-b_l:+.4f}")

    # ---- R4：混合池 ----
    r4 = {"open": {}, "leading": {}}
    for arm in ["open", "leading"]:
        for fp in sorted(glob.glob(f"{OUTDIR}/r4/{arm}/r4_s*.jsonl")):
            for line in open(fp, encoding="utf-8"):
                line = line.strip()
                if line:
                    r = json.loads(line)
                    if "p_correct" in r:
                        r4[arm][r["case_id"]] = r
    r4_stats = {}
    for arm in ["open", "leading"]:
        rows = list(r4[arm].values())
        n = len(rows)
        acc = sum(r["p_correct"] for r in rows) / n if n else 0.0
        r4_stats[arm] = {"n": n, "acc": acc}
    out["R4_mixed50"] = r4_stats
    if r4_stats["open"]["n"] and r4_stats["leading"]["n"]:
        r4_delta = r4_stats["open"]["acc"] - r4_stats["leading"]["acc"]
        out["R4_mixed50_delta"] = r4_delta
        print(f"\n[R4] 50% 混合池 open vs leading: {r4_stats['open']['acc']:.4f} vs "
              f"{r4_stats['leading']['acc']:.4f} = {r4_delta:+.4f}")
        # 四点串曲线（0% / ~13% / 50% / 100%）
        curve = [
            {"pct": 0.0, "delta": -0.0062, "label": "G2 器质型 0%"},
            {"pct": 0.13, "delta": 0.011, "label": "188 旧混合池 ~13%"},
            {"pct": 0.50, "delta": r4_delta, "label": "50% 混合池"},
            {"pct": 1.0, "delta": 0.1256, "label": "G1 深度池 100%"},
        ]
        out["R4_dose_curve_4points"] = curve
        print("  四点剂量曲线（行为定义型占比 → 效应）:")
        for pt in curve:
            print(f"    {pt['pct']*100:>5.0f}%  Δ={pt['delta']:+.4f}  ({pt['label']})")

    out_path = Path(OUTDIR) / "d53_evidence_chain.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n汇总 JSON -> {out_path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--r1", action="store_true")
    ap.add_argument("--r2", action="store_true")
    ap.add_argument("--r3", action="store_true")
    ap.add_argument("--r4", action="store_true")
    ap.add_argument("--analyze", action="store_true")
    ap.add_argument("--arm", default=None, choices=["open", "leading"])
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--smoke", type=int, default=0)
    args = ap.parse_args()

    if args.analyze:
        analyze()
    elif args.r1:
        run_r1(args.shard, args.n_shards, args.smoke)
    elif args.r2:
        run_r2(args.shard, args.n_shards, args.smoke)
    elif args.r3:
        assert args.arm, "--r3 需 --arm"
        run_r3(args.arm, args.shard, args.n_shards, args.smoke)
    elif args.r4:
        assert args.arm, "--r4 需 --arm"
        run_r4(args.arm, args.shard, args.n_shards, args.smoke)
    else:
        print("需 --r1/--r2/--r3/--r4/--analyze")
