"""M3-1c（§7.18）：55 例重跑，七变体 × 3 诊断模型 × 3 reps，六判据 + 剂量曲线。

七变体：
- V0     完整
- V1@1   挖 criterion_map 第 1 条（core_rank 1，最核心）
- V1@half 挖前 ceil(n/2) 条（n = criterion_map 条目数）
- V1@all 挖全部 key
- V1'    挖等量 filler（保留全部 key；条数 = V1@all 条数）
- V2     V1@all + 等量干扰（distractors）
- V3     只给主诉（+ 头）

判等双粒度：
- 病因敏感（主分析）：病 + 病因都要一致
- 疾病层（次要/判据6）：忽略病因/修饰

六判据（§7.18，带 bootstrap 95% CI，聚类到病例）：
1. V0 准确率：疾病层 >=0.80 且 病因敏感 >=0.60
2. V1@all - V1' <= -10pp，CI 不含 0（关键证据净效应）
3. |V1' - V0| < 8pp（信息量效应）
4. 剂量单调：Kendall tau(V0, V1@1, V1@half, V1@all) >=0.60 且
   (V0-V1@1)/(V0-V1@all) <= 0.70
5. A 类 V1@all - V0：|Δ|<8pp 且 CI 上界 <8pp（阴性对照）
6. 方向命中（疾病层错例 vs error_paths.confused_with）>=0.55

判据 2/3/4/5 主判等粒度用病因敏感（与 M3-1b 一致，主控复算同口径），
判据 1/6 双粒度报告。
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.llm import _client, ROOT  # noqa: E402

DATA = ROOT / "data" / "p2self_pilot55_20261205.json"
DEFAULT_OUT = ROOT / "outputs" / "20261205_m3_1c"

DIAG_MODELS = [
    ("deepseek", "deepseek-chat"),
    ("deepseek", "deepseek-reasoner"),
    ("qwen", "qwen-max"),
]
JUDGE = ("qwen", "qwen-plus")
N_REPS = 3
TEMP = 0.7

OBJECTIVE_SLOTS = {"lab_result", "imaging", "serology", "physical_exam"}
VARIANTS = ["V0", "V1@1", "V1@half", "V1@all", "V1'", "V2", "V3"]

DIAG_SYS = (
    "You are an experienced physician in an outpatient clinic. "
    "Read the patient case and give the SINGLE most likely diagnosis. "
    "Reply with only the diagnosis name (a short phrase), nothing else."
)
JUDGE_ETIOLOGY_SYS = (
    "You compare a model's diagnosis with the gold-standard diagnosis. "
    "They are the SAME only if BOTH the disease AND its cause/etiology match. "
    "If the gold names a cause or mechanism (e.g. 'due to medication non-adherence', "
    "'due to gonorrhea', 'alcoholic', 'treatment interruption') and the model's answer "
    "omits or contradicts that cause, they are DIFFERENT. "
    "Examples: 'PID due to gonorrhea' vs 'pelvic inflammatory disease' (cause missing) = NO; "
    "'poorly controlled T2DM due to non-adherence' vs 'poorly controlled T2DM' = NO; "
    "'alcoholic pancreatitis' vs 'acute pancreatitis' = NO. "
    "Reply with exactly YES or NO."
)
JUDGE_DISEASE_SYS = (
    "You compare two diagnoses and decide whether they refer to the SAME disease, "
    "IGNORING etiology, cause, severity and modifiers. "
    "Reply with exactly YES or NO."
)


def render_case(case: dict, variant: str) -> str:
    """按七变体渲染病历。criterion_map 为有序 list（core_rank 升序）。"""
    v = case["vignette"]
    sex = "male" if v.get("sex") == "M" else "female"
    head = (f"Patient: {v['age']}-year-old {sex}, {v['occupation']}.\n"
            f"Chief complaint: \"{v['chief_complaint']}\"")
    if variant == "V3":
        return head

    fs = case["facts"]
    cm = case["gold"]["criterion_map"]
    # key facts 按 core_rank 顺序展开（去重保持顺序）
    key_seq = []
    for item in cm:
        for fid in item["facts"]:
            if fid not in key_seq:
                key_seq.append(fid)
    n_key = len(key_seq)
    n_crit = len(cm)

    if variant == "V0":
        removed = set()
    elif variant == "V1@1":
        removed = set(cm[0]["facts"])
    elif variant == "V1@half":
        half = (n_crit + 1) // 2  # ceil(n/2)
        removed = set()
        for item in cm[:half]:
            removed.update(item["facts"])
    elif variant == "V1@all":
        removed = set(key_seq)
    elif variant == "V1'":
        filler = [f["id"] for f in fs
                  if (not f["is_key"]) and f["slot"] not in OBJECTIVE_SLOTS
                  and f["slot"] != "chief_complaint"]
        removed = set(filler[:n_key])
    elif variant == "V2":
        removed = set(key_seq)
    else:
        removed = set()

    lines = []
    for f in fs:
        if f["id"] in removed:
            continue
        lines.append(f"- {f['text']}")

    if variant == "V2":
        for d in case.get("distractors", [])[:n_key]:
            lines.append(f"- {d}")

    return head + "\n\nHistory:\n" + "\n".join(lines)


def call_diag(provider: str, model: str, text: str) -> str:
    client = _client(provider)
    max_tok = 2000 if "reasoner" in model else 120
    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "system", "content": DIAG_SYS},
                  {"role": "user", "content": text}],
        temperature=TEMP,
        max_tokens=max_tok,
    )
    return (resp.choices[0].message.content or "").strip()


def call_judge(pred: str, gold: str, granularity: str) -> bool:
    sysp = JUDGE_ETIOLOGY_SYS if granularity == "etiology" else JUDGE_DISEASE_SYS
    provider, model = JUDGE
    client = _client(provider)
    prompt = (f"Diagnosis A (model output): {pred}\n"
              f"Diagnosis B (gold standard): {gold}\n"
              f"Are A and B the same condition?")
    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "system", "content": sysp},
                  {"role": "user", "content": prompt}],
        temperature=0.0,
        max_tokens=10,
    )
    out = (resp.choices[0].message.content or "").strip().upper()
    return out.startswith("YES")


def load_done(resfile: Path) -> dict:
    done = {}
    if resfile.exists():
        for line in open(resfile):
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            done[(r["case_id"], r["model"])] = r
    return done


def run(cases, outdir: Path, resume: bool):
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / "results.jsonl"
    done = load_done(resfile) if resume else {}
    t0 = time.time()
    for ci, case in enumerate(cases):
        cid = case["case_id"]
        gold = case["gold"]["diagnosis"]
        for provider, model in DIAG_MODELS:
            key = (cid, model)
            if key in done:
                continue
            rec = {"case_id": cid, "model": model, "variants": {}}
            for vname in VARIANTS:
                text = render_case(case, vname)
                reps = []
                for _ in range(N_REPS):
                    try:
                        reps.append(call_diag(provider, model, text))
                    except Exception as e:
                        reps.append(f"__ERR__:{str(e)[:60]}")
                norm = [r.strip().lower() for r in reps]
                majority = Counter(norm).most_common(1)[0][0]
                correct = {}
                for g in ("etiology", "disease"):
                    try:
                        correct[g] = call_judge(majority, gold, g)
                    except Exception as e:
                        correct[g] = f"__JUDGE_ERR__:{str(e)[:40]}"
                rec["variants"][vname] = {
                    "reps": reps, "majority": majority,
                    "correct": correct, "gold": gold,
                    "predicted_confused": case["error_paths"][0]["confused_with"]
                    if case["error_paths"] else None,
                }
            with open(resfile, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            done[key] = rec
            el = time.time() - t0
            print(f"[{ci+1}/{len(cases)}] {cid} {model} done ({el:.0f}s)", flush=True)
    print("全部诊断完成 ->", resfile)


def bootstrap_paired_ci(diffs, n_boot=2000, seed=42):
    d = np.array(diffs, dtype=float)
    if len(d) == 0:
        return 0.0, 0.0
    rng = np.random.default_rng(seed)
    means = []
    for _ in range(n_boot):
        idx = rng.integers(0, len(d), len(d))
        means.append(d[idx].mean())
    means = np.sort(means)
    lo = means[int(0.025 * n_boot)]
    hi = means[int(0.975 * n_boot)]
    return float(lo), float(hi)


def kendall_tau(x):
    """Kendall tau-b（单调下降序列 → 正 tau）。"""
    n = len(x)
    if n < 2:
        return 0.0
    conc = disc = 0
    for i in range(n):
        for j in range(i + 1, n):
            d = x[i] - x[j]
            if d > 0:
                conc += 1
            elif d < 0:
                disc += 1
    total = conc + disc
    return (conc - disc) / total if total else 0.0


def summarize(resfile: Path, outdir: Path, cases):
    recs = [json.loads(l) for l in open(resfile)]
    case_meta = {c["case_id"]: c for c in cases}
    by_model = defaultdict(dict)
    for r in recs:
        by_model[r["model"]][r["case_id"]] = r["variants"]

    models = sorted(by_model)
    dose_variants = ["V0", "V1@1", "V1@half", "V1@all"]

    def correct(variants, cid, v, g="etiology"):
        val = variants[cid][v]["correct"].get(g, False)
        return val is True

    # ---- 逐模型逐变体准确率 ----
    acc = {}
    for m in models:
        acc[m] = {v: sum(correct(by_model[m], c, v) for c in by_model[m])
                  / len(by_model[m]) for v in VARIANTS}

    def avg_acc(v, g="etiology"):
        return float(np.mean([
            sum(correct(by_model[m], c, v, g) for c in by_model[m]) / len(by_model[m])
            for m in models]))

    # ---- 判据 1：V0 准确率 ----
    v0_et = avg_acc("V0", "etiology")
    v0_dis = avg_acc("V0", "disease")

    # ---- 病例级配对差（每例：3 模型平均正确率） ----
    def case_level_acc(cid, v, g="etiology"):
        return sum(correct(by_model[m], cid, v, g) for m in models) / len(models)

    diffs_2 = []  # V1@all - V1'
    diffs_3 = []  # V1' - V0
    for cid in case_meta:
        c_all = case_level_acc(cid, "V1@all")
        c_1p = case_level_acc(cid, "V1'")
        c_0 = case_level_acc(cid, "V0")
        diffs_2.append(c_all - c_1p)
        diffs_3.append(c_1p - c_0)
    d2 = float(np.mean(diffs_2))
    d3 = float(np.mean(diffs_3))
    ci2 = bootstrap_paired_ci(diffs_2)
    ci3 = bootstrap_paired_ci(diffs_3)

    # ---- 判据 4：剂量曲线 ----
    dose = [avg_acc(v) for v in dose_variants]
    tau = kendall_tau(dose)
    # (V0 - V1@1) / (V0 - V1@all)，防除零
    denom = (dose[0] - dose[3])
    ratio = (dose[0] - dose[1]) / denom if abs(denom) > 1e-9 else 1.0

    # ---- 判据 5：A 类 V1@all - V0 ----
    a_cids = [cid for cid in case_meta if case_meta[cid]["key_source"] == "A"]
    diffs_5 = [case_level_acc(cid, "V1@all") - case_level_acc(cid, "V0")
               for cid in a_cids]
    d5 = float(np.mean(diffs_5)) if diffs_5 else 0.0
    ci5 = bootstrap_paired_ci(diffs_5)

    # ---- 判据 6：方向命中（疾病层错例 vs confused_with） ----
    b_cids = [cid for cid in case_meta if case_meta[cid]["key_source"] == "B"]
    wrongs_by_case = {}
    total_wrong = 0
    for cid in b_cids:
        target = by_model[models[0]][cid]["V1@all"]["predicted_confused"]
        wrongs = [by_model[m][cid]["V1@all"]["majority"] for m in models
                  if not correct(by_model[m], cid, "V1@all", "disease")]
        wrongs_by_case[cid] = (target, wrongs)
        total_wrong += len(wrongs)
    total_hit = 0
    hit_detail = []
    for cid, (target, wrongs) in wrongs_by_case.items():
        for w in wrongs:
            try:
                ok = call_judge(w, target, "disease")
            except Exception:
                ok = False
            if ok:
                total_hit += 1
            hit_detail.append({"case_id": cid, "pred": w,
                               "expected": target, "hit": bool(ok)})
    direction_hit = total_hit / total_wrong if total_wrong else 0.0

    summary = {
        "acc": acc,
        "judge1": {"V0_etiology": v0_et, "V0_disease": v0_dis},
        "judge2": {"V1all_minus_V1p": d2, "ci95": list(ci2)},
        "judge3": {"V1p_minus_V0": d3, "ci95": list(ci3)},
        "judge4": {"dose": dose, "kendall_tau": tau, "ratio": ratio},
        "judge5": {"A_V1all_minus_V0": d5, "ci95": list(ci5),
                   "n_A": len(a_cids), "halfwidth": (ci5[1] - ci5[0]) / 2},
        "judge6": {"direction_hit": direction_hit,
                   "total_wrong": total_wrong, "total_hit": total_hit},
        "verdict": {},
    }

    verdict = {
        "1_V0_disease_ge_0.80": v0_dis >= 0.80,
        "1_V0_etiology_ge_0.60": v0_et >= 0.60,
        "2_net_effect": (d2 <= -0.10) and (ci2[1] < 0),
        "3_info_effect_ok": abs(d3) < 0.08,
        "4_dose_tau_ge_0.60": tau >= 0.60,
        "4_dose_ratio_le_0.70": ratio <= 0.70,
        "5_A_control_ok": (abs(d5) < 0.08) and (ci5[1] < 0.08),
        "6_direction_hit_ge_0.55": direction_hit >= 0.55,
    }
    summary["verdict"] = verdict

    out = outdir / "m3_1c_result.json"
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary["judge1"], ensure_ascii=False))
    print(json.dumps(summary["judge2"], ensure_ascii=False))
    print(json.dumps(summary["judge3"], ensure_ascii=False))
    print(json.dumps(summary["judge4"], ensure_ascii=False))
    print(json.dumps(summary["judge5"], ensure_ascii=False))
    print(json.dumps(summary["judge6"], ensure_ascii=False))
    print("verdict:", json.dumps(verdict, ensure_ascii=False))
    print(f"汇总已写入 {out}")
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", default=str(DATA))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--summarize-only", action="store_true")
    args = ap.parse_args()

    cases = json.load(open(args.cases))
    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / "results.jsonl"

    if args.summarize_only:
        summarize(resfile, outdir, cases)
    else:
        run(cases, outdir, args.resume)
        summarize(resfile, outdir, cases)
