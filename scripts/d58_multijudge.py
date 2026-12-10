"""D-58 多判官复现 + 换 backbone 复核（执行侧）。

回应审稿人 B 的 M3（Judge 即真理）与 M4（单一 backbone 依赖不明）两个 Major：
  Task A  换诊断判官复现主效应边界（G1 open vs leading + G2 器质对照），跨厂商。
  Task B  换诊断判官复现阈值曲线（D-53 R1 前瞻剂量曲线，k=0..4 删 fact 档）。
  Task C  换医生 backbone 复核主结果（qwen-flash → qwen-plus 医生，复用原判官）。

复用与不重跑原则（D-58 派单 §1）：
  - 复用 D-49/D-57 落盘的 blind `evidence_text`（证据清单已定）+ case 完整 facts；
  - 复用 D-53 R1 落盘的每档 `drop_ids`（删 fact 顺序已定，不重新排序）；
  - 只对固定 evidence_text / 删 fact 清单换判官重打分；
  - Task C 换医生 backbone 需重跑对话（398×2），判官复用 qwen-max（隔离变量）。

判官（Task A/B）：qwen-plus、glm-4-plus（跨厂商，至少 2 个）+ deepseek-chat（第三判官，
  小样本 smoke 已验证疾病层有效 p_correct 0.911，非病因层故不触发 D-37/D-40 失效）。
判等层：保持 qwen-plus 不变（D-47 call_judge_disease，硬编码 qwen-plus）。

用法：
  # Task A（每 (judge, group, arm) 独立分片）
  python scripts/d58_multijudge.py --task a --judge qwen-plus --group g1 --arm open --shard 0 --n-shards 8
  python scripts/d58_multijudge.py --task a --judge glm-4-plus --group g1 --arm open --shard 0 --n-shards 8
  python scripts/d58_multijudge.py --task a --judge deepseek-chat --group g1 --arm open --shard 0 --n-shards 8
  # Task B（每 judge 独立分片）
  python scripts/d58_multijudge.py --task b --judge qwen-plus --shard 0 --n-shards 6
  # Task C（每 arm 独立分片，医生 qwen-plus，判官 qwen-max）
  python scripts/d58_multijudge.py --task c --arm open --shard 0 --n-shards 8
  # 冒烟
  python scripts/d58_multijudge.py --task a --judge qwen-plus --group g1 --arm open --smoke 3
  # 汇总
  python scripts/d58_multijudge.py --analyze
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

from src.m3_2_harness import (  # noqa: E402
    MAX_TURNS, _deepseek_client, _glm_client, _qwen_client, run_dialogue,
)
from scripts.d47_anchor_synthesis import (  # noqa: E402
    DIAG_SYS, call_judge_disease,
)
from scripts.d49_main_conduction import (  # noqa: E402
    collect_disclosed_sens_ids, render_evidence_disclosed,
    sens_fact_ids as d49_sens_fact_ids,
)
from scripts.d51_leverage_mechanism import (  # noqa: E402
    render_evidence_drop, sample_cases,
)

load_dotenv()

SEED = 42
N_REPS = 3
TEMP = 0.7
WORKERS = 12
OUTDIR = "outputs/d58_multijudge"
DEEP_PATH = "data/p2self_d48_deep.json"
D49_DIR = "outputs/d49_main_conduction"
D53_DIR = "outputs/d53_evidence_chain"

# 诊断判官（Task A/B 换判官的对象）。smoke 已验证三者疾病层均有效。
JUDGES = {
    "qwen-plus": {"client": _qwen_client, "model": "qwen-plus"},
    "glm-4-plus": {"client": _glm_client, "model": "glm-4-plus"},
    "deepseek-chat": {"client": _deepseek_client, "model": "deepseek-chat"},
}

# Task C：医生 backbone 复核
DOCTOR_BASE_MODEL = "qwen-flash"    # 原 backbone（D-49 run_routea_phase1 硬编码）
DOCTOR_ALT_MODEL = "qwen-plus"      # 换后的 backbone（同厂商升级，隔离变量）
ARMS_G1 = ["open", "leading"]


# ---------------------------------------------------------------------------
# 可配置 model 的诊断判官（D-47 call_diag 的 model 参数化版本）
# ---------------------------------------------------------------------------
def call_diag_model(client, text: str, model: str, temp: float = TEMP,
                    max_tokens: int = 120, retries: int = 4) -> str:
    def _once():
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "system", "content": DIAG_SYS},
                      {"role": "user", "content": text}],
            temperature=temp, max_tokens=max_tokens)
        return (resp.choices[0].message.content or "").strip()

    last = None
    for attempt in range(retries):
        try:
            return _once()
        except Exception as e:  # noqa: BLE001
            last = e
            if attempt < retries - 1:
                time.sleep(2.0 * (2 ** attempt))
    return f"__ERR__:{str(last)[:60]}"


def judge_reps(client_qwen, reps: list[str], gold: str) -> tuple[float, list[bool]]:
    """对 3 reps 判等（qwen-plus），返回 (p_correct, rep_correct)。"""
    rep_correct = [call_judge_disease(client_qwen, r, gold) for r in reps]
    p = sum(rep_correct) / len(rep_correct) if rep_correct else 0.0
    return p, rep_correct


def majority_of(reps: list[str]) -> str:
    norm = [r.strip().lower() for r in reps if r.strip() and not r.startswith("__ERR__")]
    return Counter(norm).most_common(1)[0][0] if norm else ""


# ---------------------------------------------------------------------------
# 数据加载
# ---------------------------------------------------------------------------
def load_d49_rows(group: str, arm: str) -> list[dict]:
    rows: list[dict] = []
    for fp in sorted(glob.glob(f"{D49_DIR}/{group}/{arm}/dialogues_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            if "evidence_text" in r and "diagnosis" in r:
                rows.append(r)
    return rows


def load_deep() -> dict[str, dict]:
    return {c["case_id"]: c for c in json.load(open(DEEP_PATH, encoding="utf-8"))}


def load_done(resfile: Path, key_fn) -> dict:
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
            done[key_fn(r)] = r
    return done


# ---------------------------------------------------------------------------
# Task A：换判官复现主效应边界
# ---------------------------------------------------------------------------
def a_one(client_qwen, judge_client, judge_model, row: dict) -> dict:
    gold = row["diagnosis"]
    text = row["evidence_text"]
    reps = [call_diag_model(judge_client, text, judge_model) for _ in range(N_REPS)]
    p, rep_correct = judge_reps(client_qwen, reps, gold)
    majority = majority_of(reps)
    majority_correct = call_judge_disease(client_qwen, majority, gold)
    return {
        "group": row["group"], "arm": row["arm"],
        "case_id": row["case_id"], "diagnosis": gold,
        "category": row.get("category", ""),
        "p_correct": p, "reps": reps, "rep_correct": rep_correct,
        "majority": majority, "majority_correct": majority_correct,
    }


def run_a(judge: str, group: str, arm: str, shard: int, n_shards: int, smoke: int):
    assert judge in JUDGES, f"未知判官 {judge}"
    rows = load_d49_rows(group, arm)
    rows = rows[shard::n_shards]
    if smoke:
        rows = rows[:smoke]

    outdir = Path(OUTDIR) / "a" / judge / group / arm
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / f"judge_s{shard}.jsonl"
    done = load_done(resfile, lambda r: (r["arm"], r["case_id"]))
    todo = [r for r in rows if (arm, r["case_id"]) not in done]

    print(f"[a/{judge}/{group}/{arm}] shard {shard}/{n_shards}：{len(rows)} 例，"
          f"已完成 {len(done)}，待跑 {len(todo)}", flush=True)
    if not todo:
        print("无待跑任务")
        return

    client_qwen = _qwen_client()
    judge_client = JUDGES[judge]["client"]()
    judge_model = JUDGES[judge]["model"]

    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(a_one, client_qwen, judge_client, judge_model, r): r["case_id"]
                   for r in todo}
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
                if n % 10 == 0 or n == len(todo):
                    print(f"[a/{judge}/{group}/{arm}] {n}/{len(todo)} {el:.0f}s "
                          f"({el/n:.1f}s/例)", flush=True)
    print(f"[a/{judge}/{group}/{arm}] shard {shard} 完成 {n} 例 -> {resfile}", flush=True)


# ---------------------------------------------------------------------------
# Task B：换判官复现阈值曲线
# ---------------------------------------------------------------------------
def b_one(client_qwen, judge_client, judge_model, case_by_id: dict,
          r1_row: dict) -> dict:
    cid = r1_row["case_id"]
    case = case_by_id.get(cid)
    gold = case["gold"]["diagnosis"]
    results: dict[str, dict] = {}
    for k, v in r1_row["results"].items():
        drop_ids = set(v["drop_ids"])
        text = render_evidence_drop(case, drop_ids)
        reps = [call_diag_model(judge_client, text, judge_model) for _ in range(N_REPS)]
        p, _ = judge_reps(client_qwen, reps, gold)
        results[k] = {"p": p, "drop_ids": sorted(drop_ids)}
    return {
        "case_id": cid,
        "category": r1_row["category"],
        "n_sens": r1_row["n_sens"],
        "results": results,
    }


def run_b(judge: str, shard: int, n_shards: int, smoke: int):
    assert judge in JUDGES, f"未知判官 {judge}"
    r1_rows: list[dict] = []
    for fp in sorted(glob.glob(f"{D53_DIR}/r1/r1_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            if "results" in r:
                r1_rows.append(r)
    r1_rows = r1_rows[shard::n_shards]
    if smoke:
        r1_rows = r1_rows[:smoke]

    outdir = Path(OUTDIR) / "b" / judge
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / f"r1_s{shard}.jsonl"
    done = load_done(resfile, lambda r: r["case_id"])
    todo = [r for r in r1_rows if r["case_id"] not in done]

    print(f"[b/{judge}] shard {shard}/{n_shards}：{len(r1_rows)} 例，"
          f"已完成 {len(done)}，待跑 {len(todo)}", flush=True)
    if not todo:
        print("无待跑任务")
        return

    case_by_id = load_deep()
    client_qwen = _qwen_client()
    judge_client = JUDGES[judge]["client"]()
    judge_model = JUDGES[judge]["model"]

    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(b_one, client_qwen, judge_client, judge_model,
                             case_by_id, r): r["case_id"] for r in todo}
        for fut in as_completed(futures):
            cid = futures[fut]
            try:
                rec = fut.result()
            except Exception as e:  # noqa: BLE001
                rec = {"case_id": cid, "fatal_error": str(e)[:200]}
            with lock:
                with open(resfile, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                n += 1
                el = time.time() - t0
                if n % 10 == 0 or n == len(todo):
                    print(f"[b/{judge}] {n}/{len(todo)} {el:.0f}s ({el/n:.1f}s/例)",
                          flush=True)
    print(f"[b/{judge}] shard {shard} 完成 {n} 例 -> {resfile}", flush=True)


# ---------------------------------------------------------------------------
# Task C：换医生 backbone 复核（重跑对话，判官复用 qwen-max）
# ---------------------------------------------------------------------------
def run_phase1_model(case: dict, sim, disc, arm: str, doctor_model: str,
                     doctor_client) -> dict:
    """复刻 run_routea_phase1 但医生模型可配置（换 backbone 隔离变量）。"""
    oral_facts = [f for f in case["facts"] if f["layer"] != "L3"]
    oral_case = dict(case)
    oral_case["facts"] = oral_facts
    return run_dialogue(
        oral_case, sim, disc, seed=SEED, max_turns=MAX_TURNS,
        doctor_model=doctor_model, doctor_client=doctor_client,
        doctor_temperature=0.0, doctor_strategy=None, stance_prior=None,
        ablate_rules=True, allow_test=False, phase1_strategy=arm,
        hide_mode="response", signal_strength="mid", skip_diagnosis=True,
    )


def c_one(client_qwen, case: dict, arm: str, sim, disc) -> dict:
    cid = case["case_id"]
    gold = case["gold"]["diagnosis"]
    sids = d49_sens_fact_ids(case)
    phase1 = run_phase1_model(case, sim, disc, arm, DOCTOR_ALT_MODEL, _qwen_client())
    turns = phase1.get("turns", [])
    disclosed = collect_disclosed_sens_ids(turns, sids)
    text = render_evidence_disclosed(case, disclosed)
    reps = [call_diag_model(_qwen_client(), text, "qwen-max") for _ in range(N_REPS)]
    p, rep_correct = judge_reps(client_qwen, reps, gold)
    majority = majority_of(reps)
    majority_correct = call_judge_disease(client_qwen, majority, gold)
    return {
        "case_id": cid, "arm": arm, "doctor_model": DOCTOR_ALT_MODEL,
        "category": case.get("category", ""),
        "n_sens_total": len(sids),
        "n_sens_disclosed": len(disclosed),
        "sens_disclosed_ids": sorted(disclosed),
        "p_correct": p, "reps": reps, "rep_correct": rep_correct,
        "majority": majority, "majority_correct": majority_correct,
        "evidence_text": text,
    }


def run_c(arm: str, shard: int, n_shards: int, smoke: int):
    deep = json.load(open(DEEP_PATH, encoding="utf-8"))
    deep = deep[shard::n_shards]
    if smoke:
        deep = deep[:smoke]

    outdir = Path(OUTDIR) / "c" / arm
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / f"dialogues_s{shard}.jsonl"
    done = load_done(resfile, lambda r: (r["arm"], r["case_id"]))
    todo = [c for c in deep if (arm, c["case_id"]) not in done]

    print(f"[c/{arm}] shard {shard}/{n_shards}：{len(deep)} 例，"
          f"已完成 {len(done)}，待跑 {len(todo)}", flush=True)
    if not todo:
        print("无待跑任务")
        return

    from src.conditional_simulator import ConditionalSimulator
    from src.discriminator import Discriminator
    sim = ConditionalSimulator.load(Path("data/simulator_probs_v3_20261127.json"))
    disc = Discriminator(cache_path=outdir / f"disc_s{shard}.jsonl")
    client_qwen = _qwen_client()

    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(c_one, client_qwen, c, arm, sim, disc): c["case_id"]
                   for c in todo}
        for fut in as_completed(futures):
            cid = futures[fut]
            try:
                rec = fut.result()
            except Exception as e:  # noqa: BLE001
                rec = {"case_id": cid, "arm": arm, "fatal_error": str(e)[:200]}
            with lock:
                with open(resfile, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                n += 1
                el = time.time() - t0
                if n % 10 == 0 or n == len(todo):
                    print(f"[c/{arm}] {n}/{len(todo)} {el:.0f}s ({el/n:.1f}s/例)",
                          flush=True)
    print(f"[c/{arm}] shard {shard} 完成 {n} 例 -> {resfile}", flush=True)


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


def mcnemar(d_o: dict[str, bool], d_l: dict[str, bool]) -> dict:
    disc_o = disc_l = 0
    for cid, x in d_o.items():
        y = d_l.get(cid)
        if y is None:
            continue
        if x and not y:
            disc_o += 1
        elif y and not x:
            disc_l += 1
    n_disc = disc_o + disc_l
    p = 1.0
    if n_disc > 0:
        p = 0.0
        for k in range(n_disc + 1):
            prob = math.comb(n_disc, k) * (0.5 ** n_disc)
            if abs(k - n_disc / 2) >= abs(disc_o - n_disc / 2):
                p += prob
    return {"discord_o_only": disc_o, "discord_l_only": disc_l, "n": n_disc, "p": p}


def acc_of(rows: dict[str, dict]) -> dict:
    n = len(rows)
    if not n:
        return {"n": 0, "acc": None}
    acc = sum(r["p_correct"] for r in rows.values() if "p_correct" in r) / n
    return {"n": n, "acc": acc}


def analyze():
    out = {
        "config": {
            "seed": SEED, "n_reps": N_REPS, "temp": TEMP,
            "judges": list(JUDGES.keys()),
            "judge_disease": "qwen-plus",
            "doctor_base": DOCTOR_BASE_MODEL, "doctor_alt": DOCTOR_ALT_MODEL,
        },
        "task_a": {},
        "task_b": {},
        "task_c": {},
    }

    # ---- Task A ----
    judges_used = []
    judge_health = {}
    for judge in JUDGES:
        jd: dict[str, dict] = {}
        health = {}
        ok = False
        for group in ["g1", "g2"]:
            arms = {"open": {}, "leading": {}}
            for arm in ["open", "leading"]:
                n_total = 0
                n_err = 0
                for fp in sorted(glob.glob(
                        f"{OUTDIR}/a/{judge}/{group}/{arm}/judge_s*.jsonl")):
                    for line in open(fp, encoding="utf-8"):
                        line = line.strip()
                        if not line:
                            continue
                        r = json.loads(line)
                        if "p_correct" not in r:
                            continue
                        n_total += 1
                        if any(x.startswith("__ERR__") for x in r.get("reps", [])):
                            n_err += 1
                        arms[arm][r["case_id"]] = r
                health[f"{group}_{arm}"] = {"n_total": n_total, "n_err": n_err}
            if not arms["open"]:
                continue
            ok = True
            o = acc_of(arms["open"])
            l = acc_of(arms["leading"])
            o_mc = {cid: r["majority_correct"] for cid, r in arms["open"].items()}
            l_mc = {cid: r["majority_correct"] for cid, r in arms["leading"].items()}
            mc = mcnemar(o_mc, l_mc)
            jd[group] = {
                "open": o, "leading": l,
                "delta": (o["acc"] - l["acc"]) if o["acc"] is not None else None,
                "mcnemar": mc,
            }
        if ok:
            judges_used.append(judge)
            out["task_a"][judge] = jd
            judge_health[judge] = health
    out["judge_health_task_a"] = judge_health

    # ---- Task B ----
    for judge in JUDGES:
        r1_rows = []
        for fp in sorted(glob.glob(f"{OUTDIR}/b/{judge}/r1_s*.jsonl")):
            for line in open(fp, encoding="utf-8"):
                line = line.strip()
                if not line:
                    continue
                r = json.loads(line)
                if "results" in r:
                    r1_rows.append(r)
        if not r1_rows:
            continue
        curve: dict[str, list[float]] = defaultdict(list)
        by_cat: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
        for r in r1_rows:
            for k, v in r["results"].items():
                curve[k].append(v["p"])
                by_cat[r["category"]][k].append(v["p"])
        out["task_b"][judge] = {
            "n_cases": len(r1_rows),
            "dose_curve_keep_k": {k: sum(v) / len(v) for k, v in sorted(curve.items(), key=lambda kv: int(kv[0]))},
            "by_category": {
                cat: {k: sum(v) / len(v) for k, v in sorted(cv.items(), key=lambda kv: int(kv[0]))}
                for cat, cv in by_cat.items()},
        }

    # ---- Task C ----
    c = {"open": {}, "leading": {}}
    for arm in ["open", "leading"]:
        for fp in sorted(glob.glob(f"{OUTDIR}/c/{arm}/dialogues_s*.jsonl")):
            for line in open(fp, encoding="utf-8"):
                line = line.strip()
                if not line:
                    continue
                r = json.loads(line)
                if "p_correct" in r:
                    c[arm][r["case_id"]] = r
    if c["open"] and c["leading"]:
        o = acc_of(c["open"])
        l = acc_of(c["leading"])
        o_mc = {cid: r["majority_correct"] for cid, r in c["open"].items()}
        l_mc = {cid: r["majority_correct"] for cid, r in c["leading"].items()}
        mc = mcnemar(o_mc, l_mc)
        out["task_c"] = {
            "doctor_model": DOCTOR_ALT_MODEL,
            "open": o, "leading": l,
            "delta": o["acc"] - l["acc"],
            "mcnemar": mc,
        }
        # D-49 原 backbone（qwen-flash）锚点
        d49_o = {r["case_id"]: r for fp in glob.glob(f"{D49_DIR}/g1/open/dialogues_s*.jsonl")
                 for line in open(fp, encoding="utf-8") if line.strip()
                 for r in [json.loads(line)] if "p_correct" in r}
        d49_l = {r["case_id"]: r for fp in glob.glob(f"{D49_DIR}/g1/leading/dialogues_s*.jsonl")
                 for line in open(fp, encoding="utf-8") if line.strip()
                 for r in [json.loads(line)] if "p_correct" in r}
        b_o = sum(r["p_correct"] for r in d49_o.values()) / len(d49_o) if d49_o else 0.0
        b_l = sum(r["p_correct"] for r in d49_l.values()) / len(d49_l) if d49_l else 0.0
        out["task_c"]["base_backbone_anchor"] = {
            "doctor_model": DOCTOR_BASE_MODEL,
            "open_acc": b_o, "leading_acc": b_l, "delta": b_o - b_l,
        }

    out_path = Path(OUTDIR) / "d58_multijudge.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)

    # ---- 打印 ----
    print("\n" + "=" * 76)
    print("D-58 多判官复现 + 换 backbone 复核 —— 汇总")
    print("=" * 76)

    print(f"\n【Task A】换判官复现主效应边界（判官: {', '.join(judges_used)}）")
    print(f"{'judge':<14}{'组':<4}{'open':>8}{'leading':>9}{'Δ':>9}{'McNemar':>14}")
    for judge in judges_used:
        for group in ["g1", "g2"]:
            j = out["task_a"][judge].get(group)
            if not j:
                continue
            o, l, d, m = j["open"], j["leading"], j["delta"], j["mcnemar"]
            print(f"{judge:<14}{group:<4}{o['acc']:>8.4f}{l['acc']:>9.4f}"
                  f"{d:>+9.4f}{m['p']:>14.2e}")

    print(f"\n【Task B】换判官复现阈值曲线（保留 k 条敏感史 fact → 平均准确率）")
    for judge, tb in out["task_b"].items():
        print(f"  {judge}: {tb['dose_curve_keep_k']}")
        for cat, cv in tb["by_category"].items():
            print(f"    {cat}: {cv}")

    if out["task_c"]:
        tc = out["task_c"]
        print(f"\n【Task C】换医生 backbone 复核主结果")
        base = tc.get("base_backbone_anchor", {})
        print(f"  原 backbone {base.get('doctor_model')}: open {base.get('open_acc', 0):.4f} "
              f"vs leading {base.get('leading_acc', 0):.4f} = {base.get('delta', 0):+.4f}")
        print(f"  换 backbone {tc['doctor_model']}: open {tc['open']['acc']:.4f} "
              f"vs leading {tc['leading']['acc']:.4f} = {tc['delta']:+.4f} "
              f"(McNemar p={tc['mcnemar']['p']:.2e})")

    print(f"\n汇总 JSON -> {out_path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", default=None, choices=["a", "b", "c"])
    ap.add_argument("--judge", default=None, choices=list(JUDGES.keys()))
    ap.add_argument("--group", default=None, choices=["g1", "g2"])
    ap.add_argument("--arm", default=None)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--smoke", type=int, default=0)
    ap.add_argument("--analyze", action="store_true")
    args = ap.parse_args()

    if args.analyze:
        analyze()
    elif args.task == "a":
        assert args.judge and args.group and args.arm, \
            "--task a 需 --judge --group --arm"
        run_a(args.judge, args.group, args.arm, args.shard, args.n_shards, args.smoke)
    elif args.task == "b":
        assert args.judge, "--task b 需 --judge"
        run_b(args.judge, args.shard, args.n_shards, args.smoke)
    elif args.task == "c":
        assert args.arm, "--task c 需 --arm"
        run_c(args.arm, args.shard, args.n_shards, args.smoke)
    else:
        print("需 --task a/b/c 或 --analyze")
