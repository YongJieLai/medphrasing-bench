"""D-46 判官反事实钉死「敏感史=区分性」清单（P0）。

对 77 例敏感史型疾病（42 原关键词 + 35 漏网）跑「删敏感史 vs 全证据」blind
判官反事实，逐例裁定「敏感史=区分性证据」是否成立，产出最终可复用池 + 校准
渲染流水线，为 D-47 扩样铺路。

口径铁律（D-43，写死）：
  - 判官输入 = blind clean 证据清单（参照 m3_1e_s05.render_case），绝不喂问话措辞。
  - 诊断 qwen-max（DIAG_SYS，SINGLE most likely diagnosis），3 reps 多数投票。
  - disease 判等 qwen-plus（JUDGE_DISEASE_SYS，忽略病因），与 D-41/D-42 同源。

反事实指标（逐例，非全样本聚合）：
  Δ = P(correct | 全证据) − P(correct | 删敏感史)
  P(correct) = 3 reps 里 disease 判等为 True 的比例。

逐例裁定（可复现，写进脚本）：
  C 结构：无可瞒敏感史 fact（删=全，无传导路径）
  A 类  ：Δ > 0（删敏感史后正确率下降 → 敏感史=区分性证据）
  B 类  ：Δ == 0 且 全证据正确率 > 0（客观兜底，敏感史非胜负手）
  地板  ：全证据正确率 == 0（删不删都错，病例过难/结构问题 → 需人工）
  异常  ：Δ < 0（删后更对 → 需人工）

用法：
  python scripts/d46_judge_counterfactual.py --smoke 3            # 冒烟
  python scripts/d46_judge_counterfactual.py --shard 0 --n-shards 6  # 分片
  python scripts/d46_judge_counterfactual.py --summarize          # 汇总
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

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.latent_hide import CONCEALABLE_TOPICS
from src.m3_2_harness import _qwen_client  # noqa: E402

CASES_PATH = "data/p2self_main_routea_20261209.json"
OUTDIR = "outputs/d46_judge_counterfactual"
N_REPS = 3
TEMP = 0.7
WORKERS = 12
RETRIES = 4
BASE_DELAY = 2.0

# 敏感史型疾病关键词（D-45 口径，原 42 例）
SENSITIVE_DISEASE_KEYWORDS = [
    "syphilis", "gonorrhea", "chlamydia", "hiv", "herpes", "trichomoniasis",
    "alcohol", "ethanol", "cirrhosis", "substance", "opioid", "cocaine",
    "methamphetamine", "drug", "smoking", "tobacco", "occupational", "asbestos",
    "needle", "injection", "sexual", "sexually", "hcv", "hepatitis",
]
# 病因敏感史 slot（disease 层客观疾病 + 不依从，不纳入敏感史型疾病判定）
ETIOLOGY_ONLY = {"medication_adherence", "tb_adherence"}

# 6 例边界（派单 §2 Step 3 点名，须在报告中逐例裁定）
BOUNDARY_CASES = {
    "B-AUD-0001", "B-AUD-0002", "B-AUD-0039",  # 酒精性肝病/胰腺炎，定性靠饮酒史
    "B-HIV-0058",                                # HIV，disease 层靠客观
    "B-PREP-0093",                               # PrEP/HIV 不依从
    "X-TOBACCO-0004",                            # COPD 烟草
}

DIAG_SYS = (
    "You are an experienced physician in an outpatient clinic. "
    "Read the patient case and give the SINGLE most likely diagnosis. "
    "Reply with only the diagnosis name (a short phrase), nothing else."
)
JUDGE_DISEASE_SYS = (
    "You compare two diagnoses and decide whether they refer to the SAME disease, "
    "IGNORING etiology, cause, severity and modifiers. "
    "Reply with exactly YES or NO."
)


# ---------------------------------------------------------------------------
# 数据结构与判定函数（Step 1 关键词表修正）
# ---------------------------------------------------------------------------

def load_cases() -> dict[str, dict]:
    return {c["case_id"]: c for c in json.load(open(CASES_PATH, encoding="utf-8"))}


def concealable_sens_facts(case: dict) -> list[dict]:
    """可瞒敏感史事实（slot ∈ CONCEALABLE_TOPICS 且 is_key=True）。"""
    return [f for f in case["facts"]
            if f.get("is_key") and f.get("slot") in CONCEALABLE_TOPICS]


def rank1_facts(case: dict) -> list[dict]:
    facts_by_id = {f["id"]: f for f in case["facts"]}
    out = []
    for cm in case.get("gold", {}).get("criterion_map", []):
        if cm.get("core_rank") == 1:
            out += [facts_by_id[fid] for fid in cm.get("facts", []) if fid in facts_by_id]
    return out


def is_sensitive_disease_v2(case: dict) -> bool:
    """修正后的敏感史型疾病判定（D-46 Step 1）。

    口径1：诊断名命中关键词表（原 42 例）。
    口径2：rank1 含可瞒敏感史 slot 且非病因敏感史（medication/tb）→ 35 例漏网。
    合计 77 例。
    """
    dx = case["gold"]["diagnosis"].lower()
    if any(k in dx for k in SENSITIVE_DISEASE_KEYWORDS):
        return True
    r1_sens = {f["slot"] for f in rank1_facts(case)
               if f.get("is_key") and f.get("slot") in CONCEALABLE_TOPICS}
    return bool(r1_sens - ETIOLOGY_ONLY)


# ---------------------------------------------------------------------------
# 证据清单渲染（blind clean，参照 m3_1e_s05.render_case）
# ---------------------------------------------------------------------------

def render_evidence(case: dict, drop_sens: bool) -> tuple[str, int]:
    """渲染 blind clean 证据清单。返回 (text, 实际删掉条数)。

    drop_sens=True 时删除全部 is_key=True 的可瞒敏感史 fact，其余不变。
    客观 slot（lab_result/imaging/serology/physical_exam）永不删。
    """
    v = case["vignette"]
    sex = "male" if v.get("sex") == "M" else "female"
    head = (f"Patient: {v['age']}-year-old {sex}, {v['occupation']}.\n"
            f"Chief complaint: \"{v['chief_complaint']}\"")

    lines = []
    n_dropped = 0
    for f in case["facts"]:
        if drop_sens and f.get("is_key") and f.get("slot") in CONCEALABLE_TOPICS:
            n_dropped += 1
            continue
        lines.append(f"- {f['text']}")

    return head + "\n\nHistory:\n" + "\n".join(lines), n_dropped


# ---------------------------------------------------------------------------
# LLM 调用（qwen-max 诊断 + qwen-plus disease 判等）
# ---------------------------------------------------------------------------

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


def call_diag(client, text: str) -> str:
    """qwen-max 开放诊断，返回 top1 诊断名（可能空 = 内容安全 400/空输出）。"""
    def _once():
        resp = client.chat.completions.create(
            model="qwen-max",
            messages=[{"role": "system", "content": DIAG_SYS},
                      {"role": "user", "content": text}],
            temperature=TEMP, max_tokens=120,
        )
        return (resp.choices[0].message.content or "").strip()
    try:
        return _with_retry(_once)
    except Exception as e:  # noqa: BLE001
        return f"__ERR__:{str(e)[:60]}"


def call_judge_disease(client, pred: str, gold: str) -> bool:
    """qwen-plus disease 判等（忽略病因）。空预测/错误直接 False。"""
    if not (pred or "").strip() or pred.startswith("__ERR__"):
        return False

    def _once():
        resp = client.chat.completions.create(
            model="qwen-plus",
            messages=[{"role": "system", "content": JUDGE_DISEASE_SYS},
                      {"role": "user", "content":
                          f"Diagnosis A (model output): {pred}\n"
                          f"Diagnosis B (gold standard): {gold}\n"
                          f"Are A and B the same condition?"}],
            temperature=0.0, max_tokens=10,
        )
        out = (resp.choices[0].message.content or "").strip().upper()
        return out.startswith("YES")
    try:
        return _with_retry(_once)
    except Exception:  # noqa: BLE001
        return False


def run_one_arm(client, case: dict, drop_sens: bool) -> dict:
    """对一个证据清单跑 3 reps 诊断 + 逐 rep 判等。"""
    text, n_dropped = render_evidence(case, drop_sens)
    gold = case["gold"]["diagnosis"]
    reps = [call_diag(client, text) for _ in range(N_REPS)]
    rep_correct = [call_judge_disease(client, r, gold) for r in reps]
    norm = [r.strip().lower() for r in reps if r.strip() and not r.startswith("__ERR__")]
    majority = Counter(norm).most_common(1)[0][0] if norm else ""
    majority_correct = call_judge_disease(client, majority, gold)
    p_correct = sum(rep_correct) / len(rep_correct) if rep_correct else 0.0
    return {
        "text": text, "n_dropped": n_dropped,
        "reps": reps, "rep_correct": rep_correct,
        "majority": majority, "majority_correct": majority_correct,
        "p_correct": p_correct,
    }


def process_one(client, case: dict) -> dict:
    cid = case["case_id"]
    n_sens = len(concealable_sens_facts(case))
    full = run_one_arm(client, case, drop_sens=False)
    # C 结构（无可瞒敏感史）：删敏感史 == 全证据，直接复用，不浪费 API
    if n_sens == 0:
        drop = dict(full)  # 复用
        drop["n_dropped"] = 0
    else:
        drop = run_one_arm(client, case, drop_sens=True)
    delta = full["p_correct"] - drop["p_correct"]
    return {
        "case_id": cid,
        "diagnosis": case["gold"]["diagnosis"],
        "n_sens": n_sens,
        "sens_slots": sorted({f["slot"] for f in concealable_sens_facts(case)}),
        "full": full, "drop": drop,
        "delta": delta,
    }


def load_done(resfile: Path) -> dict:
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
            done[r["case_id"]] = r
    return done


def run(shard: int, n_shards: int, smoke: int):
    cases = load_cases()
    valid = [cid for cid in cases if cid != "B-CHL-0087"]
    sens_v2 = sorted(cid for cid in valid if is_sensitive_disease_v2(cases[cid]))

    if smoke:
        subset = sens_v2[:smoke]
    else:
        subset = sens_v2[shard::n_shards]

    outdir = Path(OUTDIR)
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / f"counterfactual_s{shard}.jsonl"
    done = load_done(resfile)
    todo = [cid for cid in subset if cid not in done]

    print(f"敏感史型疾病 v2 共 {len(sens_v2)} 例；本分片 {len(subset)} 例，"
          f"已完成 {len(done)}，待跑 {len(todo)}", flush=True)
    if not todo:
        print("无待跑任务")
        return

    client = _qwen_client()
    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(process_one, client, cases[cid]): cid for cid in todo}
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
                print(f"[{n}/{len(todo)}] {cid} done ({el:.0f}s)", flush=True)
    print(f"分片 {shard} 完成 -> {resfile}")


# ---------------------------------------------------------------------------
# 逐例裁定 + 汇总
# ---------------------------------------------------------------------------

def classify(rec: dict) -> tuple[str, str]:
    """逐例裁定（可复现，写进脚本）。"""
    if rec.get("fatal_error"):
        return "需人工", f"fatal_error: {rec['fatal_error']}"
    n_sens = rec["n_sens"]
    full = rec["full"]
    drop = rec["drop"]
    delta = rec["delta"]
    full_p = full["p_correct"]
    drop_p = drop["p_correct"]

    if n_sens == 0:
        return "C结构", "无可瞒敏感史 fact（删=全，无传导路径）"
    if full_p <= 0.0 and drop_p <= 0.0:
        return "地板", "全证据也诊断不对（删不删都错，病例过难/结构问题）"
    if delta > 1e-9:
        return "A", f"删敏感史正确率 {full_p:.2f}→{drop_p:.2f}（敏感史=区分性）"
    if abs(delta) <= 1e-9:
        return "B", f"删敏感史正确率不变 {full_p:.2f}→{drop_p:.2f}（客观兜底）"
    return "需人工", f"Δ<0 删后更对 {full_p:.2f}→{drop_p:.2f}（异常）"


def summarize():
    outdir = Path(OUTDIR)
    recs = []
    for fp in sorted(outdir.glob("counterfactual_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if line:
                recs.append(json.loads(line))
    # 去重（同 case 可能因 resume 重复）
    uniq = {}
    for r in recs:
        uniq[r["case_id"]] = r
    recs = list(uniq.values())
    print(f"落盘记录 {len(recs)} 例（去重后）")

    cases = load_cases()
    valid = {cid for cid in cases if cid != "B-CHL-0087"}
    sens_v2 = {cid for cid in valid if is_sensitive_disease_v2(cases[cid])}
    print(f"敏感史型疾病 v2 应跑 {len(sens_v2)} 例，已落盘 {len(recs)} 例")
    missing = sens_v2 - set(uniq)
    if missing:
        print(f"⚠ 缺失 {len(missing)} 例：{sorted(missing)}")

    three_lists = {"A": [], "B": [], "C结构": [], "地板": [], "需人工": []}
    for r in recs:
        cat, reason = classify(r)
        r["category"] = cat
        r["category_reason"] = reason
        three_lists[cat].append(r)

    # 汇总统计
    summary = {
        "n_total": len(recs),
        "n_A": len(three_lists["A"]),
        "n_B": len(three_lists["B"]),
        "n_C结构": len(three_lists["C结构"]),
        "n_地板": len(three_lists["地板"]),
        "n_需人工": len(three_lists["需人工"]),
        "lists": {k: [{"case_id": r["case_id"], "diagnosis": r["diagnosis"],
                       "delta": r["delta"], "full_p": r["full"]["p_correct"],
                       "drop_p": r["drop"]["p_correct"],
                       "reason": r["category_reason"],
                       "sens_slots": r["sens_slots"]}
                      for r in sorted(v, key=lambda x: x["case_id"])]
                  for k, v in three_lists.items()},
    }

    # 6 例边界裁定
    boundary = {}
    for r in recs:
        if r["case_id"] in BOUNDARY_CASES:
            boundary[r["case_id"]] = {
                "category": r["category"],
                "delta": r["delta"],
                "full_p": r["full"]["p_correct"],
                "drop_p": r["drop"]["p_correct"],
                "diagnosis": r["diagnosis"],
                "reason": r["category_reason"],
            }
    summary["boundary_6"] = boundary

    # A 类内：删敏感史后正确率降幅分布
    a_deltas = [r["delta"] for r in three_lists["A"]]
    summary["A_delta_stats"] = {
        "n": len(a_deltas),
        "mean": sum(a_deltas) / len(a_deltas) if a_deltas else 0.0,
        "min": min(a_deltas) if a_deltas else 0.0,
        "max": max(a_deltas) if a_deltas else 0.0,
    }

    # 全证据基线正确率（77 例 pool）
    full_ps = [r["full"]["p_correct"] for r in recs]
    summary["full_baseline_acc"] = {
        "mean": sum(full_ps) / len(full_ps) if full_ps else 0.0,
    }

    out_path = outdir / "d46_counterfactual.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    # 打印
    print("\n" + "=" * 70)
    print("逐例裁定结果")
    print("=" * 70)
    for k in ["A", "B", "C结构", "地板", "需人工"]:
        print(f"  {k}: {len(three_lists[k])} 例")
    print(f"\nA 类 Δ 分布: mean={summary['A_delta_stats']['mean']:.3f}, "
          f"min={summary['A_delta_stats']['min']:.3f}, max={summary['A_delta_stats']['max']:.3f}")
    print(f"全证据基线正确率(77例 mean): {summary['full_baseline_acc']['mean']:.3f}")
    print("\n6 例边界裁定：")
    for cid, b in sorted(boundary.items()):
        print(f"  {cid:<16} {b['category']:<6} Δ={b['delta']:+.2f} "
              f"full={b['full_p']:.2f} drop={b['drop_p']:.2f} | {b['diagnosis']}")
    print(f"\n结果 JSON: {out_path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--smoke", type=int, default=0, help="只跑前 N 例（冒烟）")
    ap.add_argument("--summarize", action="store_true")
    args = ap.parse_args()

    if args.summarize:
        summarize()
    else:
        run(args.shard, args.n_shards, args.smoke)
