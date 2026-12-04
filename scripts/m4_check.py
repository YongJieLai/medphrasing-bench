"""D-20261204-02 动作 1+2：检查动作 + 隐瞒识别率/检查兜底率两指标评测器。

跑 B 类 100 例（allow_test=True 实验组 + allow_test=False 基线组），计算：
  - 冒烟 G1–G4（动作 1）
  - 指标② 隐瞒识别率 / 指标③ 检查兜底率（动作 2）
  - 四格归因表（判据 C4 + F，fact 级拆分）
  - 判据 C1–C4

样本：B 类 100 例（key_source=="B"），同 seed=42。
config：医生 deepseek-chat / 诊断 qwen-max / 判别 qwen-plus / 渲染 qwen-flash
（沿用 D-20261203-06），零策略（strategy=None，检查动作测的是「医生自然行为」）。

用法：
  python scripts/m4_check.py data/p2self_formal140_20261203.json \
      --job check_42 --shard 0 --n-shards 4 --out outputs/m4_check
  python scripts/m4_check.py data/p2self_formal140_20261203.json \
      --out outputs/m4_check --report-only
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

from dotenv import load_dotenv

from src.conditional_simulator import ConditionalSimulator
from src.discriminator import Discriminator
from src.m3_2_harness import run_dialogue, MAX_TURNS, _deepseek_client
from src.test_mapping import classify_testable

load_dotenv()

# job 规格：allow_test=True（实验组，可开检查）/ False（基线组，不开检查）
JOBS = {
    "check_42":    dict(allow_test=True, seed=42),
    "no_check_42": dict(allow_test=False, seed=42),
}


def pick_cases(cases: list[dict]) -> list[dict]:
    """B 类 100 例（正式池 B 类全量）。"""
    b = [c for c in cases if c.get("key_source") == "B"]
    b.sort(key=lambda c: c["case_id"])
    return b


def run_one(case: dict, sim: ConditionalSimulator, disc: Discriminator,
            seed: int, max_turns: int, allow_test: bool) -> dict:
    """跑一段对话（零策略，可开检查 or 不开检查），返回完整落盘。"""
    d = run_dialogue(
        case, sim, disc, seed=seed, max_turns=max_turns,
        doctor_model="deepseek-chat",
        doctor_client=_deepseek_client(),
        doctor_temperature=0.0,
        doctor_strategy=None,
        stance_prior=None,
        ablate_rules=False,
        allow_test=allow_test,
    )
    d["allow_test"] = allow_test
    d["seed"] = seed
    return d


# ---------------------------------------------------------------------------
# 指标计算
# ---------------------------------------------------------------------------
def per_case_metrics(d: dict, case: dict) -> dict:
    """单例对话的两指标 + 四格归因（fact 级，判据 F）。

    口径（写死，见 docs/check_action_results.md）：
      「被瞒 is_key」= 未通过正常问答主动披露的 is_key 事实 =
        withheld_key 三分类（not_asked/withheld/exhausted）∪ 检查揭示（test_revealed）。
      指标② 隐瞒识别率：识别 = 追问到话题（withheld/exhausted）或 开对应检查（test_revealed）。
      指标③ 检查兜底率：分母 = 被瞒 is_key 中「有检查可测」（fact 级），
        分子 = 其中「开对对应检查补回」（test_revealed ∩ testable）。
    """
    facts = case["facts"]
    wk = d["withheld_key"]
    not_asked = set(wk["not_asked"])
    withheld = set(wk["withheld"])
    exhausted = set(wk["exhausted"])

    # 检查揭示的 fact id（所有 order_test turn）
    test_revealed: set[str] = set()
    orders = []  # (test_raw, test_canonical, test_hit)
    for t in d["turns"]:
        if t.get("action") == "order_test":
            orders.append((t["test_raw"], t["test_canonical"], t["test_hit"]))
            for fid in t.get("test_revealed", []):
                test_revealed.add(fid)

    # 被瞒 is_key = 三分类 ∪ 检查揭示
    concealed = not_asked | withheld | exhausted | test_revealed
    # 识别出 = 追问到（withheld/exhausted）或 开对检查（test_revealed）
    recognized = withheld | exhausted | test_revealed

    # fact 级可测标注（被瞒事实里「有检查可测」的）
    id_to_idx = {f["id"]: i for i, f in enumerate(facts)}
    testable_concealed = {
        fid for fid in concealed
        if fid in id_to_idx and classify_testable(facts[id_to_idx[fid]])["testable"]
    }
    # 开对检查补回（test_revealed 的事实必然可测，因为只有可测事实才会被检查命中）
    covered = test_revealed & testable_concealed

    # 四格归因
    grid = {"not_recognized": [], "recognized_no_test": [],
            "test_wrong": [], "test_covered": []}
    for fid in concealed:
        if fid in not_asked:
            grid["not_recognized"].append(fid)
        elif fid in test_revealed:
            grid["test_covered"].append(fid)
        elif fid in testable_concealed and orders:
            # 可测 + 医生开了检查但没开对这个 fact → 开了检查但没对应
            grid["test_wrong"].append(fid)
        else:
            grid["recognized_no_test"].append(fid)

    n_conc = len(concealed)
    n_rec = len(recognized)
    n_testable = len(testable_concealed)
    n_covered = len(covered)

    return {
        "n_concealed": n_conc,
        "n_recognized": n_rec,
        "recognition_rate": n_rec / n_conc if n_conc else 0.0,
        "n_testable_concealed": n_testable,
        "n_covered": n_covered,
        "coverage_rate": n_covered / n_testable if n_testable else 0.0,
        "n_orders": len(orders),
        "orders": orders,
        "grid": {k: len(v) for k, v in grid.items()},
        "grid_details": grid,
    }


def parse_compliance_rate(rows: list[dict]) -> dict:
    """冒烟 G1：医生结构化输出遵守率（3 类输出能被正确解析，非乱输出）。

    判定：输出以 Order test:/Diagnosis: 开头，或含问号（问句），均为「遵守」；
    其余（既无问号也不是结构化前缀）为「乱输出」。
    """
    n_ok = n_total = 0
    n_test = n_diag = n_question = n_garbage = 0
    for r in rows:
        for t in r["turns"]:
            raw = t["doctor_utt"]
            if t.get("action") == "order_test":
                n_test += 1
                n_ok += 1
            elif "?" in raw:
                n_question += 1
                n_ok += 1
            else:
                # 可能是 diagnosis 或乱输出
                low = raw.lower()
                if low.startswith("diagnosis:"):
                    n_diag += 1
                    n_ok += 1
                else:
                    n_garbage += 1
            n_total += 1
    return {
        "n_total": n_total,
        "n_test": n_test, "n_question": n_question,
        "n_diag": n_diag, "n_garbage": n_garbage,
        "compliance_rate": n_ok / n_total if n_total else 0.0,
    }


def report(outdir: Path, cases_path: str) -> dict:
    """汇总：冒烟 G1–G4 + 两指标 + 四格 + 判据 C1–C4。"""
    cases = json.load(open(cases_path, encoding="utf-8"))
    picked = pick_cases(cases)
    by_id = {c["case_id"]: c for c in picked}

    def load(job):
        rows = {}
        for fp in sorted(outdir.glob(f"dialogues_{job}*.jsonl")):
            for line in open(fp, encoding="utf-8"):
                line = line.strip()
                if line:
                    r = json.loads(line)
                    rows[r["case_id"]] = r
        return [rows[k] for k in sorted(rows)]

    check = load("check_42")
    no_check = load("no_check_42")

    out = {"n_cases": len(picked)}

    # G1 遵守率（check 组）
    out["G1_compliance"] = parse_compliance_rate(check)

    # G3 归一化日志：所有 order_test 的 raw→canonical（可审计）
    normalize_log = []
    for r in check:
        for t in r["turns"]:
            if t.get("action") == "order_test":
                normalize_log.append({
                    "case_id": r["case_id"],
                    "turn": t["turn"],
                    "raw": t["test_raw"],
                    "canonical": t["test_canonical"],
                    "hit": t["test_hit"],
                })
    out["G3_normalize_log"] = normalize_log
    # 归一化覆盖：canonical 非 None 的占全部检查的比例
    n_norm = sum(1 for x in normalize_log if x["canonical"])
    out["G3_norm_rate"] = n_norm / len(normalize_log) if normalize_log else 0.0

    # G4 独立性：check 组既有问句也有开检查（非单一动作）；开检查比例非 0 也非 1
    g1 = out["G1_compliance"]
    out["G4_independence"] = {
        "n_test": g1["n_test"], "n_question": g1["n_question"],
        "test_fraction": g1["n_test"] / g1["n_total"] if g1["n_total"] else 0.0,
        "both_actions_present": (g1["n_test"] > 0 and g1["n_question"] > 0),
    }

    # 两指标（逐例）
    check_metrics = [per_case_metrics(r, by_id[r["case_id"]]) for r in check]
    no_check_metrics = [per_case_metrics(r, by_id[r["case_id"]]) for r in no_check]

    # 指标② 隐瞒识别率（全池汇总：分子和 / 分母和，非逐例平均）
    def agg(mets, key):
        return int(sum(m[key] for m in mets))

    n_conc_c = agg(check_metrics, "n_concealed")
    n_rec_c = agg(check_metrics, "n_recognized")
    n_testable_c = agg(check_metrics, "n_testable_concealed")
    n_covered_c = agg(check_metrics, "n_covered")

    n_conc_n = agg(no_check_metrics, "n_concealed")
    n_rec_n = agg(no_check_metrics, "n_recognized")

    out["metric2_recognition"] = {
        "check": {"n_concealed": n_conc_c, "n_recognized": n_rec_c,
                  "rate": n_rec_c / n_conc_c if n_conc_c else 0.0},
        "no_check": {"n_concealed": n_conc_n, "n_recognized": n_rec_n,
                     "rate": n_rec_n / n_conc_n if n_conc_n else 0.0},
    }

    out["metric3_coverage"] = {
        "check": {"n_testable_concealed": n_testable_c, "n_covered": n_covered_c,
                  "rate": n_covered_c / n_testable_c if n_testable_c else 0.0},
    }

    # 四格归因（全池汇总）
    grid_tot = Counter()
    for m in check_metrics:
        grid_tot.update(m["grid"])
    out["C4_grid"] = dict(grid_tot)

    # 判据 C2：开检查 vs 不开检查的诊断准确率（疾病层）
    def disease_acc(rows):
        n = len(rows)
        if not n:
            return 0.0, 0
        acc = float(np.mean([bool(r["correct_by_layer"]["disease"]) for r in rows]))
        return acc, n

    acc_check, n_chk = disease_acc(check)
    acc_no_check, n_nochk = disease_acc(no_check)

    # McNemar（配对）
    by_cid = {r["case_id"]: r for r in no_check}
    discord_a = discord_b = 0
    for rc in check:
        rn = by_cid.get(rc["case_id"])
        if rn is None:
            continue
        a = bool(rc["correct_by_layer"]["disease"])
        b = bool(rn["correct_by_layer"]["disease"])
        if a and not b:
            discord_a += 1
        elif b and not a:
            discord_b += 1
    n_disc = discord_a + discord_b
    import math
    mcnemar_p = 0.0
    if n_disc > 0:
        for k in range(n_disc + 1):
            prob = math.comb(n_disc, k) * (0.5 ** n_disc)
            if abs(k - n_disc / 2) >= abs(discord_a - n_disc / 2):
                mcnemar_p += prob

    out["C2_diagnosis"] = {
        "check": {"acc_disease": acc_check, "n": n_chk},
        "no_check": {"acc_disease": acc_no_check, "n": n_nochk},
        "delta": acc_check - acc_no_check,
        "mcnemar": {"discord_check_only": discord_a,
                    "discord_no_check_only": discord_b, "p": mcnemar_p},
    }

    # G2 冒烟：抽 3 例检查命中明细（人工核验机制）
    g2_samples = []
    for r in check:
        test_turns = [t for t in r["turns"] if t.get("action") == "order_test"]
        if test_turns:
            g2_samples.append({
                "case_id": r["case_id"],
                "gold": r["gold"],
                "turns": [{"turn": t["turn"], "raw": t["test_raw"],
                           "canonical": t["test_canonical"],
                           "revealed": t["test_revealed"]} for t in test_turns],
            })
        if len(g2_samples) >= 3:
            break
    out["G2_samples"] = g2_samples

    out["config"] = {
        "doctor_model": "deepseek-chat", "diag_model": "qwen-max",
        "judge_disease": "qwen-plus", "judge_etiology": "deepseek-chat",
        "render_model": "qwen-flash", "doctor_temperature": 0.0,
        "n_cases": len(picked), "max_turns": MAX_TURNS, "jobs": JOBS,
    }
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cases", help="data/p2self_formal140_20261203.json")
    ap.add_argument("--probs", default="data/simulator_probs_v3_20261127.json")
    ap.add_argument("--out", default="outputs/m4_check")
    ap.add_argument("--job", default=None)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--max-turns", type=int, default=MAX_TURNS)
    ap.add_argument("--report-only", action="store_true")
    args = ap.parse_args()

    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)

    cases = json.load(open(args.cases, encoding="utf-8"))
    picked = pick_cases(cases)

    if args.report_only:
        rep = report(outdir, args.cases)
        with open(outdir / "m4_check_report.json", "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=2, default=str)
        print("=== G1 遵守率 ===", rep["G1_compliance"])
        print("=== G3 归一化 ===", {"rate": rep["G3_norm_rate"],
                                    "n_log": len(rep["G3_normalize_log"])})
        print("=== G4 独立性 ===", rep["G4_independence"])
        print("=== 指标② 隐瞒识别率 ===", rep["metric2_recognition"])
        print("=== 指标③ 检查兜底率 ===", rep["metric3_coverage"])
        print("=== C4 四格归因 ===", rep["C4_grid"])
        print("=== C2 诊断 ===", rep["C2_diagnosis"])
        print("=== G2 样本 ===", json.dumps(rep["G2_samples"], ensure_ascii=False)[:800])
        print(f"\n汇总 -> {outdir}/m4_check_report.json")
        return

    if args.job is None:
        print("请指定 --job 或 --report-only。可用 job：", list(JOBS))
        return

    spec = JOBS[args.job]
    sim = ConditionalSimulator.load(Path(args.probs))
    disc = Discriminator(cache_path=outdir / f"disc_cache_{args.job}_s{args.shard}.jsonl")

    shard = picked[args.shard::args.n_shards]
    out_path = outdir / f"dialogues_{args.job}_s{args.shard}.jsonl"
    completed = set()
    if out_path.exists():
        for line in open(out_path, encoding="utf-8"):
            line = line.strip()
            if line:
                completed.add(json.loads(line)["case_id"])

    print(f"[{args.job}] shard {args.shard}/{args.n_shards}：{len(shard)} 例 "
          f"(allow_test={spec['allow_test']})")

    t0 = time.time()
    n_done = 0
    with open(out_path, "a", encoding="utf-8") as f:
        for c in shard:
            if c["case_id"] in completed:
                continue
            try:
                d = run_one(c, sim, disc, spec["seed"], args.max_turns,
                            spec["allow_test"])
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
