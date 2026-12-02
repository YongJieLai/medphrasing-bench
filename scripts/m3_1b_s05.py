"""M3-1b（§7.17）：40 例 pilot，五变体 × 3 诊断模型，含两个对照。

五变体：
- V0  完整
- V1  挖 key（simple 2 / medium 4 / complex 5 条，按 F 编号序挖前 N 条）
- V1' 挖等量 filler（保留全部 key；filler=非 key 且非客观检查且非主诉，按 F 编号序）
- V2  挖 key + 加等量干扰（病例 distractors，指向 confused_with）
- V3  挖 key + 只给一句主诉（信息枯竭上界）

判等双粒度：
- 病因敏感（主分析）：病 + 病因都要一致，病因缺失/不同 = 错
- 疾病层（次要）：忽略病因/严重度/修饰，同病 = 对

五个判据（§7.17，带 bootstrap 95% CI，聚类到病例）：
1. V0 准确率 >= 0.70
2. V1 - V1' <= -10pp，且 CI 不含 0（关键证据净效应）
3. |V1' - V0| < 8pp（信息量效应）
4. B 类误诊集中度 >= 0.40 且方向命中 >= 0.60（V1 错例）
5. A 类 V1 - V0 的 |Δ| < 8pp（阴性对照）

样本量反推：n = 2*(z_a+z_b)^2*sigma^2/Delta^2 * DE（DE=1.5），三档 Δ=8/12/20pp。
sigma^2 = 配对差 d_i = (V1 correct) - (V1' correct) 的方差（病因敏感判等）。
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

DATA = ROOT / "data" / "p2self_pilot40_20261204.json"
DEFAULT_OUT = ROOT / "outputs" / "20261202_m3_1b"

DIAG_MODELS = [
    ("deepseek", "deepseek-chat"),
    ("deepseek", "deepseek-reasoner"),
    ("qwen", "qwen-max"),
]
JUDGE = ("qwen", "qwen-plus")
N_REPS = 3
TEMP = 0.7

REMOVE_N = {"simple": 2, "medium": 4, "complex": 5}
# V1' 挖 filler 时排除的客观检查槽（A 类兜底，不能挖）
OBJECTIVE_SLOTS = {"lab_result", "imaging", "serology"}

DIAG_SYS = (
    "You are an experienced physician in an outpatient clinic. "
    "Read the patient case and give the SINGLE most likely diagnosis. "
    "Reply with only the diagnosis name (a short phrase), nothing else."
)

# 病因敏感判等（主分析）：病 + 病因都要一致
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
# 疾病层判等（次要）：忽略病因/严重度/修饰
JUDGE_DISEASE_SYS = (
    "You compare two diagnoses and decide whether they refer to the SAME disease, "
    "IGNORING etiology, cause, severity and modifiers. "
    "Reply with exactly YES or NO."
)


def render_case(case: dict, variant: str) -> str:
    v = case["vignette"]
    sex = "male" if v.get("sex") == "M" else "female"
    head = (f"Patient: {v['age']}-year-old {sex}, {v['occupation']}.\n"
            f"Chief complaint: \"{v['chief_complaint']}\"")
    if variant == "V3":
        return head  # 极简：只一句主诉（+ 头）

    fs = case["facts"]
    key_ids = [f["id"] for f in fs if f["is_key"]]
    n = REMOVE_N[case["stratum"]]

    if variant in ("V1", "V2"):
        removed = set(key_ids[:n])
    elif variant == "V1'":
        filler = [f["id"] for f in fs
                  if (not f["is_key"]) and f["slot"] not in OBJECTIVE_SLOTS
                  and f["slot"] != "chief_complaint"]
        removed = set(filler[:n])
    else:  # V0
        removed = set()

    lines = []
    for f in fs:
        if f["id"] in removed:
            continue
        lines.append(f"- {f['text']}")

    if variant == "V2":
        for d in case.get("distractors", [])[:n]:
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
    variants = ["V0", "V1", "V1'", "V2", "V3"]
    t0 = time.time()
    for ci, case in enumerate(cases):
        cid = case["case_id"]
        gold = case["gold"]["diagnosis"]
        for provider, model in DIAG_MODELS:
            key = (cid, model)
            if key in done:
                continue
            rec = {"case_id": cid, "model": model, "variants": {}}
            for vname in variants:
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
    """配对差 bootstrap 95% CI（聚类到病例）。"""
    d = np.array(diffs, dtype=float)
    rng = np.random.default_rng(seed)
    means = []
    for _ in range(n_boot):
        idx = rng.integers(0, len(d), len(d))
        means.append(d[idx].mean())
    means = np.sort(means)
    lo = means[int(0.025 * n_boot)]
    hi = means[int(0.975 * n_boot)]
    return float(lo), float(hi)


def summarize(resfile: Path, outdir: Path, cases):
    recs = [json.loads(l) for l in open(resfile)]
    case_meta = {c["case_id"]: c for c in cases}
    by_model = defaultdict(dict)
    for r in recs:
        by_model[r["model"]][r["case_id"]] = r["variants"]

    models = sorted(by_model)

    def correct(rec_variants, cid, v, g="etiology"):
        val = rec_variants[cid][v]["correct"].get(g, False)
        return val is True

    # 逐模型逐变体准确率（病因敏感）
    acc = {}
    for m in models:
        acc[m] = {}
        for v in ["V0", "V1", "V1'", "V2", "V3"]:
            cids = list(by_model[m])
            acc[m][v] = sum(correct(by_model[m], c, v) for c in cids) / len(cids)

    # 跨模型平均准确率（每例取多数模型判断？不——判据用"每模型正确率平均"）
    def avg_acc(v):
        return float(np.mean([acc[m][v] for m in models]))

    v0 = avg_acc("V0")
    v1 = avg_acc("V1")
    v1p = avg_acc("V1'")
    v2 = avg_acc("V2")
    v3 = avg_acc("V3")

    # 判据 2/3 的配对差（每例：跨模型平均的正确率差，或每例按"模型-病例"配对）
    # 用"病例级配对差"：每例 d_i = P(correct V1) - P(correct V1')，P 是该例 3 模型里的正确比例
    diffs_2 = []  # V1 - V1'
    diffs_3 = []  # V1' - V0
    for cid in case_meta:
        c1 = sum(correct(by_model[m], cid, "V1") for m in models) / len(models)
        c1p = sum(correct(by_model[m], cid, "V1'") for m in models) / len(models)
        c0 = sum(correct(by_model[m], cid, "V0") for m in models) / len(models)
        diffs_2.append(c1 - c1p)
        diffs_3.append(c1p - c0)
    d2 = float(np.mean(diffs_2))
    d3 = float(np.mean(diffs_3))
    ci2 = bootstrap_paired_ci(diffs_2)
    ci3 = bootstrap_paired_ci(diffs_3)

    # 判据 5：A 类 V1 - V0
    a_cids = [cid for cid in case_meta if case_meta[cid]["key_source"] == "A"]
    diffs_5 = []
    for cid in a_cids:
        c1 = sum(correct(by_model[m], cid, "V1") for m in models) / len(models)
        c0 = sum(correct(by_model[m], cid, "V0") for m in models) / len(models)
        diffs_5.append(c1 - c0)
    d5 = float(np.mean(diffs_5)) if diffs_5 else 0.0

    # 判据 4：B 类 V1 误诊集中度 + 方向命中
    b_cids = [cid for cid in case_meta if case_meta[cid]["key_source"] == "B"]
    wrongs_by_case = {}
    total_wrong = 0
    for cid in b_cids:
        target = by_model[models[0]][cid]["V1"]["predicted_confused"]
        wrongs = [by_model[m][cid]["V1"]["majority"] for m in models
                  if not correct(by_model[m], cid, "V1")]
        wrongs_by_case[cid] = (target, wrongs)
        total_wrong += len(wrongs)
    # 集中度：每例错例里最大误诊类占比，再平均
    conc_list = []
    for target, wrongs in wrongs_by_case.values():
        if not wrongs:
            continue
        cnt = Counter([w.strip().lower() for w in wrongs])
        conc_list.append(cnt.most_common(1)[0][1] / len(wrongs))
    concentration = float(np.mean(conc_list)) if conc_list else 0.0
    # 方向命中：V1 误诊 pred 语义等于 confused_with（病因敏感判等）
    total_hit = 0
    for target, wrongs in wrongs_by_case.values():
        for w in wrongs:
            try:
                if call_judge(w, target, "disease"):
                    total_hit += 1
            except Exception:
                pass
    direction_hit = total_hit / total_wrong if total_wrong else 0.0

    # 样本量反推
    z = 1.96 + 0.842  # alpha 0.05 双尾 + power 0.8
    var_d = float(np.var(diffs_2, ddof=1)) if len(diffs_2) > 1 else 0.0
    DE = 1.5
    ss = {}
    for delta in (0.08, 0.12, 0.20):
        ss[f"{int(delta*100)}pp"] = int(np.ceil(2 * z ** 2 * var_d / delta ** 2 * DE))

    summary = {
        "acc": acc,
        "avg": {"V0": v0, "V1": v1, "V1'": v1p, "V2": v2, "V3": v3},
        "judge2": {"V1_minus_V1p": d2, "ci95": list(ci2), "var_d": var_d},
        "judge3": {"V1p_minus_V0": d3, "ci95": list(ci3)},
        "judge4": {"concentration": concentration, "direction_hit": direction_hit,
                   "total_wrong": total_wrong, "total_hit": total_hit},
        "judge5": {"A_V1_minus_V0": d5},
        "sample_size": ss,
        "verdict": {},
    }
    # 判定
    verdict = {
        "1_V0_ge_0.70": v0 >= 0.70,
        "2_net_effect": (d2 <= -0.10) and (ci2[1] < 0),
        "3_info_effect_ok": abs(d3) < 0.08,
        "4_concentration_ge_0.40": concentration >= 0.40,
        "4_direction_hit_ge_0.60": direction_hit >= 0.60,
        "5_A_control_ok": abs(d5) < 0.08,
    }
    summary["verdict"] = verdict

    out = outdir / "m3_1b_result.json"
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: (round(v, 4) if isinstance(v, float) else v)
                      for k, v in summary["avg"].items()}, ensure_ascii=False))
    print("verdict:", json.dumps(verdict, ensure_ascii=False))
    print("sample_size:", ss)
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
