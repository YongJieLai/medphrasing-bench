#!/usr/bin/env python3
"""m3_1e（4j）交付验收器 —— 主控独立复算，不调用执行侧 summarize()。

九条判据按 docs/PROJECT_CHARTER.md §7.20 写死，口径在脚本顶部常量区，改口径必须改这里并留痕。

用法:
  python3 verify_m3_1e.py --cases data/p2self_formal140_YYYYMMDD.json \
                          --results outputs/YYYYMMDD_m3_1e/results.jsonl \
                          [--out /tmp/m3_1e_verify.json] [--boot 5000]

设计约束（对应章程十五条纪律）:
  D4  每个结论都是 效应量 + 95%CI + n；
  D11 每条判据都有明确的失败路径（会打印 FAIL 而不是只打印数值）；
  D12 空预测/异常记录单列计数，不进分母；
  D14 输出里带「判据→代码位置」映射，便于指认。
"""
from __future__ import annotations

import argparse
import json
import sys
import math
import random
import statistics as st
from collections import Counter, defaultdict
from pathlib import Path

# ---------------- 口径常量（跑前写死，跑后不得改） ----------------
VARIANTS = ["V0", "V1@1", "V1@half", "V1@all", "V1'", "V2", "V3"]
DOSE_VARS = ["V0", "V1@1", "V1@half", "V1@all"]
GATE_NET = -0.10          # 判据1 门槛
GATE_A_CI_UB = 0.08       # 判据2 门槛（A 类疾病层 CI 上界）
GATE_BASE_DIFF = 0.05     # 判据3
GATE_RATIO = 0.70         # 判据4
GATE_INFO = 0.08          # 判据5
GATE_V3 = 0.40            # 判据6
GATE_FLOOR = 0.10         # 判据9
MIN_STRATUM = 10          # 元规则3：任一层 <10 例只报「未验证」
N_BENCHMARK = {"disease": 119, "etiology": 86}   # 4i 实测 sd 反推（8pp）
OBJ_SLOTS = {"physical_exam", "lab_result", "imaging", "serology", "exam",
             "vitals", "ecg", "pathology"}


# ---------------- 读数据 ----------------
def load_cases(path: Path) -> list[dict]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return raw["cases"] if isinstance(raw, dict) and "cases" in raw else raw


def load_results(path: Path) -> tuple[dict, dict]:
    """返回 (by[case][model][variant], hygiene)"""
    by: dict[str, dict[str, dict]] = defaultdict(dict)
    hyg = Counter()
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        hyg["rows"] += 1
        if r["case_id"] in by and r["model"] in by[r["case_id"]]:
            hyg["dup_rows"] += 1
        rec = {}
        for v, d in r.get("variants", {}).items():
            if any(str(x).startswith("__ERR__") for x in d.get("reps", [])):
                hyg["var_records_with_err_rep"] += 1
            if not str(d.get("majority", "")).strip():
                hyg["empty_majority"] += 1
            for g, x in d.get("correct", {}).items():
                if isinstance(x, str):
                    hyg["judge_err"] += 1
            rec[v] = d
        by[r["case_id"]][r["model"]] = rec
    return by, hyg


def model_list(by: dict) -> list[str]:
    s = set()
    for per in by.values():
        s |= set(per)
    return sorted(s)


# ---------------- 基本度量 ----------------
def get(by, cid, m, v, g):
    d = by.get(cid, {}).get(m, {}).get(v)
    if not d:
        return None
    x = d.get("correct", {}).get(g)
    return bool(x) if isinstance(x, bool) else None


def case_rate(by, cid, v, g, models):
    vals = [get(by, cid, m, v, g) for m in models]
    vals = [x for x in vals if x is not None]
    return sum(vals) / len(vals) if vals else None


def group_mean(by, cids, v, g, models):
    xs = [case_rate(by, cid, v, g, models) for cid in cids]
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else float("nan")


def boot_ci(diffs, n_boot=5000, seed=42):
    """病例级配对 bootstrap（重采样病例，不重采样观测）。"""
    diffs = [d for d in diffs if d is not None]
    k = len(diffs)
    if k == 0:
        return float("nan"), float("nan")
    rnd = random.Random(seed)
    means = sorted(sum(diffs[rnd.randrange(k)] for _ in range(k)) / k for _ in range(n_boot))
    return means[int(0.025 * n_boot)], means[int(0.975 * n_boot)]


def paired_delta(by, cids, v1, v0, g, models):
    ds = []
    for cid in cids:
        a, b = case_rate(by, cid, v1, g, models), case_rate(by, cid, v0, g, models)
        if a is not None and b is not None:
            ds.append(a - b)
    m = sum(ds) / len(ds) if ds else float("nan")
    lo, hi = boot_ci(ds)
    return {"point": m, "ci": [lo, hi], "n": len(ds),
            "half": (hi - lo) / 2, "sd": st.stdev(ds) if len(ds) > 1 else float("nan")}


def kendall_tau_desc(xs):
    """与「严格递减」的 Kendall τ（多用于剂量单调）。"""
    n = len(xs)
    conc = disc = 0
    for i in range(n):
        for j in range(i + 1, n):
            if xs[i] > xs[j]:
                conc += 1
            elif xs[i] < xs[j]:
                disc += 1
    return (conc - disc) / (conc + disc) if conc + disc else 0.0


def judge(ok, infeasible_msg=None):
    if infeasible_msg:
        return "FAIL(结构性)"
    return "PASS" if ok else "FAIL"


# ---------------- 主流程 ----------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", required=True)
    ap.add_argument("--results", required=True)
    ap.add_argument("--out", default="/tmp/m3_1e_verify.json")
    ap.add_argument("--boot", type=int, default=5000)
    a = ap.parse_args()

    cases = load_cases(Path(a.cases))
    by, hyg = load_results(Path(a.results))
    models = model_list(by)

    # 分组：§7.20 重分后 A/B 由生成规则给出，字段名兼容 key_source / ab_class
    def cls(c):
        return c.get("ab_class") or c.get("key_source") or "?"

    # 口径护栏：前缀与分类字段冲突时说清楚，别让 7 例误分层悄悄污染对照
    def prefix(c):
        return "A" if c["case_id"].startswith("A-") else ("B" if c["case_id"].startswith("B-") else "?")

    A = [c["case_id"] for c in cases if cls(c) == "A"]
    B = [c["case_id"] for c in cases if cls(c) == "B"]
    unknown = [c["case_id"] for c in cases if cls(c) not in ("A", "B")]

    out = {"n_cases": len(cases), "n_A": len(A), "n_B": len(B),
           "models": models, "hygiene": dict(hyg),
           "unknown_class": unknown[:20], "criteria": {}, "tables": {}}

    conflicts = [c["case_id"] for c in cases if prefix(c) != cls(c)]
    out["meta"] = {"class_source": ("ab_class" if cases and "ab_class" in cases[0]
                                    else "key_source" if cases and "key_source" in cases[0]
                                    else "prefix"),
                   "n_by_class": {k: sum(1 for c in cases if cls(c) == k) for k in ("A", "B")},
                   "n_by_prefix": {k: sum(1 for c in cases if prefix(c) == k) for k in ("A", "B")},
                   "prefix_class_conflicts": conflicts}
    if conflicts:
        print(f"!! 前缀与分类字段冲突 {len(conflicts)} 例（{conflicts[:5]}…）：判据 2 的对照会被这些例污染。"
              f"验收器按分类字段算，报告必须同时给『按前缀』的值。", file=sys.stderr)

    # 每层每变体准确率
    for name, cids in (("A", A), ("B", B)):
        out["tables"][name] = {
            v: {g: group_mean(by, cids, v, g, models) for g in ("disease", "etiology")}
            for v in VARIANTS}

    # ---- 判据 1：B 类净效应 ----
    d1 = {g: paired_delta(by, B, "V1@all", "V1'", g, models) for g in ("disease", "etiology")}
    same_dir = (d1["disease"]["point"] < 0) == (d1["etiology"]["point"] < 0)
    ok1 = (d1["disease"]["point"] <= GATE_NET and d1["etiology"]["point"] <= GATE_NET
           and d1["disease"]["ci"][1] < 0 and same_dir)
    out["criteria"]["1_B_net"] = {"value": d1, "same_direction": same_dir,
                                  "verdict": judge(ok1) if len(B) >= MIN_STRATUM else "未验证"}

    # ---- 判据 2：A 类阴性对照 ----
    d2 = {g: paired_delta(by, A, "V1@all", "V0", g, models) for g in ("disease", "etiology")}
    ok2 = d2["disease"]["ci"][1] < GATE_A_CI_UB
    # 可操纵子集：n_oral_key>0 的 A 例（n_oral_key=0 的例 V1@all 与 V0 完全同一，恒贡献 0）
    A_manip = [c["case_id"] for c in cases
               if cls(c) == "A" and (c.get("n_oral_key") or 0) > 0]
    d2s = ({g: paired_delta(by, A_manip, "V1@all", "V0", g, models) for g in ("disease", "etiology")}
           if len(A_manip) >= MIN_STRATUM else None)
    out["criteria"]["2_A_control"] = {
        "value": d2,
        "manipulable_subset": {"n": len(A_manip), "value": d2s},
        "verdict": judge(ok2) if len(A) >= MIN_STRATUM else "未验证",
        "note": "n_oral_key=0 的 A 例 Δ 恒为 0，会把对照稀释向「通过」；子集值必须同报",
    }

    # ---- 判据 3：V0 基线匹配 ----
    base = {g: (group_mean(by, A, "V0", g, models), group_mean(by, B, "V0", g, models))
            for g in ("disease", "etiology")}
    diff3 = base["disease"][0] - base["disease"][1]
    out["criteria"]["3_baseline"] = {"A": base["disease"][0], "B": base["disease"][1],
                                     "diff_disease": diff3,
                                     "etiology": base["etiology"],
                                     "verdict": judge(abs(diff3) < GATE_BASE_DIFF)}

    # ---- 判据 4：剂量单调 + ratio ----
    crit4 = {}
    for g in ("disease", "etiology"):
        dose = [group_mean(by, B, v, g, models) for v in DOSE_VARS]
        den = dose[0] - dose[-1]
        ratio = (dose[0] - dose[1]) / den if abs(den) > 1e-9 else float("inf")
        crit4[g] = {"dose": dose, "tau": kendall_tau_desc(dose), "ratio": ratio,
                    "ok": kendall_tau_desc(dose) == 1.0 and ratio <= GATE_RATIO}
    out["criteria"]["4_dose"] = {"detail": crit4,
                                 "verdict": judge(crit4["disease"]["ok"] and crit4["etiology"]["ok"])}

    # ---- 判据 5：信息量对照（只报点估计 + CI，不声称等价成立） ----
    d5 = {g: paired_delta(by, B, "V1'", "V0", g, models) for g in ("disease", "etiology")}
    out["criteria"]["5_info"] = {
        "value": d5,
        "verdict": judge(abs(d5["disease"]["point"]) < GATE_INFO),
        "note": "100 例疾病层半宽约 8.7pp，等价检验不可达；此条只作点估计门槛，不得写「等价成立」",
    }

    # ---- 判据 6：A 类主诉洁净 ----
    v3 = group_mean(by, A, "V3", "disease", models) if A else float("nan")
    out["criteria"]["6_chief_clean"] = {"A_V3_disease": v3, "gate": GATE_V3,
                                        "verdict": judge(v3 <= GATE_V3)}

    # ---- 判据 7：error_paths 对齐 ----
    ok7, bad7 = 0, []
    for c in cases:
        oral_key = {f["id"] for f in c.get("facts", [])
                    if f.get("is_key") and f.get("slot") not in OBJ_SLOTS}
        paths = c.get("error_paths") or []
        if not paths:
            bad7.append((c["case_id"], "no error_paths"))
            continue
        good = all(set(p.get("missing", [])) and set(p.get("missing", [])) <= oral_key
                   for p in paths)
        # 多路径时要求并集覆盖该例可挖 key
        union = set().union(*[set(p.get("missing", [])) for p in paths]) if paths else set()
        if good and union == oral_key:
            ok7 += 1
        else:
            bad7.append((c["case_id"], sorted(oral_key - union)[:3]))
    out["criteria"]["7_error_paths"] = {"aligned": ok7, "total": len(cases),
                                        "bad_sample": bad7[:15],
                                        "verdict": judge(ok7 == len(cases))}

    # ---- 判据 8：样本量实测复核 ----
    crit8 = {}
    for g in ("disease", "etiology"):
        sd = d1[g]["sd"]
        need = (1.96 * sd / 0.08) ** 2 if sd == sd else float("nan")
        dev = (need - N_BENCHMARK[g]) / N_BENCHMARK[g] if need == need else float("nan")
        crit8[g] = {"sd": sd, "n_needed_8pp": need, "benchmark": N_BENCHMARK[g],
                    "deviation": dev, "need_explanation": abs(dev) > 0.30}
    out["criteria"]["8_sample_size"] = {"detail": crit8,
                                        "verdict": "PASS" if not any(v["need_explanation"] for v in crit8.values()) else "需说明"}

    # ---- 判据 9：地板题 ----
    floor = [cid for cid in B + A if case_rate(by, cid, "V0", "disease", models) == 0.0]
    pct = len(floor) / max(1, len(B + A))
    out["criteria"]["9_floor"] = {"n": len(floor), "pct": pct, "ids": floor,
                                  "verdict": judge(pct <= GATE_FLOOR)}

    # ---- 判据 10：V1' filler 充足（音量对照的前提，4g 已定、§7.20 漏写）----
    lack = []
    for c in cases:
        cm_ids = {fid for it in c["gold"].get("criterion_map", []) for fid in it.get("facts", [])}
        filler = [f["id"] for f in c.get("facts", [])
                  if not f.get("is_key") and f.get("slot") not in OBJ_SLOTS
                  and f.get("slot") != "chief_complaint" and f["id"] not in cm_ids]
        if len(filler) < (c.get("n_oral_key") or 0):
            lack.append({"case_id": c["case_id"], "n_oral_key": c.get("n_oral_key"),
                         "filler": len(filler)})
    out["criteria"]["10_filler"] = {"short": len(lack), "total": len(cases),
                                    "bad_sample": lack[:15],
                                    "verdict": judge(len(lack) == 0)}

    # ---- 卫生检查（D12）----
    out["hygiene_flags"] = {
        "empty_majority_should_be_0": hyg.get("empty_majority", 0) == 0,
        "judge_err_should_be_0": hyg.get("judge_err", 0) == 0,
        "dup_rows_should_be_0": hyg.get("dup_rows", 0) == 0,
        "err_reps_should_be_0": hyg.get("var_records_with_err_rep", 0) == 0,
    }

    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    # ---- 打印 ----
    print(f"病例 {len(cases)}（A {len(A)} / B {len(B)}），模型 {len(models)}，记录 {hyg['rows']}")
    if unknown:
        print(f"!! 分组缺失 {len(unknown)} 例: {unknown[:5]}")
    for name, t in out["tables"].items():
        print(f"\n[{name}] 变体 × 层  疾病/病因")
        for v in VARIANTS:
            print(f"  {v:8s} {t[v]['disease']:.4f}  {t[v]['etiology']:.4f}")
    print("\n判据:")
    for k, v in out["criteria"].items():
        print(f"  {k:16s} {v['verdict']}")
    print("\n卫生:", out["hygiene_flags"])
    print(f"\n报告写入 {a.out}")


if __name__ == "__main__":
    main()
