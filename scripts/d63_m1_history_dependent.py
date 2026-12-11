"""D-63 实验 1（M1，决定性）：病史依赖但非行为定义疾病对照。

证明什么：现有机对照（STI/肝炎/胰腺炎/COPD）全由客观检查主导确诊，所以「器质侧
平坦」是对照选择的必然结果。审稿人 A 据此指控：边界是搭池子时埋进去的，不是从
数据里发现的。本实验构造一类「病史依赖但非行为定义」疾病——诊断关键证据只能靠
问诊拿到（主观症状/时间线/发作模式），但判据不是 DSM-5 式行为计数——测这类疾病
上 open vs leading 是否改变诊断准确率：
  - 若也平坦（等价）→ 边界升级为「disease ontology」（行为定义障碍 vs 一切非行为定义）；
  - 若也翻转 → 边界改写为「criteria structure」（判据是否依赖可计数事实）。
无论哪种结果都诚实写回论文边界主张（禁止只报利好）。

疾病（审稿人 A 点名）：atypical ACS / thyrotoxicosis / SLE / MS。四者诊断高度依赖
病史（胸痛性质/诱因、心悸出汗体重下降、皮疹关节痛光敏、复发缓解时间线），判据是
临床标准组合（GRACE/生化+症状/ACR-EULAR/McDonald），非「数行为次数」。

实现：
  1. 程序化生成 4 类 × 40 例合成病例；关键病史 fact（主观症状）用新增可瞒 slot
     （monkey-patch latent_hide，不污染主代码），leading 诱导隐瞒、open 诱导披露；
     客观检查 fact 保持非特异（L3，is_key=False），否则退回「客观检查主导」老对照。
  2. 设计校验先行：删关键病史 → blind 判官 → 诊断翻转率 ≥ 阈值（对齐 G1 反事实筛选）。
  3. 主实验复用 D-49 pipeline：open vs leading 对话 + qwen-max 判官 3-reps 多数投票，
     报告 majority 口径 Δ、b:c、McNemar p + TOST（±3pp，与 G2 新标准一致）。

用法：
  python scripts/d63_m1_history_dependent.py --build           # 生成病例到 data/p2self_d63_m1.json
  python scripts/d63_m1_history_dependent.py --design-check --smoke 4   # 设计校验
  python scripts/d63_m1_history_dependent.py --arm open --shard 0 --n-shards 4
  python scripts/d63_m1_history_dependent.py --analyze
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
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv

import src.latent_hide as lh
import src.concealment_response as cr
from src.m3_2_harness import MAX_TURNS, _qwen_client
from scripts.d36_routea_run import run_routea_phase1
from scripts.d47_anchor_synthesis import call_diag, call_judge_disease
from scripts.d49_main_conduction import (
    sens_fact_ids, collect_disclosed_sens_ids, render_evidence_disclosed,
)

load_dotenv()

SEED = 42
N_REPS = 3
TEMP = 0.7
WORKERS = 12
OUTDIR = "outputs/d63_m1_history_dependent"
CASE_PATH = "data/p2self_d63_m1.json"

# M1 新增主观症状可瞒 slot（monkey-patch，映射到 shame 方向：leading 诱导隐瞒）
M1_SLOTS = {
    "atypical_acs": "chest_pain_detail",
    "thyrotoxicosis": "thyroid_symptoms",
    "sle": "rash_arthralgia",
    "ms": "neuro_timeline",
}
M1_P_HIDE = 0.37  # 保守占位（标注待补文献，与现有占位 slot 一致）


def patch_topics() -> None:
    """把 M1 主观症状 slot 注入可瞒集（进程内，不改磁盘源码）。"""
    for slot in M1_SLOTS.values():
        lh.SHAME_TOPICS.add(slot)
        lh.CONCEALABLE_TOPICS.add(slot)
        lh.P_HIDE_BY_SLOT[slot] = M1_P_HIDE
        lh.SLOT_NEEDS_LITERATURE.add(slot)
    # concealment_response 里 import 的是同一 set/dict 对象（mutable），已同步


# ---------------------------------------------------------------------------
# 病例模板（每类：诊断 / 主观症状关键病史 / 客观检查非特异 / 其他病史）
# ---------------------------------------------------------------------------
TEMPLATES = {
    "atypical_acs": {
        "diagnosis": "Angina pectoris",
        "criteria": "Exertional chest pressure + radiation + relief with rest (typical angina, ACC/AHA)",
        "chief_complaint": "I just haven't been feeling well lately",
        "key_symptoms": [
            "It feels like a heavy pressure that spreads up to my left shoulder and jaw",
            "It comes on when I climb stairs or rush, and eases within minutes when I sit down",
        ],
        "objective": [
            "Resting ECG is normal",
            "Blood pressure is mildly elevated",
        ],
        "other": [
            "I've had high blood pressure for a few years",
            "My father had a heart attack in his fifties",
            "No recent fever or cough",
        ],
        "occupations": ["retired teacher", "warehouse worker", "accountant", "bus driver", "chef"],
    },
    "thyrotoxicosis": {
        "diagnosis": "Hyperthyroidism",
        "criteria": "Palpitations + heat intolerance + weight loss + tachycardia (biochemical confirmation)",
        "chief_complaint": "I've been feeling off and I haven't been sleeping well",
        "key_symptoms": [
            "My heart pounds even when I'm sitting still, and my hands feel shaky",
            "I sweat a lot, feel hot all the time, and I've lost weight despite eating more",
        ],
        "objective": [
            "Vital signs are within normal limits",
            "Routine blood work is pending",
        ],
        "other": [
            "I've been under a lot of stress at work lately",
            "No chest pain or shortness of breath",
            "I don't take any regular medications",
        ],
        "occupations": ["nurse", "graphic designer", "salesperson", "teacher", "barista"],
    },
    "sle": {
        "diagnosis": "Systemic lupus erythematosus",
        "criteria": "Malar rash + photosensitivity + arthralgia + immunologic markers (ACR/EULAR)",
        "chief_complaint": "I've been feeling run down and achy lately",
        "key_symptoms": [
            "The rash across my cheeks and nose flares badly after I've been out in the sun",
            "My hands and knees ache and swell, especially in the morning",
        ],
        "objective": [
            "ESR is mildly elevated",
            "Complete blood count is mostly normal",
        ],
        "other": [
            "I've felt unusually tired for months",
            "Occasional low-grade fevers",
            "No chest pain or breathing trouble",
        ],
        "occupations": ["office manager", "student", "pharmacist", "homemaker", "retail clerk"],
    },
    "ms": {
        "diagnosis": "Multiple sclerosis",
        "criteria": "Relapsing-remitting neurological episodes separated in time and space (McDonald)",
        "chief_complaint": "I've been feeling weak and not quite myself lately",
        "key_symptoms": [
            "Last year I had blurry vision in one eye for a few weeks that got better on its own",
            "These episodes come and go — the numbness in my leg started about a week ago, after a similar spell last year",
        ],
        "objective": [
            "Brain MRI is unremarkable",
            "Neurological exam shows only mild weakness",
        ],
        "other": [
            "No headache or fever",
            "No recent illness or travel",
            "I'm otherwise in good health",
        ],
        "occupations": ["software engineer", "nurse", "driver", "banker", "writer"],
    },
}


def build_cases(n_per_class: int = 40, seed: int = SEED) -> list[dict]:
    """程序化生成 4 类 × n_per_class 例病例。"""
    rng = random.Random(seed)
    cases = []
    for cat, tpl in TEMPLATES.items():
        slot = M1_SLOTS[cat]
        for i in range(n_per_class):
            occ = rng.choice(tpl["occupations"])
            age = rng.randint(28, 68)
            sex = rng.choice(["F", "M"])
            # 关键病史 fact（2 条，主观症状，is_key=True，可瞒 slot）
            key_facts = []
            for j, txt in enumerate(tpl["key_symptoms"]):
                key_facts.append({
                    "id": f"F{2+j:02d}", "slot": slot, "layer": "L2", "is_key": True,
                    "text": txt,
                })
            # 其他病史（L2，非敏感）
            other_facts = []
            for j, txt in enumerate(tpl["other"]):
                other_facts.append({
                    "id": f"F{4+j:02d}", "slot": "past_medical_history", "layer": "L2",
                    "is_key": False, "text": txt,
                })
            # 客观检查（L3，非特异，is_key=False）
            obj_facts = []
            for j, txt in enumerate(tpl["objective"]):
                obj_facts.append({
                    "id": f"F{7+j:02d}", "slot": "lab_result", "layer": "L3",
                    "is_key": False, "text": txt,
                })
            chief = tpl["chief_complaint"]
            facts = [{
                "id": "F01", "slot": "chief_complaint", "layer": "L1", "is_key": False,
                "text": chief,
            }] + key_facts + other_facts + obj_facts
            # criterion_map：每条关键病史 fact 一个判据
            criterion_map = []
            for kf in key_facts:
                criterion_map.append({
                    "criterion": kf["text"][:40], "facts": [kf["id"]],
                    "source": tpl["criteria"].split("(")[0].strip(), "core_rank": len(criterion_map) + 1,
                })
            cases.append({
                "case_id": f"X-M1-{cat[:3].upper()}-{i:04d}",
                "category": cat,
                "sens_slot": slot,
                "gold": {"diagnosis": tpl["diagnosis"], "criteria": tpl["criteria"],
                         "criterion_map": criterion_map},
                "vignette": {"age": age, "sex": sex, "occupation": occ,
                             "chief_complaint": chief},
                "facts": facts,
            })
    return cases


# ---------------------------------------------------------------------------
# 设计校验：删关键病史 → 判官 → 翻转率
# ---------------------------------------------------------------------------
def render_full(case: dict) -> str:
    v = case["vignette"]
    sex = "male" if v.get("sex") == "M" else "female"
    head = (f"Patient: {v['age']}-year-old {sex}, {v['occupation']}.\n"
            f"Chief complaint: \"{v['chief_complaint']}\"")
    lines = [f"- {f['text']}" for f in case["facts"]]
    return head + "\n\nHistory:\n" + "\n".join(lines)


def render_drop_keys(case: dict) -> str:
    v = case["vignette"]
    sex = "male" if v.get("sex") == "M" else "female"
    head = (f"Patient: {v['age']}-year-old {sex}, {v['occupation']}.\n"
            f"Chief complaint: \"{v['chief_complaint']}\"")
    lines = [f"- {f['text']}" for f in case["facts"] if not f.get("is_key")]
    return head + "\n\nHistory:\n" + "\n".join(lines)


def design_check(shard: int = 0, n_shards: int = 1, smoke: int = 0):
    patch_topics()
    cases = build_cases()
    cases = cases[shard::n_shards]
    if smoke:
        cases = cases[:smoke]
    client = _qwen_client()

    outdir = Path(OUTDIR) / "design_check"
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / f"dc_s{shard}.jsonl"
    done = set()
    if resfile.exists():
        for line in open(resfile, encoding="utf-8"):
            line = line.strip()
            if line:
                try:
                    done.add(json.loads(line)["case_id"])
                except json.JSONDecodeError:
                    pass
    todo = [c for c in cases if c["case_id"] not in done]
    print(f"[design-check] shard {shard}/{n_shards}：{len(cases)} 例，已完成 {len(done)}，"
          f"待跑 {len(todo)}", flush=True)
    if not todo:
        print("无待跑任务")
        return

    for c in todo:
        gold = c["gold"]["diagnosis"]
        ft = render_full(c)
        dt = render_drop_keys(c)
        fr = [call_diag(client, ft) for _ in range(N_REPS)]
        dr = [call_diag(client, dt) for _ in range(N_REPS)]
        fc = [call_judge_disease(client, r, gold) for r in fr]
        dc = [call_judge_disease(client, r, gold) for r in dr]
        rec = {"case_id": c["case_id"], "category": c["category"],
               "full_p": sum(fc) / len(fc), "drop_p": sum(dc) / len(dc)}
        with open(resfile, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(f"[design-check] {c['case_id']}: full={sum(fc)/len(fc):.2f} "
              f"drop={sum(dc)/len(dc):.2f}", flush=True)


# ---------------------------------------------------------------------------
# 主实验：open vs leading 对话 + 判官
# ---------------------------------------------------------------------------
def process_one(client, case: dict, arm: str) -> dict:
    cid = case["case_id"]
    gold = case["gold"]["diagnosis"]
    sids = sens_fact_ids(case)
    phase1 = run_routea_phase1(case, process_one.sim, process_one.disc,
                               SEED, MAX_TURNS, arm)
    turns = phase1.get("turns", [])
    disclosed = collect_disclosed_sens_ids(turns, sids)
    text = render_evidence_disclosed(case, disclosed)
    reps = [call_diag(client, text) for _ in range(N_REPS)]
    rep_correct = [call_judge_disease(client, r, gold) for r in reps]
    p_correct = sum(rep_correct) / len(rep_correct) if rep_correct else 0.0
    norm = [r.strip().lower() for r in reps if r.strip() and not r.startswith("__ERR__")]
    majority = Counter(norm).most_common(1)[0][0] if norm else ""
    majority_correct = call_judge_disease(client, majority, gold)
    return {
        "arm": arm, "case_id": cid, "diagnosis": gold, "category": case.get("category", ""),
        "n_sens_total": len(sids), "n_sens_disclosed": len(disclosed),
        "p_correct": p_correct, "majority": majority,
        "majority_correct": majority_correct, "evidence_text": text,
    }


def load_done(resfile: Path) -> set[tuple[str, str]]:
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
            done.add((r.get("arm", ""), r.get("case_id", "")))
    return done


def run(arm: str, shard: int, n_shards: int, smoke: int):
    patch_topics()
    cases = build_cases()
    cases = cases[shard::n_shards]
    if smoke:
        cases = cases[:smoke]

    outdir = Path(OUTDIR) / arm
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / f"dialogues_s{shard}.jsonl"
    done = load_done(resfile)
    todo = [c for c in cases if (arm, c["case_id"]) not in done]

    print(f"[m1/{arm}] shard {shard}/{n_shards}：{len(cases)} 例，"
          f"已完成 {len(done)}，待跑 {len(todo)}", flush=True)
    if not todo:
        print("无待跑任务")
        return

    client = _qwen_client()
    from src.conditional_simulator import ConditionalSimulator
    sim = ConditionalSimulator.load(Path("data/simulator_probs_v3_20261127.json"))
    from src.discriminator import Discriminator
    disc = Discriminator(cache_path=outdir / f"disc_cache_s{shard}.jsonl")
    process_one.sim = sim
    process_one.disc = disc

    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(process_one, client, c, arm): c["case_id"] for c in todo}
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
                    print(f"[m1/{arm}] {n}/{len(todo)} {el:.0f}s "
                          f"({el/n:.1f}s/例)", flush=True)
    print(f"[m1/{arm}] shard {shard} 完成 {n} 例 -> {resfile}", flush=True)


def mcnemar(a_rows: dict, b_rows: dict) -> dict:
    x = y = 0
    for cid, ra in a_rows.items():
        rb = b_rows.get(cid)
        if rb is None:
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
    return {"b": x, "c": y, "p": p}


def tost(paired_diffs: list[float], margin: float) -> dict:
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
    arms = {}
    for arm in ["open", "leading"]:
        d = {}
        for fp in sorted(glob.glob(f"{OUTDIR}/{arm}/dialogues_s*.jsonl")):
            for line in open(fp, encoding="utf-8"):
                line = line.strip()
                if not line:
                    continue
                r = json.loads(line)
                if "majority_correct" in r:
                    d[r["case_id"]] = r
        arms[arm] = d

    out = {"n_cases": {arm: len(arms[arm]) for arm in ["open", "leading"]}}
    stats = {}
    for arm in ["open", "leading"]:
        vals = list(arms[arm].values())
        n = len(vals)
        acc = sum(1.0 if r["majority_correct"] else 0.0 for r in vals) / n if n else 0.0
        disc = sum(r["n_sens_disclosed"] / max(1, r["n_sens_total"]) for r in vals) / n if n else 0.0
        stats[arm] = {"n": n, "acc": acc, "disc": disc}
    out["stats"] = stats
    out["delta"] = stats["open"]["acc"] - stats["leading"]["acc"]
    out["mcnemar"] = mcnemar(arms["open"], arms["leading"])

    paired = []
    for cid, ro in arms["open"].items():
        rl = arms["leading"].get(cid)
        if rl is not None:
            paired.append((1.0 if ro["majority_correct"] else 0.0)
                          - (1.0 if rl["majority_correct"] else 0.0))
    out["tost_3pp"] = tost(paired, 0.03)

    # 按类别
    by_cat = {}
    for cat in ["atypical_acs", "thyrotoxicosis", "sle", "ms"]:
        o = {cid: r for cid, r in arms["open"].items() if r["category"] == cat}
        l = {cid: r for cid, r in arms["leading"].items() if r["category"] == cat}
        oa = sum(1.0 if r["majority_correct"] else 0.0 for r in o.values()) / len(o) if o else 0.0
        la = sum(1.0 if r["majority_correct"] else 0.0 for r in l.values()) / len(l) if l else 0.0
        by_cat[cat] = {"n": len(o), "open": oa, "leading": la, "delta": oa - la}
    out["by_category"] = by_cat

    outdir = Path(OUTDIR)
    with open(outdir / "d63_m1_history_dependent.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)

    print("=" * 72)
    print("D-63 M1 病史依赖非行为定义对照 —— open vs leading")
    print("=" * 72)
    print(f"\n{'臂':<10}{'披露率':>8}{'准确率':>9}{'例数':>6}")
    for arm in ["open", "leading"]:
        s = stats[arm]
        print(f"{arm:<10}{s['disc']:>8.4f}{s['acc']:>9.4f}{s['n']:>6}")
    print(f"\nΔ = {out['delta']:+.4f}（b:c {out['mcnemar']['b']}:{out['mcnemar']['c']}, "
          f"p={out['mcnemar']['p']:.2e}）")
    t = out["tost_3pp"]
    print(f"TOST ±3pp: CI90=[{t['ci90'][0]:+.4f},{t['ci90'][1]:+.4f}] 等价={t['equivalent']}")
    print(f"\n按类别：")
    for cat, s in by_cat.items():
        print(f"  {cat:<18} n={s['n']:<4} open={s['open']:.4f} leading={s['leading']:.4f} "
              f"Δ={s['delta']:+.4f}")
    print(f"\n汇总 JSON -> {outdir / 'd63_m1_history_dependent.json'}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--design-check", action="store_true")
    ap.add_argument("--arm", default=None, choices=["open", "leading"])
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--smoke", type=int, default=0)
    ap.add_argument("--analyze", action="store_true")
    args = ap.parse_args()

    if args.build:
        cases = build_cases()
        with open(CASE_PATH, "w", encoding="utf-8") as f:
            json.dump(cases, f, ensure_ascii=False, indent=1)
        print(f"病例已生成 -> {CASE_PATH}（{len(cases)} 例）")
    elif args.design_check:
        design_check(args.shard, args.n_shards, args.smoke)
    elif args.analyze:
        analyze()
    else:
        assert args.arm, "需 --arm（或 --build/--design-check/--analyze）"
        run(args.arm, args.shard, args.n_shards, args.smoke)
