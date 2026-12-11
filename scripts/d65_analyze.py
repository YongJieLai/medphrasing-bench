"""D-65 任务一汇总分析：leading force_wording 重跑后完整数字（供论文回填）。

输入：
  - D-65 leading：outputs/d65_leading_rerun/{g1,g2,g3}/leading
  - D-64 open：   outputs/d64_main_rerun/{g1,g2,g3}/open
  - D-63R closed：outputs/d63r_m4_sensitivity/closed_baseline（force_wording=closed）

产出：
  - outputs/d65_leading_rerun/d65_analysis.json（完整数字）
  - 打印 G1/G2/G3 主效应 + G1 亚组 + closed-vs-leading + cluster bootstrap + wording

用法：python3 scripts/d65_analyze.py
"""
from __future__ import annotations

import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path

D65_LEADING = "outputs/d65_leading_rerun"
D64_OPEN = "outputs/d64_main_rerun"
D63R_CLOSED = "outputs/d63r_m4_sensitivity/closed_baseline"


def _load_dir(path: str) -> dict[str, dict]:
    d = {}
    for fp in sorted(Path(path).glob("dialogues_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            if "case_id" in r:
                d[r["case_id"]] = r
    return d


def acc(rows: dict) -> float:
    ok = [r for r in rows.values() if "majority_correct" in r]
    return sum(r["majority_correct"] for r in ok) / len(ok) if ok else 0.0


def disc(rows: dict) -> float:
    vals = list(rows.values())
    return sum(r["n_sens_disclosed"] / max(1, r["n_sens_total"]) for r in vals) / len(vals) if vals else 0.0


def mcnemar(a: dict, b: dict) -> dict:
    x = y = 0
    for cid, ra in a.items():
        rb = b.get(cid)
        if rb is None or "majority_correct" not in ra or "majority_correct" not in rb:
            continue
        if ra["majority_correct"] and not rb["majority_correct"]:
            x += 1
        elif rb["majority_correct"] and not ra["majority_correct"]:
            y += 1
    n = x + y
    p = 1.0
    if n > 0:
        p = 0.0
        for k in range(n + 1):
            if abs(k - n / 2) >= abs(x - n / 2):
                p += math.comb(n, k) * (0.5 ** n)
    return {"b": x, "c": y, "n": n, "p": p}


def cluster_bootstrap(open_rows, leading_rows, n_boot=10000, seed=42):
    pairs = []
    for cid, ra in open_rows.items():
        rb = leading_rows.get(cid)
        if rb is None or "majority_correct" not in ra or "majority_correct" not in rb:
            continue
        pairs.append((ra.get("diagnosis", "?"), ra["majority_correct"], rb["majority_correct"]))
    clusters = sorted({p[0] for p in pairs})
    by_cluster = defaultdict(list)
    for p in pairs:
        by_cluster[p[0]].append(p)

    def effect(subset):
        if not subset:
            return 0.0
        return (sum(1 for _, x, y in subset if x and not y)
                - sum(1 for _, x, y in subset if y and not x)) / len(subset)

    obs = effect(pairs)
    rng = random.Random(seed)
    boot = []
    for _ in range(n_boot):
        sample = []
        for _c in clusters:
            sample.extend(by_cluster[rng.choice(clusters)])
        boot.append(effect(sample))
    import numpy as np
    boot = np.asarray(boot)
    ci95 = [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))]
    p_less0 = float((boot <= 0).mean())
    p = min(1.0, 2 * min(p_less0, 1 - p_less0))
    return {"n_cases": len(pairs), "n_clusters": len(clusters),
            "obs_effect": float(obs), "boot_mean": float(boot.mean()),
            "boot_std": float(boot.std()), "ci95": ci95, "p": float(p)}


def subgroup_delta(open_rows, leading_rows, cat_map):
    """按 category 分组计算 open−leading Δ（majority 二值，b−c/N）。"""
    out = {}
    for cat in sorted(set(cat_map.values())):
        o = {cid: r for cid, r in open_rows.items() if cat_map.get(cid) == cat}
        l = {cid: r for cid, r in leading_rows.items() if cat_map.get(cid) == cat}
        mv = mcnemar(o, l)
        n = len(o)
        delta = (mv["b"] - mv["c"]) / n if n else 0.0
        out[cat] = {"n": n, "delta": delta, "b:c": f"{mv['b']}:{mv['c']}", "p": mv["p"],
                    "open_acc": acc(o), "leading_acc": acc(l)}
    return out


def wording_dist(rows):
    sens_w = Counter()
    tags = Counter()
    for r in rows.values():
        for k, v in r.get("wording", {}).get("tags", {}).items():
            tags[k] += v
        for k, v in r.get("wording", {}).get("sens_wording", {}).items():
            sens_w[k] += v
    return {"tags": dict(sorted(tags.items())), "sens_wording": dict(sorted(sens_w.items()))}


def main():
    out = {"by_group": {}}

    for g in ["g1", "g2", "g3"]:
        lead = _load_dir(f"{D65_LEADING}/{g}/leading")
        opn = _load_dir(f"{D64_OPEN}/{g}/open")
        if not lead:
            print(f"[{g}] 无 D-65 leading 数据，跳过")
            continue
        mv = mcnemar(opn, lead)
        oa, la = acc(opn), acc(lead)
        out["by_group"][g] = {
            "n": len(lead),
            "open_acc": oa, "leading_acc": la, "delta": oa - la,
            "open_disc": disc(opn), "leading_disc": disc(lead),
            "mcnemar": mv, "wording": wording_dist(lead),
        }

    # G1 亚组 + closed-vs-leading + cluster bootstrap
    if "g1" in out["by_group"]:
        opn = _load_dir(f"{D64_OPEN}/g1/open")
        lead = _load_dir(f"{D65_LEADING}/g1/leading")
        deep = json.load(open("data/p2self_d48_deep.json", encoding="utf-8"))
        cat_map = {c["case_id"]: c.get("category", "?") for c in deep}
        out["g1_subgroups"] = subgroup_delta(opn, lead, cat_map)
        out["g1_cluster_bootstrap"] = cluster_bootstrap(opn, lead)

        closed = _load_dir(D63R_CLOSED)
        cl_vs_lead = mcnemar(closed, lead)
        out["g1_closed_vs_leading"] = {
            "closed_acc": acc(closed), "leading_acc": acc(lead),
            "mcnemar": cl_vs_lead,
            "delta": acc(closed) - acc(lead),
        }
        out["g1_open_vs_closed"] = {
            "open_acc": acc(opn), "closed_acc": acc(closed),
            "mcnemar": mcnemar(opn, closed),
            "delta": acc(opn) - acc(closed),
        }

    Path(D65_LEADING).mkdir(parents=True, exist_ok=True)
    with open(f"{D65_LEADING}/d65_analysis.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)

    # ---- 打印 ----
    print("=" * 80)
    print("D-65 leading force_wording 重跑 —— 完整分析")
    print("=" * 80)
    for g in ["g1", "g2", "g3"]:
        e = out["by_group"].get(g)
        if not e:
            continue
        mv = e["mcnemar"]
        print(f"\n【{g.upper()}】n={e['n']}")
        print(f"  open     acc={e['open_acc']:.4f}  disc={e['open_disc']:.4f}")
        print(f"  leading  acc={e['leading_acc']:.4f}  disc={e['leading_disc']:.4f}")
        print(f"  Δ open−leading = {e['delta']:+.4f}  (b:c {mv['b']}:{mv['c']}, p={mv['p']:.3e})")
        print(f"  sens_wording: {e['wording']['sens_wording']}")

    if "g1_subgroups" in out:
        print("\n【G1 亚组（open−leading Δ，majority 二值）】")
        for cat, s in out["g1_subgroups"].items():
            print(f"  {cat:<28} n={s['n']:>3}  Δ={s['delta']:+.4f}  "
                  f"b:c={s['b:c']}  p={s['p']:.3e}")

    if "g1_closed_vs_leading" in out:
        c = out["g1_closed_vs_leading"]
        mv = c["mcnemar"]
        print("\n【G1 closed vs leading（closed 用 D-63R force_wording=closed）】")
        print(f"  closed acc={c['closed_acc']:.4f}  leading acc={c['leading_acc']:.4f}")
        print(f"  Δ = {c['delta']:+.4f}  (b:c {mv['b']}:{mv['c']}, p={mv['p']:.3e})")

    if "g1_open_vs_closed" in out:
        c = out["g1_open_vs_closed"]
        mv = c["mcnemar"]
        print("\n【G1 open vs closed】")
        print(f"  open acc={c['open_acc']:.4f}  closed acc={c['closed_acc']:.4f}")
        print(f"  Δ = {c['delta']:+.4f}  (b:c {mv['b']}:{mv['c']}, p={mv['p']:.3e})")

    if "g1_cluster_bootstrap" in out:
        cb = out["g1_cluster_bootstrap"]
        print("\n【G1 cluster bootstrap】")
        print(f"  病例 {cb['n_cases']}，cluster {cb['n_clusters']}，"
              f"效应量 {cb['obs_effect']:+.4f}，CI95={cb['ci95']}，p={cb['p']:.4g}")

    print(f"\n分析 JSON -> {D65_LEADING}/d65_analysis.json")


if __name__ == "__main__":
    main()
