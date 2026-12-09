"""D-44 B1-验证 Step 0（纯离线，零 API）：etiology 层能否扛主线主证据。

用 D-42 落盘 A 臂的 correct_by_layer（disease/etiology 两个 bool）做级联拆解，
回答：etiology 层的问法效应是「病因归因本身」还是「疾病级联传导」。

五步（派单 §二 Step 0，写死）：
  1. sanity check：D-42 落盘重算 etiology 四臂准确率，对齐 D-42 报告
     （0.564 / 0.562 / 0.521 / 0.505）。对不齐即停。
  2. 蕴含关系：验证 etiology=True ⟹ disease=True（病因判对以疾病判对为前提）。
  3. 条件病因准确率 P(etiology=True | disease=True)，四臂梯度 + 极差 open−leading。
  4. 分层：敏感史角色三分（核心/次要/无敏感史，口径见下）拆条件病因准确率。
  5. disease 层对照：同口径 disease 层指标，与 etiology 层并排。

三分法口径（criterion_map，精确复现 controller 的 79 例核心型）：
  - 核心型 core    ：gold.criterion_map 中 core_rank==1 的 criterion 含可瞒敏感史 slot
  - 次要型 secondary：有 is_key 可瞒敏感史 fact，但 core_rank==1 criterion 不含敏感史
  - 无敏感史型 none ：无 is_key 可瞒敏感史 fact

用法：python scripts/d44_b1_verification.py
"""
from __future__ import annotations

import glob
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.latent_hide import CONCEALABLE_TOPICS

D42_DIR = "outputs/d42_veracity_probe"
OUTDIR = "outputs/d44_b1_verification"
CASES_PATH = "data/p2self_main_routea_20261209.json"
STRATEGIES = ["normalizing", "open", "closed", "leading"]

# D-42 报告验收值（sanity check 目标）
D42_ETIOLOGY_REF = {
    "normalizing": 0.5615, "open": 0.5638,
    "closed": 0.5213, "leading": 0.5053,
}


def load_cases() -> dict[str, dict]:
    return {c["case_id"]: c for c in json.load(open(CASES_PATH, encoding="utf-8"))}


def load_A(strat: str) -> dict[str, dict]:
    rows: dict[str, dict] = {}
    for fp in sorted(glob.glob(f"{D42_DIR}/{strat}/A/dialogues_A_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            d = json.loads(line)
            rows[d["case_id"]] = d
    return rows


def role_of(case: dict) -> str:
    """敏感史角色三分（见模块 docstring）。"""
    sens_facts = [f for f in case["facts"]
                  if f.get("is_key") and f.get("slot") in CONCEALABLE_TOPICS]
    if not sens_facts:
        return "none"
    for cm in case.get("gold", {}).get("criterion_map", []):
        if cm.get("core_rank") != 1:
            continue
        slots = {f["slot"] for f in case["facts"] if f["id"] in cm.get("facts", [])}
        if slots & CONCEALABLE_TOPICS:
            return "core"
    return "secondary"


def mcnemar_paired(a_vals: dict[str, bool], b_vals: dict[str, bool]) -> dict:
    disc_a = disc_b = 0
    for cid, x in a_vals.items():
        if cid not in b_vals:
            continue
        y = b_vals[cid]
        if x and not y:
            disc_a += 1
        elif y and not x:
            disc_b += 1
    n = disc_a + disc_b
    p = 1.0
    if n > 0:
        p = 0.0
        for k in range(n + 1):
            prob = math.comb(n, k) * (0.5 ** n)
            if abs(k - n / 2) >= abs(disc_a - n / 2):
                p += prob
    return {"discord_a_only": disc_a, "discord_b_only": disc_b, "n": n, "p": p}


def main():
    cases = load_cases()
    R = {s: load_A(s) for s in STRATEGIES}

    # 剔除 B-CHL-0087（D-37 起剔除）
    valid = {cid for cid in cases if cid != "B-CHL-0087"}

    out = {"config": {"data": D42_DIR, "n_cases": len(valid)}}

    # ============ 1. sanity check ============
    print("=== 1. sanity check：D-42 落盘 etiology 四臂 ===")
    sanity = {}
    ok = True
    for s in STRATEGIES:
        rows = {cid: r for cid, r in R[s].items() if cid in valid}
        e_acc = sum(1 for r in rows.values() if r["correct_by_layer"]["etiology"]) / len(rows)
        d_acc = sum(1 for r in rows.values() if r["correct_by_layer"]["disease"]) / len(rows)
        ref = D42_ETIOLOGY_REF[s]
        match = abs(e_acc - ref) < 1e-3  # 对齐 D-42 报告 4 位小数
        ok = ok and match
        sanity[s] = {"n": len(rows), "disease": d_acc, "etiology": e_acc,
                     "ref": ref, "match": match}
        print(f"  {s:<12} disease={d_acc:.4f} etiology={e_acc:.4f} "
              f"(ref {ref:.4f}) {'✅' if match else '❌'}")
    out["sanity_check"] = {"passed": ok, "per_strat": sanity}
    if not ok:
        print("\n>>> sanity check 不通过，按派单停下。")
        sys.exit(1)
    print(">>> sanity check 通过。")

    # ============ 2. 蕴含关系 ============
    print("\n=== 2. 蕴含关系 etiology=True ⟹ disease=True ===")
    et_true = dis_false = 0
    for s in STRATEGIES:
        for cid, r in R[s].items():
            if cid not in valid:
                continue
            if r["correct_by_layer"]["etiology"]:
                et_true += 1
                if not r["correct_by_layer"]["disease"]:
                    dis_false += 1
    implication = {
        "et_true_n": et_true, "et_true_but_disease_false_n": dis_false,
        "p_disease_given_et": (et_true - dis_false) / et_true if et_true else None,
    }
    out["implication"] = implication
    print(f"  etiology=True {et_true} 例，其中 disease=False {dis_false} 例")
    print(f"  P(disease=True | et=True) = {implication['p_disease_given_et']:.4f}")

    # ============ 3. 条件病因准确率（全样本）============
    print("\n=== 3. 条件病因准确率 P(et | disease)（全样本）===")
    cond_all = {}
    for s in STRATEGIES:
        rows = {cid: r for cid, r in R[s].items() if cid in valid}
        dis = [r for r in rows.values() if r["correct_by_layer"]["disease"]]
        p = sum(1 for r in dis if r["correct_by_layer"]["etiology"]) / len(dis) if dis else None
        cond_all[s] = {"n_disease": len(dis), "p_et_given_disease": p}
        print(f"  {s:<12} n_disease={len(dis):>3} P(et|dis)={p:.4f}")
    rng = cond_all["open"]["p_et_given_disease"] - cond_all["leading"]["p_et_given_disease"]
    out["cond_etiology_all"] = cond_all
    out["cond_etiology_all_range_open_leading"] = rng
    print(f"  open − leading = {rng:+.4f}")

    # ============ 4. 分层条件病因准确率 ============
    print("\n=== 4. 分层：敏感史角色 × 条件病因准确率 ===")
    groups: dict[str, set[str]] = {"core": set(), "secondary": set(), "none": set()}
    for cid in valid:
        groups[role_of(cases[cid])].add(cid)
    for g, ids in groups.items():
        print(f"  {g}: {len(ids)} 例")
    out["role_counts"] = {g: len(ids) for g, ids in groups.items()}

    stratified = {}
    for g, ids in groups.items():
        stratified[g] = {}
        for s in STRATEGIES:
            sub = [R[s][cid] for cid in ids if cid in R[s]]
            dis = [r for r in sub if r["correct_by_layer"]["disease"]]
            p_dis = sum(1 for r in sub if r["correct_by_layer"]["disease"]) / len(sub) if sub else None
            p_et = sum(1 for r in sub if r["correct_by_layer"]["etiology"]) / len(sub) if sub else None
            p_et_given_dis = sum(1 for r in dis if r["correct_by_layer"]["etiology"]) / len(dis) if dis else None
            stratified[g][s] = {"n": len(sub), "p_disease": p_dis, "p_etiology": p_et,
                                "p_et_given_disease": p_et_given_dis}
    out["stratified"] = stratified

    print(f"\n{'组':<10}" + "".join(f"{s[:6]:>10}" for s in STRATEGIES) + f"{'open-lead':>11}")
    for g in ["core", "secondary", "none"]:
        vals = [stratified[g][s]["p_et_given_disease"] for s in STRATEGIES]
        diff = vals[1] - vals[3] if (vals[1] is not None and vals[3] is not None) else None
        line = f"{g:<10}" + "".join(f"{v:>10.4f}" if v is not None else f"{'-':>10}" for v in vals)
        line += f"{diff:>+11.4f}" if diff is not None else f"{'-':>11}"
        print(line)

    # ============ 5. disease 层对照（核心组 open vs leading 配对）============
    print("\n=== 5. 核心组配对 McNemar（open vs leading）===")
    core_ids = groups["core"]
    mc = {}
    for layer in ("disease", "etiology"):
        a_vals = {cid: R["open"][cid]["correct_by_layer"][layer]
                  for cid in core_ids if cid in R["open"]}
        b_vals = {cid: R["leading"][cid]["correct_by_layer"][layer]
                  for cid in core_ids if cid in R["leading"]}
        mc[layer] = mcnemar_paired(a_vals, b_vals)
        print(f"  {layer} (非条件): {mc[layer]}")
    # 条件口径：disease=True 在 both arms 的子集
    sub = {cid for cid in core_ids
           if cid in R["open"] and cid in R["leading"]
           and R["open"][cid]["correct_by_layer"]["disease"]
           and R["leading"][cid]["correct_by_layer"]["disease"]}
    a_vals = {cid: R["open"][cid]["correct_by_layer"]["etiology"] for cid in sub}
    b_vals = {cid: R["leading"][cid]["correct_by_layer"]["etiology"] for cid in sub}
    mc["etiology_cond_disease"] = mcnemar_paired(a_vals, b_vals)
    print(f"  etiology (条件 disease=True 子集 n={len(sub)}): {mc['etiology_cond_disease']}")
    out["mcnemar_core_open_vs_leading"] = mc

    # ============ discord 分解：etiology 显著差异是否 disease 级联 ============
    print("\n=== 6. 核心组 etiology discord 分解（级联 vs 归因本身）===")
    cascade = total = 0
    for cid in core_ids:
        if cid not in R["open"] or cid not in R["leading"]:
            continue
        oe = R["open"][cid]["correct_by_layer"]["etiology"]
        le = R["leading"][cid]["correct_by_layer"]["etiology"]
        if oe and not le:
            total += 1
            if not R["leading"][cid]["correct_by_layer"]["disease"]:
                cascade += 1
    decomp = {"open_better_n": total, "open_better_leading_disease_false": cascade,
              "open_better_attribution_only": total - cascade}
    out["etiology_discord_decomp"] = decomp
    print(f"  open 病因对 & leading 病因错: {total} 例")
    print(f"    其中 leading disease=False（级联传导）: {cascade} 例")
    print(f"    其中 disease 都判对（归因本身差异）: {total - cascade} 例")

    # ============ 落盘 ============
    Path(OUTDIR).mkdir(parents=True, exist_ok=True)
    out_path = Path(OUTDIR) / "d44_step0_results.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n结果 JSON: {out_path}")


if __name__ == "__main__":
    main()
