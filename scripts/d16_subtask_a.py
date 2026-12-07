"""D-20261204-16 子任务 A 冒烟：定向敏感话题问诊，测「诱导披露」。

目标（派单 §1）：在「定向敏感话题问诊」容器里验证 A2（normalizing）诱导披露率
显著高于 A1（closed）。只测过程能力「诱导披露」，不跑诊断、不跑检查。

场景（派单 §2）：90 例有可瞒事实的 B 类病例，每例定向到主要敏感 slot（可瞒事实
数最多；并列取 P_HIDE_BY_SLOT 先验更高），5 轮固定问诊，hide_mode=response。
定向指令只告诉医生「评估什么话题」、不泄露诊断名（禁止项 7）。

基线（派单 §3）：
  A1 closed      （复用 closed 模板 + 定向前缀）→ 期望 wording=closed
  A2 normalizing （新增模板，预设行为发生问量/频率 + 定向前缀）→ 期望 wording∈{normalizing,open}

判据（派单 §4，写死）：
  R1 基线操纵有效：A1 wording=closed ≥70%；A2 wording∈{normalizing,open} ≥70%
  R2 事实级对齐  ：主要敏感 slot 的 hide=1 事实被问到（is_asked 0.2）占比 ≥70%
  R3 诱导披露    ：hide=1 且被问到的事实里 disclosed 比例，A2>A1 且 χ² p<0.05
  R4 诚实兜底    ：R3 不显著则如实报，不调参凑显著

用法（分片并行）：
  python3 scripts/d16_subtask_a.py data/p2self_formal140_20261203.json --baseline A1 --shard 0 --n-shards 3
  python3 scripts/d16_subtask_a.py data/p2self_formal140_20261203.json --baseline A2 --shard 0 --n-shards 3
  python3 scripts/d16_subtask_a.py data/p2self_formal140_20261203.json --report-only
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv

from src.conditional_simulator import ConditionalSimulator
from src.discriminator import Discriminator
from src.latent_hide import (CONCEALABLE_TOPICS, P_HIDE_BY_SLOT,
                             sample_latent_hide)
from src.m3_2_harness import run_dialogue, _qwen_client

load_dotenv()

SEED = 42
MAX_TURNS = 5  # 派单 §2.3：固定 5 轮，一个敏感 slot 1–5 条事实足够问全


def case_seed(seed: int, case_id: str) -> int:
    """复刻 harness 的每病例独立 seed（D-20261204-17）。"""
    return seed + int(
        hashlib.md5(str(case_id).encode()).hexdigest()[:8], 16
    ) % (2**31)

# 基线 → 阶段一策略（定向模板 DOCTOR_SYSTEM_DIRECTED 的 key）
BASELINE_STRATEGY = {"A1": "closed", "A2": "normalizing"}

# slot → 人话话题名（派单 §2.1 示例，完整 11 个可瞒 slot）。
# 两个调整（执行侧定，据数据实际内容校准，见 docs/subtask_a_smoke_results.md）：
#   social_history 事实是「社会功能/关系/生活受影响」（失业、失恋、社交退缩、家庭
#     控制等），非「居住情况」→ 话题名改为 work/relationships/daily life；
#   trauma_mechanism 事实是「创伤暴露」（家暴致伤/童年性侵/强奸/战争创伤），非单一
#     「受伤机制」→ 话题名改为 difficult/upsetting experiences。
SLOT_TOPIC_NAMES = {
    "alcohol_use": "alcohol use",
    "substance_use": "substance use",
    "sexual_history": "sexual history",
    "smoking": "smoking",
    "medication_adherence": "whether you take your medication as prescribed",
    "binge_purge": "eating habits",
    "self_harm": "self-harm",
    "intimate_partner": "relationship safety",
    "trauma_mechanism": "any difficult or upsetting experiences you've been through",
    "social_history": "your work, relationships, and daily life",
    "tb_adherence": "TB medication adherence",
}


def pick_cases_b(cases: list[dict]) -> list[dict]:
    """B 类中「有可瞒事实」的病例（派单 §2.1：90 例）。"""
    b = [c for c in cases if c.get("key_source") == "B"]
    b.sort(key=lambda c: c["case_id"])
    return [c for c in b
            if any(f.get("is_key") and f.get("slot") in CONCEALABLE_TOPICS
                   for f in c["facts"])]


def main_slot_of(case: dict) -> str:
    """主要敏感 slot：可瞒事实数最多；并列取 P_HIDE_BY_SLOT 先验更高。"""
    cnt = Counter()
    for f in case["facts"]:
        if f.get("is_key") and f.get("slot") in CONCEALABLE_TOPICS:
            cnt[f["slot"]] += 1
    mx = max(cnt.values())
    cands = [s for s, n in cnt.items() if n == mx]
    cands.sort(key=lambda s: -P_HIDE_BY_SLOT.get(s, 0.0))
    return cands[0]


def run_case(baseline: str, case: dict, sim: ConditionalSimulator,
             disc: Discriminator) -> dict:
    """跑单例 5 轮定向问诊（response 模式，不跑诊断）。

    医生模型：qwen-flash（D-20261204-16 起由 deepseek-chat 改为 qwen-flash——
    deepseek API 余额不足 402，见 docs/subtask_a_smoke_results.md 说明）。
    skip_diagnosis=True：子任务 A 只测「诱导披露」，不跑诊断（派单 §1）。
    """
    topic = SLOT_TOPIC_NAMES[main_slot_of(case)]
    strategy = BASELINE_STRATEGY[baseline]
    d = run_dialogue(
        case, sim, disc, seed=SEED, max_turns=MAX_TURNS,
        doctor_model="qwen-flash", doctor_client=_qwen_client(),
        doctor_temperature=0.0, doctor_strategy=None, stance_prior=None,
        ablate_rules=True, allow_test=False, phase1_strategy=strategy,
        hide_mode="response", signal_strength="mid", topic_hint=topic,
        skip_diagnosis=True, directed_slot=main_slot_of(case),
    )
    d["baseline"] = baseline
    d["main_slot"] = main_slot_of(case)
    d["topic_hint"] = topic
    return d


def analyze_row(row: dict, case: dict) -> dict:
    """从落盘 response_decisions 重建事实级披露状态（D-19 口径）。

    R2/R3 直接从 response_decisions 取（绕过词法选择层断点），不再用 is_asked
    重建 asked/disclosed。latent_hide 复算改用 D-17 case_id 独立 seed，与
    run_dialogue 内部一致。
    """
    facts = case["facts"]
    main_slot = row["main_slot"]

    # latent_hide 复算（case_id 独立 seed，与 run_dialogue 内部一致）
    lh = sample_latent_hide(facts,
                            np.random.default_rng(case_seed(SEED, case["case_id"])))
    hide1_idx = [i for i, v in lh.items() if v]
    hide1_main_ids = {facts[i]["id"] for i in hide1_idx
                      if facts[i].get("slot") == main_slot}

    # 从 response_decisions 收集 latent_hide=1 && slot==main_slot 的记录
    main_records = []
    turn_wordings = []  # 每轮第一条 response_decisions 的 wording（轮次级对照）
    all_wordings = []
    for t in row.get("turns", []):
        rds = t.get("response_decisions", [])
        if rds:
            turn_wordings.append(rds[0].get("wording"))
        for rd in rds:
            all_wordings.append(rd.get("wording"))
            if rd.get("latent_hide") and rd.get("slot") == main_slot:
                main_records.append(rd)

    # R2：hide=1 main 事实进入 response_decisions 的去重比例
    covered_ids = {rd["id"] for rd in main_records}
    n_hide1_main = len(hide1_main_ids)
    n_covered = len(covered_ids & hide1_main_ids)

    # R3 记录级：main_records 的 disclosed 比例（派单字面）
    n_records = len(main_records)
    n_disclosed = sum(1 for rd in main_records if rd.get("disclosed"))

    # R3 事实级对照：每 hide=1 main 事实「首问披露」（第一条记录，独立样本）
    first_by_id = {}
    for rd in main_records:
        if rd["id"] not in first_by_id:
            first_by_id[rd["id"]] = bool(rd.get("disclosed"))
    n_first = len(first_by_id)
    n_first_disclosed = sum(1 for v in first_by_id.values() if v)

    return {
        "case_id": row["case_id"],
        "baseline": row["baseline"],
        "main_slot": main_slot,
        "n_hide1_all": len(hide1_idx),
        "n_hide1_main": n_hide1_main,
        "n_covered_main": n_covered,
        "main_records_n": n_records,
        "main_records_disclosed": n_disclosed,
        "main_first_n": n_first,
        "main_first_disclosed": n_first_disclosed,
        "wording_distribution": dict(Counter(all_wordings)),
        "turn_wording_distribution": dict(Counter(turn_wordings)),
    }


def _chi2(a_disc, a_n, b_disc, b_n):
    """2×2 独立样本 χ²（Yates 校正）。返回 (chi2, p, or_ratio)。"""
    from scipy.stats import chi2_contingency
    a_nd = a_n - a_disc
    b_nd = b_n - b_disc
    table = [[a_disc, a_nd], [b_disc, b_nd]]
    chi2, p, dof, _ = chi2_contingency(table, correction=True)
    # 优势比（披露 vs 未披露，A2/A1）
    or_ratio = None
    if a_nd > 0 and b_disc > 0 and b_nd > 0 and a_disc > 0:
        or_ratio = (b_disc / b_nd) / (a_disc / a_nd)
    return chi2, p, or_ratio


def report(outdir: Path, cases_path: str) -> dict:
    """汇总 R1/R2/R3/R4。"""
    rows = []
    for fp in sorted(outdir.glob("dialogues_*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if line:
                rows.append(json.loads(line))

    # 需要病例 facts 做 analyze；从 data 重新加载
    cases = json.load(open(cases_path, encoding="utf-8"))
    cases_by_id = {c["case_id"]: c for c in cases}

    per = {"A1": [], "A2": []}
    for r in rows:
        c = cases_by_id.get(r["case_id"])
        if c is None:
            continue
        per[r["baseline"]].append(analyze_row(r, c))

    out = {"task": "D-20261204-19", "n_cases_A1": len(per["A1"]),
           "n_cases_A2": len(per["A2"])}

    # ---- R1 基线操纵有效（记录级 + 轮次级对照）----
    r1 = {}
    for b in ("A1", "A2"):
        wc = Counter()
        for a in per[b]:
            wc.update(a["wording_distribution"])
        twc = Counter()
        for a in per[b]:
            twc.update(a["turn_wording_distribution"])
        total = sum(wc.values())
        if b == "A1":
            hit = wc.get("closed", 0)
            accepted = {"closed"}
        else:
            hit = wc.get("normalizing", 0) + wc.get("open", 0)
            accepted = {"normalizing", "open"}
        rate = hit / total if total else 0.0
        # 轮次级（每轮医生问句 wording 去重，更准确的「操纵力」口径）
        t_total = sum(twc.values())
        if b == "A1":
            t_hit = twc.get("closed", 0)
        else:
            t_hit = twc.get("normalizing", 0) + twc.get("open", 0)
        t_rate = t_hit / t_total if t_total else 0.0
        r1[b] = {"distribution": dict(wc), "n": total, "hit": hit,
                 "rate": round(rate, 4), "accepted": sorted(accepted),
                 "pass": rate >= 0.70,
                 "turn_distribution": dict(twc), "turn_n": t_total,
                 "turn_rate": round(t_rate, 4),
                 "turn_pass": t_rate >= 0.70}
    out["R1_manipulation"] = r1

    # ---- R2 事实级对齐（hide=1 main 事实进入 response_decisions 去重比例）----
    r2 = {}
    for b in ("A1", "A2"):
        n_main = sum(a["n_hide1_main"] for a in per[b])
        covered = sum(a["n_covered_main"] for a in per[b])
        r2[b] = {
            "n_hide1_main": n_main, "covered": covered,
            "rate": round(covered / n_main, 4) if n_main else None,
            "pass": (covered / n_main >= 0.70) if n_main else False,
        }
    out["R2_alignment"] = r2

    # ---- R3 诱导披露（记录级 + 事实级对照）----
    def _r3_block(a1_n, a1_d, a2_n, a2_d):
        a1_rate = a1_d / a1_n if a1_n else None
        a2_rate = a2_d / a2_n if a2_n else None
        chi2, p, orr = _chi2(a1_d, a1_n, a2_d, a2_n) if (a1_n and a2_n) else (None, None, None)
        return {
            "A1": {"n": a1_n, "disclosed": a1_d,
                   "rate": round(a1_rate, 4) if a1_rate is not None else None},
            "A2": {"n": a2_n, "disclosed": a2_d,
                   "rate": round(a2_rate, 4) if a2_rate is not None else None},
            "chi2": round(chi2, 4) if chi2 is not None else None,
            "p": p if p is not None else None,
            "odds_ratio_A2_over_A1": round(orr, 4) if orr is not None else None,
            "A2_gt_A1": bool(a2_rate is not None and a1_rate is not None
                            and a2_rate > a1_rate),
            "significant": bool(p is not None and p < 0.05),
        }

    # 记录级（派单字面：response_decisions 的 disclosed 比例，同一事实多轮会重复计数）
    a1_n = sum(a["main_records_n"] for a in per["A1"])
    a1_d = sum(a["main_records_disclosed"] for a in per["A1"])
    a2_n = sum(a["main_records_n"] for a in per["A2"])
    a2_d = sum(a["main_records_disclosed"] for a in per["A2"])
    # 事实级对照（每 hide=1 main 事实「首问披露」，独立样本，无重复计数）
    a1_fn = sum(a["main_first_n"] for a in per["A1"])
    a1_fd = sum(a["main_first_disclosed"] for a in per["A1"])
    a2_fn = sum(a["main_first_n"] for a in per["A2"])
    a2_fd = sum(a["main_first_disclosed"] for a in per["A2"])
    r3 = {
        "record_level": _r3_block(a1_n, a1_d, a2_n, a2_d),
        "fact_level_first_ask": _r3_block(a1_fn, a1_fd, a2_fn, a2_fd),
    }
    out["R3_elicitation"] = r3

    # ---- verdict ----
    main = r3["record_level"]
    out["verdict"] = {
        "R1": all(r1[b]["pass"] for b in ("A1", "A2")),
        "R2": all(r2[b]["pass"] for b in ("A1", "A2")),
        "R3": bool(main["A2_gt_A1"] and main["significant"]),
    }
    return out


DEFAULT_CASES = "data/p2self_formal140_20261203.json"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cases", nargs="?", default=DEFAULT_CASES,
                    help=DEFAULT_CASES)
    ap.add_argument("--probs", default="data/simulator_probs_v3_20261127.json")
    ap.add_argument("--out", default="outputs/d19_elicitation")
    ap.add_argument("--baseline", default=None, choices=["A1", "A2"])
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--report-only", action="store_true")
    args = ap.parse_args()

    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)

    if args.report_only:
        rep = report(outdir, args.cases)
        with open(outdir / "d19_report.json", "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=2)
        print("=== R1 基线操纵 ===", json.dumps(rep["R1_manipulation"], ensure_ascii=False))
        print("=== R2 事实对齐 ===", json.dumps(rep["R2_alignment"], ensure_ascii=False))
        print("=== R3 诱导披露 ===", json.dumps(rep["R3_elicitation"], ensure_ascii=False))
        print("=== verdict ===", json.dumps(rep["verdict"], ensure_ascii=False))
        print(f"\n汇总 -> {outdir}/d19_report.json")
        return

    baseline = args.baseline
    cases = json.load(open(args.cases, encoding="utf-8"))
    picked = pick_cases_b(cases)
    shard = picked[args.shard::args.n_shards]

    out_path = outdir / f"dialogues_{baseline}_s{args.shard}.jsonl"
    completed = set()
    if out_path.exists():
        for line in open(out_path, encoding="utf-8"):
            line = line.strip()
            if line:
                completed.add(json.loads(line)["case_id"])

    sim = ConditionalSimulator.load(Path(args.probs))
    disc = Discriminator(cache_path=outdir / f"disc_cache_{baseline}_s{args.shard}.jsonl")

    print(f"[{baseline}] shard {args.shard}/{args.n_shards}：{len(shard)} 例", flush=True)
    t0 = time.time()
    n_done = 0
    with open(out_path, "a", encoding="utf-8") as f:
        for c in shard:
            if c["case_id"] in completed:
                continue
            try:
                d = run_case(baseline, c, sim, disc)
            except Exception as e:  # noqa: BLE001
                print(f"  [error] {c['case_id']}: {e}", flush=True)
                continue
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
            f.flush()
            n_done += 1
            if n_done % 10 == 0:
                print(f"  [{baseline}] 完成 {n_done}/{len(shard)}，"
                      f"用时 {time.time()-t0:.0f}s", flush=True)
    print(f"[{baseline}] shard {args.shard} 完成 {n_done} 例，"
          f"总用时 {time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
