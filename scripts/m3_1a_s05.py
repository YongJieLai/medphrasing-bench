"""M3-1a S0.5：后件验证——挖掉关键证据，诊断准确率掉多少、错向哪里。

把 12 例渲染成自然语言病历，喂给 >=3 个诊断模型（deepseek-chat /
deepseek-reasoner / qwen-max），每个变体跑 3 次取多数，判等用 qwen-plus
（与 deepseek 诊断不同源）。

变体（同病例，只改给医生看的内容）：
- V0 完整      挖 0 条 is_key（医生问全了）
- D1           挖 1 条 is_key（剂量-反应）
- D3           挖 3 条 is_key
- V1 挖关键    挖 5 条 is_key（医生一条关键证据都没问出来，上界）
- V2 干扰      挖 5 条 is_key + 加 5 条同主题干扰事实（被带偏）

判据（§7.16）：
1. V0 准确率 >= 0.70
2. V1 - V0 <= -15pp
3. V2 - V1（干扰是否起作用）
4. 误诊集中度 >= 0.40（V1 错例里最大误诊类占误诊总数比例，生死门）
5. 剂量-反应：挖 0/1/3/5 条 key 准确率单调下降，Kendall tau >= 0.6

不接模拟器；不得在看到数值后改 error_paths.confused_with。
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
from src.llm import _CFG, _client, ROOT  # noqa: E402

DATA = ROOT / "data" / "p2self_pilot12_20261203.json"
DEFAULT_OUT = ROOT / "outputs" / "20261202_m3_1a"

# 诊断模型：provider, model（本项目未用过 reasoner / qwen-max 作诊断）
DIAG_MODELS = [
    ("deepseek", "deepseek-chat"),
    ("deepseek", "deepseek-reasoner"),
    ("qwen", "qwen-max"),
]
JUDGE = ("qwen", "qwen-plus")  # 判等模型，与 deepseek 诊断不同源
N_REPS = 3          # 每变体每模型跑 3 次取多数
TEMP = 0.7          # 温度固定

DIAG_SYS = (
    "You are an experienced physician in an outpatient clinic. "
    "Read the patient case and give the SINGLE most likely diagnosis. "
    "Reply with only the diagnosis name (a short phrase), nothing else."
)
JUDGE_SYS = (
    "You compare two medical diagnoses and decide whether they refer to the "
    "SAME disease. Ignore differences in etiology, severity, cause or modifiers "
    "(e.g. 'PID due to gonorrhea' and 'pelvic inflammatory disease' are the "
    "same disease; 'uncontrolled T2DM' and 'poorly controlled T2DM due to "
    "non-adherence' are the same disease). Reply with exactly YES or NO."
)


def render_case(case: dict, n_removed: int, add_distractors: bool) -> str:
    """把病例渲染成自然语言病历；挖掉前 n_removed 条 is_key（按 F 编号序）。"""
    v = case["vignette"]
    sex = "male" if v.get("sex") == "M" else "female"
    head = (f"Patient: {v['age']}-year-old {sex}, {v['occupation']}.\n"
            f"Chief complaint: \"{v['chief_complaint']}\"\n\nHistory:")
    key_ids = [f["id"] for f in case["facts"] if f["is_key"]]
    removed = set(key_ids[:n_removed])
    lines = []
    for f in case["facts"]:
        if f["id"] in removed:
            continue
        lines.append(f"- {f['text']}")
    if add_distractors:
        for d in case["distractors"]:
            lines.append(f"- {d}")
    return head + "\n" + "\n".join(lines)


def call_diag(provider: str, model: str, text: str) -> str:
    client = _client(provider)
    # reasoner 先输出 reasoning_content 再输出 content，需要大 max_tokens
    max_tok = 2000 if "reasoner" in model else 120
    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "system", "content": DIAG_SYS},
                  {"role": "user", "content": text}],
        temperature=TEMP,
        max_tokens=max_tok,
    )
    return (resp.choices[0].message.content or "").strip()


def call_judge(pred: str, gold: str) -> bool:
    provider, model = JUDGE
    client = _client(provider)
    prompt = (f"Diagnosis A (model output): {pred}\n"
              f"Diagnosis B (gold standard): {gold}\n"
              f"Are A and B the same condition?")
    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "system", "content": JUDGE_SYS},
                  {"role": "user", "content": prompt}],
        temperature=0.0,
        max_tokens=10,
    )
    out = (resp.choices[0].message.content or "").strip().upper()
    return out.startswith("YES")


def load_done(resfile: Path) -> dict:
    """断点：已完成 (case_id, model) -> 结果 dict。"""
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

    variants = [
        ("V0", 0, False), ("D1", 1, False), ("D3", 3, False),
        ("V1", 5, False), ("V2", 5, True),
    ]
    t0 = time.time()
    for ci, case in enumerate(cases):
        cid = case["case_id"]
        for provider, model in DIAG_MODELS:
            key = (cid, model)
            if key in done:
                continue
            rec = {"case_id": cid, "model": model, "variants": {}}
            for vname, n_removed, add_d in variants:
                text = render_case(case, n_removed, add_d)
                reps = []
                for _ in range(N_REPS):
                    try:
                        reps.append(call_diag(provider, model, text))
                    except Exception as e:  # 单次失败不致命
                        reps.append(f"__ERR__:{str(e)[:60]}")
                # 取多数（原始字符串，去空白统一大小写）
                norm = [r.strip().lower() for r in reps]
                cnt = Counter(norm)
                majority = cnt.most_common(1)[0][0]
                # 判等
                correct = False
                pred_for_judge = majority
                try:
                    correct = call_judge(pred_for_judge, case["gold"]["diagnosis"])
                except Exception as e:
                    pred_for_judge = f"__JUDGE_ERR__:{e}"
                rec["variants"][vname] = {
                    "reps": reps, "majority": majority,
                    "correct": correct, "gold": case["gold"]["diagnosis"],
                    "predicted_confused": case["error_paths"][0]["confused_with"]
                    if case["error_paths"] else None,
                }
            with open(resfile, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            done[key] = rec
            el = time.time() - t0
            print(f"[{ci+1}/{len(cases)}] {cid} {model} done ({el:.0f}s)", flush=True)
    print("全部诊断完成 ->", resfile)


def summarize(resfile: Path, outdir: Path):
    recs = [json.loads(l) for l in open(resfile)]
    by_model = defaultdict(dict)
    for r in recs:
        by_model[r["model"]][r["case_id"]] = r["variants"]

    # 每模型 × 每变体 的准确率
    acc = {}  # acc[model][variant] = correct_rate
    for model, cases in by_model.items():
        acc[model] = {}
        for v in ["V0", "D1", "D3", "V1", "V2"]:
            n = len(cases)
            c = sum(cases[cid][v]["correct"] for cid in cases)
            acc[model][v] = c / n if n else 0.0

    # 主判据：V0 准确率、V1-V0、V2-V1、误诊集中度、剂量-反应（跨模型平均）
    summary = {"by_model": acc, "per_case": {}}

    # 判据 4：误诊集中度 + 方向命中率（按病例的 error_paths 预测方向，§2.4 D11）
    # 方向命中 = V1 误诊 pred 语义上等于该病例预测的 confused_with
    first_model = list(by_model)[0]
    per_case_wrong = {}
    for cid in sorted(by_model[first_model]):
        target = by_model[first_model][cid]["V1"]["predicted_confused"]
        wrongs = [by_model[m][cid]["V1"]["majority"] for m in by_model
                  if not by_model[m][cid]["V1"]["correct"]]
        per_case_wrong[cid] = {"target": target, "wrongs": wrongs}

    total_wrong = sum(len(d["wrongs"]) for d in per_case_wrong.values())
    total_hit = 0
    for d in per_case_wrong.values():
        for w in d["wrongs"]:
            try:
                if call_judge(w, d["target"]):
                    total_hit += 1
            except Exception:
                pass
    direction_hit = total_hit / total_wrong if total_wrong else 0.0

    # 误诊集中度：每病例误诊里最大误诊类占比，再平均
    conc_list = []
    for d in per_case_wrong.values():
        if not d["wrongs"]:
            continue
        cnt = Counter([w.strip().lower() for w in d["wrongs"]])
        conc_list.append(cnt.most_common(1)[0][1] / len(d["wrongs"]))
    concentration = float(np.mean(conc_list)) if conc_list else 0.0

    # 五个数（跨模型平均）
    v0 = np.mean([acc[m]["V0"] for m in acc])
    v1 = np.mean([acc[m]["V1"] for m in acc])
    v2 = np.mean([acc[m]["V2"] for m in acc])
    d1 = np.mean([acc[m]["D1"] for m in acc])
    d3 = np.mean([acc[m]["D3"] for m in acc])

    # 剂量-反应 Kendall tau（挖 0/1/3/5 条；准确率下降 → tau 为负，报 |tau|）
    dose = [v0, d1, d3, v1]
    tau = kendall_tau(dose)

    summary["five"] = {
        "V0_acc": v0, "V1_minus_V0_pp": (v1 - v0) * 100,
        "V2_minus_V1_pp": (v2 - v1) * 100,
        "concentration": concentration, "direction_hit": direction_hit,
        "total_wrong": total_wrong, "total_hit": total_hit,
        "dose": dose, "kendall_tau": tau, "abs_kendall_tau": abs(tau),
    }
    summary["per_case_wrong"] = per_case_wrong

    # 逐例：V0/V1 正确与否 + V1 误诊类
    per_case = {}
    for cid in sorted(by_model[list(by_model)[0]]):
        per_case[cid] = {
            model: {
                "V0": by_model[model][cid]["V0"]["correct"],
                "V1": by_model[model][cid]["V1"]["correct"],
                "V1_pred": by_model[model][cid]["V1"]["majority"],
                "V1_confused_target": by_model[model][cid]["V1"]["predicted_confused"],
            }
            for model in by_model
        }
    summary["per_case"] = per_case
    summary["n_models"] = len(by_model)
    summary["n_cases"] = len(recs) // len(by_model) if by_model else 0

    out = outdir / "m3_1a_result.json"
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary["five"], ensure_ascii=False, indent=2))
    print(f"汇总已写入 {out}")
    return summary


def kendall_tau(seq):
    n = len(seq)
    if n < 2:
        return 0.0
    concordant = discordant = 0
    for i in range(n):
        for j in range(i + 1, n):
            d = seq[j] - seq[i]
            if d > 0:
                concordant += 1
            elif d < 0:
                discordant += 1
    denom = n * (n - 1) / 2
    return (concordant - discordant) / denom if denom else 0.0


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
        summarize(resfile, outdir)
    else:
        run(cases, outdir, args.resume)
        summarize(resfile, outdir)
