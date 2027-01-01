#!/usr/bin/env python3
"""D-130 汇总分析：统一修正后次要实验的逐例合并 + Δ/b:c/p。

离线汇总，不调用 LLM。产出：
- outputs/d130_secondary_unification/final_summary.json
- outputs/d130_secondary_unification/g1_outlets/merged_per_case.jsonl
- outputs/d130_secondary_unification/g1_outlets/summary.json
- outputs/d130_secondary_unification/replication/merged_summary.json
- outputs/d130_secondary_unification/g3/summary.json
"""
import json
import math
import glob
from collections import defaultdict
from pathlib import Path

OUTDIR = Path("outputs/d130_secondary_unification")
RULEFIX = "data/p2self_d48_deep_rulefix.json"
BROAD_RULEFIX = "data/p2self_d48_broad_rulefix.json"
TARGET_DX = {"Gambling disorder", "Bulimia nervosa"}
REPL_MODELS = ["qwen-plus", "deepseek-chat", "glm-4-plus", "gpt-4o"]
NON_GPT = ["qwen-plus", "deepseek-chat", "glm-4-plus"]


def load_rulefix():
    return json.load(open(RULEFIX, encoding="utf-8"))


def target_ids():
    return {c["case_id"] for c in load_rulefix()
            if c["gold"]["diagnosis"] in TARGET_DX}


def load_dir(path, key="case_id"):
    """读取目录下所有 *.jsonl（跳过 disc_cache），按 key 去重（后写覆盖）。"""
    d = {}
    for fp in sorted(Path(path).glob("*.jsonl")):
        if fp.name.startswith("disc"):
            continue
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if key in r:
                d[r[key]] = r
    return d


def _read_new_rows(new_dir):
    """读取新落盘目录下的逐例结果（per_case_s*.jsonl 或 dialogues_s*.jsonl）。"""
    rows = {}
    for fp in sorted(Path(new_dir).glob("*.jsonl")):
        if fp.name.startswith("disc") or fp.name.endswith(".response"):
            continue
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if "case_id" in r and "majority_correct" in r:
                rows[r["case_id"]] = r
    return rows


def merge(old_dir, new_dir, tids):
    """旧落盘剔除 target，替换为新落盘 target；返回 {case_id: row}。"""
    old = load_dir(old_dir)
    merged = {cid: r for cid, r in old.items() if cid not in tids}
    merged.update(_read_new_rows(new_dir))
    return merged


def acc(rows):
    if not rows:
        return 0.0, 0
    return sum(r["majority_correct"] for r in rows.values()) / len(rows), len(rows)


def mcnemar(a, b):
    """a/b 为 {case_id: bool}；返回 b:c:n:p（b=a对b错, c=a错b对）。"""
    bb = cc = 0
    for cid, x in a.items():
        y = b.get(cid)
        if y is None:
            continue
        if x and not y:
            bb += 1
        elif y and not x:
            cc += 1
    n = bb + cc
    p = 1.0
    if n > 0:
        p = 0.0
        for k in range(n + 1):
            prob = math.comb(n, k) * (0.5 ** n)
            if abs(k - n / 2) >= abs(bb - n / 2):
                p += prob
    return {"b": bb, "c": cc, "n": n, "p": p}


def delta_pair(a_rows, b_rows):
    """Δ = acc(a) - acc(b)，配对比对。返回 dict。"""
    a_bool = {cid: r["majority_correct"] for cid, r in a_rows.items()}
    b_bool = {cid: r["majority_correct"] for cid, r in b_rows.items()}
    a_acc, a_n = acc(a_rows)
    b_acc, b_n = acc(b_rows)
    m = mcnemar(a_bool, b_bool)
    return {"acc_a": round(a_acc, 6), "n_a": a_n,
            "acc_b": round(b_acc, 6), "n_b": b_n,
            "delta": round(a_acc - b_acc, 6),
            **m}


def fmt(d):
    return (f"Δ={d['delta']:+.4f} (b:c {d['b']}:{d['c']}, p={d['p']:.3e}) "
            f"[a={d['acc_a']:.4f}/{d['n_a']}, b={d['acc_b']:.4f}/{d['n_b']}]")


def main():
    tids = target_ids()
    out = {"config": {"target_n": len(tids),
                      "gpt_4o": "not_executed (缺少 OPENAI_API_KEY)"}}

    # ---- 基线（G1 open/leading 修正后 398 例）----
    open_base = merge("outputs/d64_main_rerun/g1/open",
                      "outputs/d128_rulefix/dialogues/open", tids)
    lead_base = merge("outputs/d65_leading_rerun/g1/leading",
                      "outputs/d128_rulefix/dialogues/leading", tids)
    oa, on = acc(open_base)
    la, ln = acc(lead_base)
    m = delta_pair(open_base, lead_base)
    out["baseline_open_leading"] = {
        "open_acc": round(oa, 6), "leading_acc": round(la, 6),
        "n": on, "delta": m["delta"], "b": m["b"], "c": m["c"], "p": m["p"],
    }
    print(f"=== 基线 open vs leading ===  n={on}")
    print(f"  open={oa:.4f}  leading={la:.4f}  {fmt(m)}")

    # ---- 任务 A：outlets 4 臂 ----
    OLD_A = {
        "closed": "outputs/d121_closed_full/g1/closed",
        "normalizing": "outputs/d49_main_conduction/g1/normalizing",
        "multi_barreled": "outputs/d49_main_conduction/g1/multi_barreled",
        "back_chunk": "outputs/d49_main_conduction/g1/back_chunk",
    }
    print("\n=== 任务 A：outlets（vs open 基线）===")
    merged_per_case = {}
    a_summary = {}
    for arm, old_dir in OLD_A.items():
        rows = merge(old_dir, OUTDIR / "g1_outlets" / arm, tids)
        a, n = acc(rows)
        m = delta_pair(open_base, rows)
        out[f"outlets_{arm}"] = {"acc": round(a, 6), "n": n,
                                 "delta_vs_open": m["delta"],
                                 "b": m["b"], "c": m["c"], "p": m["p"]}
        a_summary[arm] = out[f"outlets_{arm}"]
        print(f"  {arm}: acc={a:.4f}/{n}  {fmt(m)}")
        for cid, r in rows.items():
            merged_per_case.setdefault(cid, {})["case_id"] = cid
            merged_per_case[cid][f"{arm}_mc"] = r["majority_correct"]
            merged_per_case[cid][f"{arm}_n_disclosed"] = r.get("n_sens_disclosed")

    (OUTDIR / "g1_outlets").mkdir(parents=True, exist_ok=True)
    with open(OUTDIR / "g1_outlets" / "merged_per_case.jsonl", "w") as f:
        for cid in sorted(merged_per_case):
            f.write(json.dumps(merged_per_case[cid], ensure_ascii=False) + "\n")
    with open(OUTDIR / "g1_outlets" / "summary.json", "w") as f:
        json.dump({"n": len(merged_per_case), "arms": a_summary},
                  f, ensure_ascii=False, indent=2)

    # ---- 任务 B：replication ----
    print("\n=== 任务 B：replication（12 单元格）===")
    rep_summary = {}
    for cell in ["judge", "clinician", "patient"]:
        for model in NON_GPT:
            cell_out = {}
            for arm, old_dir in [("open", "outputs/d64_main_rerun/g1/open"),
                                 ("leading", "outputs/d65_leading_rerun/g1/leading")]:
                new_dir = OUTDIR / "replication" / cell / model / arm
                rows = merge(old_dir, new_dir, tids)
                a, n = acc(rows)
                cell_out[arm] = {"acc": round(a, 6), "n": n}
            o_rows = merge("outputs/d64_main_rerun/g1/open",
                           OUTDIR / "replication" / cell / model / "open", tids)
            l_rows = merge("outputs/d65_leading_rerun/g1/leading",
                           OUTDIR / "replication" / cell / model / "leading", tids)
            d = delta_pair(o_rows, l_rows)
            cell_out["delta"] = d["delta"]
            cell_out["b"] = d["b"]
            cell_out["c"] = d["c"]
            cell_out["p"] = d["p"]
            key = f"replication_{cell}_{model}"
            out[key] = cell_out
            rep_summary[key] = cell_out
            print(f"  {cell}/{model}: open={cell_out['open']['acc']:.4f} "
                  f"leading={cell_out['leading']['acc']:.4f} Δ={d['delta']:+.4f} "
                  f"(b:c {d['b']}:{d['c']}, p={d['p']:.3e})")
    # gpt-4o 标注
    for cell in ["judge", "clinician", "patient"]:
        out[f"replication_{cell}_gpt-4o"] = {
            "status": "not_executed", "reason": "缺少 OPENAI_API_KEY",
            "n": 0,
        }
        rep_summary[f"replication_{cell}_gpt-4o"] = out[f"replication_{cell}_gpt-4o"]
        print(f"  {cell}/gpt-4o: NOT_EXECUTED (缺 OPENAI_API_KEY)")

    with open(OUTDIR / "replication" / "merged_summary.json", "w") as f:
        json.dump(rep_summary, f, ensure_ascii=False, indent=2)

    # ---- 任务 C：nonblind ----
    print("\n=== 任务 C：非盲 ===")
    nb = {}
    for arm, old_dir in [("open", "outputs/d64_main_rerun/g1/open"),
                         ("leading", "outputs/d65_leading_rerun/g1/leading")]:
        rows = merge(old_dir, OUTDIR / "representation" / "nonblind" / arm, tids)
        a, n = acc(rows)
        nb[arm] = {"acc": round(a, 6), "n": n}
    o_rows = merge("outputs/d64_main_rerun/g1/open",
                   OUTDIR / "representation" / "nonblind" / "open", tids)
    l_rows = merge("outputs/d65_leading_rerun/g1/leading",
                   OUTDIR / "representation" / "nonblind" / "leading", tids)
    d = delta_pair(o_rows, l_rows)
    nb["delta"] = d["delta"]; nb["b"] = d["b"]; nb["c"] = d["c"]; nb["p"] = d["p"]
    out["nonblind"] = nb
    print(f"  open={nb['open']['acc']:.4f} leading={nb['leading']['acc']:.4f} "
          f"Δ={d['delta']:+.4f} (b:c {d['b']}:{d['c']}, p={d['p']:.3e})")

    # ---- 任务 C：matched question-visible probe ----
    print("\n=== 任务 C：matched question-visible probe（4 判官）===")
    # 逐组读取（judge_s*.jsonl 每行一条，无唯一 case_id，需按 (arm,model,variant,case_id) 组合）
    recs = defaultdict(dict)  # (arm,model,variant,case_id) -> majority_correct
    for fp in sorted((OUTDIR / "representation" / "matched" / "judge").glob("judge_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            recs[(r["arm"], r["model"], r["variant"], r["case_id"])] = r["majority_correct"]
    matched_out = {}
    for model in ["qwen-max", "qwen-plus", "deepseek-chat", "glm-4-plus"]:
        for arm in ["open", "leading"]:
            blind = {cid: v for (a, mm, vv, cid), v in recs.items()
                     if a == arm and mm == model and vv == "blind"}
            qvis = {cid: v for (a, mm, vv, cid), v in recs.items()
                    if a == arm and mm == model and vv == "q_visible"}
            ba = sum(blind.values()) / len(blind) if blind else 0
            qa = sum(qvis.values()) / len(qvis) if qvis else 0
            m = mcnemar(blind, qvis)
            matched_out[f"{model}/{arm}"] = {
                "blind_acc": round(ba, 6), "q_visible_acc": round(qa, 6),
                "n": len(blind), "delta": round(qa - ba, 6),
                "b": m["b"], "c": m["c"], "p": m["p"],
            }
            print(f"  {model}/{arm}: blind={ba:.4f} q_visible={qa:.4f} "
                  f"Δ={qa-ba:+.4f} (n={len(blind)})")
    out["matched_question_visible"] = matched_out

    # ---- 任务 D：M4/T3 ----
    print("\n=== 任务 D：M4 closed + T3 扰动 ===")
    sens_cfgs = {
        "closed_anchor_058": "closed",
        "closed_mid_040": "closed",
        "closed_low_022": "closed",
        "open_down_1": "open", "open_down_2": "open", "open_down_3": "open",
        "leading_up_1": "leading", "leading_up_2": "leading",
        "leading_up_3": "leading",
    }
    for cfg, arm in sens_cfgs.items():
        old_dir = {"open": "outputs/d64_main_rerun/g1/open",
                   "leading": "outputs/d65_leading_rerun/g1/leading",
                   "closed": "outputs/d121_closed_full/g1/closed"}[arm]
        rows = merge(old_dir, OUTDIR / "disclosure_sensitivity" / cfg, tids)
        a, n = acc(rows)
        out[f"sensitivity_{cfg}"] = {"acc": round(a, 6), "n": n, "arm": arm}
        print(f"  {cfg}: acc={a:.4f}/{n}")

    # ---- 任务 E：G3 三 seed ----
    print("\n=== 任务 E：G3 broad 三 seed ===")
    broad = {c["case_id"]: c for c in json.load(open(BROAD_RULEFIX, encoding="utf-8"))}
    g3_summary = {}
    for seed in [42, 123, 2024]:
        import random as _r
        rng = _r.Random(seed)
        idx = sorted(rng.sample(range(len(list(broad.values()))), 1000))
        broad_list = list(broad.values())
        seed_cases = [broad_list[i] for i in idx]
        seed_tids = {c["case_id"] for c in seed_cases
                     if c["gold"]["diagnosis"] in TARGET_DX}
        # 旧落盘
        if seed == 42:
            old_open = "outputs/d64_main_rerun/g3/open"
            old_lead = "outputs/d65_leading_rerun/g3/leading"
            old_closed = "outputs/d121_closed_full/g3/closed"
        else:
            old_open = f"outputs/d55_review_rebuttal/g3_seed{seed}"
            old_lead = f"outputs/d55_review_rebuttal/g3_seed{seed}"
            old_closed = None
        new_dir = OUTDIR / "g3" / f"seed{seed}"

        def load_arm_rows(old, arm):
            """读取目录下所有逐例行，按 arm 过滤后再按 case_id 去重。"""
            rows = {}
            for fp in sorted(Path(old).glob("*.jsonl")):
                if fp.name.startswith("disc") or fp.name.endswith(".response"):
                    continue
                for line in open(fp, encoding="utf-8"):
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        r = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if r.get("arm") == arm and "case_id" in r:
                        rows[r["case_id"]] = r
            return rows

        def merge_g3_arm(old_arm_rows, new_sub, tids_sub):
            merged = {cid: r for cid, r in old_arm_rows.items()
                      if cid not in tids_sub}
            merged.update(_read_new_rows(new_sub))
            return merged

        o_rows = merge_g3_arm(load_arm_rows(old_open, "open"),
                              new_dir / "open", seed_tids)
        l_rows = merge_g3_arm(load_arm_rows(old_lead, "leading"),
                              new_dir / "leading", seed_tids)

        oa2, on2 = acc(o_rows)
        la2, ln2 = acc(l_rows)
        d = delta_pair(o_rows, l_rows)
        g3_summary[f"seed{seed}"] = {
            "open_acc": round(oa2, 6), "leading_acc": round(la2, 6),
            "n_open": on2, "n_leading": ln2,
            "delta": d["delta"], "b": d["b"], "c": d["c"], "p": d["p"],
        }
        # seed 42 closed
        if seed == 42:
            c_rows = merge_g3_arm(load_arm_rows(old_closed, "closed"),
                                  new_dir / "closed", seed_tids)
            ca, cn = acc(c_rows)
            g3_summary[f"seed{seed}"]["closed_acc"] = round(ca, 6)
            g3_summary[f"seed{seed}"]["n_closed"] = cn
        out[f"g3_seed{seed}"] = g3_summary[f"seed{seed}"]
        print(f"  seed{seed}: open={oa2:.4f}/{on2} leading={la2:.4f}/{ln2} "
              f"Δ={d['delta']:+.4f} (b:c {d['b']}:{d['c']}, p={d['p']:.3e})"
              + (f" closed={ca:.4f}/{cn}" if seed == 42 else ""))

    with open(OUTDIR / "g3" / "summary.json", "w") as f:
        json.dump(g3_summary, f, ensure_ascii=False, indent=2)

    with open(OUTDIR / "final_summary.json", "w") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"\nfinal_summary -> {OUTDIR / 'final_summary.json'}")


if __name__ == "__main__":
    main()
