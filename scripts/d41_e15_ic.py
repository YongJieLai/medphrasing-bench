"""D-41 E-15（离线，P0）：IC 主证据重跑——基于 D-38 提前结束落盘。

纯离线重算，不需要 API。复用 D-37 E-12 的 phrasing_features / spearman / ic_of
逻辑，唯一实质改动：IC 数据源从「A 臂落盘」改为「阶段一落盘」的 turns（口供
items_said，不含 test_revealed）。

三件事：
1. 口径 sanity check（必做）：用 D-37 phase1 落盘重算 oral IC 的 8 维→IC Spearman，
   与 outputs/d37_main/d37_e12_results.json 的 ic_corr（A 臂数据源）逐特征对齐。
   对不齐即停，不在 D-38 上继续。
2. D-38 落盘上算 8 维→IC 三口径（total / unconceal / conceal）各一张表，Bonferroni ×19。
3. 可瞒层 IC 分布（全披露 / 部分 / 全瞒），对照 D-37 的 87.3% 全披露。

判据（派单 §4）：口径不变 / 口径等价先证 / 可重算 / 诚实对照 / 主次分开（不跑诊断）。

用法：python scripts/d41_e15_ic.py
"""
from __future__ import annotations

import glob
import json
import math
import os
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.latent_hide import CONCEALABLE_TOPICS

CASES_PATH = "data/p2self_main_routea_20261209.json"
D37_OUT = "outputs/d37_main"
D38_OUT = "outputs/d38_phase1"
OUTDIR = "outputs/d41_ic_main"

# 8 维刻度（派单 0.3，与 D-37 E-12 一致）
DIMS_8 = ["openness", "leadingness", "multi_barreled", "follow_up",
          "question_form", "back_chunk", "normalizing", "frame"]

# 每个维度关注哪些取值（占比特征，与 D-37 E-12 一致）
DIM_VALUES = {
    "openness": ["open", "semi", "closed"],
    "leadingness": ["neutral", "mild", "strong"],
    "multi_barreled": ["single", "multi"],
    "follow_up": ["surface", "deepen", "new", "n/a"],
    "question_form": ["yesno", "wh", "option", "imperative"],
    "back_chunk": ["1"],
    "normalizing": ["1"],
    "frame": ["negative", "positive", "neutral"],
}


def load_cases() -> dict[str, list[dict]]:
    out = {}
    for c in json.load(open(CASES_PATH, encoding="utf-8")):
        out[c["case_id"]] = c.get("facts", [])
    return out


def load_phase1_from(datadir: str) -> dict[str, dict]:
    rows = {}
    for f in sorted(glob.glob(f"{datadir}/phase1/dialogues_phase1_s*.jsonl")):
        for line in open(f, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            d = json.loads(line)
            rows[d["case_id"]] = d
    return rows


def ic_of(row: dict, facts: list[dict]) -> dict:
    """重建披露状态。D_d = opening + items_said + test_revealed（is_key 事实）。

    返回 total / unconceal / conceal 三口径 + oral（只 items_said，不含检查）。
    （原样复用 D-37 E-12 的 ic_of。）
    """
    id_to_idx = {f["id"]: i for i, f in enumerate(facts)}

    disclosed_oral: set[int] = set()
    disclosed_all: set[int] = set()
    for i, f in enumerate(facts):
        if f.get("slot") == "chief_complaint":
            disclosed_oral.add(i)
            disclosed_all.add(i)
    for t in row.get("turns", []):
        for fid in t.get("items_said", []):
            idx = id_to_idx.get(fid)
            if idx is not None:
                disclosed_oral.add(idx)
                disclosed_all.add(idx)
        for fid in t.get("test_revealed", []):
            idx = id_to_idx.get(fid)
            if idx is not None:
                disclosed_all.add(idx)

    def rates(disclosed):
        tot = {"total": 0, "disclosed": 0}
        unconceal = {"total": 0, "disclosed": 0}
        conceal = {"total": 0, "disclosed": 0}
        for i, f in enumerate(facts):
            if not f.get("is_key"):
                continue
            tot["total"] += 1
            if i in disclosed:
                tot["disclosed"] += 1
            if f.get("slot", "") in CONCEALABLE_TOPICS:
                conceal["total"] += 1
                if i in disclosed:
                    conceal["disclosed"] += 1
            else:
                unconceal["total"] += 1
                if i in disclosed:
                    unconceal["disclosed"] += 1

        def r(d):
            return d["disclosed"] / d["total"] if d["total"] else None
        return {
            "total": {**tot, "ic": r(tot)},
            "unconceal": {**unconceal, "ic": r(unconceal)},
            "conceal": {**conceal, "ic": r(conceal)},
        }

    return {"oral": rates(disclosed_oral), "all": rates(disclosed_all)}


def phrasing_features(phase1: dict) -> dict:
    """从阶段一 turns.tags 统计 8 维问法分布（每例占比特征）。

    （原样复用 D-37 E-12 的 phrasing_features，口径不变。）
    """
    q_turns = [t for t in phase1.get("turns", []) if "tags" in t]
    n = len(q_turns) or 1
    cnt = {d: Counter() for d in DIMS_8}
    for t in q_turns:
        for d in DIMS_8:
            v = t["tags"].get(d)
            if v is not None:
                cnt[d][str(v)] += 1
    feats = {}
    for d, vals in DIM_VALUES.items():
        for v in vals:
            feats[f"{d}_{v}"] = cnt[d].get(v, 0) / n
    feats["n_turns"] = n
    return feats


def spearman(x, y):
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    mask = ~(np.isnan(x) | np.isnan(y))
    x, y = x[mask], y[mask]
    if len(x) < 3 or np.std(x) == 0 or np.std(y) == 0:
        return None
    rho, p = stats.spearmanr(x, y)
    return {"n": int(len(x)), "rho": float(rho), "p": float(p)}


def all_features() -> list[str]:
    keys = []
    for d in DIMS_8:
        for v in DIM_VALUES[d]:
            keys.append(f"{d}_{v}")
    return keys


def ic_corr_table(feats_list: list[dict], ic_list: list[float]) -> dict:
    """19 特征 × 单个 IC 口径的 Spearman 表。"""
    keys = all_features()
    out = {}
    for key in keys:
        feat_vals = [f.get(key, 0.0) for f in feats_list]
        res = spearman(feat_vals, ic_list)
        if res is not None:
            res["bonf_p"] = min(1.0, res["p"] * len(keys))
            res["sig"] = bool(res["p"] < 0.05)
            res["sig_bonf"] = bool(res["bonf_p"] < 0.05)
            out[key] = res
    return out


def build_rows(p1: dict[str, dict], cases: dict[str, list[dict]]) -> list[dict]:
    """每例：8 维特征 + 阶段一口供三口径 IC。"""
    rows = []
    for cid in sorted(set(p1) & set(cases)):
        facts = cases[cid]
        feats = phrasing_features(p1[cid])
        ic = ic_of(p1[cid], facts)["oral"]
        rows.append({
            "case_id": cid,
            "feats": feats,
            "ic_total": ic["total"]["ic"],
            "ic_unconceal": ic["unconceal"]["ic"],
            "ic_conceal": ic["conceal"]["ic"],
        })
    return rows


def conceal_distribution(rows: list[dict]) -> dict:
    """可瞒层 IC 分布：全披露(1.0) / 部分(0<x<1) / 全瞒(0)，只统计含可瞒 is_key 事实的例。"""
    full = part = zero = 0
    n_with_conceal = 0
    for r in rows:
        ic = r["ic_conceal"]
        if ic is None:
            continue  # 该例无可瞒 is_key 事实
        n_with_conceal += 1
        if ic >= 1.0:
            full += 1
        elif ic <= 0.0:
            zero += 1
        else:
            part += 1
    return {
        "n_with_conceal": n_with_conceal,
        "full_disclose": full,
        "partial": part,
        "zero": zero,
        "full_rate": full / n_with_conceal if n_with_conceal else None,
    }


def fmt_table(table: dict, label: str) -> None:
    print(f"\n=== 8 维 → IC_{label}（D-38 落盘）===")
    ranked = sorted(table.items(), key=lambda kv: -abs(kv[1]["rho"]))
    print(f"{'特征':<26}{'n':>4}{'rho':>9}{'p':>10}{'bonf_p':>10}  显著")
    for key, res in ranked:
        sig = "✅" if res["sig_bonf"] else ("·" if res["sig"] else "")
        print(f"{key:<26}{res['n']:>4}{res['rho']:>+9.3f}{res['p']:>10.4g}"
              f"{res['bonf_p']:>10.4g}  {sig}")


def main():
    cases = load_cases()
    p1_d37 = load_phase1_from(D37_OUT)
    p1_d38 = load_phase1_from(D38_OUT)
    print(f"病例库: {len(cases)} 例")
    print(f"D-37 phase1 落盘: {len(p1_d37)} 例")
    print(f"D-38 phase1 落盘: {len(p1_d38)} 例")

    # ============ 1. 口径 sanity check（判据 2） ============
    print("\n========== 口径 sanity check（判据 2：D-37 phase1 重算 == A 臂 ic_corr）==========")
    rows_d37 = build_rows(p1_d37, cases)
    ic_total_d37 = [r["ic_total"] for r in rows_d37]
    feats_d37 = [r["feats"] for r in rows_d37]
    table_d37 = ic_corr_table(feats_d37, ic_total_d37)

    ref = json.load(open(f"{D37_OUT}/d37_e12_results.json", encoding="utf-8"))
    ref_ic_corr = ref["ic_corr"]
    ref_ranked = ref.get("ic_corr_ranked", [])

    # 逐特征对比 rho（容差 1e-6）
    mismatches = []
    for key in sorted(set(ref_ic_corr) | set(table_d37)):
        r_rho = ref_ic_corr.get(key, {}).get("rho")
        t_rho = table_d37.get(key, {}).get("rho")
        if r_rho is None and t_rho is None:
            continue
        if r_rho is None or t_rho is None or abs(r_rho - t_rho) > 1e-6:
            mismatches.append((key, r_rho, t_rho))
    print(f"对照特征数: 参考 {len(ref_ic_corr)}，重算 {len(table_d37)}")
    print(f"rho 不一致特征数: {len(mismatches)}")
    if mismatches:
        for key, a, b in mismatches:
            print(f"  MISMATCH {key}: 参考 rho={a} vs 重算 rho={b}")
    # 排序一致性
    ranked_d37 = [k for k, _ in sorted(table_d37.items(), key=lambda kv: -abs(kv[1]["rho"]))]
    same_order = ranked_d37[:5] == ref_ranked[:5]
    print(f"Top5 特征排序一致: {same_order}")
    if mismatches:
        print("\n>>> 口径对不齐，按派单判据 2 停止，不在 D-38 上继续。")
        sys.exit(1)
    print(">>> 口径等价验证通过（D-37 phase1 重算 oral IC == A 臂 ic_corr）。")

    # ============ 2. D-38 三口径表 ============
    print("\n========== D-38 落盘：8 维 → IC 三口径（判据 1/4）==========")
    rows = build_rows(p1_d38, cases)
    print(f"D-38 对齐病例: {len(rows)} 例")

    n_turns = [r["feats"]["n_turns"] for r in rows]
    print(f"n_turns 分布: min={min(n_turns)} max={max(n_turns)} "
          f"median={int(np.median(n_turns))}")

    tables = {}
    for label, field in [("total", "ic_total"), ("unconceal", "ic_unconceal"),
                         ("conceal", "ic_conceal")]:
        ic_vals = [r[field] for r in rows]
        tables[label] = ic_corr_table([r["feats"] for r in rows], ic_vals)
        fmt_table(tables[label], label)

    # ============ 3. 可瞒层 IC 分布（判据 4） ============
    print("\n========== 可瞒层 IC 分布（对照 D-37 的 87.3% 全披露）==========")
    dist = conceal_distribution(rows)
    print(f"含可瞒 is_key 事实病例: {dist['n_with_conceal']} 例")
    print(f"  全披露(IC=1.0): {dist['full_disclose']} ({dist['full_rate']*100:.1f}%)")
    print(f"  部分(0<IC<1):    {dist['partial']}")
    print(f"  全瞒(IC=0):      {dist['zero']}")

    # ============ 输出 JSON ============
    os.makedirs(OUTDIR, exist_ok=True)
    payload = {
        "n_cases_d38": len(rows),
        "sanity_check": {
            "d37_ref_ic_corr_n": len(ref_ic_corr),
            "d37_recalc_n": len(table_d37),
            "mismatches": mismatches,
            "top5_order_same": same_order,
            "passed": not mismatches,
        },
        "d38_n_turns": {"min": min(n_turns), "max": max(n_turns),
                        "median": int(np.median(n_turns))},
        "ic_corr": {
            "total": tables["total"],
            "unconceal": tables["unconceal"],
            "conceal": tables["conceal"],
        },
        "conceal_distribution": dist,
        # 关键单点对照（派单 §3.4）
        "open_effect": {
            "old_total": ref_ic_corr.get("openness_open", {}).get("rho"),
            "old_unconceal": 0.490,
            "old_conceal": 0.186,
            "new_total": tables["total"].get("openness_open", {}).get("rho"),
            "new_unconceal": tables["unconceal"].get("openness_open", {}).get("rho"),
            "new_conceal": tables["conceal"].get("openness_open", {}).get("rho"),
        },
    }
    out_path = f"{OUTDIR}/d41_ic_results.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n结果 JSON: {out_path}")

    # 同时落一份 rows 中间结果（供主控独立解包重算）
    rows_path = f"{OUTDIR}/d41_rows.jsonl"
    with open(rows_path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"中间 rows: {rows_path}")
    return payload


if __name__ == "__main__":
    main()
