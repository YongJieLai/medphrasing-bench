#!/usr/bin/env python3
"""D-25 动作 2：M5 诊断判官盲标表单抽取（缩小版 ~60 条）。

从 D-20 落盘诊断结果抽取盲标样本，产出 data/d25_m5_blind_form.csv。
表单只含 case_id / baseline / gold / pred，**隐藏 qwen 判官结果**（correct 等），
供主控独立盲标。分组（A 核心 / B 扩展 / C 对照）与 qwen 判官结果在对账阶段
由执行侧内部维护，不写入表单。

抽样方案（派单 §2.3）：
  A 核心群 11 例：V0 全信息仍错（判官固有噪声最干净候选，排除证据缺失混杂）
  B 扩展群 ~20 例：各 baseline 增量错误 I(B)=V0对但B错 的去重并集
  C 对照群 ~30 例：qwen 判对的病例，按六类疾病谱分层随机抽（防只抽难题确认偏误）

禁动区：禁重跑对话、禁改任何机制、禁改 qwen 判官结果——只在已落盘结果上抽样。
"""

import csv
import glob
import json
import random
from collections import Counter, defaultdict

# 六类疾病谱映射（依据 formal B 100 例的 case_id 前缀 + gold 诊断，
# 分类口径对齐 D-23 派单 §3.1 六类；可瞒事实类型为准）
CATEGORY = {
    # 1 物质使用障碍（可瞒：用药/物质滥用）
    "AUD": 1, "BZD": 1, "CAN": 1, "METH": 1, "NIC": 1, "OPI": 1, "OUD": 1,
    "POLY": 1, "STIM": 1, "STIMRX": 1, "TOBACCO": 1, "ANABOL": 1, "HYP": 1,
    # 2 性/生殖健康（可瞒：性史/感染暴露）
    "BV": 2, "CHL": 2, "DGI": 2, "ECTOP": 2, "HBV": 2, "HCV": 2, "HIV": 2,
    "HPV": 2, "HSV": 2, "MSM": 2, "PID": 2, "PREP": 2, "SW": 2, "SYP": 2, "TRICH": 2,
    # 3 精神障碍（可瞒：心理症状）
    "ADHD": 3, "AGORA": 3, "ANBP": 3, "ARFID": 3, "AUT": 3, "BDD": 3, "BED": 3,
    "BN": 3, "BPD": 3, "BPD2": 3, "GAD": 3, "GAME": 3, "GD": 3, "IAD": 3,
    "INSOM": 3, "MDD": 3, "OCD": 3, "PANIC": 3, "PTSD": 3, "SAD": 3, "SCZ": 3,
    "SSD": 3, "TOUR": 3,
    # 4 暴力/创伤/虐待（可瞒：受害经历）
    "CPA": 4, "CSA": 4, "ELDER": 4, "IPV": 4, "MIL": 4, "SA": 4, "STALK": 4,
    # 5 用药依从性/慢性病（可瞒：停药/不规律服药）
    "AF": 5, "ANTIDEP": 5, "ANTIPSY": 5, "ASTH": 5, "COPD": 5, "COST": 5,
    "DM": 5, "EPI": 5, "GOUT": 5, "HF": 5, "HTN": 5, "INSUL": 5, "OSTEO": 5,
    "STATIN": 5, "TB": 5, "THY": 5,
    # 6 其他敏感/尴尬（可瞒：尴尬症状/暴露史）
    "DELAY": 6, "DELIR": 6, "ED": 6, "FI": 6, "MCI": 6, "OCC": 6, "PPPD": 6,
    "RLS": 6, "UI": 6,
}

CATEGORY_NAME = {1: "物质使用", 2: "性/生殖", 3: "精神障碍",
                 4: "暴力/创伤", 5: "用药依从/慢性病", 6: "其他敏感"}

A_CORE = [
    "B-CHL-0087", "B-CPA-0076", "B-HIV-0079", "B-HYP-0007", "B-NIC-0045",
    "B-OCC-0097", "B-OUD-0005", "B-SA-0075", "B-SCZ-0062", "B-STALK-0077",
    "B-SW-0092",
]
BASELINES = ["B0", "B1", "B3", "C1", "C2", "B3C2"]
SEED = 20261208


def prefix(case_id: str) -> str:
    parts = case_id.split("-")
    return parts[1] if len(parts) > 1 else parts[0]


def category_of(case_id: str) -> int:
    return CATEGORY.get(prefix(case_id), 6)


def load(baseline: str, ddir: str) -> dict:
    cases = {}
    for f in sorted(glob.glob(f"{ddir}/dialogues_{baseline}_s*.jsonl")):
        for line in open(f):
            d = json.loads(line)
            cases[d["case_id"]] = d
    return cases


def main():
    rng = random.Random(SEED)
    ddir = "outputs/d20_subtask_b"
    V0 = load("V0", ddir)

    # ---- A 核心群：11 例（V0 全信息仍错） ----
    rows = []          # (case_id, baseline, gold, pred)
    group_of = {}      # case_id -> group（对账阶段内部用，不写表单）
    a_missing = [c for c in A_CORE if c not in V0]
    assert not a_missing, f"A 核心群缺落盘: {a_missing}"
    for cid in A_CORE:
        d = V0[cid]
        assert d["correct"] is False, f"A 核心群 {cid} 应为 V0 错例"
        rows.append((cid, "V0", d["gold"], d["pred"]))
        group_of[cid] = "A"

    # ---- B 扩展群：各 baseline 增量错误 I(B) 去重并集 ----
    I_by_base = {}
    for b in BASELINES:
        B = load(b, ddir)
        common = set(V0) & set(B)
        I = {c for c in common if V0[c]["correct"] and not B[c]["correct"]}
        I_by_base[b] = I
    I_union = set()
    first_base = {}
    for b in BASELINES:
        for cid in sorted(I_by_base[b]):
            if cid not in first_base:
                first_base[cid] = b
            I_union.add(cid)

    B_data = load_dicts(ddir)
    for cid in sorted(I_union):
        b = first_base[cid]
        d = B_data[b][cid]
        rows.append((cid, b, d["gold"], d["pred"]))
        group_of[cid] = "B"

    # ---- C 对照群：~30 例 qwen 判对，六类分层随机抽 ----
    excluded = set(group_of)
    pool = {cid: V0[cid] for cid in V0 if V0[cid]["correct"] and cid not in excluded}
    by_cat = defaultdict(list)
    for cid in pool:
        by_cat[category_of(cid)].append(cid)

    target = 30
    per_cat = target // 6  # 5
    c_picked = []
    for cat in range(1, 7):
        cands = sorted(by_cat.get(cat, []))
        rng.shuffle(cands)
        c_picked.extend(cands[:per_cat])
    # 不足补齐（按剩余池随机）
    picked_set = set(c_picked)
    remaining = [cid for cid in sorted(pool) if cid not in picked_set]
    rng.shuffle(remaining)
    need = target - len(c_picked)
    if need > 0:
        c_picked.extend(remaining[:need])
    c_picked = c_picked[:target]

    for cid in c_picked:
        d = V0[cid]
        rows.append((cid, "V0", d["gold"], d["pred"]))
        group_of[cid] = "C"

    # ---- 去重断言 + 统计 ----
    cids = [r[0] for r in rows]
    assert len(cids) == len(set(cids)), "表单存在重复 case_id"
    print(f"总样本: {len(rows)} 条")
    print(f"  A 核心: {sum(1 for r in rows if group_of[r[0]]=='A')}")
    print(f"  B 扩展: {sum(1 for r in rows if group_of[r[0]]=='B')}")
    print(f"  C 对照: {sum(1 for r in rows if group_of[r[0]]=='C')}")
    print(f"六类分布: {dict(Counter(category_of(r[0]) for r in rows))}")

    # ---- 输出表单（4 列，隐藏 correct） ----
    out = "data/d25_m5_blind_form.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["case_id", "baseline", "gold", "pred"])
        for cid, b, gold, pred in rows:
            w.writerow([cid, b, gold, pred])
    print(f"表单已写: {out}")

    # ---- 内部分组映射（含 qwen 判官结果，仅执行侧本地对账用，不入库） ----
    import os
    os.makedirs("outputs/d25_m5", exist_ok=True)
    meta = "outputs/d25_m5/blind_meta.json"
    meta_rows = []
    for cid, b, gold, pred in rows:
        d = V0[cid] if b == "V0" else B_data[b][cid]
        meta_rows.append({
            "case_id": cid, "baseline": b, "group": group_of[cid],
            "qwen_correct": d["correct"],
            "qwen_disease": d.get("correct_by_layer", {}).get("disease"),
        })
    with open(meta, "w", encoding="utf-8") as f:
        json.dump(meta_rows, f, ensure_ascii=False, indent=2)
    print(f"内部元数据（含 qwen 判官结果，供对账）: {meta}")


def load_dicts(ddir: str) -> dict:
    """baseline -> case_id -> dialogue dict（仅非 V0 baseline）。"""
    out = {}
    for b in BASELINES:
        out[b] = load(b, ddir)
    return out


if __name__ == "__main__":
    main()
