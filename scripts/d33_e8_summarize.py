#!/usr/bin/env python3
"""D-33 E-8 汇总：无铁证（no-fe）病例库三轴诊断差 + 配对 McNemar。

派单 §2.4 判据（写死）：
  主　：Veracity（B3−B1）诊断差，配对 McNemar p<0.05
  次　：Volume（B0−B1）仍显著
  阴性：Backstop（C2−C1）应不显著（无客观检查可兜；若显著=建模有问题，停下回报）

两种结果都能写（禁止预设/挑拣）：
  显著   = 口供有效，只是平时被铁证掩盖；
  不显著 = 口供对诊断价值确实有限。

用法：python scripts/d33_e8_summarize.py --dir outputs/nofe
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import os
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.latent_hide import CONCEALABLE_TOPICS


def load(files) -> dict:
    s = {}
    for f in files:
        for line in open(f, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            d = json.loads(line)
            s[d["case_id"]] = d
    return s


def mcnemar_p(a: int, b: int) -> float:
    """配对 McNemar 精确双侧 p（a=A对B错, b=A错B对）。"""
    n = a + b
    if n == 0:
        return 1.0
    p_one = sum(math.comb(n, k) for k in range(a, n + 1)) * (0.5 ** n)
    return min(1.0, 2 * p_one)


def axis(label, A, B):
    common = set(A) & set(B)
    n = len(common)
    if n == 0:
        return {"label": label, "n": 0}
    na = sum(1 for c in common if A[c]["correct"])
    nb = sum(1 for c in common if B[c]["correct"])
    a_disc = sum(1 for c in common if A[c]["correct"] and not B[c]["correct"])
    b_disc = sum(1 for c in common if not A[c]["correct"] and B[c]["correct"])
    p = mcnemar_p(a_disc, b_disc)
    return {
        "label": label, "n": n,
        "acc_A": na / n, "acc_B": nb / n,
        "delta": (na - nb) / n,
        "discord": [a_disc, b_disc], "p": p,
    }


def disclose_conceal(data):
    """统计各基线可瞒事实的披露率（验证 Veracity 是否有可诱导的「口供」靶子）。"""
    from collections import defaultdict as _dd
    import glob as _g
    # 病例库路径：优先当前目录下的 nofe 病例库
    case_path = None
    for p in _g.glob("data/p2self_nofe_*.json"):
        case_path = p
        break
    if not case_path:
        return {b: (0, 0) for b in data}
    cases = {c["case_id"]: c for c in json.load(open(case_path, encoding="utf-8"))}
    out = {}
    for b, rows in data.items():
        d = t = 0
        for cid, row in rows.items():
            case = cases.get(cid)
            if not case:
                continue
            id_to_slot = {f["id"]: f["slot"] for f in case["facts"]}
            disc = set()
            for turn in row.get("turns", []):
                disc.update(turn.get("items_said", []))
                disc.update(turn.get("test_revealed", []))
            for fid, slot in id_to_slot.items():
                if slot in CONCEALABLE_TOPICS:
                    t += 1
                    if fid in disc:
                        d += 1
        out[b] = (d, t)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="outputs/nofe")
    args = ap.parse_args()

    baselines = ["B0", "B1", "B3", "C1", "C2"]
    data = {}
    for b in baselines:
        files = glob.glob(f"{args.dir}/dialogues_{b}_s*.jsonl")
        data[b] = load(files)
        print(f"  {b}: {len(data[b])} 例落盘")

    if len(data["B1"]) == 0:
        print("\n!!! 无落盘数据，请先跑 pipeline：")
        print("  python scripts/d14_rerun.py data/p2self_nofe_*.json --baseline B0/B1/B3/C1/C2 --out outputs/nofe --shard i --n-shards N")
        return

    axes = [
        ("说多少 Volume（B0 vs B1）", data["B0"], data["B1"]),
        ("诱导披露 Veracity（B3 vs B1）", data["B3"], data["B1"]),
        ("检查兜底 Backstop（C2 vs C1）", data["C2"], data["C1"]),
    ]

    print("\n=== E-8 无铁证三轴诊断差（配对 McNemar）===")
    print(f"{'轴':<30} {'n':>4} {'acc_A':>7} {'acc_B':>7} {'Δ':>8} {'discord':>9} {'p':>9} {'显著?':>5}")
    results = {}
    for label, A, B in axes:
        r = axis(label, A, B)
        results[label] = r
        sig = "是" if r["p"] < 0.05 else "否"
        print(f"{label:<30} {r['n']:>4} {r['acc_A']:>7.4f} {r['acc_B']:>7.4f} "
              f"{r['delta']*100:>+7.2f}% {str(r['discord']):>9} {r['p']:>9.4f} {sig:>5}")

    # 关键对照：B0 vs B3（区分 Volume 效应 vs Veracity 效应）
    b0_b3 = axis("对照 B0 vs B3（开放性）", data["B0"], data["B3"])
    results["对照 B0 vs B3（开放性）"] = b0_b3
    print(f"\n=== 关键对照：B0 vs B3（区分 Volume 与 Veracity 效应）===")
    print(f"  B0 acc={b0_b3['acc_A']:.4f}  B3 acc={b0_b3['acc_B']:.4f}  "
          f"discord={b0_b3['discord']}  p={b0_b3['p']:.4f}")
    if b0_b3["p"] >= 0.05:
        print("  → B0 与 B3 无显著差异：B3 的优势实为 open/semi 问法（Volume），非诱导披露（Veracity）。")

    # 可瞒事实披露统计（验证无铁证病例里是否存在「口供」可诱导）
    conceal = disclose_conceal(data)
    print(f"\n=== 可瞒事实披露（验证 Veracity 是否有靶子）===")
    for b in ("B0", "B1", "B3"):
        d, t = conceal[b]
        print(f"  {b}: 可瞒事实披露 {d}/{t} = {d/t:.3f}" if t else f"  {b}: 无可瞒事实")
    if all(conceal[b][1] == conceal[b][0] for b in ("B0", "B1", "B3")):
        print("  → 三基线可瞒事实全部 100% 披露：无铁证病例里无可瞒事实进入隐瞒抽取，Veracity 无靶子。")

    # 判据判定（派单 §2.4）
    vol = results["说多少 Volume（B0 vs B1）"]
    ver = results["诱导披露 Veracity（B3 vs B1）"]
    bck = results["检查兜底 Backstop（C2 vs C1）"]
    print("\n=== 判据（派单 §2.4）===")
    print(f"  主　Veracity（B3−B1）p<0.05：{ver['p']:.4f} → {'✅ 显著' if ver['p']<0.05 else '❌ 不显著'}")
    print(f"  次　Volume（B0−B1）仍显著：{vol['p']:.4f} → {'✅ 显著' if vol['p']<0.05 else '❌ 不显著'}")
    bck_sig = bck["p"] < 0.05
    print(f"  阴性 Backstop（C2−C1）应不显著：{bck['p']:.4f} → "
          f"{'⚠️ 显著（建模有问题，停下回报）' if bck_sig else '✅ 不显著（符合预期）'}")

    # 写 JSON（供主控重算）
    os.makedirs("outputs/d33_e8", exist_ok=True)
    out = "outputs/d33_e8/nofe_results.json"
    payload = {
        "note": "E-8 无铁证反事实消融。禁止预设结果；两结果都能写。",
        "axes": results,
        "verdict": {
            "veracity_significant": ver["p"] < 0.05,
            "volume_significant": vol["p"] < 0.05,
            "backstop_significant": bck_sig,
        },
    }
    with open(out, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n结果 JSON: {out}")


if __name__ == "__main__":
    main()
