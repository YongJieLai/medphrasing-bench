#!/usr/bin/env python3
"""D-20261204-23 汇总：合并 formal + expand，判 P2/P3 + 亚组拆分。

P2：扩样后 B0 vs B1 诊断准确率差，配对 McNemar p<0.05（坐实说多少传导）。
P3：诱导披露（B3 vs B1）、检查兜底（C2 vs C1）如实报——本单只扩 B0/B1（派单 §4），
    B3/C1/C2 沿用 D-20 formal 落盘（未扩样），如实标注。
亚组拆分（谱系混杂硬要求）：formal 亚组 vs expand 亚组，各自说多少传导方向 + 合并方向。

纯离线，读落盘 dialogues_*.jsonl。
"""
from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path


def load_rows(outdir: Path, baseline: str) -> dict[str, dict]:
    rows = {}
    for fp in sorted(outdir.glob(f"dialogues_{baseline}_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if line:
                r = json.loads(line)
                rows[r["case_id"]] = r
    return rows


def mcnemar_paired(a_rows: list[dict], b_rows: list[dict]) -> dict:
    """配对 McNemar（disease 层），口径与 d14_rerun.py 一致。"""
    b_by = {r["case_id"]: r for r in b_rows}
    disc_a = disc_b = 0
    for ra in a_rows:
        rb = b_by.get(ra["case_id"])
        if rb is None:
            continue
        x = bool(ra["correct_by_layer"]["disease"])
        y = bool(rb["correct_by_layer"]["disease"])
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


def acc(rows: list[dict]) -> tuple[float, int]:
    n = len(rows)
    if not n:
        return 0.0, 0
    return sum(1 for r in rows if r["correct_by_layer"]["disease"]) / n, n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--formal-dir", default="outputs/d20_subtask_b")
    ap.add_argument("--expand-dir", default="outputs/d23_expand")
    ap.add_argument("--out", default="outputs/d23_expand/d23_report.json")
    args = ap.parse_args()

    formal = Path(args.formal_dir)
    expand = Path(args.expand_dir)

    # 加载
    fB0 = load_rows(formal, "B0")
    fB1 = load_rows(formal, "B1")
    fB3 = load_rows(formal, "B3")
    fC1 = load_rows(formal, "C1")
    fC2 = load_rows(formal, "C2")
    eB0 = load_rows(expand, "B0")
    eB1 = load_rows(expand, "B1")

    report = {"config": {"formal_dir": args.formal_dir, "expand_dir": args.expand_dir}}

    # ---- P2：合并 B0 vs B1 ----
    merged_B0 = {**fB0, **eB0}
    merged_B1 = {**fB1, **eB1}
    common = sorted(set(merged_B0) & set(merged_B1))
    m = mcnemar_paired([merged_B0[c] for c in common], [merged_B1[c] for c in common])
    acc_b0 = acc([merged_B0[c] for c in common])
    acc_b1 = acc([merged_B1[c] for c in common])
    delta = acc_b0[0] - acc_b1[0]
    p2 = {"n_common": len(common), "acc_B0": acc_b0[0], "acc_B1": acc_b1[0],
          "delta_pp": round(delta * 100, 3), "mcnemar": m,
          "P2_pass": m["p"] < 0.05}
    report["P2"] = p2

    # ---- 亚组拆分（谱系混杂） ----
    def subgroup(name, b0, b1):
        c = sorted(set(b0) & set(b1))
        mm = mcnemar_paired([b0[x] for x in c], [b1[x] for x in c])
        a0 = acc([b0[x] for x in c])
        a1 = acc([b1[x] for x in c])
        return {"n_common": len(c), "acc_B0": a0[0], "acc_B1": a1[0],
                "delta_pp": round((a0[0] - a1[0]) * 100, 3), "mcnemar": mm}

    formal_sub = subgroup("formal", fB0, fB1)
    expand_sub = subgroup("expand", eB0, eB1)
    report["subgroup"] = {"formal": formal_sub, "expand": expand_sub}

    # ---- P3：B3 vs B1 / C2 vs C1（formal 未扩样，如实标注） ----
    p3 = {}
    b3b1 = mcnemar_paired([fB3[c] for c in sorted(set(fB3) & set(fB1))],
                          [fB1[c] for c in sorted(set(fB3) & set(fB1))])
    c2c1 = mcnemar_paired([fC2[c] for c in sorted(set(fC2) & set(fC1))],
                          [fC1[c] for c in sorted(set(fC2) & set(fC1))])
    p3["veracity_B3_vs_B1"] = {"note": "未扩样（派单§4只扩B0/B1），沿用D-20 formal落盘",
                               "mcnemar": b3b1}
    p3["backstop_C2_vs_C1"] = {"note": "未扩样，沿用D-20 formal落盘",
                               "mcnemar": c2c1}
    report["P3"] = p3

    # ---- 打印 ----
    print("=" * 76)
    print("D-23 汇总：说多少传导坐实（B0 vs B1）")
    print("=" * 76)
    print(f"\n【P2 合并】 common={p2['n_common']}, "
          f"acc B0={p2['acc_B0']:.4f} B1={p2['acc_B1']:.4f}, "
          f"delta={p2['delta_pp']}pp")
    print(f"  McNemar: discord {m['discord_a_only']} vs {m['discord_b_only']} "
          f"(n={m['n']}), p={m['p']:.4f}")
    print(f"  P2 达标 (p<0.05): {p2['P2_pass']}")

    print("\n【亚组拆分】")
    for name, s in [("formal", formal_sub), ("expand", expand_sub)]:
        mm = s["mcnemar"]
        print(f"  {name}: common={s['n_common']}, acc B0={s['acc_B0']:.4f} "
              f"B1={s['acc_B1']:.4f}, delta={s['delta_pp']}pp, "
              f"discord {mm['discord_a_only']}:{mm['discord_b_only']} p={mm['p']:.4f}")

    print("\n【P3 未扩样维度（沿用 D-20）】")
    for name, d in p3.items():
        mm = d["mcnemar"]
        print(f"  {name}: discord {mm['discord_a_only']}:{mm['discord_b_only']} "
              f"p={mm['p']:.4f} | {d['note']}")

    args.out and Path(args.out).write_text(
        json.dumps(report, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print(f"\n报告 -> {args.out}")


if __name__ == "__main__":
    main()
