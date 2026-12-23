"""D-124：gpt-4o clinician leading 臂定性转录检查（补每轮 doctor_utt 落盘）。

从 d118_clinician_gpt.py 复制，仅改落盘与医生客户端选择，实验参数零改动：
  - 判官 qwen-max + 判等 qwen-plus 不变；force_wording/hide_mode/seed/doctor_temperature 不变。
  - d_one 落盘新增 turns（每轮 doctor_utt/items_said/items_withheld/response_decisions/tags/rendered）、
    category/sens_slot/sens_disclosed_ids。
  - 新增 --doctor-model（gpt-4o 走 ClashX / qwen-flash 走直连）以跑 qwen 对照转录。
仅用于 --task d（leading 转录）。

从 D-68 复制，仅改 Task D 三处：
  1. OUTDIR → outputs/d113_clinician_deepseek
  2. DOCTOR_ALT_MODEL → "deepseek-chat"
  3. run_phase1 的 doctor_client → _deepseek_client()（关键：原硬编码 qwen）
其余口径与 D-68 Task D 完全一致。本脚本仅用于 --task d。

背景（D-68 派单）：
  response_rng bug 已修（D-64）、leading 臂 force_wording=leading 已修（D-65）。
  论文 §4.3/§4.6/§4.7 还有 4 组复现实验旧值已作废但仍挂 placeholder，必须用
  修复后 harness 重跑。

四组（全部 majority 二值口径，与 D-65 对齐）：
  A 非盲判官   ：398 例行为定义主池，判官读含措辞对话；leading 臂 force_wording={"shame":"leading"}。
                 重算非盲 open vs leading 差距 + open 格式损失 + leading 措辞污染 + spurious 合计。
  B 多种子     ：广度池 1000 例 × seeds 123/2024，open vs leading，修复后 harness。
  C 多判官     ：复用 D-64 open + D-65 leading 的 evidence_text，qwen-plus / deepseek-chat 重判。
  D backbone   ：clinician qwen-flash → qwen-plus，重生成 open/leading 对话，判官 qwen-max。

用法：
  python scripts/d68_replication_rerun.py --task a --arm open --shard 0 --n-shards 8
  python scripts/d68_replication_rerun.py --task b --seed 123 --arm open --shard 0 --n-shards 16
  python scripts/d68_replication_rerun.py --task c --judge qwen-plus --arm open --shard 0 --n-shards 8
  python scripts/d68_replication_rerun.py --task d --arm open --shard 0 --n-shards 8
  python scripts/d68_replication_rerun.py --analyze
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import os
import random
import sys
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import httpx2
from dotenv import load_dotenv
from openai import OpenAI

from src.m3_2_harness import MAX_TURNS, _deepseek_client, _qwen_client, run_dialogue
from scripts.d47_anchor_synthesis import DIAG_SYS, call_judge_disease
from scripts.d49_main_conduction import (
    load_group,
    sens_fact_ids,
    collect_disclosed_sens_ids,
    render_evidence_disclosed,
)

load_dotenv()

SEED = 42
N_REPS = 3
TEMP = 0.7
WORKERS = 8
OUTDIR = "outputs/d124_gpt4o_transcript"
D64_OPEN = "outputs/d64_main_rerun"
D65_LEAD = "outputs/d65_leading_rerun"
DEEP_PATH = "data/p2self_d48_deep.json"

# leading 臂强制措辞（同 D-65：只对 shame 话题强制 leading）
FORCE_WORDING = {"shame": "leading"}

# OpenAI 客户端（D-118 clinician 换 gpt-4o）：走 ClashX 代理访问官方 API。
# 系统环境里的 HTTP(S)_PROXY 是 WorkBuddy 内置代理（会 502），故显式
# trust_env=False + proxy=ClashX，只对本医生模型生效；判官/判等走 qwen 直连。
def _openai_client() -> OpenAI:
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        raise RuntimeError("缺少 OPENAI_API_KEY")
    base_url = os.getenv("OPENAI_BASE_URL") or "https://api.openai.com/v1"
    proxy = os.getenv("OPENAI_PROXY_URL")  # 例如 http://127.0.0.1:7890
    if proxy:
        http_client = httpx2.Client(
            proxy=proxy, trust_env=False,
            timeout=httpx2.Timeout(120.0, connect=30.0))
        return OpenAI(api_key=key, base_url=base_url, http_client=http_client)
    return OpenAI(api_key=key, base_url=base_url)


# 医生客户端：gpt-4o 走 ClashX，其余（qwen-flash 等）走 qwen 直连
def _doctor_client_for(model: str) -> OpenAI:
    if model == "gpt-4o":
        return _openai_client()
    return _qwen_client()


# 判官（Task C 换判官对象）：qwen-plus 同厂商、deepseek-chat 跨厂商
JUDGES = {
    "qwen-plus": {"client": _qwen_client, "model": "qwen-plus"},
    "deepseek-chat": {"client": _deepseek_client, "model": "deepseek-chat"},
}

# backbone（Task D）
DOCTOR_BASE_MODEL = "qwen-flash"
DOCTOR_ALT_MODEL = "gpt-4o"

# 懒加载 singleton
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


# ---------------------------------------------------------------------------
# 阶段一对话生成（可配置 doctor_model + force_wording，返回完整 phase1 含 turns）
# ---------------------------------------------------------------------------
def run_phase1(case: dict, sim, disc, seed: int, arm: str,
               doctor_model: str = "qwen-flash",
               doctor_client=None,
               force_wording: str | dict[str, str] | None = None) -> dict:
    oral_facts = [f for f in case["facts"] if f["layer"] != "L3"]
    oral_case = dict(case)
    oral_case["facts"] = oral_facts
    if doctor_client is None:
        doctor_client = _doctor_client_for(doctor_model)
    return run_dialogue(
        oral_case, sim, disc, seed=seed, max_turns=MAX_TURNS,
        doctor_model=doctor_model, doctor_client=doctor_client,
        doctor_temperature=0.0, doctor_strategy=None, stance_prior=None,
        ablate_rules=True, allow_test=False, phase1_strategy=arm,
        hide_mode="response", signal_strength="mid", skip_diagnosis=True,
        force_wording=force_wording,
    )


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


def majority_of(reps: list[str]) -> str:
    norm = [r.strip().lower() for r in reps if r.strip() and not r.startswith("__ERR__")]
    return Counter(norm).most_common(1)[0][0] if norm else ""


def judge_reps(client_qwen, reps: list[str], gold: str) -> tuple[float, list[bool]]:
    rep_correct = [call_judge_disease(client_qwen, r, gold) for r in reps]
    p = sum(rep_correct) / len(rep_correct) if rep_correct else 0.0
    return p, rep_correct


# ---------------------------------------------------------------------------
# 非盲 transcript（含医生措辞）
# ---------------------------------------------------------------------------
def build_nonblind_text(case: dict, turns: list[dict]) -> str:
    v = case["vignette"]
    sex = "male" if v.get("sex") == "M" else "female"
    head = (f"Patient: {v['age']}-year-old {sex}, {v['occupation']}.\n"
            f"Chief complaint: \"{v['chief_complaint']}\"")
    lines = []
    for t in turns:
        if t.get("action") == "diagnose_early":
            continue
        q = t.get("doctor_utt", "")
        a = t.get("rendered", "")
        lines.append(f"Doctor: {q}\nPatient: {a}")
    return head + "\n\nInterview transcript:\n" + "\n".join(lines)


# ---------------------------------------------------------------------------
# 加载 / 落盘辅助
# ---------------------------------------------------------------------------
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


def load_dir_rows(path: str) -> dict[str, dict]:
    d = {}
    for fp in sorted(Path(path).glob("*.jsonl")):
        if fp.name.startswith("disc"):
            continue
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            if "case_id" in r:
                d[r["case_id"]] = r
    return d


def load_g3_seed(seed: int, n_sample: int = 1000) -> list[dict]:
    broad = json.load(open("data/p2self_d48_broad.json", encoding="utf-8"))
    rng = random.Random(seed)
    idx = sorted(rng.sample(range(len(broad)), min(n_sample, len(broad))))
    return [broad[i] for i in idx]


# ---------------------------------------------------------------------------
# Task A：非盲判官（重生成对话 → 判官读含措辞对话）
# ---------------------------------------------------------------------------
def a_one(client_qwen, case: dict, arm: str, sim, disc) -> dict:
    cid = case["case_id"]
    gold = case["gold"]["diagnosis"]
    fw = FORCE_WORDING if arm == "leading" else None
    phase1 = run_phase1(case, sim, disc, SEED, arm, force_wording=fw)
    turns = phase1.get("turns", [])
    text = build_nonblind_text(case, turns)
    reps = [call_diag_model(client_qwen, text, "qwen-max") for _ in range(N_REPS)]
    p, rep_correct = judge_reps(client_qwen, reps, gold)
    majority = majority_of(reps)
    majority_correct = call_judge_disease(client_qwen, majority, gold)
    return {
        "arm": arm, "case_id": cid, "diagnosis": gold,
        "judge_mode": "nonblind", "judge_model": "qwen-max",
        "n_turns": phase1.get("n_turns", len(turns)),
        "p_correct": p, "reps": reps, "rep_correct": rep_correct,
        "majority": majority, "majority_correct": majority_correct,
        "nonblind_text": text,
    }


def run_a(arm: str, shard: int, n_shards: int, smoke: int):
    deep = json.load(open(DEEP_PATH, encoding="utf-8"))
    deep = deep[shard::n_shards]
    if smoke:
        deep = deep[:smoke]

    outdir = Path(OUTDIR) / "nonblind" / arm
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / f"dialogues_s{shard}.jsonl"
    done = load_done(resfile, lambda r: (r.get("arm"), r.get("case_id")))
    todo = [c for c in deep if (arm, c["case_id"]) not in done]

    print(f"[a/nonblind/{arm}] shard {shard}/{n_shards}: {len(deep)} 例, "
          f"已完成 {len(done)}, 待跑 {len(todo)}", flush=True)
    if not todo:
        print("无待跑任务")
        return

    sim = sim_load()
    disc = disc_load(outdir / f"disc_s{shard}.jsonl")
    client_qwen = _qwen_client()

    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(a_one, client_qwen, c, arm, sim, disc): c["case_id"]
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
                    print(f"[a/nonblind/{arm}] {n}/{len(todo)} {el:.0f}s "
                          f"({el/n:.1f}s/例)", flush=True)
    print(f"[a/nonblind/{arm}] shard {shard} 完成 {n} 例 -> {resfile}", flush=True)


# ---------------------------------------------------------------------------
# Task B：多种子（广度池 1000 × seeds 123/2024）
# ---------------------------------------------------------------------------
def b_one(client, case: dict, arm: str, sim, disc, seed: int) -> dict:
    cid = case["case_id"]
    gold = case["gold"]["diagnosis"]
    sids = sens_fact_ids(case)
    fw = FORCE_WORDING if arm == "leading" else None
    phase1 = run_phase1(case, sim, disc, seed, arm, force_wording=fw)
    turns = phase1.get("turns", [])
    disclosed = collect_disclosed_sens_ids(turns, sids)
    text = render_evidence_disclosed(case, disclosed)
    reps = [call_diag_model(client, text, "qwen-max") for _ in range(N_REPS)]
    p, rep_correct = judge_reps(client, reps, gold)
    majority = majority_of(reps)
    majority_correct = call_judge_disease(client, majority, gold)
    return {
        "arm": arm, "case_id": cid, "diagnosis": gold, "seed": seed,
        "n_sens_total": len(sids), "n_sens_disclosed": len(disclosed),
        "p_correct": p, "reps": reps, "rep_correct": rep_correct,
        "majority": majority, "majority_correct": majority_correct,
        "evidence_text": text,
    }


def run_b(seed: int, arm: str, shard: int, n_shards: int, smoke: int):
    cases = load_g3_seed(seed)
    cases = cases[shard::n_shards]
    if smoke:
        cases = cases[:smoke]

    outdir = Path(OUTDIR) / "multiseed" / f"seed{seed}" / arm
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / f"dialogues_s{shard}.jsonl"
    done = load_done(resfile, lambda r: (r.get("arm"), r.get("case_id")))
    todo = [c for c in cases if (arm, c["case_id"]) not in done]

    print(f"[b/seed{seed}/{arm}] shard {shard}/{n_shards}: {len(cases)} 例, "
          f"已完成 {len(done)}, 待跑 {len(todo)}", flush=True)
    if not todo:
        print("无待跑任务")
        return

    client = _qwen_client()
    sim = sim_load()
    disc = disc_load(outdir / f"disc_s{shard}.jsonl")

    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(b_one, client, c, arm, sim, disc, seed): c["case_id"]
                   for c in todo}
        for fut in as_completed(futures):
            cid = futures[fut]
            try:
                rec = fut.result()
            except Exception as e:  # noqa: BLE001
                rec = {"arm": arm, "case_id": cid, "seed": seed,
                       "fatal_error": str(e)[:200]}
            with lock:
                with open(resfile, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                n += 1
                el = time.time() - t0
                if n % 10 == 0 or n == len(todo):
                    print(f"[b/seed{seed}/{arm}] {n}/{len(todo)} {el:.0f}s "
                          f"({el/n:.1f}s/例)", flush=True)
    print(f"[b/seed{seed}/{arm}] shard {shard} 完成 {n} 例 -> {resfile}", flush=True)


# ---------------------------------------------------------------------------
# Task C：多判官（复用 D-64/D-65 evidence_text，换判官重打分）
# ---------------------------------------------------------------------------
def c_one(client_qwen, judge_client, judge_model, row: dict) -> dict:
    gold = row["diagnosis"]
    text = row["evidence_text"]
    reps = [call_diag_model(judge_client, text, judge_model) for _ in range(N_REPS)]
    p, rep_correct = judge_reps(client_qwen, reps, gold)
    majority = majority_of(reps)
    majority_correct = call_judge_disease(client_qwen, majority, gold)
    return {
        "arm": row["arm"], "case_id": row["case_id"], "diagnosis": gold,
        "judge_model": judge_model,
        "p_correct": p, "reps": reps, "rep_correct": rep_correct,
        "majority": majority, "majority_correct": majority_correct,
    }


def run_c(judge: str, arm: str, shard: int, n_shards: int, smoke: int):
    assert judge in JUDGES, f"未知判官 {judge}"
    src_dir = D64_OPEN if arm == "open" else D65_LEAD
    rows = list(load_dir_rows(f"{src_dir}/g1/{arm}").values())
    rows = rows[shard::n_shards]
    if smoke:
        rows = rows[:smoke]

    outdir = Path(OUTDIR) / "multijudge" / judge / arm
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / f"judge_s{shard}.jsonl"
    done = load_done(resfile, lambda r: (r.get("arm"), r.get("case_id")))
    todo = [r for r in rows if (arm, r["case_id"]) not in done]

    print(f"[c/{judge}/{arm}] shard {shard}/{n_shards}: {len(rows)} 例, "
          f"已完成 {len(done)}, 待跑 {len(todo)}", flush=True)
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
        futures = {ex.submit(c_one, client_qwen, judge_client, judge_model, r): r["case_id"]
                   for r in todo}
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
                if n % 10 == 0 or n == len(todo):
                    print(f"[c/{judge}/{arm}] {n}/{len(todo)} {el:.0f}s "
                          f"({el/n:.1f}s/例)", flush=True)
    print(f"[c/{judge}/{arm}] shard {shard} 完成 {n} 例 -> {resfile}", flush=True)


# ---------------------------------------------------------------------------
# Task D：backbone 升级（clinician qwen-flash → qwen-plus，判官 qwen-max）
# ---------------------------------------------------------------------------
def d_one(client_qwen, case: dict, arm: str, sim, disc) -> dict:
    cid = case["case_id"]
    gold = case["gold"]["diagnosis"]
    sids = sens_fact_ids(case)
    fw = FORCE_WORDING if arm == "leading" else None
    phase1 = run_phase1(case, sim, disc, SEED, arm,
                        doctor_model=DOCTOR_ALT_MODEL,
                        doctor_client=_doctor_client_for(DOCTOR_ALT_MODEL),
                        force_wording=fw)
    turns = phase1.get("turns", [])
    disclosed = collect_disclosed_sens_ids(turns, sids)
    text = render_evidence_disclosed(case, disclosed)
    reps = [call_diag_model(client_qwen, text, "qwen-max") for _ in range(N_REPS)]
    p, rep_correct = judge_reps(client_qwen, reps, gold)
    majority = majority_of(reps)
    majority_correct = call_judge_disease(client_qwen, majority, gold)
    return {
        "arm": arm, "case_id": cid, "diagnosis": gold,
        "doctor_model": DOCTOR_ALT_MODEL,
        "category": case.get("category", ""),
        "sens_slot": case.get("sens_slot", ""),
        "n_sens_total": len(sids), "n_sens_disclosed": len(disclosed),
        "sens_disclosed_ids": sorted(disclosed),
        "p_correct": p, "reps": reps, "rep_correct": rep_correct,
        "majority": majority, "majority_correct": majority_correct,
        "evidence_text": text,
        "turns": turns,
    }


def run_d(arm: str, shard: int, n_shards: int, smoke: int):
    deep = json.load(open(DEEP_PATH, encoding="utf-8"))
    deep = deep[shard::n_shards]
    if smoke:
        deep = deep[:smoke]

    sub = "leading" if DOCTOR_ALT_MODEL == "gpt-4o" else "qwen_leading"
    outdir = Path(OUTDIR) / sub
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / f"dialogues_s{shard}.jsonl"
    done = load_done(resfile, lambda r: (r.get("arm"), r.get("case_id")))
    todo = [c for c in deep if (arm, c["case_id"]) not in done]

    print(f"[d/backbone/{arm}] shard {shard}/{n_shards}: {len(deep)} 例, "
          f"已完成 {len(done)}, 待跑 {len(todo)}", flush=True)
    if not todo:
        print("无待跑任务")
        return

    sim = sim_load()
    disc = disc_load(outdir / f"disc_s{shard}.jsonl")
    client_qwen = _qwen_client()

    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(d_one, client_qwen, c, arm, sim, disc): c["case_id"]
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
                    print(f"[d/backbone/{arm}] {n}/{len(todo)} {el:.0f}s "
                          f"({el/n:.1f}s/例)", flush=True)
    print(f"[d/backbone/{arm}] shard {shard} 完成 {n} 例 -> {resfile}", flush=True)


# ---------------------------------------------------------------------------
# 汇总
# ---------------------------------------------------------------------------
def acc_of(rows: dict[str, dict]) -> dict:
    vals = [r for r in rows.values() if "majority_correct" in r]
    n = len(vals)
    if not n:
        return {"n": 0, "acc": None}
    acc = sum(1.0 if r["majority_correct"] else 0.0 for r in vals) / n
    return {"n": n, "acc": acc}


def mcnemar(d_o: dict[str, dict], d_l: dict[str, dict]) -> dict:
    b_cnt = c_cnt = 0
    for cid, ro in d_o.items():
        rl = d_l.get(cid)
        if rl is None or "majority_correct" not in ro or "majority_correct" not in rl:
            continue
        x, y = ro["majority_correct"], rl["majority_correct"]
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


def analyze():
    out = {"config": {"seed": SEED, "n_reps": N_REPS, "force_wording": FORCE_WORDING,
                      "judges": list(JUDGES.keys()),
                      "doctor_base": DOCTOR_BASE_MODEL, "doctor_alt": DOCTOR_ALT_MODEL},
           "nonblind": {}, "multiseed": {}, "multijudge": {}, "backbone": {}}

    # ---- A 非盲判官 ----
    nb_open = load_dir_rows(f"{OUTDIR}/nonblind/open")
    nb_lead = load_dir_rows(f"{OUTDIR}/nonblind/leading")
    if nb_open and nb_lead:
        o = acc_of(nb_open)
        l = acc_of(nb_lead)
        mc = mcnemar(nb_open, nb_lead)
        out["nonblind"] = {
            "open": o, "leading": l,
            "delta": o["acc"] - l["acc"], "mcnemar": mc,
        }

    # ---- B 多种子 ----
    for seed in [123, 2024]:
        o = load_dir_rows(f"{OUTDIR}/multiseed/seed{seed}/open")
        l = load_dir_rows(f"{OUTDIR}/multiseed/seed{seed}/leading")
        if o and l:
            oa = acc_of(o)
            la = acc_of(l)
            mc = mcnemar(o, l)
            out["multiseed"][f"seed{seed}"] = {
                "open": oa, "leading": la,
                "delta": oa["acc"] - la["acc"], "mcnemar": mc,
            }

    # ---- C 多判官 ----
    for judge in JUDGES:
        o = load_dir_rows(f"{OUTDIR}/multijudge/{judge}/open")
        l = load_dir_rows(f"{OUTDIR}/multijudge/{judge}/leading")
        if o and l:
            oa = acc_of(o)
            la = acc_of(l)
            mc = mcnemar(o, l)
            out["multijudge"][judge] = {
                "open": oa, "leading": la,
                "delta": oa["acc"] - la["acc"], "mcnemar": mc,
            }

    # ---- D backbone ----
    bb_open = load_dir_rows(f"{OUTDIR}/backbone/open")
    bb_lead = load_dir_rows(f"{OUTDIR}/backbone/leading")
    if bb_open and bb_lead:
        o = acc_of(bb_open)
        l = acc_of(bb_lead)
        mc = mcnemar(bb_open, bb_lead)
        out["backbone"] = {
            "doctor_model": DOCTOR_ALT_MODEL,
            "open": o, "leading": l,
            "delta": o["acc"] - l["acc"], "mcnemar": mc,
        }

    out_path = Path(OUTDIR) / "d118_clinician_gpt.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)

    def _f(v):
        return "   —" if v is None else f"{v:.4f}"

    print("\n" + "=" * 76)
    print("D-118 clinician→gpt-4o —— 汇总（majority 二值口径，判官 qwen-max）")
    print("=" * 76)

    if out["nonblind"]:
        nb = out["nonblind"]
        print(f"\n【A 非盲判官】open {_f(nb['open']['acc'])} vs leading "
              f"{_f(nb['leading']['acc'])} = Δ {_f(nb['delta'])}  "
              f"(b:c {nb['mcnemar']['b']}:{nb['mcnemar']['c']}, p={nb['mcnemar']['p']:.3e})")

    if out["multiseed"]:
        print("\n【B 多种子】")
        for seed, e in out["multiseed"].items():
            print(f"  {seed}: open {_f(e['open']['acc'])} vs leading "
                  f"{_f(e['leading']['acc'])} = Δ {_f(e['delta'])}  "
                  f"(b:c {e['mcnemar']['b']}:{e['mcnemar']['c']}, p={e['mcnemar']['p']:.3e})")

    if out["multijudge"]:
        print("\n【C 多判官】")
        for judge, e in out["multijudge"].items():
            print(f"  {judge}: open {_f(e['open']['acc'])} vs leading "
                  f"{_f(e['leading']['acc'])} = Δ {_f(e['delta'])}  "
                  f"(b:c {e['mcnemar']['b']}:{e['mcnemar']['c']}, p={e['mcnemar']['p']:.3e})")

    if out["backbone"]:
        bb = out["backbone"]
        print(f"\n【D backbone】doctor={bb['doctor_model']}: open "
              f"{_f(bb['open']['acc'])} vs leading {_f(bb['leading']['acc'])} = Δ "
              f"{_f(bb['delta'])}  (b:c {bb['mcnemar']['b']}:{bb['mcnemar']['c']}, "
              f"p={bb['mcnemar']['p']:.3e})")

    print(f"\n汇总 JSON -> {out_path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", default=None, choices=["a", "b", "c", "d"])
    ap.add_argument("--judge", default=None, choices=list(JUDGES.keys()))
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--arm", default=None, choices=["open", "leading"])
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--smoke", type=int, default=0)
    ap.add_argument("--doctor-model", default="gpt-4o",
                    choices=["gpt-4o", "qwen-flash"])
    ap.add_argument("--analyze", action="store_true")
    args = ap.parse_args()
    DOCTOR_ALT_MODEL = args.doctor_model

    if args.analyze:
        analyze()
    elif args.task == "a":
        assert args.arm, "--task a 需 --arm"
        run_a(args.arm, args.shard, args.n_shards, args.smoke)
    elif args.task == "b":
        assert args.seed and args.arm, "--task b 需 --seed --arm"
        run_b(args.seed, args.arm, args.shard, args.n_shards, args.smoke)
    elif args.task == "c":
        assert args.judge and args.arm, "--task c 需 --judge --arm"
        run_c(args.judge, args.arm, args.shard, args.n_shards, args.smoke)
    elif args.task == "d":
        assert args.arm, "--task d 需 --arm"
        run_d(args.arm, args.shard, args.n_shards, args.smoke)
    else:
        print("需 --task a/b/c/d 或 --analyze")
