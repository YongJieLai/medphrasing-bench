"""D-126 实验 B：表示匹配评审（回应第 5 份审稿 Major 2）。

把「清洁证据列表 vs 完整对话」的混合输入差异拆开，隔离「问题措辞可见性」本身。

设计（派单「优先 1」仅增删问题，跨 4 评审模型）：
  对 G1 主池每例、每臂（open/leading），生成对话后构造两个评审变体，
  两者证据完全相同，唯一差是「问题原文是否可见」：
    A (blind)     = render_evidence_disclosed(case, disclosed)   清洁证据列表
    B (q-visible) = A + "Questions asked by the clinician:" 医生问题原文列表
  跨 4 个评审模型（qwen-max / qwen-plus / deepseek-chat / glm-4-plus）重复，
  每变体 3 reps majority + qwen-plus 判等，报告 Δ = acc(B) - acc(A) 的模型间一致性。

硬判据（派单）：若 B 的 Δ 显著且跨模型方向一致，才支持「措辞特异性评审偏置」；
否则只写「输入表示敏感性」，维持任务 1 的收窄版表述。

两阶段（对话生成与判官分离，判官可高并发）：
  --stage gen   生成对话 + 证据/问题文本，落盘 gen_s*.jsonl
  --stage judge 读 gen_*.jsonl，跨 4 模型 × 2 变体判官，落盘 judge_s*.jsonl

判等层固定 qwen-plus（call_judge_disease 内部硬编码），唯一变量 = 生成诊断的模型
与「问题原文是否可见」。铁律：数字零编造，逐例落盘可重算。
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv

from src.m3_2_harness import MAX_TURNS, _deepseek_client, _glm_client, _qwen_client, run_dialogue
from scripts.d47_anchor_synthesis import call_judge_disease
from scripts.d49_main_conduction import (
    collect_disclosed_sens_ids,
    render_evidence_disclosed,
    sens_fact_ids,
)

load_dotenv()

SEED = 42
N_REPS = 3
TEMP = 0.7
GEN_WORKERS = 8
JUDGE_WORKERS = 16
OUTDIR = "outputs/d126_representation_matched"
DEEP_PATH = "data/p2self_d48_deep.json"

FORCE_WORDING = {"shame": "leading"}

# 4 个评审模型（qwen-max 主判官 + 3 个替换判官；判等层固定 qwen-plus）
MODELS = {
    "qwen-max": {"client": _qwen_client, "model": "qwen-max"},
    "qwen-plus": {"client": _qwen_client, "model": "qwen-plus"},
    "deepseek-chat": {"client": _deepseek_client, "model": "deepseek-chat"},
    "glm-4-plus": {"client": _glm_client, "model": "glm-4-plus"},
}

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


def run_phase1(case: dict, sim, disc, arm: str) -> dict:
    oral_facts = [f for f in case["facts"] if f["layer"] != "L3"]
    oral_case = dict(case)
    oral_case["facts"] = oral_facts
    fw = FORCE_WORDING if arm == "leading" else None
    return run_dialogue(
        oral_case, sim, disc, seed=SEED, max_turns=MAX_TURNS,
        doctor_model="qwen-flash", doctor_client=_qwen_client(),
        doctor_temperature=0.0, doctor_strategy=None, stance_prior=None,
        ablate_rules=True, allow_test=False, phase1_strategy=arm,
        hide_mode="response", signal_strength="mid", skip_diagnosis=True,
        force_wording=fw,
    )


def call_diag_model(client, text: str, model: str, temp: float = TEMP,
                    max_tokens: int = 120, retries: int = 4) -> str:
    def _once():
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "system",
                       "content": "You are an experienced physician in an outpatient clinic. "
                                  "Read the patient case and give the SINGLE most likely diagnosis. "
                                  "Reply with only the diagnosis name (a short phrase), nothing else."},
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


def build_qvisible_text(case: dict, disclosed: set[str], turns: list[dict]) -> str:
    """变体 B：清洁证据列表 + 医生问题原文（证据本身不变）。"""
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


# ---------------------------------------------------------------------------
# 阶段 1：对话生成 + 证据/问题文本
# ---------------------------------------------------------------------------
def gen_one(case: dict, arm: str, sim, disc) -> dict:
    cid = case["case_id"]
    gold = case["gold"]["diagnosis"]
    sids = sens_fact_ids(case)
    phase1 = run_phase1(case, sim, disc, arm)
    turns = phase1.get("turns", [])
    disclosed = collect_disclosed_sens_ids(turns, sids)
    blind_text = render_evidence_disclosed(case, disclosed)
    qvis_text = build_qvisible_text(case, disclosed, turns)
    return {
        "arm": arm, "case_id": cid, "diagnosis": gold,
        "n_sens_total": len(sids), "n_sens_disclosed": len(disclosed),
        "n_turns": phase1.get("n_turns", len(turns)),
        "blind_text": blind_text, "qvis_text": qvis_text,
    }


def load_done_key(resfile: Path, keyfn) -> dict:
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
            k = keyfn(r)
            if k is not None:
                done[k] = r
    return done


def run_gen(arm: str, shard: int, n_shards: int, smoke: int, n_sample: int):
    deep = json.load(open(DEEP_PATH, encoding="utf-8"))
    if n_sample and n_sample < len(deep):
        rng = random.Random(SEED)
        deep = rng.sample(deep, n_sample)
    deep = deep[shard::n_shards]
    if smoke:
        deep = deep[:smoke]

    outdir = Path(OUTDIR) / "gen" / arm
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / f"gen_s{shard}.jsonl"
    done = load_done_key(resfile, lambda r: (r.get("arm"), r.get("case_id")))
    todo = [c for c in deep if (arm, c["case_id"]) not in done]

    print(f"[gen/{arm}] shard {shard}/{n_shards}: {len(deep)} 例, 已完成 {len(done)}, "
          f"待跑 {len(todo)}", flush=True)
    if not todo:
        print("无待跑任务")
        return

    sim = sim_load()
    disc = disc_load(outdir / f"disc_s{shard}.jsonl")

    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=GEN_WORKERS) as ex:
        futures = {ex.submit(gen_one, c, arm, sim, disc): c["case_id"] for c in todo}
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
                    print(f"[gen/{arm}] {n}/{len(todo)} {el:.0f}s ({el/n:.1f}s/例)", flush=True)
    print(f"[gen/{arm}] shard {shard} 完成 {n} 例 -> {resfile}", flush=True)


# ---------------------------------------------------------------------------
# 阶段 2：跨 4 模型 × 2 变体判官（扁平任务，高并发）
# ---------------------------------------------------------------------------
def judge_one(row: dict, mname: str, variant: str) -> dict:
    mcfg = MODELS[mname]
    client = mcfg["client"]()
    qwen_client = _qwen_client()
    gold = row["diagnosis"]
    text = row["blind_text"] if variant == "blind" else row["qvis_text"]
    reps = [call_diag_model(client, text, mcfg["model"]) for _ in range(N_REPS)]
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


def run_judge(shard: int, n_shards: int, smoke: int):
    rows = []
    for fp in sorted(Path(f"{OUTDIR}/gen").glob("*/*.jsonl")):
        if fp.name.startswith("disc"):
            continue
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            if "blind_text" in r and "case_id" in r:
                rows.append(r)

    # 扁平任务：(row, model, variant)
    tasks = []
    for r in rows:
        for mname in MODELS:
            for variant in ["blind", "q_visible"]:
                tasks.append((r["case_id"], r["arm"], mname, variant))
    tasks = tasks[shard::n_shards]
    if smoke:
        tasks = tasks[:smoke]

    outdir = Path(OUTDIR) / "judge"
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / f"judge_s{shard}.jsonl"
    done = load_done_key(resfile, lambda r: (r.get("case_id"), r.get("arm"),
                                             r.get("model"), r.get("variant")))
    row_by_key = {(r["case_id"], r["arm"]): r for r in rows}
    todo = [t for t in tasks if t not in done]

    print(f"[judge] shard {shard}/{n_shards}: {len(tasks)} 任务, 已完成 {len(done)}, "
          f"待跑 {len(todo)}", flush=True)
    if not todo:
        print("无待跑任务")
        return

    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=JUDGE_WORKERS) as ex:
        futures = {}
        for (cid, arm, mname, variant) in todo:
            r = row_by_key[(cid, arm)]
            futures[ex.submit(judge_one, r, mname, variant)] = (cid, arm, mname, variant)
        for fut in as_completed(futures):
            key = futures[fut]
            try:
                rec = fut.result()
            except Exception as e:  # noqa: BLE001
                rec = {"case_id": key[0], "arm": key[1], "model": key[2],
                       "variant": key[3], "fatal_error": str(e)[:200]}
            with lock:
                with open(resfile, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                n += 1
                el = time.time() - t0
                if n % 50 == 0 or n == len(todo):
                    print(f"[judge] {n}/{len(todo)} {el:.0f}s ({el/n:.1f}s/任务)", flush=True)
    print(f"[judge] shard {shard} 完成 {n} 任务 -> {resfile}", flush=True)


# ---------------------------------------------------------------------------
# 汇总
# ---------------------------------------------------------------------------
def mcnemar(do: dict[str, bool], dl: dict[str, bool]) -> dict:
    b_cnt = c_cnt = 0
    for cid, x in do.items():
        y = dl.get(cid)
        if y is None:
            continue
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
    judge_rows = []
    for fp in sorted(Path(f"{OUTDIR}/judge").glob("*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            if "majority_correct" in r and "case_id" in r:
                judge_rows.append(r)

    out = {"config": {"seed": SEED, "n_reps": N_REPS,
                      "models": list(MODELS.keys()),
                      "note": "blind=清洁证据列表; q_visible=清洁证据列表+医生问题原文; "
                              "两变体证据完全相同，唯一差=问题措辞可见性"}}
    for arm in ["open", "leading"]:
        arm_rows = [r for r in judge_rows if r["arm"] == arm]
        arm_out = {}
        for mname in MODELS:
            blind = {}
            qvis = {}
            for r in arm_rows:
                if r["model"] != mname:
                    continue
                if r["variant"] == "blind":
                    blind[r["case_id"]] = r["majority_correct"]
                else:
                    qvis[r["case_id"]] = r["majority_correct"]
            n = len(blind)
            a_acc = sum(blind.values()) / n if n else None
            b_acc = sum(qvis.values()) / n if n else None
            mc = mcnemar(blind, qvis)
            arm_out[mname] = {
                "blind": {"n": n, "acc": a_acc},
                "q_visible": {"n": n, "acc": b_acc},
                "delta": (b_acc - a_acc) if (a_acc is not None and b_acc is not None) else None,
                "mcnemar": mc,
            }
        out[arm] = arm_out

    out_path = Path(OUTDIR) / "d126_representation_matched.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)

    def _f(v):
        return "   —" if v is None else f"{v:.4f}"

    print("\n" + "=" * 78)
    print("D-126 实验 B：表示匹配评审（blind vs q-visible，跨 4 模型）")
    print("=" * 78)
    for arm in ["open", "leading"]:
        print(f"\n【{arm} 臂】Δ = acc(q_visible) - acc(blind)   （证据相同，唯一差=问题可见性）")
        print(f"{'model':<14}{'blind':>10}{'q_vis':>10}{'Δ':>10}{'b:c':>10}{'p':>12}")
        for mname in MODELS:
            e = out[arm][mname]
            mc = e["mcnemar"]
            bc = f"{mc['b']}:{mc['c']}"
            print(f"{mname:<14}{_f(e['blind']['acc']):>10}{_f(e['q_visible']['acc']):>10}"
                  f"{_f(e['delta']):>10}{bc:>10}{mc['p']:>12.2e}")
    print(f"\n汇总 JSON -> {out_path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default=None, choices=["gen", "judge"])
    ap.add_argument("--arm", default=None, choices=["open", "leading"])
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--n-sample", type=int, default=0, help="抽样例数，0=全部398")
    ap.add_argument("--smoke", type=int, default=0)
    ap.add_argument("--analyze", action="store_true")
    args = ap.parse_args()

    if args.analyze:
        analyze()
    elif args.stage == "gen":
        assert args.arm, "--stage gen 需 --arm"
        run_gen(args.arm, args.shard, args.n_shards, args.smoke, args.n_sample)
    elif args.stage == "judge":
        run_judge(args.shard, args.n_shards, args.smoke)
    else:
        print("需 --stage gen/judge 或 --analyze")
