#!/usr/bin/env python3
"""
D-20261204-21：诊断错误归因（纯离线分析，不重跑对话、不改任何机制）。

把每个基线的诊断错误拆成两层：
  1. 诊断层噪声   —— V0（全信息 oracle）也判错的病例，与问法无关的固有错误。
  2. 问法可归因的增量错误 —— 「V0 判对 且 基线 B 判错」的病例集合 I(B)。

对 I(B) 中每个病例读 D-20 落盘的 `withheld_key` 字段：
  - 关键证据缺失 = n_key_disclosed < n_key_total；
  - 缺失类型拆分：not_asked（没问到）/ withheld（问了被瞒）/ exhausted（漏答/轮次用尽，兜底类）。

判据（写死）：
  - E1 诊断层噪声上限 = 1 - acc(V0)；
  - E2(B) = |{I(B) 中关键证据缺失的病例}| / |I(B)|，并拆分缺失类型；
  - E3 根因判定：
      * E2 普遍高  → 样本量不足主导；
      * E2 普遍低 且 E1 >= 基线间最大差异(~9pp)  → 诊断层分辨率不足主导。

输入 : outputs/d20_subtask_b/dialogues_{baseline}_s*.jsonl
输出 : outputs/d21_error_attribution/{attribution.json, attribution.csv, v0_right_b_wrong_cases.csv, ...}
"""
import argparse
import json
import glob
import os
from collections import Counter, OrderedDict

# 诊断判据字段：d14_report.json 的 acc_disease 即 correct_by_layer.disease，
# 且已逐条核对 correct == correct_by_layer.disease（全 686 条一致）。
CORRECT_KEY = "correct"

DEFAULT_BASELINES = ["B0", "B1", "B3", "C1", "C2", "B3C2"]


def load_baseline(outdir: str, baseline: str) -> dict:
    """读 dialogues_{baseline}_s*.jsonl，返回 {case_id: record}。"""
    cases = {}
    pattern = os.path.join(outdir, f"dialogues_{baseline}_s*.jsonl")
    for fp in sorted(glob.glob(pattern)):
        with open(fp) as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                d = json.loads(line)
                cases[d["case_id"]] = d
    return cases


def key_missing(record: dict) -> bool:
    """关键证据缺失 = n_key_disclosed < n_key_total。"""
    wk = record.get("withheld_key") or {}
    return wk.get("n_key_disclosed", 0) < wk.get("n_key_total", 0)


def missing_types(record: dict) -> dict:
    """返回该病例关键证据缺失的类型拆分（事实 id 列表 + 计数，允许一例多类型）。"""
    wk = record.get("withheld_key") or {}
    types = {}
    for t in ("not_asked", "withheld", "exhausted"):
        lst = wk.get(t, []) or []
        types[t] = list(lst)
    return types


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", default="outputs/d20_subtask_b",
                    help="D-20 落盘目录（含 dialogues_*.jsonl）")
    ap.add_argument("--baselines", nargs="*", default=None,
                    help="基线列表，默认 B0,B1,B3,C1,C2,B3C2")
    ap.add_argument("--result-dir", default="outputs/d21_error_attribution",
                    help="归因结果输出目录")
    args = ap.parse_args()

    baselines = args.baselines if args.baselines is not None else DEFAULT_BASELINES
    os.makedirs(args.result_dir, exist_ok=True)

    V0 = load_baseline(args.outdir, "V0")
    n_v0 = len(V0)
    v0_wrong = {cid for cid, d in V0.items() if not d[CORRECT_KEY]}

    # ---- E1：诊断层噪声上限 ----
    acc_v0 = (n_v0 - len(v0_wrong)) / n_v0
    E1 = 1.0 - acc_v0

    rows = []          # 每基线一行归因
    case_list = []     # 「V0 对 B 错」病例清单（人工抽查用）

    for base in baselines:
        B = load_baseline(args.outdir, base)
        common = set(V0) & set(B)
        only_v0 = sorted(set(V0) - set(B))
        n = len(common)

        v0_wrong_in_common = {cid for cid in common if cid in v0_wrong}
        v0_right_in_common = {cid for cid in common if cid not in v0_wrong}
        b_wrong = {cid for cid in common if not B[cid][CORRECT_KEY]}

        # 增量错误 I(B) = V0 对 且 B 错
        I = [cid for cid in common if cid in v0_right_in_common and cid in b_wrong]
        # 诊断噪声（对齐后） = V0 在 common 中也错
        noise = sorted(v0_wrong_in_common)

        I_keymissing = [cid for cid in I if key_missing(B[cid])]
        I_keyfull = [cid for cid in I if not key_missing(B[cid])]

        # 缺失类型拆分（在 I_keymissing 中，允许一例多类型）
        type_counter = Counter()
        for cid in I_keymissing:
            mt = missing_types(B[cid])
            for t in ("not_asked", "withheld", "exhausted"):
                if mt[t]:
                    type_counter[t] += 1

        E2 = len(I_keymissing) / len(I) if I else float("nan")

        row = OrderedDict()
        row["baseline"] = base
        row["n_common"] = n
        row["only_v0"] = ",".join(only_v0)
        row["acc_b"] = (n - len(b_wrong)) / n
        row["b_wrong"] = len(b_wrong)
        row["noise_v0wrong_in_common"] = len(noise)
        row["incremental_I"] = len(I)
        row["I_key_missing"] = len(I_keymissing)
        row["I_key_full"] = len(I_keyfull)
        row["E2"] = round(E2, 4) if I else None
        row["I_missing_not_asked"] = type_counter.get("not_asked", 0)
        row["I_missing_withheld"] = type_counter.get("withheld", 0)
        row["I_missing_exhausted"] = type_counter.get("exhausted", 0)
        rows.append(row)

        # 病例清单
        for cid in sorted(I):
            rec = B[cid]
            wk = rec.get("withheld_key") or {}
            mt = missing_types(rec)
            case_list.append({
                "baseline": base,
                "case_id": cid,
                "gold": rec.get("gold", ""),
                "pred": rec.get("pred", ""),
                "key_missing": key_missing(rec),
                "n_key_total": wk.get("n_key_total", 0),
                "n_key_disclosed": wk.get("n_key_disclosed", 0),
                "not_asked_ids": ";".join(mt["not_asked"]),
                "withheld_ids": ";".join(mt["withheld"]),
                "exhausted_ids": ";".join(mt["exhausted"]),
            })

    # ---- 汇总输出 ----
    report = {
        "config": {
            "outdir": args.outdir,
            "baselines": baselines,
            "correct_key": CORRECT_KEY,
            "note": "诊断判据=disease层(correct==correct_by_layer.disease 已逐条核对一致)；"
                    "V0=全信息oracle(100例)，各基线98例(性健康2例渲染400失败)。",
        },
        "E1_diagnostic_noise_ceiling": {
            "acc_v0": acc_v0,
            "E1": E1,
            "v0_wrong_count": len(v0_wrong),
            "v0_wrong_cases": sorted(v0_wrong),
        },
        "per_baseline": rows,
    }

    # 基线间最大准确率差（对齐后，与 E1 对比）
    accs = [r["acc_b"] for r in rows] + [acc_v0]
    max_gap = max(accs) - min(accs)
    report["baseline_max_acc_gap"] = round(max_gap, 4)

    # E2 摘要
    E2_vals = {r["baseline"]: r["E2"] for r in rows if r["E2"] is not None}
    report["E2_summary"] = E2_vals

    # ---- 写 JSON ----
    json_path = os.path.join(args.result_dir, "attribution.json")
    with open(json_path, "w") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    # ---- 写 CSV（归因表）----
    csv_path = os.path.join(args.result_dir, "attribution.csv")
    import csv as csvmod
    if rows:
        with open(csv_path, "w", newline="") as f:
            w = csvmod.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)

    # ---- 写病例清单 CSV ----
    cases_csv = os.path.join(args.result_dir, "v0_right_b_wrong_cases.csv")
    if case_list:
        with open(cases_csv, "w", newline="") as f:
            w = csvmod.DictWriter(f, fieldnames=list(case_list[0].keys()))
            w.writeheader()
            w.writerows(case_list)

    # ---- 打印结果 ----
    print("=" * 78)
    print("D-21 诊断错误归因（纯离线）")
    print("=" * 78)
    print(f"\nE1 诊断层噪声上限 = 1 - acc(V0) = 1 - {acc_v0:.4f} = {E1:.4f}")
    print(f"   V0 判错 {len(v0_wrong)} 例（全信息仍错，与问法无关）")
    print(f"   基线间最大准确率差 = {max_gap:.4f}（E1 是否 >= ~9pp 且与之间同量级）")
    print(f"\n{'baseline':<8}{'acc_b':>8}{'b_wrong':>9}{'noise':>7}{'I':>5}{'I_miss':>8}{'I_full':>8}{'E2':>8}")
    for r in rows:
        e2 = f"{r['E2']:.3f}" if r["E2"] is not None else "n/a"
        print(f"{r['baseline']:<8}{r['acc_b']:>8.3f}{r['b_wrong']:>9}"
              f"{r['noise_v0wrong_in_common']:>7}{r['incremental_I']:>5}"
              f"{r['I_key_missing']:>8}{r['I_key_full']:>8}{e2:>8}")
    print("\n缺失类型拆分（在 I_key_missing 中，允许一例多类型）：")
    for r in rows:
        print(f"   {r['baseline']:<8} not_asked={r['I_missing_not_asked']} "
              f"withheld={r['I_missing_withheld']} exhausted={r['I_missing_exhausted']}")

    print("\n输出文件：")
    print(f"   {json_path}")
    print(f"   {csv_path}")
    print(f"   {cases_csv}")


if __name__ == "__main__":
    main()
