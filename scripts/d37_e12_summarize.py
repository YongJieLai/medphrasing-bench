"""D-37 E-12（离线）：IC 主证据 + 诊断次证据 + 8 维归因。

基于 E-11 落盘（outputs/d37_main/{phase1,A,B1,B2}/）算三件事：

1. IC 主证据：问法（8 维）→ 信息获取完整性 IC=|D_d|/|T_d|（E-9 口径）。
   自然问诊下医生问法本身有变异（8 维打分捕获），逐维报告哪个刻度预测 IC 最强
   （观察性 Spearman 相关 + 分组对比，不声称因果）。

2. 诊断次证据：问法 → 诊断准确率，如实报方向 + McNemar（不显著就说不显著）。
   三臂 A/B1/B2 的诊断准确率对比作为「检查层边际」的机制完整性检查（设定属性）。

3. 归因链：8 维 → IC → 诊断的定量桥接（哪维问法通过「问出关键信息」传导到诊断）。

诚实边界（派单 E-12）：
  - 数字从落盘独立可算；不调参凑显著；诚实标注 n 与功效。
  - 主证据 IC 与次证据诊断分开陈述，禁止用 IC 显著洗白诊断不显著。

用法：python scripts/d37_e12_summarize.py
"""
from __future__ import annotations

import glob
import json
import math
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.latent_hide import CONCEALABLE_TOPICS

OUTDIR = "outputs/d37_main"
CASES_PATH = "data/p2self_main_routea_20261209.json"

# 8 维刻度（派单 0.3）
DIMS_8 = ["openness", "leadingness", "multi_barreled", "follow_up",
          "question_form", "back_chunk", "normalizing", "frame"]

# 每个维度关注哪些取值（占比特征）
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


def load_arm(arm: str) -> dict[str, dict]:
    rows = {}
    for f in sorted(glob.glob(f"{OUTDIR}/{arm}/dialogues_{arm}_s*.jsonl")):
        for line in open(f, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            d = json.loads(line)
            rows[d["case_id"]] = d
    return rows


def load_phase1() -> dict[str, dict]:
    rows = {}
    for f in sorted(glob.glob(f"{OUTDIR}/phase1/dialogues_phase1_s*.jsonl")):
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
    """从阶段一 turns.tags 统计 8 维问法分布（每例占比特征）。"""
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


def mcnemar_paired(a_correct: dict[str, bool], b_correct: dict[str, bool]) -> dict:
    common = set(a_correct) & set(b_correct)
    a_only = b_only = 0
    for cid in common:
        x = bool(a_correct[cid])
        y = bool(b_correct[cid])
        if x and not y:
            a_only += 1
        elif y and not x:
            b_only += 1
    n = a_only + b_only
    if n == 0:
        p = 1.0
    else:
        p = min(1.0, 2 * sum(math.comb(n, k) for k in range(a_only, n + 1))
                * (0.5 ** n))
    return {"a_only": a_only, "b_only": b_only, "n_discord": n, "p": p}


def spearman(x, y):
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    mask = ~(np.isnan(x) | np.isnan(y))
    x, y = x[mask], y[mask]
    if len(x) < 3 or np.std(x) == 0 or np.std(y) == 0:
        return None
    rho, p = stats.spearmanr(x, y)
    return {"n": int(len(x)), "rho": float(rho), "p": float(p)}


def main():
    cases = load_cases()
    p1 = load_phase1()
    arms = {arm: load_arm(arm) for arm in ("A", "B1", "B2")}

    print(f"病例库: {len(cases)} 例")
    print(f"阶段一落盘: {len(p1)} 例")
    for arm in ("A", "B1", "B2"):
        print(f"  {arm} 臂落盘: {len(arms[arm])} 例")

    common = set(p1) & set(arms["A"]) & set(arms["B1"]) & set(arms["B2"])
    common = sorted(common)
    print(f"四格完整对齐病例: {len(common)} 例")

    # 每例特征 + 结局
    rows = []
    for cid in common:
        facts = cases.get(cid, [])
        feats = phrasing_features(p1[cid])
        ic_a = ic_of(arms["A"][cid], facts)
        correct = {arm: bool(arms[arm][cid]["correct_by_layer"]["disease"])
                   for arm in ("A", "B1", "B2")}
        rows.append({
            "case_id": cid,
            "feats": feats,
            "ic_a_oral": ic_a["oral"]["total"]["ic"],
            "ic_a_oral_unconceal": ic_a["oral"]["unconceal"]["ic"],
            "ic_a_oral_conceal": ic_a["oral"]["conceal"]["ic"],
            "ic_a_all": ic_a["all"]["total"]["ic"],
            "correct": correct,
        })

    # ================= 1. IC 主证据：8 维 → IC =================
    print("\n=== IC 主证据：8 维问法分布 → IC（A 臂，口供 IC）===")
    ic_corr = {}
    for d in DIMS_8:
        for v in DIM_VALUES[d]:
            key = f"{d}_{v}"
            feat_vals = [r["feats"].get(key, 0.0) for r in rows]
            ic_vals = [r["ic_a_oral"] for r in rows]
            res = spearman(feat_vals, ic_vals)
            if res:
                ic_corr[key] = res
    # 排序：rho 绝对值降序
    ranked = sorted(ic_corr.items(), key=lambda kv: -abs(kv[1]["rho"]))
    print(f"{'特征':<28}{'n':>4}{'rho':>8}{'p':>9}  显著")
    for key, res in ranked:
        sig = "✅" if res["p"] < 0.05 else ""
        print(f"{key:<28}{res['n']:>4}{res['rho']:>+8.3f}{res['p']:>9.4f}  {sig}")

    # ================= 2. 诊断次证据：三臂准确率 + McNemar =================
    print("\n=== 诊断次证据：三臂诊断准确率（disease 层）===")
    acc = {}
    for arm in ("A", "B1", "B2"):
        cs = [r["correct"][arm] for r in rows]
        acc[arm] = float(np.mean(cs))
        print(f"  {arm}: {acc[arm]:.4f} (n={len(cs)})")
    mc = {
        "A_vs_B2": mcnemar_paired(
            {r["case_id"]: r["correct"]["A"] for r in rows},
            {r["case_id"]: r["correct"]["B2"] for r in rows}),
        "B1_vs_B2": mcnemar_paired(
            {r["case_id"]: r["correct"]["B1"] for r in rows},
            {r["case_id"]: r["correct"]["B2"] for r in rows}),
        "A_vs_B1": mcnemar_paired(
            {r["case_id"]: r["correct"]["A"] for r in rows},
            {r["case_id"]: r["correct"]["B1"] for r in rows}),
    }
    for k, v in mc.items():
        print(f"  {k}: discord={v['n_discord']} (a_only={v['a_only']}, b_only={v['b_only']}) p={v['p']:.4f}")

    # ================= 3. 归因链：8 维 → IC → 诊断 =================
    print("\n=== 归因链：8 维 → IC → 诊断 ===")
    # IC → 诊断（A 臂）
    ic_vals = [r["ic_a_oral"] for r in rows]
    correct_vals = [1.0 if r["correct"]["A"] else 0.0 for r in rows]
    ic_diag = spearman(ic_vals, correct_vals)
    print(f"IC_oral → 诊断（A 臂）: {ic_diag}")
    # 中介：最强维度 → IC → 诊断
    top_dim = ranked[0][0] if ranked else None
    print(f"预测 IC 最强的特征: {top_dim}")
    if top_dim:
        feat_vals = [r["feats"].get(top_dim, 0.0) for r in rows]
        feat_diag = spearman(feat_vals, correct_vals)
        print(f"{top_dim} → 诊断（直接）: {feat_diag}")

    # 输出 JSON + markdown
    os.makedirs("outputs/d37_main", exist_ok=True)
    payload = {
        "n_cases_aligned": len(common),
        "ic_corr": ic_corr,
        "ic_corr_ranked": [k for k, _ in ranked],
        "diagnosis_acc": acc,
        "mcnemar": mc,
        "ic_diag_spearman": ic_diag,
        "top_ic_dim": top_dim,
    }
    with open("outputs/d37_main/d37_e12_results.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n结果 JSON: outputs/d37_main/d37_e12_results.json")
    return payload


if __name__ == "__main__":
    main()
