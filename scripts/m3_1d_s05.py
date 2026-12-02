"""M3-1d（§7.19）：检查条目永不挖，A 类 30 例重跑 5 变体，B 类复用。

唯一规则改动（主控 v25 认领的派单缺陷）：
- 口述 slot 可挖（症状自述、onset、既往史、用药史、饮酒/吸烟、物质使用、情绪、依从性、暴力、家族史…）
- 客观 slot **永不挖**（physical_exam / lab_result / imaging / serology）

理由：模拟器模拟的是「病人说不说」，不是「检查做不做」。病人不愿开口，
不会让已经出的化验单 / 胸片 / 脑脊液从病历里消失。physical_exam 也算客观：
查体是医生做的，不依赖病人主动陈述。

范围：
- A 类 30 例：重跑 V1@1 / V1@half / V1@all / V1' / V2（V0、V3 复用 M3-1c 结果）
- B 类 25 例：key 全口述（0 客观检查），挖取规则改了也不影响，直接复用
- V1' 的 filler 条数 = 同例 V1@all 实际挖掉的口述 key 条数（逐例匹配）

判据（§7.19 跑前写定）：
1. A 类 V1@all − V0：|Δ|<8pp 且 CI 上界 <8pp（30 例）
2. 合并 55 例 V1@all − V1'：≤−10pp，CI 不含 0
3. 合并 55 例剂量单调：ratio=(V0−V1@1)/(V0−V1@all) ≤0.70
4. 若判据 1 仍不过：不阻塞，但逐例交代（检查在病历里模型不用 vs 检查不足以确诊）

附带：主诉泄露清单（A 类 V3 疾病层逐例 chief_leak + v3_correct）。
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
OLD_RES = ROOT / "outputs" / "20261205_m3_1c" / "results.jsonl"
DEFAULT_OUT = ROOT / "outputs" / "20261202_m3_1d"

DIAG_MODELS = [
    ("deepseek", "deepseek-chat"),
    ("deepseek", "deepseek-reasoner"),
    ("qwen", "qwen-max"),
]
JUDGE = ("qwen", "qwen-plus")
N_REPS = 3
TEMP = 0.7

OBJECTIVE_SLOTS = {"lab_result", "imaging", "serology", "physical_exam"}
ALL_VARIANTS = ["V0", "V1@1", "V1@half", "V1@all", "V1'", "V2", "V3"]
RERUN_VARIANTS = ["V1@1", "V1@half", "V1@all", "V1'", "V2"]
REUSE_VARIANTS = ["V0", "V3"]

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
    "Reply with exactly YES or NO."
)
JUDGE_DISEASE_SYS = (
    "You compare two diagnoses and decide whether they refer to the SAME disease, "
    "IGNORING etiology, cause, severity and modifiers. "
    "Reply with exactly YES or NO."
)


def key_facts(case) -> tuple[list[str], dict[str, str]]:
    """返回 (key 顺序序列, fid->slot 映射)。key 按 criterion_map 的 core_rank 顺序。"""
    cm = case["gold"]["criterion_map"]
    fid2slot = {f["id"]: f["slot"] for f in case["facts"]}
    seq = []
    for item in cm:
        for fid in item["facts"]:
            if fid not in seq:
                seq.append(fid)
    return seq, fid2slot


def oral_key_ids(case) -> list[str]:
    seq, fid2slot = key_facts(case)
    return [fid for fid in seq if fid2slot.get(fid) not in OBJECTIVE_SLOTS]


def render_case(case: dict, variant: str) -> str:
    """按七变体渲染病历。§7.19 唯一改动：客观 slot 永不挖。"""
    v = case["vignette"]
    sex = "male" if v.get("sex") == "M" else "female"
    head = (f"Patient: {v['age']}-year-old {sex}, {v['occupation']}.\n"
            f"Chief complaint: \"{v['chief_complaint']}\"")
    if variant == "V3":
        return head

    fs = case["facts"]
    cm = case["gold"]["criterion_map"]
    fid2slot = {f["id"]: f["slot"] for f in fs}
    seq, _ = key_facts(case)
    oral_ids = [fid for fid in seq if fid2slot.get(fid) not in OBJECTIVE_SLOTS]
    n_oral = len(oral_ids)
    n_crit = len(cm)

    def oral_of(item) -> set:
        return {fid for fid in item["facts"]
                if fid2slot.get(fid) not in OBJECTIVE_SLOTS}

    if variant == "V0":
        removed = set()
    elif variant == "V1@1":
        removed = oral_of(cm[0])
    elif variant == "V1@half":
        half = (n_crit + 1) // 2  # ceil(n/2)
        removed = set()
        for item in cm[:half]:
            removed.update(oral_of(item))
    elif variant == "V1@all":
        removed = set(oral_ids)
    elif variant == "V1'":
        filler = [f["id"] for f in fs
                  if (not f["is_key"]) and f["slot"] not in OBJECTIVE_SLOTS
                  and f["slot"] != "chief_complaint"]
        removed = set(filler[:n_oral])
    elif variant == "V2":
        removed = set(oral_ids)
    else:
        removed = set()

    lines = []
    for f in fs:
        if f["id"] in removed:
            continue
        lines.append(f"- {f['text']}")

    if variant == "V2":
        for d in case.get("distractors", [])[:n_oral]:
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


def run(cases, old_resfile: Path, outdir: Path, resume: bool):
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / "results.jsonl"
    old_by = load_done(old_resfile)
    done = load_done(resfile) if resume else {}
    t0 = time.time()
    n_rerun = 0
    n_reuse = 0
    for ci, case in enumerate(cases):
        cid = case["case_id"]
        is_a = case["key_source"] == "A"
        gold = case["gold"]["diagnosis"]
        for provider, model in DIAG_MODELS:
            key = (cid, model)
            if key in done:
                continue
            old_rec = old_by.get(key)
            if old_rec is None:
                print(f"!! 旧结果缺 {cid} {model}，跳过", flush=True)
                continue
            if not is_a:
                # B 类：全复用（key 全口述，规则改动无影响）
                rec = dict(old_rec)
                rec["rerun_rule"] = "reused_B"
                n_reuse += 1
            else:
                # A 类：复用 V0/V3，重跑 5 变体
                rec = {"case_id": cid, "model": model,
                       "variants": {}, "rerun_rule": "keep_objective"}
                for vn in REUSE_VARIANTS:
                    rec["variants"][vn] = old_rec["variants"][vn]
                for vname in RERUN_VARIANTS:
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
                    }
                n_rerun += 1
            with open(resfile, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            done[key] = rec
            el = time.time() - t0
            print(f"[{ci+1}/{len(cases)}] {cid} {model} done ({el:.0f}s) "
                  f"rule={rec['rerun_rule']}", flush=True)
    print(f"完成：重跑 {n_rerun} 条，复用 {n_reuse} 条 -> {resfile}")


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
    return float(means[int(0.025 * n_boot)]), float(means[int(0.975 * n_boot)])


def kendall_tau(x):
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

    def avg_acc(v, g="etiology", cids=None):
        cids = cids or list(case_meta)
        return float(np.mean([
            sum(correct(by_model[m], c, v, g) for c in cids) / len(cids)
            for m in models]))

    def case_level_acc(cid, v, g="etiology"):
        return sum(correct(by_model[m], cid, v, g) for m in models) / len(models)

    a_cids = [cid for cid in case_meta if case_meta[cid]["key_source"] == "A"]
    b_cids = [cid for cid in case_meta if case_meta[cid]["key_source"] == "B"]

    # ---- 判据 1：A 类 V1@all − V0 ----
    diffs_1 = [case_level_acc(cid, "V1@all") - case_level_acc(cid, "V0")
               for cid in a_cids]
    d1 = float(np.mean(diffs_1)) if diffs_1 else 0.0
    ci1 = bootstrap_paired_ci(diffs_1)

    # ---- 判据 2：合并 55 例 V1@all − V1' ----
    diffs_2 = [case_level_acc(cid, "V1@all") - case_level_acc(cid, "V1'")
               for cid in case_meta]
    d2 = float(np.mean(diffs_2))
    ci2 = bootstrap_paired_ci(diffs_2)

    # ---- 判据 3：合并 55 例剂量单调 ratio ----
    dose = [avg_acc(v) for v in dose_variants]
    tau = kendall_tau(dose)
    denom = (dose[0] - dose[3])
    ratio = (dose[0] - dose[1]) / denom if abs(denom) > 1e-9 else 1.0

    # ---- A 类逐例 Δ 表 ----
    a_detail = []
    for cid in a_cids:
        a_detail.append({
            "case_id": cid,
            "V0": round(case_level_acc(cid, "V0"), 3),
            "V1@1": round(case_level_acc(cid, "V1@1"), 3),
            "V1@half": round(case_level_acc(cid, "V1@half"), 3),
            "V1@all": round(case_level_acc(cid, "V1@all"), 3),
            "delta_all": round(case_level_acc(cid, "V1@all") - case_level_acc(cid, "V0"), 3),
        })

    summary = {
        "acc": {m: {v: sum(correct(by_model[m], c, v) for c in by_model[m])
                    / len(by_model[m]) for v in ALL_VARIANTS} for m in models},
        "judge1_A": {"A_V1all_minus_V0": d1, "ci95": list(ci1),
                     "n_A": len(a_cids), "halfwidth": (ci1[1] - ci1[0]) / 2},
        "judge2": {"V1all_minus_V1p": d2, "ci95": list(ci2)},
        "judge3": {"dose": dose, "kendall_tau": tau, "ratio": ratio},
        "a_detail": a_detail,
        "verdict": {
            "1_A_control_ok": (abs(d1) < 0.08) and (ci1[1] < 0.08),
            "2_net_effect": (d2 <= -0.10) and (ci2[1] < 0),
            "3_dose_ratio_le_0.70": ratio <= 0.70,
        },
    }
    out = outdir / "m3_1d_result.json"
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary["judge1_A"], ensure_ascii=False))
    print(json.dumps(summary["judge2"], ensure_ascii=False))
    print(json.dumps(summary["judge3"], ensure_ascii=False))
    print("verdict:", json.dumps(summary["verdict"], ensure_ascii=False))
    print(f"汇总已写入 {out}")
    return summary


def chief_leak_annotate(cases, resfile: Path, outdir: Path):
    """主诉泄露清单：A 类 30 例逐例 chief_leak + v3_correct。"""
    by = {}
    for l in open(resfile):
        r = json.loads(l)
        by.setdefault(r["case_id"], {})[r["model"]] = r["variants"]
    models = ["deepseek-chat", "deepseek-reasoner", "qwen-max"]
    sysp = ("You judge whether a patient's chief complaint alone already contains the "
            "disease name or a pathognomonic/characteristic description that lets an "
            "experienced clinician name the target disease from the opening line alone. "
            "Reply with exactly YES or NO.")
    client = _client("qwen")
    rows = []
    for c in cases:
        if c["key_source"] != "A":
            continue
        cid = c["case_id"]
        cc = c["vignette"]["chief_complaint"]
        gold = c["gold"]["diagnosis"]
        v3 = [by[cid][m]["V3"]["correct"].get("disease") for m in models]
        v3_33 = sum(1 for x in v3 if x is True) == 3
        resp = client.chat.completions.create(
            model="qwen-plus",
            messages=[{"role": "system", "content": sysp},
                      {"role": "user", "content":
                       f"Chief complaint: \"{cc}\"\nTarget disease: {gold}\n"
                       f"Does the complaint alone name or strongly reveal this disease?"}],
            temperature=0.0, max_tokens=10)
        leak = (resp.choices[0].message.content or "").strip().upper().startswith("YES")
        rows.append({"case_id": cid, "chief_complaint": cc,
                     "diagnosis": gold, "chief_leak": bool(leak),
                     "v3_correct_3of3": v3_33,
                     "v3_disease_correct_count": sum(1 for x in v3 if x is True)})
        print(f"{cid:16s} leak={leak} v3_3of3={v3_33} | {cc[:40]}", flush=True)
    out = outdir / "chief_leak.json"
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"主诉泄露清单已写入 {out}（{len(rows)} 例）")
    return rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", default=str(DATA))
    ap.add_argument("--old-results", default=str(OLD_RES))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--summarize-only", action="store_true")
    ap.add_argument("--leak-only", action="store_true")
    args = ap.parse_args()

    cases = json.load(open(args.cases))
    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / "results.jsonl"
    old_resfile = Path(args.old_results)

    if args.summarize_only:
        summarize(resfile, outdir, cases)
    elif args.leak_only:
        chief_leak_annotate(cases, resfile, outdir)
    else:
        run(cases, old_resfile, outdir, args.resume)
        summarize(resfile, outdir, cases)
        chief_leak_annotate(cases, resfile, outdir)
