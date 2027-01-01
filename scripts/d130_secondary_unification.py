"""D-130 —— 修正后次要实验全量统一（执行侧主脚本）。

统一口径：N_REPS=3，诊断 temperature=0.7，seed=42；判等 qwen-plus temperature=0；
每例唯一 majority_correct。只重跑受影响 67 例（gambling 34 + bulimia 33），
其余 331 例复用同设置旧逐例结果，合并保持 N=398。

任务：
  --task outlets     --arm {closed,normalizing,multi_barreled,back_chunk}
  --task rep-judge   --model {qwen-plus,deepseek-chat,glm-4-plus,gpt-4o} --arm {open,leading}
  --task rep-clinician --model {...} --arm {...}
  --task rep-patient --model {...} --arm {...}
  --task nonblind    --arm {open,leading}
  --task matched     --judge {qwen-max,qwen-plus,deepseek-chat,glm-4-plus}
  --task m4          --config {closed_anchor_058,closed_mid_040,closed_low_022}
  --task t3          --config {open_down_1,open_down_2,open_down_3,leading_up_1,leading_up_2,leading_up_3}
  --task g3          --seed {42,123,2024} --arm {open,leading,closed}

每个 --task 支持 --shard/--n-shards 分片断点续跑；--analyze 生成合并汇总。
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

from src.m3_2_harness import MAX_TURNS, _qwen_client, _deepseek_client, _glm_client
from src import concealment_response as cr
from src import llm as _llm
from scripts.d36_routea_run import run_routea_phase1
from scripts.d47_anchor_synthesis import DIAG_SYS, call_judge_disease
from scripts.d49_main_conduction import (
    sens_fact_ids,
    collect_disclosed_sens_ids,
    render_evidence_disclosed,
)
from scripts.d68_replication_rerun import (
    run_phase1, call_diag_model, judge_reps, majority_of, build_nonblind_text,
)

load_dotenv()

SEED = 42
N_REPS = 3
TEMP = 0.7
WORKERS = 8
OUTDIR = "outputs/d130_secondary_unification"
RULEFIX_PATH = "data/p2self_d48_deep_rulefix.json"
BROAD_RULEFIX_PATH = "data/p2self_d48_broad_rulefix.json"
FORCE_WORDING = {"shame": "leading"}

TARGET_DX = {"Gambling disorder", "Bulimia nervosa"}

# 旧落盘复用映射（G1 398 例，修正前病例）
OLD_G1 = {
    "open": "outputs/d64_main_rerun/g1/open",
    "leading": "outputs/d65_leading_rerun/g1/leading",
    "closed": "outputs/d121_closed_full/g1/closed",
    "normalizing": "outputs/d49_main_conduction/g1/normalizing",
    "multi_barreled": "outputs/d49_main_conduction/g1/multi_barreled",
    "back_chunk": "outputs/d49_main_conduction/g1/back_chunk",
}
# D-128 已跑 67 例 open/leading（修正后病例）
NEW_67 = {
    "open": "outputs/d128_rulefix/dialogues/open",
    "leading": "outputs/d128_rulefix/dialogues/leading",
}

# 判官模型（replication / matched 共用）
JUDGE_MODELS = {
    "qwen-max": ("qwen", "qwen-max"),
    "qwen-plus": ("qwen", "qwen-plus"),
    "deepseek-chat": ("deepseek", "deepseek-chat"),
    "glm-4-plus": ("glm", "glm-4-plus"),
    "gpt-4o": ("gpt", "gpt-4o"),
}

# clinician / patient 替换模型（backbone replication）
REPL_MODELS = ["qwen-plus", "deepseek-chat", "glm-4-plus", "gpt-4o"]

# clinician 替换：{model: (provider, model_name)}，doctor_client 用对应 provider
CLINICIAN_MODELS = {
    "qwen-plus": ("qwen", "qwen-plus"),
    "deepseek-chat": ("deepseek", "deepseek-chat"),
    "glm-4-plus": ("glm", "glm-4-plus"),
    "gpt-4o": ("gpt", "gpt-4o"),
}

_SIM = None


def sim_load():
    global _SIM
    if _SIM is None:
        from src.conditional_simulator import ConditionalSimulator
        _SIM = ConditionalSimulator.load(Path("data/simulator_probs_v3_20261127.json"))
    return _SIM


def _client_for(provider: str):
    if provider == "qwen":
        return _qwen_client()
    if provider == "deepseek":
        return _deepseek_client()
    if provider == "glm":
        return _glm_client()
    if provider == "gpt":
        from scripts.d116_gpt_judge import _openai_client
        return _openai_client()
    raise ValueError(f"未知 provider: {provider}")


def load_rulefix() -> list[dict]:
    return json.load(open(RULEFIX_PATH, encoding="utf-8"))


def target_cases() -> list[dict]:
    return [c for c in load_rulefix() if c["gold"]["diagnosis"] in TARGET_DX]


def target_ids() -> set[str]:
    return {c["case_id"] for c in load_rulefix()
            if c["gold"]["diagnosis"] in TARGET_DX}


def dx_group(dx: str) -> str:
    if dx == "Gambling disorder":
        return "gambling"
    if dx == "Bulimia nervosa":
        return "bulimia"
    return "other"


def load_done(resfile: Path, key_fn) -> dict:
    done = {}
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
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if "case_id" in r:
                d[r["case_id"]] = r
    return d


def mcnemar_paired(a: dict[str, bool], b: dict[str, bool]) -> dict:
    b_cnt = c_cnt = 0
    for cid, x in a.items():
        y = b.get(cid)
        if y is None:
            continue
        if x and not y:
            b_cnt += 1
        elif y and not x:
            c_cnt += 1
    n = b_cnt + c_cnt
    p = 1.0
    if n > 0:
        p = 0.0
        for k in range(n + 1):
            prob = math.comb(n, k) * (0.5 ** n)
            if abs(k - n / 2) >= abs(b_cnt - n / 2):
                p += prob
    return {"b": b_cnt, "c": c_cnt, "n": n, "p": p}


# ---------------------------------------------------------------------------
# 对话 + 判官（qwen-max 诊断 / qwen-plus 判等），用于 outlets / replication 对话臂
# ---------------------------------------------------------------------------
def process_arm(client, case: dict, arm: str, sim, disc,
                force_wording, doctor_model: str = "qwen-flash") -> dict:
    cid = case["case_id"]
    gold = case["gold"]["diagnosis"]
    sids = sens_fact_ids(case)
    phase1 = run_routea_phase1(case, sim, disc, SEED, MAX_TURNS, arm,
                               force_wording=force_wording)
    turns = phase1.get("turns", [])
    disclosed = collect_disclosed_sens_ids(turns, sids)
    text = render_evidence_disclosed(case, disclosed)
    reps = [call_diag_model(client, text, "qwen-max") for _ in range(N_REPS)]
    p, rep_correct = judge_reps(client, reps, gold)
    majority = majority_of(reps)
    majority_correct = call_judge_disease(client, majority, gold)
    return {
        "arm": arm, "case_id": cid, "diagnosis": gold,
        "category": case.get("category", ""), "dx_group": dx_group(gold),
        "n_sens_total": len(sids), "n_sens_disclosed": len(disclosed),
        "sens_disclosed_ids": sorted(disclosed),
        "p_correct": p, "reps": reps, "rep_correct": rep_correct,
        "majority": majority, "majority_correct": majority_correct,
        "evidence_text": text,
    }


def _run_target(task: str, key_suffix: str, out_rel: str, fn, shard: int,
                n_shards: int, smoke: int, extra: dict | None = None):
    """分片跑 67 例（fn 单例处理），断点续跑。"""
    extra = extra or {}
    cases = target_cases()
    cases = cases[shard::n_shards]
    if smoke:
        cases = cases[:smoke]

    outdir = Path(OUTDIR) / out_rel
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / f"per_case_s{shard}.jsonl"

    def keyfn(r):
        return (r.get("case_id"), r.get(key_suffix))

    done = load_done(resfile, keyfn)
    todo = [c for c in cases if (c["case_id"], c.get(key_suffix)) not in done]

    print(f"[d130/{task}/{out_rel}] shard {shard}/{n_shards}: 分片 {len(cases)} 例, "
          f"已完成 {len(done)}, 待跑 {len(todo)}", flush=True)
    if not todo:
        print("无待跑任务")
        return

    client = _qwen_client()
    sim = sim_load()
    from src.discriminator import Discriminator
    disc = Discriminator(cache_path=outdir / f"disc_cache_s{shard}.jsonl")

    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(fn, client, c, sim, disc, extra): c["case_id"]
                   for c in todo}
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
                if n % 5 == 0 or n == len(todo):
                    print(f"[d130/{task}/{out_rel}] {n}/{len(todo)} {el:.0f}s "
                          f"({el/n:.1f}s/例)", flush=True)
    print(f"[d130/{task}/{out_rel}] shard {shard} 完成 {n} 例 -> {resfile}", flush=True)


# ---------------------------------------------------------------------------
# 任务 A：outlets 臂（closed / normalizing / multi_barreled / back_chunk）
# ---------------------------------------------------------------------------
def _outlets_fn(client, case, sim, disc, extra):
    arm = extra["arm"]
    fw = extra["force_wording"]
    return process_arm(client, case, arm, sim, disc, fw)


OUTLET_FW = {
    "closed": "closed",
    "normalizing": None,
    "multi_barreled": None,
    "back_chunk": None,
}


def run_outlets(arm: str, shard: int, n_shards: int, smoke: int):
    assert arm in OUTLET_FW, f"未知 arm {arm}"
    _run_target("outlets", "case_id", f"g1_outlets/{arm}",
                _outlets_fn, shard, n_shards, smoke,
                {"arm": arm, "force_wording": OUTLET_FW[arm]})


# ---------------------------------------------------------------------------
# 任务 B：replication judge 替换（只重判，不重对话）
# ---------------------------------------------------------------------------
def _rep_judge_fn(client, case, sim, disc, extra):
    """用 D-128 67 例已跑对话的 disclosed ids 重建 evidence，替换判官重判。"""
    arm = extra["arm"]
    model = extra["model"]
    gold = case["gold"]["diagnosis"]
    sids = sens_fact_ids(case)
    # 从 D-128 落盘读 disclosed ids
    d128 = load_dir_rows(NEW_67[arm])
    row = d128.get(case["case_id"])
    disclosed = set(row.get("sens_disclosed_ids", [])) if row else set()
    text = render_evidence_disclosed(case, disclosed)
    judge_provider, judge_model = JUDGE_MODELS[model]
    judge_client = _client_for(judge_provider)
    reps = [call_diag_model(judge_client, text, judge_model) for _ in range(N_REPS)]
    p, rep_correct = judge_reps(client, reps, gold)
    majority = majority_of(reps)
    majority_correct = call_judge_disease(client, majority, gold)
    return {
        "arm": arm, "case_id": case["case_id"], "diagnosis": gold,
        "judge_model": model, "n_sens_disclosed": len(disclosed),
        "p_correct": p, "reps": reps, "rep_correct": rep_correct,
        "majority": majority, "majority_correct": majority_correct,
        "evidence_text": text,
    }


def run_rep_judge(model: str, arm: str, shard: int, n_shards: int, smoke: int):
    assert model in REPL_MODELS, f"未知 model {model}"
    _run_target("rep-judge", "case_id", f"replication/judge/{model}/{arm}",
                _rep_judge_fn, shard, n_shards, smoke, {"arm": arm, "model": model})


# ---------------------------------------------------------------------------
# 任务 B：replication clinician 替换（重跑对话，doctor_model 替换）
# ---------------------------------------------------------------------------
def _rep_clinician_fn(client, case, sim, disc, extra):
    arm = extra["arm"]
    model = extra["model"]
    gold = case["gold"]["diagnosis"]
    sids = sens_fact_ids(case)
    fw = FORCE_WORDING if arm == "leading" else None
    provider, model_name = CLINICIAN_MODELS[model]
    doctor_client = _client_for(provider)
    phase1 = _run_phase1_clinician(case, sim, disc, SEED, arm, model_name,
                                   doctor_client, fw)
    turns = phase1.get("turns", [])
    disclosed = collect_disclosed_sens_ids(turns, sids)
    text = render_evidence_disclosed(case, disclosed)
    reps = [call_diag_model(client, text, "qwen-max") for _ in range(N_REPS)]
    p, rep_correct = judge_reps(client, reps, gold)
    majority = majority_of(reps)
    majority_correct = call_judge_disease(client, majority, gold)
    return {
        "arm": arm, "case_id": case["case_id"], "diagnosis": gold,
        "doctor_model": model, "n_sens_total": len(sids),
        "n_sens_disclosed": len(disclosed),
        "p_correct": p, "reps": reps, "rep_correct": rep_correct,
        "majority": majority, "majority_correct": majority_correct,
        "evidence_text": text,
    }


def _run_phase1_clinician(case, sim, disc, seed, arm, doctor_model, doctor_client,
                          force_wording=None):
    """clinician 替换：doctor_client 用对应 provider（同 D-113/D-117/D-118 口径）。"""
    from src.m3_2_harness import run_dialogue
    oral_facts = [f for f in case["facts"] if f["layer"] != "L3"]
    oral_case = dict(case)
    oral_case["facts"] = oral_facts
    return run_dialogue(
        oral_case, sim, disc, seed=seed, max_turns=MAX_TURNS,
        doctor_model=doctor_model, doctor_client=doctor_client,
        doctor_temperature=0.0, doctor_strategy=None, stance_prior=None,
        ablate_rules=True, allow_test=False, phase1_strategy=arm,
        hide_mode="response", signal_strength="mid", skip_diagnosis=True,
        force_wording=force_wording,
    )


def run_rep_clinician(model: str, arm: str, shard: int, n_shards: int, smoke: int):
    assert model in REPL_MODELS, f"未知 model {model}"
    _run_target("rep-clinician", "case_id", f"replication/clinician/{model}/{arm}",
                _rep_clinician_fn, shard, n_shards, smoke,
                {"arm": arm, "model": model})


# ---------------------------------------------------------------------------
# 任务 B：replication patient 替换（重跑对话，patient 渲染模型替换）
# ---------------------------------------------------------------------------
def _rep_patient_fn(client, case, sim, disc, extra):
    arm = extra["arm"]
    model = extra["model"]
    gold = case["gold"]["diagnosis"]
    sids = sens_fact_ids(case)
    fw = FORCE_WORDING if arm == "leading" else None
    phase1 = run_phase1_patient(case, sim, disc, SEED, arm, patient_model=model,
                                force_wording=fw)
    turns = phase1.get("turns", [])
    disclosed = collect_disclosed_sens_ids(turns, sids)
    text = render_evidence_disclosed(case, disclosed)
    reps = [call_diag_model(client, text, "qwen-max") for _ in range(N_REPS)]
    p, rep_correct = judge_reps(client, reps, gold)
    majority = majority_of(reps)
    majority_correct = call_judge_disease(client, majority, gold)
    return {
        "arm": arm, "case_id": case["case_id"], "diagnosis": gold,
        "patient_model": model, "n_sens_total": len(sids),
        "n_sens_disclosed": len(disclosed),
        "p_correct": p, "reps": reps, "rep_correct": rep_correct,
        "majority": majority, "majority_correct": majority_correct,
        "evidence_text": text,
    }


# patient 替换模型：{model: (provider, model_name)}
PATIENT_MODELS = {
    "qwen-plus": ("qwen", "qwen-plus"),
    "deepseek-chat": ("deepseek", "deepseek-chat"),
    "glm-4-plus": ("glm", "glm-4-plus"),
    "gpt-4o": ("openai", "gpt-4o"),
}


def run_phase1_patient(case, sim, disc, seed, arm, patient_model="qwen-flash",
                       force_wording=None):
    """patient 替换：patch _llm._CFG roles 后跑对话（同 D-119/D-120 口径）。"""
    provider, model = PATIENT_MODELS[patient_model]
    if provider == "glm":
        _llm._CFG["providers"]["glm"] = {
            "base_url": "https://open.bigmodel.cn/api/paas/v4",
            "api_key_env": "GLM_API_KEY",
        }
    if provider == "openai":
        from scripts.d116_gpt_judge import _openai_client
        _llm._CFG["providers"]["openai"] = {
            "base_url": "https://api.openai.com/v1",
            "api_key_env": "OPENAI_API_KEY",
        }
        _llm._clients["openai"] = _openai_client()
    _llm._CFG["roles"]["patient"] = {"provider": provider, "model": model}
    return run_phase1(case, sim, disc, seed, arm, doctor_model="qwen-flash",
                      force_wording=force_wording)


def run_rep_patient(model: str, arm: str, shard: int, n_shards: int, smoke: int):
    assert model in REPL_MODELS, f"未知 model {model}"
    _run_target("rep-patient", "case_id", f"replication/patient/{model}/{arm}",
                _rep_patient_fn, shard, n_shards, smoke,
                {"arm": arm, "model": model})


# ---------------------------------------------------------------------------
# 任务 C：非盲判官
# ---------------------------------------------------------------------------
def _nonblind_fn(client, case, sim, disc, extra):
    arm = extra["arm"]
    gold = case["gold"]["diagnosis"]
    sids = sens_fact_ids(case)
    fw = FORCE_WORDING if arm == "leading" else None
    phase1 = run_routea_phase1(case, sim, disc, SEED, MAX_TURNS, arm,
                               force_wording=fw)
    turns = phase1.get("turns", [])
    text = build_nonblind_text(case, turns)
    reps = [call_diag_model(client, text, "qwen-max") for _ in range(N_REPS)]
    p, rep_correct = judge_reps(client, reps, gold)
    majority = majority_of(reps)
    majority_correct = call_judge_disease(client, majority, gold)
    return {
        "arm": arm, "case_id": case["case_id"], "diagnosis": gold,
        "judge_mode": "nonblind", "judge_model": "qwen-max",
        "p_correct": p, "reps": reps, "rep_correct": rep_correct,
        "majority": majority, "majority_correct": majority_correct,
        "nonblind_text": text,
    }


def run_nonblind(arm: str, shard: int, n_shards: int, smoke: int):
    _run_target("nonblind", "case_id", f"representation/nonblind/{arm}",
                _nonblind_fn, shard, n_shards, smoke, {"arm": arm})


# ---------------------------------------------------------------------------
# 任务 C2：Appendix N matched probe（blind vs q-visible，4 判官）
# ---------------------------------------------------------------------------
def _matched_gen_fn(client, case, sim, disc, extra):
    arm = extra["arm"]
    gold = case["gold"]["diagnosis"]
    sids = sens_fact_ids(case)
    fw = FORCE_WORDING if arm == "leading" else None
    phase1 = run_routea_phase1(case, sim, disc, SEED, MAX_TURNS, arm,
                               force_wording=fw)
    turns = phase1.get("turns", [])
    disclosed = collect_disclosed_sens_ids(turns, sids)
    blind_text = render_evidence_disclosed(case, disclosed)
    qvis_text = build_qvisible_text(case, disclosed, turns)
    return {
        "arm": arm, "case_id": case["case_id"], "diagnosis": gold,
        "n_sens_total": len(sids), "n_sens_disclosed": len(disclosed),
        "n_turns": phase1.get("n_turns", len(turns)),
        "blind_text": blind_text, "qvis_text": qvis_text,
    }


def build_qvisible_text(case: dict, disclosed: set[str], turns: list[dict]) -> str:
    evidence = render_evidence_disclosed(case, disclosed)
    questions = []
    for t in turns:
        if t.get("action") == "diagnose_early":
            continue
        q = (t.get("doctor_utt") or "").strip()
        if q:
            questions.append(q)
    if not questions:
        return evidence
    qs = "\n".join(f"- {q}" for q in questions)
    return evidence + "\n\nQuestions asked by the clinician (for context):\n" + qs


def run_matched_gen(arm: str, shard: int, n_shards: int, smoke: int):
    _run_target("matched-gen", "case_id", f"representation/matched/gen/{arm}",
                _matched_gen_fn, shard, n_shards, smoke, {"arm": arm})


MATCHED_JUDGES = ["qwen-max", "qwen-plus", "deepseek-chat", "glm-4-plus"]


def run_matched_judge(shard: int, n_shards: int, smoke: int):
    """从 matched/gen 落盘读 67 例，4 判官 × blind/q_visible 重判。"""
    rows = []
    for fp in sorted((Path(OUTDIR) / "representation/matched/gen").glob("*/*.jsonl")):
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
    rows = rows[shard::n_shards]
    if smoke:
        rows = rows[:smoke]
    outdir = Path(OUTDIR) / "representation/matched/judge"
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / f"judge_s{shard}.jsonl"
    done = load_done(resfile, lambda r: (r.get("case_id"), r.get("arm"),
                                         r.get("model"), r.get("variant")))
    tasks = []
    for r in rows:
        for mname in MATCHED_JUDGES:
            for variant in ["blind", "q_visible"]:
                key = (r["case_id"], r["arm"], mname, variant)
                if key not in done:
                    tasks.append((r, mname, variant))
    print(f"[d130/matched-judge] shard {shard}/{n_shards}: {len(rows)} 例, "
          f"待判 {len(tasks)} 组", flush=True)
    if not tasks:
        print("无待判任务")
        return
    qwen_client = _qwen_client()
    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(_matched_judge_one, r, mname, variant, qwen_client):
                   (r["case_id"], mname, variant) for r, mname, variant in tasks}
        for fut in as_completed(futures):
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
                    print(f"[d130/matched-judge] {n}/{len(tasks)} {el:.0f}s "
                          f"({el/n:.1f}s/组)", flush=True)
    print(f"[d130/matched-judge] shard {shard} 完成 {n} 组 -> {resfile}", flush=True)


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


# ---------------------------------------------------------------------------
# 任务 D：M4 closed 扰动
# ---------------------------------------------------------------------------
M4_CONFIGS = {
    "closed_anchor_058": (0.80, 0.20),
    "closed_mid_040": (0.50, 0.23),
    "closed_low_022": (0.30, 0.08),
}


def _m4_fn(client, case, sim, disc, extra):
    config = extra["config"]
    p0, p1 = M4_CONFIGS[config]
    cr.DISCLOSE_TABLE["shame"]["closed"] = (p0, p1)
    return process_arm(client, case, "closed", sim, disc, "closed")


def run_m4(config: str, shard: int, n_shards: int, smoke: int):
    assert config in M4_CONFIGS, f"未知 config {config}"
    _run_target("m4", "case_id", f"disclosure_sensitivity/{config}",
                _m4_fn, shard, n_shards, smoke, {"config": config})


# ---------------------------------------------------------------------------
# 任务 D：T3 open/leading 扰动
# ---------------------------------------------------------------------------
T3_CONFIGS = {
    "open_down_1": {"arm": "open", "p": (0.80, 0.60)},
    "open_down_2": {"arm": "open", "p": (0.60, 0.40)},
    "open_down_3": {"arm": "open", "p": (0.40, 0.20)},
    "leading_up_1": {"arm": "leading", "p": (0.75, 0.15)},
    "leading_up_2": {"arm": "leading", "p": (0.85, 0.30)},
    "leading_up_3": {"arm": "leading", "p": (0.95, 0.50)},
}


def _t3_fn(client, case, sim, disc, extra):
    config = extra["config"]
    cfg = T3_CONFIGS[config]
    arm = cfg["arm"]
    p0, p1 = cfg["p"]
    if arm == "open":
        cr.DISCLOSE_TABLE["shame"]["open"] = (p0, p1)
        cr.DISCLOSE_TABLE["shame"]["normalizing"] = (p0, p1)
    else:
        cr.DISCLOSE_TABLE["shame"]["leading"] = (p0, p1)
    fw = FORCE_WORDING if arm == "leading" else None
    return process_arm(client, case, arm, sim, disc, fw)


def run_t3(config: str, shard: int, n_shards: int, smoke: int):
    assert config in T3_CONFIGS, f"未知 config {config}"
    _run_target("t3", "case_id", f"disclosure_sensitivity/{config}",
                _t3_fn, shard, n_shards, smoke, {"config": config})


# ---------------------------------------------------------------------------
# 任务 E2：G3 三 seed 重跑（仅受影响 gambling/bulimia，其余复用旧）
# ---------------------------------------------------------------------------
def _g3_load_seed(seed: int, n_sample: int = 1000) -> list[dict]:
    broad = json.load(open(BROAD_RULEFIX_PATH, encoding="utf-8"))
    rng = random.Random(seed)
    idx = sorted(rng.sample(range(len(broad)), min(n_sample, len(broad))))
    return [broad[i] for i in idx]


def _g3_fn(client, case, sim, disc, extra):
    arm = extra["arm"]
    fw = FORCE_WORDING if arm == "leading" else ("closed" if arm == "closed" else None)
    return process_arm(client, case, arm, sim, disc, fw)


def run_g3(seed: int, arm: str, shard: int, n_shards: int, smoke: int):
    # 只重跑受影响病例（gambling/bulimia）
    cases = [c for c in _g3_load_seed(seed) if c["gold"]["diagnosis"] in TARGET_DX]
    cases = cases[shard::n_shards]
    if smoke:
        cases = cases[:smoke]
    outdir = Path(OUTDIR) / "g3" / f"seed{seed}" / arm
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / f"per_case_s{shard}.jsonl"
    done = load_done(resfile, lambda r: r.get("case_id"))
    todo = [c for c in cases if c["case_id"] not in done]
    print(f"[d130/g3/seed{seed}/{arm}] shard {shard}/{n_shards}: 分片 {len(cases)} 例, "
          f"已完成 {len(done)}, 待跑 {len(todo)}", flush=True)
    if not todo:
        print("无待跑任务")
        return
    client = _qwen_client()
    sim = sim_load()
    from src.discriminator import Discriminator
    disc = Discriminator(cache_path=outdir / f"disc_cache_s{shard}.jsonl")
    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(_g3_fn, client, c, sim, disc, {"arm": arm}): c["case_id"]
                   for c in todo}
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
                if n % 5 == 0 or n == len(todo):
                    print(f"[d130/g3/seed{seed}/{arm}] {n}/{len(todo)} {el:.0f}s "
                          f"({el/n:.1f}s/例)", flush=True)
    print(f"[d130/g3/seed{seed}/{arm}] shard {shard} 完成 {n} 例 -> {resfile}", flush=True)


# ---------------------------------------------------------------------------
# 合并 + 汇总
# ---------------------------------------------------------------------------
def merge_target_with_old(old_path: str, new_rel: str,
                          key_fn) -> dict[str, dict]:
    """合并：旧落盘 398 例中剔除 67 例 target，替换为新跑 67 例。"""
    old = load_dir_rows(old_path)
    tids = target_ids()
    merged = {cid: r for cid, r in old.items() if cid not in tids}
    newdir = Path(OUTDIR) / new_rel
    for fp in sorted(newdir.glob("per_case_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if "case_id" in r and "majority_correct" in r:
                merged[r["case_id"]] = r
    return merged


def analyze():
    out = {"config": {"seed": SEED, "n_reps": N_REPS, "target_n": 67}}
    # 逐任务/臂的合并 accuracy
    tasks = []

    # 任务 A：outlets
    for arm in ["closed", "normalizing", "multi_barreled", "back_chunk"]:
        merged = merge_target_with_old(OLD_G1[arm], f"g1_outlets/{arm}",
                                       lambda r: r.get("case_id"))
        acc = sum(r["majority_correct"] for r in merged.values()) / len(merged)
        tasks.append({"task": "outlets", "arm": arm, "n": len(merged), "acc": acc})
        out[f"outlets_{arm}"] = {"n": len(merged), "acc": round(acc, 6)}

    # 任务 B：replication（judge/clinician/patient × 4 model）
    for cell in ["judge", "clinician", "patient"]:
        for model in REPL_MODELS:
            cell_out = {}
            for arm in ["open", "leading"]:
                merged = merge_target_with_old(
                    OLD_G1[arm], f"replication/{cell}/{model}/{arm}",
                    lambda r: r.get("case_id"))
                acc = sum(r["majority_correct"] for r in merged.values()) / len(merged)
                cell_out[arm] = {"n": len(merged), "acc": round(acc, 6)}
            out[f"replication_{cell}_{model}"] = cell_out

    # 任务 C：非盲
    for arm in ["open", "leading"]:
        merged = merge_target_with_old(
            OLD_G1[arm], f"representation/nonblind/{arm}",
            lambda r: r.get("case_id"))
        acc = sum(r["majority_correct"] for r in merged.values()) / len(merged)
        out[f"nonblind_{arm}"] = {"n": len(merged), "acc": round(acc, 6)}

    # 任务 D：M4 + T3
    for config in list(M4_CONFIGS) + list(T3_CONFIGS):
        arm = T3_CONFIGS[config]["arm"] if config in T3_CONFIGS else "closed"
        merged = merge_target_with_old(
            OLD_G1[arm], f"disclosure_sensitivity/{config}",
            lambda r: r.get("case_id"))
        acc = sum(r["majority_correct"] for r in merged.values()) / len(merged)
        out[f"sensitivity_{config}"] = {"n": len(merged), "acc": round(acc, 6)}

    # 写 final_summary
    out_path = Path(OUTDIR) / "final_summary.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=2)[:4000])
    print(f"\nfinal_summary -> {out_path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True,
                    choices=["outlets", "rep-judge", "rep-clinician", "rep-patient",
                             "nonblind", "matched-gen", "matched-judge", "m4", "t3",
                             "g3", "analyze"])
    ap.add_argument("--arm", default=None)
    ap.add_argument("--model", default=None)
    ap.add_argument("--judge", default=None)
    ap.add_argument("--config", default=None)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--smoke", type=int, default=0)
    args = ap.parse_args()

    if args.task == "analyze":
        analyze()
    elif args.task == "outlets":
        run_outlets(args.arm, args.shard, args.n_shards, args.smoke)
    elif args.task == "rep-judge":
        run_rep_judge(args.model, args.arm, args.shard, args.n_shards, args.smoke)
    elif args.task == "rep-clinician":
        run_rep_clinician(args.model, args.arm, args.shard, args.n_shards, args.smoke)
    elif args.task == "rep-patient":
        run_rep_patient(args.model, args.arm, args.shard, args.n_shards, args.smoke)
    elif args.task == "nonblind":
        run_nonblind(args.arm, args.shard, args.n_shards, args.smoke)
    elif args.task == "matched-gen":
        run_matched_gen(args.arm, args.shard, args.n_shards, args.smoke)
    elif args.task == "matched-judge":
        run_matched_judge(args.shard, args.n_shards, args.smoke)
    elif args.task == "m4":
        run_m4(args.config, args.shard, args.n_shards, args.smoke)
    elif args.task == "t3":
        run_t3(args.config, args.shard, args.n_shards, args.smoke)
    elif args.task == "g3":
        run_g3(args.seed, args.arm, args.shard, args.n_shards, args.smoke)
    else:
        ap.error(f"任务 {args.task} 尚未实现")
