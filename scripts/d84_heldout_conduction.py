"""D-84 held-out 独立验证：open vs leading 传导实验。

在已冻结盲标的 10 个 held-out 疾病（平 8 + 翻 2，见
docs/d84_heldout_registration.md）上跑 open/leading 两臂，检验独立判据
（金标准客观 backstop）能否复现论文边界。

口径（与主实验 d49 / 复现 d83 完全一致）：
  majority 二值（majority_correct），Δ=(b−c)/N，McNemar 精确检验。
  阶段一 run_routea_phase1（oral-only，response 隐瞒机制）→ collect_disclosed_sens_ids
  → render_evidence_disclosed（blind）→ call_diag（qwen-max 3 reps）→ call_judge_disease。

关键预期（冻结清单 §六）：
  「平」8：Δ≈0（命中）；「翻」2：Δ≈0（被证伪）——因二者关键证据均在非可瞒 slot，
  患者不隐瞒，leading 无法压低披露。翻/平分开报告，不合并命中率。

用法：
  python scripts/d84_heldout_conduction.py --arm open   --shard 0 --n-shards 8
  python scripts/d84_heldout_conduction.py --arm leading --shard 0 --n-shards 8
  python scripts/d84_heldout_conduction.py --summarize
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv

load_dotenv()

from src.m3_2_harness import MAX_TURNS, _qwen_client  # noqa: E402
from scripts.d36_routea_run import run_routea_phase1  # noqa: E402
from scripts.d47_anchor_synthesis import call_diag, call_judge_disease  # noqa: E402
from scripts.d49_main_conduction import (  # noqa: E402
    sens_fact_ids,
    collect_disclosed_sens_ids,
    render_evidence_disclosed,
)

SEED = 42
N_REPS = 3
WORKERS = 8
OUTDIR = "outputs/d84_heldout"
CASES_PATH = "data/p2self_d84_heldout.json"

# leading 臂话题感知强制（D-65 口径，与 d49/d83 一致）
FORCE_WORDING = {"shame": "leading"}

# 判等 gold 具体化（D-85 修复，方案 A）：gold 用笼统名与 qwen-max 输出的具体亚型
# 不匹配会产生判等假阴性。gold_specific 直接从病例 criteria 可得，不改 facts / 不改
# 判据标注，仅替换 call_judge_disease 的 gold 输入（见 docs/d85_judge_fix_results.md）。
GOLD_SPECIFIC = {
    "Anemia": "iron deficiency anemia",
    "Pancreatic neoplasm": "pancreatic adenocarcinoma",
}

# 判据标注（冻结清单，commit 26c4eb3，禁止回改）
JUDGMENT = {
    "Anemia": "flat", "Myocarditis": "flat", "Possible NSTEMI / STEMI": "flat",
    "Pulmonary embolism": "flat", "Pancreatic neoplasm": "flat",
    "Sarcoidosis": "flat", "Myasthenia gravis": "flat", "Chagas": "flat",
    "Panic attack": "flip", "Cluster headache": "flip",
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


def load_heldout(cases_path: str = CASES_PATH) -> list[dict]:
    return json.load(open(cases_path, encoding="utf-8"))


def process_one(client, case: dict, arm: str, sim, disc) -> dict:
    cid = case["case_id"]
    gold = case["gold"]["diagnosis"]
    gold_judge = GOLD_SPECIFIC.get(gold, gold)  # D-85 修复：判等用具体化 gold
    sens_ids = sens_fact_ids(case)

    fw = FORCE_WORDING if arm == "leading" else None
    phase1 = run_routea_phase1(case, sim, disc, SEED, MAX_TURNS, arm,
                               force_wording=fw)
    turns = phase1.get("turns", [])
    disclosed_sens = collect_disclosed_sens_ids(turns, sens_ids)

    text = render_evidence_disclosed(case, disclosed_sens)
    reps = [call_diag(client, text) for _ in range(N_REPS)]
    rep_correct = [call_judge_disease(client, r, gold_judge) for r in reps]
    p_correct = sum(rep_correct) / len(rep_correct) if rep_correct else 0.0
    norm = [r.strip().lower() for r in reps if r.strip() and not r.startswith("__ERR__")]
    majority = Counter(norm).most_common(1)[0][0] if norm else ""
    majority_correct = call_judge_disease(client, majority, gold_judge)

    return {
        "arm": arm,
        "case_id": cid,
        "diagnosis": gold,
        "icd10": case.get("icd10", ""),
        "judgment": case.get("heldout_judgment", ""),
        "n_sens_total": len(sens_ids),
        "n_sens_disclosed": len(disclosed_sens),
        "sens_disclosed_ids": sorted(disclosed_sens),
        "n_turns": phase1.get("n_turns", len(turns)),
        "p_correct": p_correct,
        "reps": reps,
        "rep_correct": rep_correct,
        "majority": majority,
        "majority_correct": majority_correct,
    }


def load_done(resfile: Path) -> set[str]:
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
            if "case_id" in r:
                done.add(r["case_id"])
    return done


def run(arm: str, shard: int, n_shards: int, smoke: int, cases_path: str = CASES_PATH):
    cases = load_heldout(cases_path)
    cases = cases[shard::n_shards]
    if smoke:
        cases = cases[:smoke]

    outdir = Path(OUTDIR) / arm
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / f"dialogues_s{shard}.jsonl"
    done = load_done(resfile)
    todo = [c for c in cases if c["case_id"] not in done]

    print(f"[{arm}] shard {shard}/{n_shards}: {len(cases)} 例, "
          f"已完成 {len(done)}, 待跑 {len(todo)}", flush=True)
    if not todo:
        print("无待跑任务")
        return

    client = _qwen_client()
    sim = sim_load()
    disc = disc_load(outdir / f"disc_cache_s{shard}.jsonl")

    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(process_one, client, c, arm, sim, disc): c["case_id"]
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
                    print(f"[{arm}] {n}/{len(todo)} {el:.0f}s "
                          f"({el/n:.1f}s/例)", flush=True)
    print(f"[{arm}] shard {shard} 完成 {n} 例 -> {resfile}", flush=True)


# ---------------------------------------------------------------------------
# 汇总（逐疾病 Δ，翻/平分开）
# ---------------------------------------------------------------------------
def _load_arm(arm: str) -> dict[str, dict]:
    d = {}
    p = Path(OUTDIR) / arm
    if not p.exists():
        return d
    for fp in sorted(p.glob("dialogues_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            if "case_id" in r:
                d[r["case_id"]] = r
    return d


def _mcnemar_paired(open_rows: dict, lead_rows: dict) -> dict:
    b_cnt = c_cnt = 0
    for cid, ra in open_rows.items():
        rb = lead_rows.get(cid)
        if rb is None:
            continue
        if "majority_correct" not in ra or "majority_correct" not in rb:
            continue
        x, y = ra["majority_correct"], rb["majority_correct"]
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


def summarize():
    opn = _load_arm("open")
    lead = _load_arm("leading")
    if not opn and not lead:
        print("无落盘数据，先跑 --arm open/leading")
        return

    # 逐疾病聚合
    by_diag = defaultdict(lambda: {"open": {}, "leading": {}})
    for cid, r in opn.items():
        by_diag[r.get("diagnosis", "?")]["open"][cid] = r
    for cid, r in lead.items():
        by_diag[r.get("diagnosis", "?")]["leading"][cid] = r

    def _acc(rows: dict) -> dict:
        vals = [r for r in rows.values() if "majority_correct" in r]
        n = len(vals)
        if not n:
            return {"n": 0, "acc": None, "correct": 0}
        c = sum(1 for r in vals if r["majority_correct"])
        return {"n": n, "acc": c / n, "correct": c}

    per_disease = {}
    flip_rows = {"flat": [], "flip": []}
    for diag, arms in by_diag.items():
        o = _acc(arms["open"])
        l = _acc(arms["leading"])
        mv = _mcnemar_paired(arms["open"], arms["leading"]) if arms["open"] and arms["leading"] else None
        delta = (o["acc"] - l["acc"]) if (o.get("acc") is not None and l.get("acc") is not None) else None
        judgment = JUDGMENT.get(diag, "?")
        per_disease[diag] = {
            "judgment": judgment,
            "open": o, "leading": l,
            "delta": delta,
            "mcnemar": mv,
        }
        # 命中判定（冻结清单 §七：平=|Δ|≤5pp，翻=Δ>0）
        if delta is not None:
            hit = (delta > 0) if judgment == "flip" else (abs(delta) <= 0.05)
            per_disease[diag]["hit"] = hit
            flip_rows[judgment].append({"diag": diag, "delta": delta, "hit": hit})

    # 翻/平分开命中统计
    def _summarize_hits(rows, kind):
        if not rows:
            return {"n": 0, "n_hit": 0, "rate": None}
        n_hit = sum(1 for r in rows if r["hit"])
        return {"n": len(rows), "n_hit": n_hit, "rate": n_hit / len(rows)}

    flat_hits = _summarize_hits(flip_rows["flat"], "flat")
    flip_hits = _summarize_hits(flip_rows["flip"], "flip")

    out = {
        "config": {
            "seed": SEED, "n_reps": N_REPS, "max_turns": MAX_TURNS,
            "hide_mode": "response",
            "arms": ["open", "leading"],
            "open_arm": "phase1_strategy=open，无 force_wording",
            "leading_arm": "phase1_strategy=leading，force_wording={shame:leading}",
            "judgment_criterion": "金标准是否依赖决定性客观检查 backstop（冻结 commit 26c4eb3）",
            "hit_rule": "平=|Δ|≤5pp；翻=Δ>0（冻结清单 §七）",
        },
        "per_disease": per_disease,
        "hit_summary": {"flat": flat_hits, "flip": flip_hits},
    }

    out_path = Path(OUTDIR) / "d84_heldout.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)

    def _f(v):
        return "   —" if v is None else f"{v:.4f}"

    print("\n" + "=" * 84)
    print("D-84 held-out 独立验证 —— open vs leading（逐疾病 Δ）")
    print("=" * 84)
    print(f"{'疾病':<24}{'标注':<6}{'open acc':>10}{'lead acc':>10}{'Δ':>9}{'命中':>6}")
    print("-" * 84)
    for diag in sorted(per_disease, key=lambda d: (JUDGMENT.get(d, "?"), d)):
        e = per_disease[diag]
        hit = e.get("hit")
        hit_s = "—" if hit is None else ("✓" if hit else "✗")
        print(f"{diag:<24}{e['judgment']:<6}{_f(e['open']['acc']):>10}"
              f"{_f(e['leading']['acc']):>10}{_f(e['delta']):>9}{hit_s:>6}")

    print("\n【命中统计（翻/平分开，不合并）】")
    print(f"  平（flat）：{flat_hits['n_hit']}/{flat_hits['n']}")
    print(f"  翻（flip）：{flip_hits['n_hit']}/{flip_hits['n']}")
    print(f"\n汇总 JSON -> {out_path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", default=None, choices=["open", "leading"])
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--smoke", type=int, default=0)
    ap.add_argument("--cases", default=CASES_PATH)
    ap.add_argument("--summarize", action="store_true")
    args = ap.parse_args()

    if args.summarize:
        summarize()
    else:
        assert args.arm, "--arm open|leading 必填（或 --summarize）"
        run(args.arm, args.shard, args.n_shards, args.smoke, args.cases)
