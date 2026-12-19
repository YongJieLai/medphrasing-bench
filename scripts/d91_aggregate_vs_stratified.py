#!/usr/bin/env python3
"""D-91 任务 C：聚合 vs 分层定量对比（逐 case_id 重算，含追溯）。

从落盘数据重算 G1（行为定义）与 G2（器质）两池的 open/leading 正确数，
合并为聚合口径，输出三行对比表。

数据来源（data/ 下 tar.gz，解包后逐 case_id 统计 majority_correct）：
  - G1 open   : data/d64_main_rerun.tar.gz  -> outputs/d64_main_rerun/g1/open/dialogues_s*.jsonl
  - G1 leading: data/d65_leading_rerun.tar.gz -> outputs/d65_leading_rerun/g1/leading/dialogues_s*.jsonl
  - G2        : data/d69_g2_cleaned.tar.gz  -> outputs/d69_g2_cleaned/g2_cleaned_137.jsonl
                （每行含 open_majority_correct / leading_majority_correct）

口径说明（诚信红线）：
  - 聚合 = 分层两池的并集（G1 398 + G2 137 = 535），G1 与 G2 的 case_id 零交集，
    不是独立新样本、不是新实验、不是新 claim。
  - G1 与 G2 的分池数字此前已逐例验证；本脚本只是把两个已验证池合并为聚合口径。

运行：python3 scripts/d91_aggregate_vs_stratified.py
"""
import json
import tarfile
import tempfile
import glob
import os
from collections import OrderedDict

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")


def load_jsonl_rows(path):
    rows = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def load_g1_open_leading():
    with tempfile.TemporaryDirectory() as tmp:
        open_files = []
        with tarfile.open(os.path.join(DATA_DIR, "d64_main_rerun.tar.gz"), "r:gz") as tf:
            for m in tf.getmembers():
                if m.isfile() and "g1/open/dialogues_s" in m.name and m.name.endswith(".jsonl"):
                    tf.extract(m, tmp)
                    open_files.append(os.path.join(tmp, m.name))
        lead_files = []
        with tarfile.open(os.path.join(DATA_DIR, "d65_leading_rerun.tar.gz"), "r:gz") as tf:
            for m in tf.getmembers():
                if m.isfile() and "g1/leading/dialogues_s" in m.name and m.name.endswith(".jsonl"):
                    tf.extract(m, tmp)
                    lead_files.append(os.path.join(tmp, m.name))

        open_cases = {}
        for f in sorted(open_files):
            for d in load_jsonl_rows(f):
                open_cases[d["case_id"]] = d

        lead_cases = {}
        for f in sorted(lead_files):
            for d in load_jsonl_rows(f):
                lead_cases[d["case_id"]] = d

        return open_cases, lead_cases


def load_g2():
    with tempfile.TemporaryDirectory() as tmp:
        with tarfile.open(os.path.join(DATA_DIR, "d69_g2_cleaned.tar.gz"), "r:gz") as tf:
            tf.extractall(tmp)
        g2_path = os.path.join(tmp, "outputs", "d69_g2_cleaned", "g2_cleaned_137.jsonl")
        return load_jsonl_rows(g2_path)


def count_correct(rows, key):
    return sum(1 for d in rows if d.get(key))


def main():
    open_cases, lead_cases = load_g1_open_leading()
    g2 = load_g2()

    g1_ids = set(open_cases.keys())
    g2_ids = set(d["case_id"] for d in g2)
    overlap = g1_ids & g2_ids

    # G1
    g1_n = len(g1_ids)
    g1_open = count_correct([open_cases[c] for c in g1_ids], "majority_correct")
    g1_lead = count_correct([lead_cases[c] for c in g1_ids], "majority_correct")

    # G2
    g2_n = len(g2)
    g2_open = count_correct(g2, "open_majority_correct")
    g2_lead = count_correct(g2, "leading_majority_correct")

    # 聚合
    agg_n = g1_n + g2_n
    agg_open = g1_open + g2_open
    agg_lead = g1_lead + g2_lead

    def delta(o, l, n):
        return (o - l) / n * 100

    rows = [
        ("G1 (behavior-defined, stratified)", g1_n, g1_open, g1_lead, delta(g1_open, g1_lead, g1_n)),
        ("G2 (organic, stratified)", g2_n, g2_open, g2_lead, delta(g2_open, g2_lead, g2_n)),
        ("Aggregate (G1 \u222a G2)", agg_n, agg_open, agg_lead, delta(agg_open, agg_lead, agg_n)),
    ]

    delta_pp = "\u0394(pp)"
    print("G1/G2 case_id 交集:", len(overlap), "（应 = 0）")
    print()
    print(f"{'口径':<28}{'N':>6}{'open':>9}{'leading':>11}{delta_pp:>10}")
    for label, n, o, l, dlt in rows:
        print(f"{label:<28}{n:>6}{o:>6}/{n:<3}{l:>8}/{n:<3}{dlt:>+9.2f}")

    print()
    print("校验：聚合 open = G1 open + G2 open =",
          g1_open, "+", g2_open, "=", agg_open)
    print("校验：聚合 leading = G1 leading + G2 leading =",
          g1_lead, "+", g2_lead, "=", agg_lead)
    print("校验：G1 \u0394 =", f"{delta(g1_open, g1_lead, g1_n):.2f}",
          "| G2 \u0394 =", f"{delta(g2_open, g2_lead, g2_n):.2f}",
          "| 聚合 \u0394 =", f"{delta(agg_open, agg_lead, agg_n):.2f}")


if __name__ == "__main__":
    main()
