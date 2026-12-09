"""D-40 汇总（离线）：三臂诊断准确率 + 铁证泄漏核对 + 改前改后对照。

读 outputs/d40_phase2/{B1,B2,A}/ 落盘，算：
1. 三臂 disease / etiology 两层准确率（判据 5：必须分两层报）
2. 铁证泄漏核对（判据 1）：B1 全开应拿到全部 L3 铁证，B2 禁开应拿不到任何 L3 铁证，硬泄漏 0
3. 三臂间 McNemar（B1 vs B2、A vs B1、A vs B2）
4. 改前（D-37 强制 16 轮）vs 改后（D-38 允许提前结束）三臂对照

用法：python scripts/d40_phase2_summarize.py
"""
from __future__ import annotations

import glob
import json
import math
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.latent_hide import CONCEALABLE_TOPICS

OUTDIR = "outputs/d40_phase2"
ARMS = ["A", "B1", "B2"]
CASES_PATH = "data/p2self_main_routea_20261209.json"
D37_OUT = "outputs/d37_main"

# D-37 改前三臂（强制 16 轮），来源 outputs/d37_main/d37_e12_results.json
D37_RESULTS = "outputs/d37_main/d37_e12_results.json"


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


def acc(rows: dict[str, dict], layer: str) -> float:
    if not rows:
        return 0.0
    return float(np.mean([bool(r["correct_by_layer"][layer]) for r in rows.values()]))


def mcnemar_paired(a: dict[str, dict], b: dict[str, dict], layer: str = "disease") -> dict:
    common = set(a) & set(b)
    a_only = b_only = 0
    for cid in common:
        x = bool(a[cid]["correct_by_layer"][layer])
        y = bool(b[cid]["correct_by_layer"][layer])
        if x and not y:
            a_only += 1
        elif y and not x:
            b_only += 1
    n = a_only + b_only
    if n == 0:
        p = 1.0
    else:
        # 单侧 ×2（D-31 口径）
        p = min(1.0, 2 * sum(math.comb(n, k) for k in range(a_only, n + 1))
                * (0.5 ** n))
    return {"a_only": a_only, "b_only": b_only, "n_discord": n, "p": p}


def l3_leak_check(rows: dict[str, dict]) -> dict:
    """判据 1：B1 全开应 l3_key_revealed==l3_key_ids；B2 禁开应 l3_key_revealed==[]。

    返回每臂的 L3 key 覆盖统计（硬泄漏 0 检查）。
    """
    n_cases = len(rows)
    n_l3_key_total = n_l3_key_revealed = 0
    b1_full = b2_none = 0  # 仅当 arm 已知时用，这里不区分
    for cid, r in rows.items():
        n_l3_key_total += len(r.get("l3_key_ids", []))
        n_l3_key_revealed += len(r.get("l3_key_revealed", []))
    return {
        "n_cases": n_cases,
        "n_l3_key_total": n_l3_key_total,
        "n_l3_key_revealed": n_l3_key_revealed,
        "key_reveal_rate": n_l3_key_revealed / n_l3_key_total if n_l3_key_total else 0.0,
    }


def has_conceal(cid: str, cases: dict[str, list[dict]]) -> bool:
    for f in cases.get(cid, []):
        if f.get("is_key") and f.get("slot", "") in CONCEALABLE_TOPICS:
            return True
    return False


def conceal_layered(cases: dict[str, list[dict]]) -> dict:
    """按「病例是否含可瞒 is_key 事实」分层，对比改前（D-37）vs 改后（D-40）disease 准确率。

    派单 §7 验收口径：下降是否主要落在可瞒病例上。
    """
    def load_from(dir_, arm):
        rows = {}
        for f in sorted(glob.glob(f"{dir_}/{arm}/dialogues_{arm}_s*.jsonl")):
            for line in open(f, encoding="utf-8"):
                line = line.strip()
                if not line:
                    continue
                d = json.loads(line)
                rows[d["case_id"]] = d
        return rows

    out = {}
    for arm in ARMS:
        old_rows = load_from(D37_OUT, arm)
        new_rows = load_from(OUTDIR, arm)
        out[arm] = {}
        for grp, cond in [("conceal", has_conceal), ("unconceal",
                          lambda c, cc: not has_conceal(c, cc))]:
            cids = [c for c in cases
                    if c in old_rows and c in new_rows
                    and (has_conceal(c, cases) if grp == "conceal"
                         else not has_conceal(c, cases))]
            n = len(cids)
            old = sum(bool(old_rows[c]["correct_by_layer"]["disease"]) for c in cids)
            new = sum(bool(new_rows[c]["correct_by_layer"]["disease"]) for c in cids)
            out[arm][grp] = {
                "n": n,
                "old_acc": old / n if n else None,
                "new_acc": new / n if n else None,
                "delta": (new - old) / n if n else None,
            }
    return out


def main():
    arms = {arm: load_arm(arm) for arm in ARMS}
    for arm in ARMS:
        print(f"{arm} 臂落盘: {len(arms[arm])} 例")

    common = set(arms["A"]) & set(arms["B1"]) & set(arms["B2"])
    print(f"三臂完整对齐病例: {len(common)} 例")

    # 1. 三臂两层准确率
    print("\n=== 三臂诊断准确率（改后，D-38 提前结束落盘）===")
    acc_disease = {}
    acc_etiology = {}
    for arm in ARMS:
        acc_disease[arm] = acc(arms[arm], "disease")
        acc_etiology[arm] = acc(arms[arm], "etiology")
        print(f"  {arm}: disease={acc_disease[arm]:.4f}  etiology={acc_etiology[arm]:.4f} "
              f"(n={len(arms[arm])})")

    # 2. 铁证泄漏核对
    print("\n=== 铁证泄漏核对（判据 1）===")
    leak = {}
    for arm in ARMS:
        leak[arm] = l3_leak_check(arms[arm])
        print(f"  {arm}: L3-key 覆盖 {leak[arm]['n_l3_key_revealed']}/{leak[arm]['n_l3_key_total']} "
              f"({leak[arm]['key_reveal_rate']:.3f})")

    # B1 全开 / B2 禁开的逐例核对
    b1_full = b2_none = 0
    for cid in common:
        r1 = arms["B1"][cid]
        r2 = arms["B2"][cid]
        if set(r1.get("l3_key_revealed", [])) == set(r1.get("l3_key_ids", [])):
            b1_full += 1
        if len(r2.get("l3_key_revealed", [])) == 0:
            b2_none += 1
    print(f"  B1 全开逐例拿全 L3-key 铁证: {b1_full}/{len(common)}")
    print(f"  B2 禁开逐例零 L3-key 铁证: {b2_none}/{len(common)}")

    # 3. McNemar
    print("\n=== 三臂间 McNemar（disease 层）===")
    mc = {
        "B1_vs_B2": mcnemar_paired(arms["B1"], arms["B2"], "disease"),
        "A_vs_B1": mcnemar_paired(arms["A"], arms["B1"], "disease"),
        "A_vs_B2": mcnemar_paired(arms["A"], arms["B2"], "disease"),
    }
    for k, v in mc.items():
        print(f"  {k}: discord={v['n_discord']} (a_only={v['a_only']}, b_only={v['b_only']}) p={v['p']:.4f}")

    # 4. 改前改后对照
    print("\n=== 改前（D-37 强制 16 轮）vs 改后（D-38 提前结束）三臂对照 ===")
    old_acc = None
    if os.path.exists(D37_RESULTS):
        ref = json.load(open(D37_RESULTS, encoding="utf-8"))
        old_acc = ref.get("diagnosis_acc")
    print(f"{'臂':<4}{'改前 disease':>14}{'改后 disease':>14}{'Δ':>8}")
    deltas = {}
    if old_acc:
        for arm in ARMS:
            old = old_acc.get(arm)
            new = acc_disease[arm]
            deltas[arm] = (new - old) if old is not None else None
            dstr = f"{deltas[arm]:+.4f}" if deltas[arm] is not None else "N/A"
            print(f"{arm:<4}{old if old is not None else 'N/A':>14.4f}{new:>14.4f}{dstr:>8}")
    else:
        print("  （D-37 结果文件缺失，无法对照）")

    # 检查层边际
    b1_b2_delta = acc_disease["B1"] - acc_disease["B2"]
    print(f"\n检查层边际 B1−B2（改后）= {b1_b2_delta:+.4f}（改前 +0.0532）")

    # 可瞒/不可瞒分层（派单 §7）
    cases = json.load(open(CASES_PATH, encoding="utf-8"))
    cases_by_id = {c["case_id"]: c.get("facts", []) for c in cases}
    layered = conceal_layered(cases_by_id)
    print("\n=== 可瞒/不可瞒分层：改前 vs 改后 disease 准确率 ===")
    for arm in ARMS:
        c = layered[arm]["conceal"]
        u = layered[arm]["unconceal"]
        print(f"  {arm} 可瞒(n={c['n']}): {c['old_acc']:.4f}→{c['new_acc']:.4f} "
              f"Δ{c['delta']:+.4f}  不可瞒(n={u['n']}): "
              f"{u['old_acc']:.4f}→{u['new_acc']:.4f} Δ{u['delta']:+.4f}")

    payload = {
        "n_cases_aligned": len(common),
        "acc_disease": acc_disease,
        "acc_etiology": acc_etiology,
        "l3_leak": leak,
        "b1_full_l3": b1_full,
        "b2_none_l3": b2_none,
        "mcnemar": mc,
        "old_acc_disease": old_acc,
        "delta_disease": deltas,
        "check_marginal": b1_b2_delta,
        "conceal_layered": layered,
    }
    out_path = f"{OUTDIR}/d40_phase2_results.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n结果 JSON: {out_path}")
    return payload


if __name__ == "__main__":
    main()
