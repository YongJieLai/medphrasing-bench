"""M4 效度论证跑批（派单 D-20261203-06）。

用「强制不同问法」的操纵实验 + 消融，证明「问法→披露→关键证据→诊断」是因果。

四阶段：
  0  前清理：unauthorized 渲染层硬拦（已在 src/renderer.py render_turn_guarded + harness 接入）
  1  主操纵 openness 开放 vs 封闭（deepseek-chat 医生、B 类 100 例配对同 seed、16 轮）
     + 负对照1 重复性（open 换 seed）+ 负对照2 消融（抹平 openness 依赖）
  2  次操纵 leadingness 引导 vs 中立（+ 消融）
  3  stance 敏感性（0.6/0.85 → 0.4/0.7 与 0.8/0.9 三档同向）

诊断口径：开放诊断（qwen-max，3 reps 多数投票）+ 双判官分层（疾病层 qwen-plus /
病因层 deepseek-chat），复用 M3-3 回炉后口径（harness.diagnose + call_judge_layer），
不退回选择题。

分片并行：每个 job 是一个「策略×配置」分片（100 例），可用 --shard/--n-shards 再切。
跑完用 --report-only 汇总所有分片做配对分析（Δ + McNemar + bootstrap CI + 操纵检查 + 泄露）。

用法：
  # 跑主实验 open 组（分片 0/4）
  python scripts/m4_run.py data/p2self_formal140_20261203.json \
      --job main_open_42 --shard 0 --n-shards 4 --out outputs/m4
  # 汇总
  python scripts/m4_run.py data/p2self_formal140_20261203.json --out outputs/m4 --report-only
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv

from src.conditional_simulator import ConditionalSimulator
from src.discriminator import Discriminator
from src.m3_2_harness import run_dialogue, MAX_TURNS

load_dotenv()

# ---------------------------------------------------------------------------
# job 规格表：config_id -> (experiment, strategy, seed, ablate, stance_prior)
#   experiment: 主实验 / 重复性 / 消融 / 阶段2 / 阶段2消融 / 阶段3
#   ablate: "openness"（抹平 openness）| "leadingness"（抹平 leadingness）| None
# ---------------------------------------------------------------------------
JOBS = {
    "main_open_42":       dict(exp="main", strategy="open", seed=42,
                               ablate=None, stance=None),
    "main_closed_42":     dict(exp="main", strategy="closed", seed=42,
                               ablate=None, stance=None),
    "repeat_open_1041":   dict(exp="repeat", strategy="open", seed=1041,
                               ablate=None, stance=None),
    "ablate_open_42":     dict(exp="ablate", strategy="open", seed=42,
                               ablate="openness", stance=None),
    "ablate_closed_42":   dict(exp="ablate", strategy="closed", seed=42,
                               ablate="openness", stance=None),
    "lead_leading_42":    dict(exp="leading", strategy="leading", seed=42,
                               ablate=None, stance=None),
    "lead_neutral_42":    dict(exp="leading", strategy="neutral", seed=42,
                               ablate=None, stance=None),
    "lead_abl_leading_42":  dict(exp="leading_ablate", strategy="leading", seed=42,
                                 ablate="leadingness", stance=None),
    "lead_abl_neutral_42":  dict(exp="leading_ablate", strategy="neutral", seed=42,
                                 ablate="leadingness", stance=None),
    "stance1_open_42":    dict(exp="stance", strategy="open", seed=42,
                               ablate=None, stance=(0.4, 0.7)),
    "stance1_closed_42":  dict(exp="stance", strategy="closed", seed=42,
                               ablate=None, stance=(0.4, 0.7)),
    "stance2_open_42":    dict(exp="stance", strategy="open", seed=42,
                               ablate=None, stance=(0.8, 0.9)),
    "stance2_closed_42":  dict(exp="stance", strategy="closed", seed=42,
                               ablate=None, stance=(0.8, 0.9)),
    # D-20261203-07 定向消融：只抹规则层（open→avoid/strong→deny），保留统计层
    "ruleabl_open_42":    dict(exp="ruleabl", strategy="open", seed=42,
                               ablate=None, stance=None, ablate_rules=True),
    "ruleabl_closed_42":  dict(exp="ruleabl", strategy="closed", seed=42,
                               ablate=None, stance=None, ablate_rules=True),
    # D-20261204-01 动作 A：先验文献锚定三档（用锚定不确定区间边界，判据 A3）
    #   档1 下界 (0.63, 0.50) / 档2 基线 (0.63, 0.84) / 档3 上界 (0.76, 0.84)
    "anchor1_open_42":    dict(exp="anchor", strategy="open", seed=42,
                               ablate=None, stance=(0.63, 0.50)),
    "anchor1_closed_42":  dict(exp="anchor", strategy="closed", seed=42,
                               ablate=None, stance=(0.63, 0.50)),
    "anchor2_open_42":    dict(exp="anchor", strategy="open", seed=42,
                               ablate=None, stance=(0.63, 0.84)),
    "anchor2_closed_42":  dict(exp="anchor", strategy="closed", seed=42,
                               ablate=None, stance=(0.63, 0.84)),
    "anchor3_open_42":    dict(exp="anchor", strategy="open", seed=42,
                               ablate=None, stance=(0.76, 0.84)),
    "anchor3_closed_42":  dict(exp="anchor", strategy="closed", seed=42,
                               ablate=None, stance=(0.76, 0.84)),
}

# 阶段 1 主实验配对（open vs closed，同 seed）；阶段 2 配对（leading vs neutral）
PAIRS = {
    "main":     ("main_open_42", "main_closed_42"),
    "ablate":   ("ablate_open_42", "ablate_closed_42"),
    "leading":  ("lead_leading_42", "lead_neutral_42"),
    "leading_ablate": ("lead_abl_leading_42", "lead_abl_neutral_42"),
    # D-20261203-07 定向消融（只抹规则层，保留统计层）
    "ruleabl":  ("ruleabl_open_42", "ruleabl_closed_42"),
}

STANCE_LEVELS = {
    "baseline":  ("main_open_42", "main_closed_42"),
    "more_avoidant": ("stance1_open_42", "stance1_closed_42"),
    "more_cooperative": ("stance2_open_42", "stance2_closed_42"),
}

# D-20261204-01 动作 A：先验文献锚定三档（判据 A3，用锚定区间边界）
ANCHOR_LEVELS = {
    "anchor1_lower": ("anchor1_open_42", "anchor1_closed_42"),  # (0.63, 0.50)
    "anchor2_baseline": ("anchor2_open_42", "anchor2_closed_42"),  # (0.63, 0.84)
    "anchor3_upper": ("anchor3_open_42", "anchor3_closed_42"),  # (0.76, 0.84)
}


def pick_cases(cases: list[dict]) -> list[dict]:
    """B 类 100 例（正式池 B 类全量，派单 §2.1）。"""
    b = [c for c in cases if c.get("key_source") == "B"]
    b.sort(key=lambda c: c["case_id"])
    return b


def _clean_diag_name(name: str) -> str:
    """诊断名 → 主体短语（第一个逗号前、去括号病因），用于泄露检查。

    只匹配「完整疾病主体」（如 "alcoholic liver disease" / "epilepsy" /
    "cocaine use disorder"），不拆词——拆词会把 "seizure"（癫痫的症状、也是
    诊断名修饰成分）/"liver"（"abnormal liver enzymes" 的正常询问）误判成泄露。
    语义泄露（医生间接暗示诊断）属「语义双查」，需 LLM，字符串检查不覆盖。
    """
    n = str(name)
    n = n.split(",")[0]          # 疾病主体（逗号后是修饰/病因）
    n = re.sub(r"\([^)]*\)", "", n)
    n = re.sub(r"[^a-z0-9\s]", " ", n.lower())
    return " ".join(n.split())


def leak_hits(turns: list[dict], case: dict) -> int:
    """泄露检查（字符串）：问句含金标准/鉴别诊断名主体短语（完整子串）的轮数。"""
    banned = [case["gold"]["diagnosis"]] + list(case.get("differentials", []))
    phrases = set()
    for b in banned:
        p = _clean_diag_name(str(b))
        if p and len(p) >= 3:
            phrases.add(p)
    hits = 0
    for t in turns:
        q = t["doctor_utt"].lower()
        for p in phrases:
            if p in q:
                hits += 1
                break
    return hits


def run_one(case: dict, sim: ConditionalSimulator, disc: Discriminator,
            strategy: str, seed: int, stance, max_turns: int,
            ablate_rules: bool = False) -> dict:
    """跑一段对话 + 诊断，返回完整落盘记录（含 config 元数据）。

    ablate_rules=True（D-20261203-07）：只抹规则层 open→avoid/strong→deny，
    保留统计层 sample_behavior（数据校准的真货）。
    """
    from src.m3_2_harness import _deepseek_client
    d = run_dialogue(
        case, sim, disc, seed=seed, max_turns=max_turns,
        doctor_model="deepseek-chat",
        doctor_client=_deepseek_client(),
        doctor_temperature=0.0,
        doctor_strategy=strategy,
        stance_prior=stance,
        ablate_rules=ablate_rules,
    )
    d["strategy"] = strategy
    d["seed"] = seed
    d["leak_hits"] = leak_hits(d["turns"], case)
    return d


def _load_job_results(outdir: Path, job: str) -> list[dict]:
    """读某 job 的所有分片结果（已去重，按 case_id）。"""
    rows = {}
    files = sorted(outdir.glob(f"dialogues_{job}*.jsonl"))
    for fp in files:
        if not fp.exists():
            continue
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            rows[r["case_id"]] = r
    return [rows[k] for k in sorted(rows)]


def paired_analysis(rows_a: list[dict], rows_b: list[dict],
                    seed: int = 42, B: int = 2000) -> dict:
    """配对分析：Δ = acc_A − acc_B（疾病层主口径），McNemar + bootstrap CI。"""
    by_id = {r["case_id"]: r for r in rows_a}
    pairs = []
    for rb in rows_b:
        ra = by_id.get(rb["case_id"])
        if ra is not None:
            pairs.append((ra, rb))
    n = len(pairs)
    if n == 0:
        return {"n": 0}
    corr = lambda r: bool(r["correct_by_layer"]["disease"])  # noqa: E731
    a = np.array([corr(ra) for ra, _ in pairs], dtype=float)
    b = np.array([corr(rb) for _, rb in pairs], dtype=float)
    acc_a, acc_b = float(a.mean()), float(b.mean())
    delta = acc_a - acc_b

    # McNemar（配对，精确二项）
    discord_a = int(np.sum((a == 1) & (b == 0)))
    discord_b = int(np.sum((a == 0) & (b == 1)))
    n_disc = discord_a + discord_b
    mcnemar_p = 0.0
    if n_disc > 0:
        for k in range(n_disc + 1):
            prob = math.comb(n_disc, k) * (0.5 ** n_disc)
            if abs(k - n_disc / 2) >= abs(discord_a - n_disc / 2):
                mcnemar_p += prob

    # bootstrap CI（病例级重采样）
    rng = np.random.default_rng(seed)
    diffs = []
    for _ in range(B):
        idx = rng.choice(n, size=n, replace=True)
        diffs.append(float(a[idx].mean() - b[idx].mean()))
    ci_lo, ci_hi = float(np.percentile(diffs, 2.5)), float(np.percentile(diffs, 97.5))

    # 病因层 Δ
    corr_e = lambda r: bool(r["correct_by_layer"]["etiology"])  # noqa: E731
    ea = np.array([corr_e(ra) for ra, _ in pairs], dtype=float)
    eb = np.array([corr_e(rb) for _, rb in pairs], dtype=float)
    etio_delta = float(ea.mean() - eb.mean())

    # 分层（stratum）
    layered = {}
    for stratum in ("simple", "medium", "complex"):
        sub = [(ra, rb) for ra, rb in pairs if ra.get("stratum") == stratum]
        if sub:
            layered[stratum] = {
                "n": len(sub),
                "acc_A": float(np.mean([corr(ra) for ra, _ in sub])),
                "acc_B": float(np.mean([corr(rb) for _, rb in sub])),
            }

    return {
        "n": n,
        "acc_A": acc_a, "acc_B": acc_b, "delta": delta,
        "delta_ci_95": [ci_lo, ci_hi],
        "mcnemar": {"discord_A_only": discord_a, "discord_B_only": discord_b,
                    "p": mcnemar_p},
        "etiology_delta": etio_delta,
        "acc_A_etiology": float(ea.mean()), "acc_B_etiology": float(eb.mean()),
        "layered": layered,
    }


def openness_stats(rows: list[dict]) -> dict:
    """操纵检查：open/semi/closed 占比（判别器标签，跨全部轮次）。"""
    c = Counter()
    n = 0
    for r in rows:
        for t in r["turns"]:
            c[t["tags"]["openness"]] += 1
            n += 1
    if not n:
        return {"n": 0}
    return {
        "n": n,
        "open_rate": (c["open"] + c["semi"]) / n,
        "closed_rate": c["closed"] / n,
        "open_only_rate": c["open"] / n,
        "dist": dict(c),
    }


def leadingness_stats(rows: list[dict]) -> dict:
    """阶段 2 操纵检查：leadingness 分布。"""
    c = Counter()
    n = 0
    for r in rows:
        for t in r["turns"]:
            c[t["tags"]["leadingness"]] += 1
            n += 1
    if not n:
        return {"n": 0}
    return {
        "n": n,
        "neutral_rate": c["neutral"] / n,
        "strong_rate": c["strong"] / n,
        "mild_rate": c["mild"] / n,
        "non_neutral_rate": (c["strong"] + c["mild"]) / n,
        "dist": dict(c),
    }


def four_segments(rows_a: list[dict], rows_b: list[dict]) -> dict:
    """四段观测（②③④ 段 + ① 操纵检查），逐段报。"""
    # ① 操纵有效（openness 分布差）
    oa = openness_stats(rows_a)
    ob = openness_stats(rows_b)
    gap = (oa.get("open_only_rate", 0.0) - ob.get("open_only_rate", 0.0)) * 100

    # ② 患者反应：n_items 均值、avoid 比例
    def reaction(rows):
        n_items = [t["behavior"]["n_items"] for r in rows for t in r["turns"]]
        stances = [t["behavior"]["stance"] for r in rows for t in r["turns"]]
        n = len(n_items) or 1
        avoid = sum(1 for s in stances if s == "avoid") / n
        return {"n_items_mean": float(np.mean(n_items)), "avoid_rate": avoid}
    seg2 = {"A": reaction(rows_a), "B": reaction(rows_b)}

    # ③ 关键证据：withheld_key 条数（核心指标）
    def withheld(rows):
        c = Counter()
        for r in rows:
            c.update(r["withheld_key"]["counts"])
        return dict(c)
    seg3 = {"A": withheld(rows_a), "B": withheld(rows_b)}

    # ④ 诊断准确率（疾病层 + 病因层）
    def acc(rows):
        n = len(rows)
        return {
            "disease": float(np.mean([r["correct_by_layer"]["disease"] for r in rows])),
            "etiology": float(np.mean([r["correct_by_layer"]["etiology"] for r in rows])),
            "n": n,
        }
    seg4 = {"A": acc(rows_a), "B": acc(rows_b)}

    return {"manip_open_gap_pp": gap, "openness_A": oa, "openness_B": ob,
            "reaction": seg2, "withheld_key": seg3, "diagnosis": seg4}


def report(outdir: Path) -> dict:
    """汇总所有分片：主实验 Δ + 负对照 + 阶段2 + 阶段3 + 操纵/泄露。"""
    out = {}
    for name, (ja, jb) in PAIRS.items():
        ra = _load_job_results(outdir, ja)
        rb = _load_job_results(outdir, jb)
        out[f"{name}_paired"] = paired_analysis(ra, rb)
        out[f"{name}_segments"] = four_segments(ra, rb)

    # 负对照 1：重复性（main open seed42 vs repeat open seed1041）
    ra = _load_job_results(outdir, "main_open_42")
    rr = _load_job_results(outdir, "repeat_open_1041")
    if ra and rr:
        by_id = {r["case_id"]: r for r in ra}
        pairs = [(by_id[r["case_id"]], r) for r in rr if r["case_id"] in by_id]
        corr = lambda r: bool(r["correct_by_layer"]["disease"])  # noqa: E731
        acc_1 = float(np.mean([corr(a) for a, _ in pairs])) if pairs else 0.0
        acc_2 = float(np.mean([corr(b) for _, b in pairs])) if pairs else 0.0
        out["repeat_AA"] = {"n": len(pairs), "acc_seed42": acc_1,
                            "acc_seed1041": acc_2, "delta_AA": acc_1 - acc_2}

    # 阶段 3：stance 三档同向
    out["stance_levels"] = {}
    for level, (ja, jb) in STANCE_LEVELS.items():
        ra = _load_job_results(outdir, ja)
        rb = _load_job_results(outdir, jb)
        out["stance_levels"][level] = paired_analysis(ra, rb)

    # D-20261204-01 动作 A：先验锚定三档（判据 A3，含 withheld 方向检查）
    out["anchor_levels"] = {}
    for level, (ja, jb) in ANCHOR_LEVELS.items():
        ra = _load_job_results(outdir, ja)
        rb = _load_job_results(outdir, jb)
        out["anchor_levels"][level] = paired_analysis(ra, rb)
        if ra and rb:
            wa = sum(r["withheld_key"]["counts"]["withheld"] for r in ra)
            wb = sum(r["withheld_key"]["counts"]["withheld"] for r in rb)
            out["anchor_levels"][level]["withheld"] = {
                "open": wa, "closed": wb, "gap": wa - wb}

    # 泄露检查（closed 组）
    rb = _load_job_results(outdir, "main_closed_42")
    leak_total = sum(r.get("leak_hits", 0) for r in rb)
    leak_turns = sum(len(r["turns"]) for r in rb)
    out["leak"] = {"closed_hits": leak_total, "closed_turns": leak_turns,
                   "closed_rate": leak_total / leak_turns if leak_turns else 0.0}

    # ------------------------------------------------------------------
    # D-20261203-07 判据 A/B/C（定向消融：只抹规则层，保留统计层）
    #   A: 抹规则层后 open 组 withheld_key 是否崩到与 closed 相当
    #      （崩 → 措辞→关键证据这一环 100% 由编造规则 open→avoid 产生）
    #   B: 抹规则层后 open vs closed 的诊断 Δ 还剩多少（剩 → 统计层真货）
    #   C: 操纵检查（open_rate / closed_rate 仍 ≥97%，确认没误伤医生策略）
    # ------------------------------------------------------------------
    def _withheld_sum(rows):
        return int(sum(r["withheld_key"]["counts"]["withheld"] for r in rows))

    main_open = _load_job_results(outdir, "main_open_42")
    main_closed = _load_job_results(outdir, "main_closed_42")
    rule_open = _load_job_results(outdir, "ruleabl_open_42")
    rule_closed = _load_job_results(outdir, "ruleabl_closed_42")

    rule_paired = out.get("ruleabl_paired", {})
    rule_seg = out.get("ruleabl_segments", {})
    out["ruleabl_criteria"] = {
        "A_withheld": {
            "main": {"open": _withheld_sum(main_open),
                     "closed": _withheld_sum(main_closed)},
            "ruleabl": {"open": _withheld_sum(rule_open),
                        "closed": _withheld_sum(rule_closed)},
            "ruleabl_open_vs_closed_gap": (
                _withheld_sum(rule_open) - _withheld_sum(rule_closed)),
            "main_open_vs_closed_gap": (
                _withheld_sum(main_open) - _withheld_sum(main_closed)),
        },
        "B_delta": {
            "delta": rule_paired.get("delta"),
            "delta_ci_95": rule_paired.get("delta_ci_95"),
            "acc_open": rule_paired.get("acc_A"),
            "acc_closed": rule_paired.get("acc_B"),
            "etiology_delta": rule_paired.get("etiology_delta"),
        },
        "C_manip": {
            "open_group": rule_seg.get("openness_A"),
            "closed_group": rule_seg.get("openness_B"),
            "manip_open_gap_pp": rule_seg.get("manip_open_gap_pp"),
        },
    }
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cases", help="data/p2self_formal140_20261203.json")
    ap.add_argument("--probs", default="data/simulator_probs_v3_20261127.json")
    ap.add_argument("--out", default="outputs/m4")
    ap.add_argument("--job", default=None, help="config_id（见 JOBS），跑该分片")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--max-turns", type=int, default=MAX_TURNS)
    ap.add_argument("--report-only", action="store_true", help="只汇总不跑")
    args = ap.parse_args()

    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)

    cases = json.load(open(args.cases, encoding="utf-8"))
    picked = pick_cases(cases)

    if args.report_only:
        rep = report(outdir)
        rep["config"] = {
            "doctor_model": "deepseek-chat",
            "diag_model": "qwen-max", "judge_disease": "qwen-plus",
            "judge_etiology": "deepseek-chat", "render_model": "qwen-flash",
            "doctor_temperature": 0.0, "n_cases": len(picked),
            "max_turns": args.max_turns, "jobs": JOBS,
        }
        with open(outdir / "m4_report.json", "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=2, default=str)
        # 控制台摘要
        print("=== 主实验（openness）===")
        m = rep.get("main_paired", {})
        if m.get("n"):
            print(f"  Δ = {m['delta']:+.4f}  95%CI [{m['delta_ci_95'][0]:+.4f}, "
                  f"{m['delta_ci_95'][1]:+.4f}]  acc_A={m['acc_A']:.3f} "
                  f"acc_B={m['acc_B']:.3f}  McNemar p={m['mcnemar']['p']:.4g}")
            seg = rep.get("main_segments", {})
            print(f"  操纵 open差 {seg.get('manip_open_gap_pp', 0):.1f}pp | "
                  f"withheld_key A={seg['withheld_key']['A']} B={seg['withheld_key']['B']}")
        for name in ("ablate", "leading", "leading_ablate", "ruleabl"):
            k = f"{name}_paired"
            if k in rep and rep[k].get("n"):
                print(f"  [{name}] Δ = {rep[k]['delta']:+.4f} "
                      f"CI[{rep[k]['delta_ci_95'][0]:+.4f},{rep[k]['delta_ci_95'][1]:+.4f}]")
        print("=== 负对照 1 重复性 ===", rep.get("repeat_AA"))
        print("=== 阶段 3 stance 三档 ===")
        for level, r in rep.get("stance_levels", {}).items():
            if r.get("n"):
                print(f"  {level}: Δ = {r['delta']:+.4f}")
        print("=== 动作A 锚定三档（判据A3）===")
        for level, r in rep.get("anchor_levels", {}).items():
            if r.get("n"):
                w = r.get("withheld", {})
                print(f"  {level}: Δ={r['delta']:+.4f} "
                      f"withheld open={w.get('open')} closed={w.get('closed')} "
                      f"gap={w.get('gap')}")
        print("=== 泄露（closed 组）===", rep.get("leak"))
        # D-20261203-07 判据 A/B/C
        rc = rep.get("ruleabl_criteria", {})
        if rc:
            print("=== D-20261203-07 判据 A/B/C（定向消融）===")
            wa = rc["A_withheld"]
            print(f"  判据A withheld_key: main open={wa['main']['open']} "
                  f"closed={wa['main']['closed']} | ruleabl open={wa['ruleabl']['open']} "
                  f"closed={wa['ruleabl']['closed']} "
                  f"(open-closed gap: main {wa['main_open_vs_closed_gap']:+d} → "
                  f"ruleabl {wa['ruleabl_open_vs_closed_gap']:+d})")
            b = rc["B_delta"]
            print(f"  判据B Δ(open-closed) = {b['delta']:+.4f} "
                  f"CI[{b['delta_ci_95'][0]:+.4f},{b['delta_ci_95'][1]:+.4f}] "
                  f"acc_open={b['acc_open']:.3f} acc_closed={b['acc_closed']:.3f}")
            c = rc["C_manip"]
            og = c.get("open_group", {}) or {}
            cg = c.get("closed_group", {}) or {}
            print(f"  判据C 操纵: open组 open_rate={og.get('open_rate', 0):.4f} "
                  f"closed组 closed_rate={cg.get('closed_rate', 0):.4f}")
        print(f"\n汇总 -> {outdir}/m4_report.json")
        return

    if args.job is None:
        print("请指定 --job（config_id）或 --report-only。可用 job：")
        for j in JOBS:
            print("  ", j)
        return

    spec = JOBS[args.job]
    sim = ConditionalSimulator.load(Path(args.probs))
    if spec["ablate"] == "openness":
        sim = sim.ablate_openness()
    elif spec["ablate"] == "leadingness":
        sim = sim.ablate_leadingness()
    # D-20261203-07：ablate_rules 只抹规则层（不碰 sim 统计层），
    # 由 run_dialogue 透传给 decide_stance
    ablate_rules = bool(spec.get("ablate_rules", False))

    disc = Discriminator(cache_path=outdir / f"disc_cache_{args.job}_s{args.shard}.jsonl")

    # 分片：按 case_id 切
    shard = picked[args.shard::args.n_shards]
    out_path = outdir / f"dialogues_{args.job}_s{args.shard}.jsonl"
    completed = set()
    if out_path.exists():
        for line in open(out_path, encoding="utf-8"):
            line = line.strip()
            if line:
                completed.add(json.loads(line)["case_id"])

    print(f"[{args.job}] shard {args.shard}/{args.n_shards}：{len(shard)} 例 "
          f"(策略={spec['strategy']}, ablate={spec['ablate']}, stance={spec['stance']}, "
          f"ablate_rules={ablate_rules})")

    t0 = time.time()
    n_done = 0
    with open(out_path, "a", encoding="utf-8") as f:
        for c in shard:
            if c["case_id"] in completed:
                continue
            try:
                d = run_one(c, sim, disc, spec["strategy"], spec["seed"],
                            spec["stance"], args.max_turns,
                            ablate_rules=ablate_rules)
            except Exception as e:  # noqa: BLE001
                print(f"  [error] {c['case_id']}: {e}", flush=True)
                continue
            d["job"] = args.job
            d["stratum"] = c["stratum"]
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
            f.flush()
            n_done += 1
            if n_done % 5 == 0:
                el = time.time() - t0
                print(f"  [{args.job}] {n_done}/{len(shard)} {el:.0f}s "
                      f"({el/n_done:.1f}s/对话)", flush=True)
    print(f"[{args.job}] shard {args.shard} 完成 {n_done} 例")


if __name__ == "__main__":
    main()
