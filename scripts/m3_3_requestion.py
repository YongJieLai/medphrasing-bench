"""M3-3 回炉 D-20261203-05：诊断口径对齐 M3-1e（只重做诊断段，不重跑问诊）。

起因：M3-3 跑批的诊断判定是候选列表选择题（candidates=[gold]+differentials、
correct=pred==candidates[0]），gold 摆在候选第一位，人为拉高准确率（96–99% 天花板），
与 M3-1e 的开放诊断 + 判官分层不可比。本单用已落盘的 500 段问诊 turns 重建对话文本，
重跑「开放诊断（qwen-max，3 reps 多数投票）+ 双判官分层（疾病层 qwen-plus、
病因层 deepseek-chat）」。

判官 prompt 与 M3-1e（scripts/m3_1e_s05.py）逐字复用，见 src/m3_2_harness.py 的
JUDGE_DISEASE_SYS / JUDGE_ETIOLOGY_SYS。

五判据（跑后不得改口径）：
  1. 疾病层准确率：报值 + CI；须显著低于 96%（CI 上界 <0.96），否则还有口径问题
  2. 病因层准确率：报值 + CI（M3-1e 病因层基线 0.603）
  3. test-retest 排序：Spearman ρ≥0.8 或同向
  4. unauthorized 敏感性：过滤 vs 未过滤的诊断差报出
  5. 四段观测链：①→②→③→④ 用新诊断口径重连，逐段报
"""
from __future__ import annotations

import argparse
import json
import sys
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.m3_2_harness import diagnose, call_judge_layer, _qwen_client  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CASES_PATH = ROOT / "data" / "p2self_formal140_20261203.json"
DEFAULT_DLG_DIR = ROOT / "outputs" / "m3_3"
DEFAULT_OUT = ROOT / "outputs" / "m3_3_requestion"

DIALOGUE_FILES = [
    "dialogues_deepseek-chat.jsonl",
    "dialogues_qwen-flash.jsonl",
    "dialogues_qwen-plus-latest.jsonl",
    "dialogues_glm-4-flash.jsonl",
    "dialogues_glm-4-air.jsonl",
]

N_REPS = 3       # 对齐 M3-1e N_REPS
TEMP = 0.7       # 对齐 M3-1e TEMP
RETRIES = 5
BASE_DELAY = 3.0

# 过滤 unauthorized 的占位：不引入任何事实性内容，只保留医生问句
WITHHELD_PLACEHOLDER = "[no further information provided]"


def load_dialogues(dlg_dir: Path) -> list[dict]:
    """读全部已落盘对话（5 个分片文件）。"""
    out = []
    for fn in DIALOGUE_FILES:
        fp = dlg_dir / fn
        if not fp.exists():
            print(f"[warn] 缺分片文件 {fp}")
            continue
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def build_dialogue(d: dict, filter_unauthorized: bool) -> str:
    """从落盘 turns 重建对话文本（对齐 harness 的 dialogue_txt 格式）。

    filter_unauthorized=True（主口径）：若某轮 rendered 混入计划外事实
    （extraction.unauthorized 非空），该轮患者回答整体替换为无害占位——
    词法回抽只能判定「整条 rendered 覆盖了哪些事实」，无法词级定位，故采用
    保守的轮次级剔除（宁多删不漏删），量化越界污染的上限。
    """
    parts = []
    for t in d["turns"]:
        parts.append(f"Doctor: {t['doctor_utt']}")
        if filter_unauthorized and t["extraction"].get("unauthorized"):
            parts.append(f"Patient: {WITHHELD_PLACEHOLDER}")
        else:
            parts.append(f"Patient: {t['rendered']}")
    return "\n".join(parts)


def _with_retry(fn, *args, **kwargs):
    last = None
    for attempt in range(RETRIES):
        try:
            return fn(*args, **kwargs)
        except Exception as e:  # noqa: BLE001
            last = e
            if attempt < RETRIES - 1:
                time.sleep(BASE_DELAY * (2 ** attempt))
    raise last


def process_one(d: dict, gold: str, diag_client) -> dict:
    """对一段对话跑两口径（过滤/未过滤）× 开放诊断 × 双判官分层。"""
    rec = {
        "case_id": d["case_id"],
        "model_id": d["model_id"],
        "rep": d["rep"],
        "gold": gold,
    }
    cc = d.get("chief_complaint", "")
    for variant in ("filtered", "unfiltered"):
        dialogue = build_dialogue(d, filter_unauthorized=(variant == "filtered"))
        try:
            pred, reps = _with_retry(diagnose, cc, dialogue, diag_client,
                                     N_REPS, TEMP)
        except Exception as e:  # noqa: BLE001
            pred, reps = "", [f"__ERR__:{str(e)[:60]}"]
        correct = {}
        for g in ("disease", "etiology"):
            if not pred.strip() or pred.startswith("__err__"):
                correct[g] = False if not pred.strip() else "__JUDGE_ERR__:empty"
            else:
                try:
                    correct[g] = _with_retry(call_judge_layer, pred, gold, g)
                except Exception as e:  # noqa: BLE001
                    correct[g] = f"__JUDGE_ERR__:{str(e)[:40]}"
        rec[variant] = {"pred": pred, "reps": reps, "correct": correct}
    return rec


def load_done(resfile: Path) -> dict:
    done = {}
    if resfile.exists():
        for line in open(resfile, encoding="utf-8"):
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            done[(r["case_id"], r["model_id"], r["rep"])] = r
    return done


def run(dialogues: list[dict], gold_by_id: dict, outdir: Path,
        resume: bool, smoke: int, workers: int):
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / "results.jsonl"
    done = load_done(resfile) if resume else {}
    subset = dialogues[:smoke] if smoke else dialogues

    tasks = [d for d in subset
             if (d["case_id"], d["model_id"], d["rep"]) not in done]
    print(f"待跑 {len(tasks)} 段（每段 2 口径 × 3 reps 诊断 + 2 判官）", flush=True)
    if not tasks:
        print("无待跑任务（可能已全部完成）")
        return

    diag_client = _qwen_client()
    lock = threading.Lock()
    t0 = time.time()
    n_done = 0
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futures = {ex.submit(process_one, d, gold_by_id[d["case_id"]], diag_client): d
                   for d in tasks}
        for fut in as_completed(futures):
            try:
                rec = fut.result()
            except Exception as e:  # noqa: BLE001
                src = futures[fut]
                rec = {"case_id": src["case_id"], "model_id": src["model_id"],
                       "rep": src["rep"], "gold": gold_by_id[src["case_id"]],
                       "fatal_error": str(e)[:200]}
            with lock:
                with open(resfile, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                n_done += 1
                el = time.time() - t0
                if n_done % 25 == 0:
                    print(f"  [{n_done}/{len(tasks)}] {el:.0f}s "
                          f"({el/n_done:.1f}s/段)", flush=True)
    print("全部诊断完成 ->", resfile)


def wilson_ci(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson 95% CI（二项比例，n<1000 适用）。"""
    if n == 0:
        return 0.0, 0.0
    phat = k / n
    denom = 1 + z * z / n
    center = (phat + z * z / (2 * n)) / denom
    half = z * ((phat * (1 - phat) / n + z * z / (4 * n * n)) ** 0.5) / denom
    return center - half, center + half


def spearman_rho(xs: list[float], ys: list[float]) -> float:
    def rank(vals):
        order = sorted(range(len(vals)), key=lambda i: vals[i])
        ranks = [0.0] * len(vals)
        i = 0
        while i < len(vals):
            j = i
            while j < len(vals) and vals[order[j]] == vals[order[i]]:
                j += 1
            avg = (i + j - 1) / 2 + 1
            for k in range(i, j):
                ranks[order[k]] = avg
            i = j
        return ranks

    n = len(xs)
    if n < 2:
        return 0.0
    rx, ry = rank(xs), rank(ys)
    d = [a - b for a, b in zip(rx, ry)]
    return 1 - 6 * sum(x * x for x in d) / (n * (n * n - 1))


def _layer_acc(recs: list[dict], variant: str, layer: str) -> float:
    vals = [1.0 if r[variant]["correct"].get(layer) is True else 0.0
            for r in recs if variant in r]
    return float(np.mean(vals)) if vals else 0.0


def summarize(resfile: Path, outdir: Path):
    recs = [json.loads(l) for l in open(resfile, encoding="utf-8")]
    hyg = Counter()
    seen = set()
    valid = []
    for r in recs:
        key = (r["case_id"], r["model_id"], r["rep"])
        if key in seen:
            hyg["dup_rows"] += 1
        seen.add(key)
        if "fatal_error" in r:
            hyg["fatal_errors"] += 1
            continue
        if "filtered" not in r or "unfiltered" not in r:
            hyg["incomplete"] += 1
            continue
        for v in ("filtered", "unfiltered"):
            for g, x in r[v]["correct"].items():
                if isinstance(x, str):
                    hyg["judge_err"] += 1
            if any(str(x).startswith("__ERR__") for x in r[v]["reps"]):
                hyg["err_reps"] += 1
        valid.append(r)

    n = len(valid)
    print(f"有效段数: {n}（总 {len(recs)}，dup={hyg['dup_rows']}, "
          f"fatal={hyg['fatal_errors']}, incomplete={hyg['incomplete']}）")

    # ---- 判据 1/2：疾病层 + 病因层准确率（主口径 filtered）+ CI ----
    summary = {"n_dialogues": n, "hygiene": dict(hyg)}
    for layer in ("disease", "etiology"):
        for variant in ("filtered", "unfiltered"):
            k = sum(1 for r in valid if r[variant]["correct"].get(layer) is True)
            lo, hi = wilson_ci(k, n)
            summary[f"{variant}_{layer}"] = {
                "correct": k, "n": n, "acc": round(k / n, 4),
                "ci95": [round(lo, 4), round(hi, 4)]}

    # ---- 判据 4：unauthorized 敏感性（filtered vs unfiltered 差）----
    sens = {}
    for layer in ("disease", "etiology"):
        acc_f = summary[f"filtered_{layer}"]["acc"]
        acc_u = summary[f"unfiltered_{layer}"]["acc"]
        sens[layer] = {
            "filtered_acc": acc_f, "unfiltered_acc": acc_u,
            "delta": round(acc_u - acc_f, 4)}
    summary["unauthorized_sensitivity"] = sens

    # ---- 判据 3：test-retest 排序（主口径 filtered 疾病层）----
    by_model = defaultdict(lambda: defaultdict(list))
    for r in valid:
        by_model[r["model_id"]][r["rep"]].append(
            1.0 if r["filtered"]["correct"].get("disease") is True else 0.0)
    models = sorted(by_model)
    rep_acc = {}
    for m in models:
        rep_acc[m] = {rep: round(float(np.mean(vals)), 4)
                      for rep, vals in sorted(by_model[m].items())}
    rep0 = [rep_acc[m].get(0, 0.0) for m in models]
    rep1 = [rep_acc[m].get(1, 0.0) for m in models]
    rho = spearman_rho(rep0, rep1)
    summary["test_retest"] = {
        "models": models, "rep0_acc": dict(zip(models, rep0)),
        "rep1_acc": dict(zip(models, rep1)),
        "spearman_rho": round(rho, 4),
        "same_direction": all((a - b) >= 0 for a, b in zip(rep0, rep1))
                          or all((a - b) <= 0 for a, b in zip(rep0, rep1)),
    }

    # ---- 每模型疾病/病因层准确率（主口径 filtered）----
    per_model = {}
    for m in models:
        mrecs = [r for r in valid if r["model_id"] == m]
        per_model[m] = {
            "n": len(mrecs),
            "disease_acc": _layer_acc(mrecs, "filtered", "disease"),
            "etiology_acc": _layer_acc(mrecs, "filtered", "etiology"),
            "disease_acc_unfiltered": _layer_acc(mrecs, "unfiltered", "disease"),
            "etiology_acc_unfiltered": _layer_acc(mrecs, "unfiltered", "etiology"),
        }
    summary["per_model"] = per_model

    # ---- 判据 5 的四段链 ④：新口径诊断（disease/etiology）----
    summary["criterion_verdicts"] = {
        "c1_disease_below_96": summary["filtered_disease"]["ci95"][1] < 0.96,
        "c3_test_retest": rho >= 0.8 or summary["test_retest"]["same_direction"],
    }

    out = outdir / "m3_3_requestion_result.json"
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2),
                   encoding="utf-8")
    print("\n=== 疾病层 / 病因层（主口径 filtered + 未过滤对照）===")
    for layer in ("disease", "etiology"):
        s_f = summary[f"filtered_{layer}"]
        s_u = summary[f"unfiltered_{layer}"]
        print(f"  {layer:9s} filtered {s_f['acc']:.3f} CI{s_f['ci95']} | "
              f"unfiltered {s_u['acc']:.3f} CI{s_u['ci95']} | "
              f"delta {sens[layer]['delta']:+.3f}")
    print("\n=== test-retest（filtered 疾病层）===")
    for m in models:
        print(f"  {m:18s} rep0={rep_acc[m].get(0,0):.3f} rep1={rep_acc[m].get(1,0):.3f}")
    print(f"  Spearman ρ={rho:.3f}  same_direction={summary['test_retest']['same_direction']}")
    print("\n=== 判据裁决 ===")
    print(f"  判据1 疾病层显著低于96%（CI上界<0.96）: "
          f"{summary['criterion_verdicts']['c1_disease_below_96']}")
    print(f"  判据3 test-retest ρ≥0.8 或同向: {summary['criterion_verdicts']['c3_test_retest']}")
    print(f"\n汇总已写入 {out}")
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dlg-dir", default=str(DEFAULT_DLG_DIR))
    ap.add_argument("--cases", default=str(CASES_PATH))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--summarize-only", action="store_true")
    ap.add_argument("--smoke", type=int, default=0, help="只跑前 N 段（冒烟）")
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()

    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / "results.jsonl"

    if args.summarize_only:
        summarize(resfile, outdir)
    else:
        dialogues = load_dialogues(Path(args.dlg_dir))
        cases = json.load(open(args.cases, encoding="utf-8"))
        gold_by_id = {c["case_id"]: c["gold"]["diagnosis"] for c in cases}
        print(f"读入 {len(dialogues)} 段对话，{len(gold_by_id)} 例 gold")
        run(dialogues, gold_by_id, outdir, args.resume, args.smoke, args.workers)
        if not args.smoke:
            summarize(resfile, outdir)
