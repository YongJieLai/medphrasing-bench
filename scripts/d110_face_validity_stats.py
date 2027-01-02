#!/usr/bin/env python3
"""D-110 PhrSim face validity 统计：从落盘 responses 逐例重算。"""
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
RESP = ROOT / "data/d110_phrsim_face_validity_responses.json"
KEY = ROOT / "data/d110_phrsim_face_validity_key.json"

with open(RESP) as f:
    resp = json.load(f)
with open(KEY) as f:
    key = json.load(f)

# form_id -> group
group_map = {s["form_id"]: s["group"] for s in key["samples"]}
non_shame_ids = [i for i, g in group_map.items() if g == "non_shame"]
shame_ids = [i for i, g in group_map.items() if g == "shame"]
non_shame_ids.sort()
shame_ids.sort()

doctors = resp["_医生"]
responses = resp["responses"]

def q1(doc, ids):
    arr = responses[doc]["Q1"]
    return [arr[i - 1] for i in ids]

def q2(doc, ids):
    arr = responses[doc]["Q2"]
    return [arr[i - 1] for i in ids]

print("=" * 70)
print("Q1（会不会隐瞒，1–5）逐医生分组均值")
print("=" * 70)
rows = []
for d in doctors:
    ns = q1(d, non_shame_ids)
    sh = q1(d, shame_ids)
    mn, ms = np.mean(ns), np.mean(sh)
    rows.append((d, mn, ms, ms - mn))
    print(f"{d:6s}  non_shame mean={mn:.4f} (n={len(ns)})  shame mean={ms:.4f} (n={len(sh)})  diff={ms-mn:+.4f}")

ns_means = np.array([r[1] for r in rows])
sh_means = np.array([r[2] for r in rows])
diffs = np.array([r[3] for r in rows])
print()
print("跨医生均值：non_shame = %.4f, shame = %.4f, 平均差值 = %+.4f" % (
    ns_means.mean(), sh_means.mean(), diffs.mean()))
print("5 位医生同向（羞耻组 > 非羞耻组）:", (diffs > 0).all(), " 最小差值 = %+.4f" % diffs.min())

# 配对 t 检验（以医生为单元，df = n-1 = 4）
n = len(diffs)
d_mean = diffs.mean()
d_sd = diffs.std(ddof=1)
t = d_mean / (d_sd / math.sqrt(n))
df = n - 1
# Cohen's d_z (paired): mean diff / sd of diffs（与配对 t 对应，df=4 的医生单元）
cohen_d_z = d_mean / d_sd
# Cohen's d (pooled): mean diff / pooled SD of the raw 1--5 ratings（论文报告口径，每组 n=75）
all_ns = np.array([responses[d]["Q1"][i - 1] for d in doctors for i in non_shame_ids], dtype=float)
all_sh = np.array([responses[d]["Q1"][i - 1] for d in doctors for i in shame_ids], dtype=float)
sd_ns = all_ns.std(ddof=1)
sd_sh = all_sh.std(ddof=1)
pooled_sd = math.sqrt((sd_ns ** 2 + sd_sh ** 2) / 2)
cohen_d_pooled = (all_sh.mean() - all_ns.mean()) / pooled_sd
print()
print("配对 t 检验（医生为随机单元）：t=%.4f, df=%d" % (t, df))
print("Cohen's d_z (paired, 差值 SD) = %.4f" % cohen_d_z)
print("Cohen's d (pooled, 原始评分合并 SD, 论文口径) = %.4f" % cohen_d_pooled)

# Mann-Whitney U per doctor (15 vs 15)
print()
print("=" * 70)
print("Mann-Whitney U（每位医生 15 vs 15，最大 225）")
print("=" * 70)
for d in doctors:
    ns = np.array(q1(d, non_shame_ids), dtype=float)
    sh = np.array(q1(d, shame_ids), dtype=float)
    # U for shame vs non_shame (Mann-Whitney, one-sided greater)
    combined = np.concatenate([ns, sh])
    order = np.argsort(combined, kind="stable")
    ranks = np.empty_like(order, dtype=float)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and combined[order[j + 1]] == combined[order[i]]:
            j += 1
        avg = (i + j) / 2 + 1
        ranks[order[i:j + 1]] = avg
        i = j + 1
    rank_sh = ranks[len(ns):].sum()
    U = rank_sh - len(sh) * (len(sh) + 1) / 2
    print(f"{d:6s}  U(shame>non_shame) = {U:.1f} / 225")

# Q2 汇总
print()
print("=" * 70)
print("Q2（是否敏感主题）")
print("=" * 70)
for group, ids in [("non_shame", non_shame_ids), ("shame", shame_ids)]:
    yes = no = unc = 0
    for d in doctors:
        for a in q2(d, ids):
            if a == "是":
                yes += 1
            elif a == "否":
                no += 1
            else:
                unc += 1
    total = yes + no + unc
    print(f"{group:10s}  是={yes}/{total}  否={no}/{total}  不确定={unc}/{total}")

# 逐样例 Q1 均值（5 医生）与 Q2 多数判定
print()
print("=" * 70)
print("逐样例（form_id）Q1 均值 / Q2 多数判定 / 真实分组")
print("=" * 70)
for i in range(1, 31):
    vals = [responses[d]["Q1"][i - 1] for d in doctors]
    q2s = [responses[d]["Q2"][i - 1] for d in doctors]
    from collections import Counter
    q2_major = Counter(q2s).most_common(1)[0][0]
    g = group_map[i]
    print(f"form_id={i:2d}  group={g:10s}  Q1_mean={np.mean(vals):.2f}  Q2_major={q2_major}  ({','.join(q2s)})")
