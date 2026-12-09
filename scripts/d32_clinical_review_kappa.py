#!/usr/bin/env python3
"""D-32 T3：读医生回传的问卷，算真实性均分、像真人比例、合理比例、医生间一致性。

派单 §2 T3 / §4 判据（写死）：
  - 真实性均分（每位医生 + 合并）
  - 「像真人」比例：authenticity ≥ 4 的样本占比
  - 「合理」比例：plausible_yn=1 占比
  - 医生间一致性：authenticity 的 Fleiss' κ（≥3 名医生）/ Cohen's κ（2 名医生）

判据达标线（§4）：
  - 医生间一致性（真实性）κ ≥ 0.6
  - 「像真人」比例：≥ 80% 样本 authenticity 中位数 ≥ 4
  - 「合理」比例：≥ 80% 样本被评「合理」

用法：
  python scripts/d32_clinical_review_kappa.py                      # 读默认 form.csv
  python scripts/d32_clinical_review_kappa.py --form data/xxx.csv  # 指定医生回传文件

禁止项（§5）：禁止伪造评分——医生没评就不得编数据；本脚本对空问卷直接报
「等待评分回传」，不产出假结果。
"""
from __future__ import annotations

import argparse
import csv
import json
import os
from collections import Counter, defaultdict

import numpy as np


def load_form(path: str) -> list[dict]:
    rows = []
    with open(path, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            rows.append(r)
    return rows


def parse_ratings(rows: list[dict]):
    """解析评分，返回 (by_rater, by_sample)。

    by_rater: {rater_id: {sample_id: {"auth": int, "plausible": int}}}
    by_sample: {sample_id: [{"rater": id, "auth": int, "plausible": int}, ...]}
    """
    by_rater = defaultdict(dict)
    by_sample = defaultdict(list)
    for r in rows:
        rater = (r.get("rater_id") or "").strip()
        auth_raw = (r.get("authenticity_1to5") or "").strip()
        plaus_raw = (r.get("plausible_yn") or "").strip()
        sid = (r.get("sample_id") or "").strip()
        if not sid:
            continue
        if not rater or auth_raw == "" or plaus_raw == "":
            continue  # 该行未填，跳过
        try:
            auth = int(float(auth_raw))
            plaus = int(float(plaus_raw))
        except ValueError:
            continue
        rec = {"rater": rater, "auth": auth, "plausible": plaus}
        by_rater[rater][sid] = rec
        by_sample[sid].append(rec)
    return by_rater, by_sample


def cohen_kappa(a: list[int], b: list[int]) -> float:
    """2 名评分者的 Cohen's κ（nominal）。"""
    assert len(a) == len(b)
    n = len(a)
    if n == 0:
        return float("nan")
    cats = sorted(set(a) | set(b))
    p_o = sum(1 for x, y in zip(a, b) if x == y) / n
    p_e = 0.0
    for c in cats:
        p1 = sum(1 for x in a if x == c) / n
        p2 = sum(1 for y in b if y == c) / n
        p_e += p1 * p2
    if abs(1 - p_e) < 1e-12:
        return 0.0
    return (p_o - p_e) / (1 - p_e)


def fleiss_kappa(counts: np.ndarray) -> float:
    """Fleiss' κ（nominal）。counts: n_samples × k_categories 计数矩阵。"""
    n, k = counts.shape
    N = counts.sum(axis=1)
    if not np.all(N == N[0]):
        raise ValueError("Fleiss' κ 要求每个样本的评分者数相同")
    N = int(N[0])
    if N <= 1:
        return float("nan")
    P_i = (np.sum(counts.astype(float) ** 2, axis=1) - N) / (N * (N - 1))
    P_bar = float(np.mean(P_i))
    p_j = counts.sum(axis=0).astype(float) / (n * N)
    P_e = float(np.sum(p_j ** 2))
    if abs(1 - P_e) < 1e-12:
        return 0.0
    return (P_bar - P_e) / (1 - P_e)


def compute(by_rater, by_sample):
    n_raters = len(by_rater)
    n_samples = len(by_sample)
    rater_ids = sorted(by_rater)

    # 真实性均分（每位医生 + 合并）
    auth_by_rater = {}
    all_auth = []
    for rid in rater_ids:
        vals = [rec["auth"] for rec in by_rater[rid].values()]
        auth_by_rater[rid] = float(np.mean(vals)) if vals else float("nan")
        all_auth.extend(vals)
    auth_all = float(np.mean(all_auth)) if all_auth else float("nan")

    # 「像真人」比例：authenticity ≥ 4 的样本占比（按中位数口径 + 直接占比双口径）
    median_auth = {}
    for sid, recs in by_sample.items():
        median_auth[sid] = float(np.median([r["auth"] for r in recs]))
    like_median = sum(1 for v in median_auth.values() if v >= 4) / n_samples if n_samples else float("nan")
    like_direct = sum(1 for v in all_auth if v >= 4) / len(all_auth) if all_auth else float("nan")

    # 「合理」比例：plausible_yn=1 占比（直接占比 + 多数票双口径）
    plaus_all = [rec["plausible"] for recs in by_sample.values() for rec in recs]
    plaus_direct = sum(plaus_all) / len(plaus_all) if plaus_all else float("nan")
    plaus_majority = 0
    for sid, recs in by_sample.items():
        votes1 = sum(1 for r in recs if r["plausible"] == 1)
        if votes1 >= len(recs) / 2:
            plaus_majority += 1
    plaus_majority_ratio = plaus_majority / n_samples if n_samples else float("nan")

    # 医生间一致性：authenticity
    kappa = float("nan")
    kappa_method = None
    if n_raters >= 3:
        # Fleiss' κ：构造 n_samples × 5 计数矩阵
        cats = [1, 2, 3, 4, 5]
        counts = np.zeros((n_samples, len(cats)), dtype=int)
        for i, sid in enumerate(sorted(by_sample)):
            for rec in by_sample[sid]:
                if rec["auth"] in cats:
                    counts[i, rec["auth"] - 1] += 1
        kappa = fleiss_kappa(counts)
        kappa_method = f"Fleiss κ ({n_raters} raters)"
    elif n_raters == 2:
        common = sorted(set(by_rater[rater_ids[0]]) & set(by_rater[rater_ids[1]]))
        a = [by_rater[rater_ids[0]][s]["auth"] for s in common]
        b = [by_rater[rater_ids[1]][s]["auth"] for s in common]
        kappa = cohen_kappa(a, b)
        kappa_method = f"Cohen κ (2 raters, n={len(common)})"

    return {
        "n_raters": n_raters, "n_samples": n_samples,
        "rater_ids": rater_ids,
        "auth_mean_by_rater": auth_by_rater, "auth_mean_all": auth_all,
        "like_median_ratio": like_median, "like_direct_ratio": like_direct,
        "plausible_direct_ratio": plaus_direct,
        "plausible_majority_ratio": plaus_majority_ratio,
        "kappa": kappa, "kappa_method": kappa_method,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--form", default="data/d32_review_form.csv")
    ap.add_argument("--out", default="docs/d32_clinical_review_results.md")
    args = ap.parse_args()

    rows = load_form(args.form)
    by_rater, by_sample = parse_ratings(rows)

    if not by_rater:
        print("!!! 未检测到任何医生评分（rater_id / authenticity_1to5 / plausible_yn 为空）。")
        print("    等待主控协调真人医生回传评分后再运行本脚本。禁止伪造评分。")
        return

    res = compute(by_rater, by_sample)
    res["form_path"] = args.form

    # 判据判定
    kappa_ok = res["kappa"] == res["kappa"] and res["kappa"] >= 0.6  # 排除 nan
    like_ok = res["like_median_ratio"] == res["like_median_ratio"] and res["like_median_ratio"] >= 0.8
    plaus_ok = res["plausible_direct_ratio"] == res["plausible_direct_ratio"] and res["plausible_direct_ratio"] >= 0.8

    lines = []
    lines.append("# D-32 临床真实性盲评 · 一致率结果")
    lines.append("")
    lines.append(f"- 评分者数：{res['n_raters']}（{', '.join(res['rater_ids'])}）")
    lines.append(f"- 样本数：{res['n_samples']} 条")
    lines.append(f"- 数据来源：`{res['form_path']}`")
    lines.append("")
    lines.append("## 真实性均分（authenticity 1–5）")
    lines.append("")
    lines.append("| 评分者 | 均分 |")
    lines.append("|---|---|")
    for rid in res["rater_ids"]:
        lines.append(f"| {rid} | {res['auth_mean_by_rater'][rid]:.3f} |")
    lines.append(f"| **合并** | {res['auth_mean_all']:.3f} |")
    lines.append("")
    lines.append("## 「像真人」比例（authenticity ≥ 4）")
    lines.append("")
    lines.append(f"- 按样本中位数口径：{res['like_median_ratio']*100:.1f}%")
    lines.append(f"- 按全部评分直接占比：{res['like_direct_ratio']*100:.1f}%")
    lines.append("")
    lines.append("## 「合理」比例（plausible_yn=1）")
    lines.append("")
    lines.append(f"- 全部评分直接占比：{res['plausible_direct_ratio']*100:.1f}%")
    lines.append(f"- 按样本多数票口径：{res['plausible_majority_ratio']*100:.1f}%")
    lines.append("")
    lines.append("## 医生间一致性（authenticity）")
    lines.append("")
    lines.append(f"- 方法：{res['kappa_method']}")
    lines.append(f"- κ = {res['kappa']:.3f}")
    lines.append("")
    lines.append("## 判据判定（§4 达标线）")
    lines.append("")
    lines.append("| 指标 | 达标线 | 实测 | 判定 |")
    lines.append("|---|---|---|---|")
    lines.append(f"| 医生间一致性 κ | ≥ 0.6 | {res['kappa']:.3f} | {'✅ 达标' if kappa_ok else '❌ 未达标'} |")
    lines.append(f"| 「像真人」比例（中位数≥4） | ≥ 80% | {res['like_median_ratio']*100:.1f}% | {'✅ 达标' if like_ok else '❌ 未达标'} |")
    lines.append(f"| 「合理」比例（plausible_yn=1） | ≥ 80% | {res['plausible_direct_ratio']*100:.1f}% | {'✅ 达标' if plaus_ok else '❌ 未达标'} |")
    lines.append("")

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"结果已写: {args.out}")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
