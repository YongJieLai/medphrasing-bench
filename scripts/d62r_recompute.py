"""D-62 返工单执行侧数据重算：三处收尾全部落在 majority 二值口径。

零 LLM 成本，全部从 D-49 / D-53 已落盘 jsonl 用 majority_correct 字段重算：

  1. 返工项一（TOST 等价界）：G2 器质 open vs leading 配对差的 90% CI（majority 口径），
     验证主控锚点 CI=[−1.24pp, +2.58pp]，TOST ±3pp 通过、±2pp 不通过。
  2. 返工项二（附录剂量明细）：12 个诊断模板 ×（病例数 / 掉分病例数 b / 反向 c /
     净掉分 b−c / 掉分幅度 (b−c)/N），列总计 Σ(b−c)/398 = +12.31。
  3. 返工项三（§4.3 非盲对照）：D-53 R3 非盲判官落盘重算 majority 口径，
     分解 dialogue-format 代价与 leading 污染增量。

主数字 +12.31 / +0.67 / +13.50 一律零改动（本脚本只读不改）。
"""
from __future__ import annotations

import argparse
import glob
import json
import math
from pathlib import Path

D49_DIR = "outputs/d49_main_conduction"
D53_DIR = "outputs/d53_evidence_chain"
OUTDIR = "outputs/d62r_recompute"


def load_pairs(group: str, a: str = "open", b: str = "leading") -> list[dict]:
    """读 D-49 某组两臂的配对行（按 case_id 配对，保留 majority_correct）。"""
    arm_rows: dict[str, dict[str, dict]] = {}
    for arm in [a, b]:
        d = {}
        for fp in sorted(glob.glob(f"{D49_DIR}/{group}/{arm}/dialogues_s*.jsonl")):
            for line in open(fp, encoding="utf-8"):
                line = line.strip()
                if not line:
                    continue
                r = json.loads(line)
                if "majority_correct" in r:
                    d[r["case_id"]] = r
        arm_rows[arm] = d
    pairs = []
    for cid, ra in arm_rows[a].items():
        rb = arm_rows[b].get(cid)
        if rb is not None:
            pairs.append({"case_id": cid, a: ra, b: rb})
    return pairs


def tost(paired_diffs: list[float], margin: float) -> dict:
    n = len(paired_diffs)
    if n == 0:
        return {"n": 0, "mean": 0.0, "ci90": [0, 0], "equivalent": False}
    m = sum(paired_diffs) / n
    var = sum((d - m) ** 2 for d in paired_diffs) / (n - 1) if n > 1 else 0.0
    se = math.sqrt(var / n)
    z90 = 1.645
    lo, hi = m - z90 * se, m + z90 * se
    return {"n": n, "mean": m, "ci90": [lo, hi],
            "equivalent": lo >= -margin and hi <= margin}


def recompute_tost() -> dict:
    """返工项一：G2 器质 TOST 重算到 majority 口径。"""
    pairs = load_pairs("g2", "open", "leading")
    diffs = []
    for p in pairs:
        x = 1.0 if p["open"]["majority_correct"] else 0.0
        y = 1.0 if p["leading"]["majority_correct"] else 0.0
        diffs.append(x - y)
    out = {"n_paired": len(pairs)}
    for m in [0.03, 0.02]:
        out[f"tost_{int(m*100)}pp"] = tost(diffs, m)
    # 两端准确率（majority）
    acc_o = sum(1.0 if p["open"]["majority_correct"] else 0.0 for p in pairs) / len(pairs)
    acc_l = sum(1.0 if p["leading"]["majority_correct"] else 0.0 for p in pairs) / len(pairs)
    out["acc_open"] = acc_o
    out["acc_leading"] = acc_l
    out["delta"] = acc_o - acc_l
    # b:c
    b = sum(1 for p in pairs if p["open"]["majority_correct"] and not p["leading"]["majority_correct"])
    c = sum(1 for p in pairs if p["leading"]["majority_correct"] and not p["open"]["majority_correct"])
    out["b_c"] = [b, c]
    return out


def recompute_dose_by_template() -> dict:
    """返工项二：12 诊断模板逐模板剂量分解（majority 口径）。"""
    pairs = load_pairs("g1", "open", "leading")
    # 诊断名 → 模板
    deep = {c["case_id"]: c for c in json.load(open("data/p2self_d48_deep.json", encoding="utf-8"))}
    by_template: dict[str, dict] = {}
    for p in pairs:
        case = deep[p["case_id"]]
        tmpl = case["gold"]["diagnosis"]
        cat = case["category"]
        o = 1 if p["open"]["majority_correct"] else 0
        l = 1 if p["leading"]["majority_correct"] else 0
        d = by_template.setdefault(tmpl, {"n": 0, "b": 0, "c": 0, "cat": cat})
        d["n"] += 1
        if o and not l:
            d["b"] += 1
        elif l and not o:
            d["c"] += 1

    rows = []
    tot_n = tot_net = tot_b = tot_c = 0
    for tmpl, d in sorted(by_template.items(), key=lambda kv: (-kv[1]["n"], kv[0])):
        net = d["b"] - d["c"]
        rows.append({
            "template": tmpl,
            "category": d["cat"],
            "n": d["n"],
            "b_open_only": d["b"],
            "c_lead_only": d["c"],
            "net": net,
            "drop_pp": round(net / d["n"] * 100, 4),
        })
        tot_n += d["n"]; tot_net += net; tot_b += d["b"]; tot_c += d["c"]
    return {
        "n_templates": len(rows),
        "total_n": tot_n,
        "total_b": tot_b,
        "total_c": tot_c,
        "total_net": tot_net,
        "delta_pp": round(tot_net / tot_n * 100, 4),
        "rows": rows,
    }


def recompute_nonblind() -> dict:
    """返工项三：D-53 R3 非盲对照重算 majority 口径 + 分解。"""
    # 非盲（D-53 R3，含 dialogue_txt）
    nb = {"open": {}, "leading": {}}
    for arm in ["open", "leading"]:
        for fp in sorted(glob.glob(f"{D53_DIR}/r3/{arm}/r3_s*.jsonl")):
            for line in open(fp, encoding="utf-8"):
                line = line.strip()
                if not line:
                    continue
                r = json.loads(line)
                if "majority_correct" in r:
                    nb[arm][r["case_id"]] = r
    nb_acc = {}
    for arm in ["open", "leading"]:
        rows = list(nb[arm].values())
        nb_acc[arm] = sum(1.0 if r["majority_correct"] else 0.0 for r in rows) / len(rows) if rows else 0.0
    nb_delta = nb_acc["open"] - nb_acc["leading"]

    # blind（D-49 G1，majority）
    blind = {"open": {}, "leading": {}}
    for arm in ["open", "leading"]:
        for fp in sorted(glob.glob(f"{D49_DIR}/g1/{arm}/dialogues_s*.jsonl")):
            for line in open(fp, encoding="utf-8"):
                line = line.strip()
                if not line:
                    continue
                r = json.loads(line)
                if "majority_correct" in r:
                    blind[arm][r["case_id"]] = r
    blind_acc = {}
    for arm in ["open", "leading"]:
        rows = list(blind[arm].values())
        blind_acc[arm] = sum(1.0 if r["majority_correct"] else 0.0 for r in rows) / len(rows) if rows else 0.0
    blind_delta = blind_acc["open"] - blind_acc["leading"]

    # 分解（对齐 §4.3 逻辑）
    fmt_cost = blind_acc["open"] - nb_acc["open"]          # dialogue-format 代价
    lead_total = blind_acc["leading"] - nb_acc["leading"]   # leading 总降幅
    lead_contam = lead_total - fmt_cost                     # leading 污染增量
    return {
        "nonblind_acc": nb_acc,
        "nonblind_delta": nb_delta,
        "blind_acc": blind_acc,
        "blind_delta": blind_delta,
        "inflation_ratio": nb_delta / blind_delta if blind_delta else None,
        "decomp": {
            "dialogue_format_cost_pp": round(fmt_cost * 100, 4),
            "leading_total_drop_pp": round(lead_total * 100, 4),
            "leading_contamination_pp": round(lead_contam * 100, 4),
        },
    }


def run(show: bool = True):
    out = {
        "rework_1_tost": recompute_tost(),
        "rework_2_dose_by_template": recompute_dose_by_template(),
        "rework_3_nonblind": recompute_nonblind(),
    }
    outdir = Path(OUTDIR)
    outdir.mkdir(parents=True, exist_ok=True)
    with open(outdir / "d62r_recompute.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)

    if show:
        t = out["rework_1_tost"]
        print("=" * 72)
        print("D-62 返工数据重算（majority 二值口径）")
        print("=" * 72)
        print(f"\n【返工项一】G2 器质 TOST（n={t['n_paired']}）")
        print(f"  open {t['acc_open']:.4f} / leading {t['acc_leading']:.4f} = Δ{t['delta']:+.4f}")
        print(f"  b:c = {t['b_c'][0]}:{t['b_c'][1]}")
        for m in [0.03, 0.02]:
            tt = t[f"tost_{int(m*100)}pp"]
            print(f"  TOST ±{int(m*100)}pp: CI90=[{tt['ci90'][0]:+.4f},{tt['ci90'][1]:+.4f}] "
                  f"等价={tt['equivalent']}")

        d = out["rework_2_dose_by_template"]
        print(f"\n【返工项二】逐诊断模板剂量分解（{d['n_templates']} 模板，N={d['total_n']}）")
        print(f"{'模板':<46}{'N':>5}{'b':>4}{'c':>4}{'净':>5}{'drop_pp':>9}")
        for r in d["rows"]:
            print(f"{r['template']:<46}{r['n']:>5}{r['b_open_only']:>4}{r['c_lead_only']:>4}"
                  f"{r['net']:>5}{r['drop_pp']:>9.2f}")
        print(f"{'Σ（全部）':<46}{d['total_n']:>5}{d['total_b']:>4}{d['total_c']:>4}"
              f"{d['total_net']:>5}{d['delta_pp']:>9.2f}")

        n = out["rework_3_nonblind"]
        print(f"\n【返工项三】§4.3 非盲对照（majority 口径）")
        print(f"  非盲: open {n['nonblind_acc']['open']:.4f} / leading {n['nonblind_acc']['leading']:.4f} "
              f"= Δ{n['nonblind_delta']:+.4f}")
        print(f"  盲 : open {n['blind_acc']['open']:.4f} / leading {n['blind_acc']['leading']:.4f} "
              f"= Δ{n['blind_delta']:+.4f}")
        print(f"  放大倍数 ≈ {n['inflation_ratio']:.2f}×")
        print(f"  分解: dialogue-format 代价 {n['decomp']['dialogue_format_cost_pp']:+.2f}pp / "
              f"leading 污染增量 {n['decomp']['leading_contamination_pp']:+.2f}pp")
        print(f"\n汇总 JSON -> {outdir / 'd62r_recompute.json'}")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()
    run(show=not args.quiet)
