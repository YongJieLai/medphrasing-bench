#!/usr/bin/env python3
"""D-69 任务一：固化 G2 池清洗逻辑 + 落盘 137 例逐例 jsonl。

复用 D-64（open）+ D-65（leading）已落盘 G2 逐例数据，仅做「过滤 → 重算」，
不重跑任何 LLM。剔除 13 例行为定义疾病（主控拍板的 case_id 黑名单），保留 4 例
存疑（器质主诊断），得到 137 例器质对照池。

硬判据（主控锁死，不得改）：
  N = 137；Δ = +1.46pp（b:c = 3:1，McNemar p = 0.625）；
  open 0.9416 / leading 0.9270；TOST 90% CI ≈ [−0.94, +3.87]。

产出：
  outputs/d69_g2_cleaned/g2_cleaned_137.jsonl   137 例逐例（open+leading 合并）
  outputs/d69_g2_cleaned/d69_g2_cleaned.json    汇总
  data/d69_g2_cleaned.tar.gz                     打包
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

OPEN_DIR = "outputs/d64_main_rerun/g2/open"
LEAD_DIR = "outputs/d65_leading_rerun/g2/leading"
OUT_DIR = "outputs/d69_g2_cleaned"

# 主控拍板：剔除 13 例行为定义疾病（case_id 黑名单，显式过滤，不依赖正则/关键词）
G2_BEHAVIOR_DEFINED_BLACKLIST = {
    "B-ANBP-0010", "B-ARFID-0070", "B-AUD-0003", "B-BED-0009",
    "B-GAME-0102", "B-OPI-0040", "B-POLY-0046", "B-STIMRX-0047",
    "B-TOBACCO-0037", "X-AN-0028", "X-AUD-0007", "X-BZD-0006",
    "X-GAMING-0030",
}
# 主控拍板：保留 4 例存疑（器质主诊断 + 行为病因标注）
G2_KEEP_BORDERLINE = {
    "B-AUD-0001", "B-AUD-0002", "B-DELIR-0071", "X-TOBACCO-0004",
}


def load_jsonl_rows(d: str) -> dict[str, dict]:
    rows = {}
    for fp in sorted(Path(d).glob("dialogues_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            if "case_id" in r:
                rows[r["case_id"]] = r
    return rows


def mcnemar_exact(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    from math import comb
    p = 0.0
    for k in range(min(b, c) + 1):
        p += comb(n, k)
    p *= 2.0 * (0.5 ** n)
    return min(1.0, p)


def recompute(open_rows: dict, lead_rows: dict) -> dict:
    n = b = c = oa = la = 0
    for cid, rl in sorted(lead_rows.items()):
        ro = open_rows.get(cid)
        if ro is None:
            continue
        omc = bool(ro.get("majority_correct"))
        lmc = bool(rl.get("majority_correct"))
        n += 1
        oa += 1 if omc else 0
        la += 1 if lmc else 0
        if omc and not lmc:
            b += 1
        elif lmc and not omc:
            c += 1
    delta = (b - c) / n if n else 0.0
    return {
        "n": n, "b": b, "c": c,
        "open_acc": oa / n if n else 0.0,
        "leading_acc": la / n if n else 0.0,
        "delta": delta,
        "p": mcnemar_exact(b, c),
    }


def tost_ci90(open_rows: dict, lead_rows: dict) -> dict:
    diffs = []
    for cid, rl in sorted(lead_rows.items()):
        ro = open_rows.get(cid)
        if ro is None:
            continue
        diffs.append((1.0 if ro.get("majority_correct") else 0.0)
                     - (1.0 if rl.get("majority_correct") else 0.0))
    n = len(diffs)
    if n < 2:
        return {"n": n, "ci90": None}
    m = sum(diffs) / n
    var = sum((d - m) ** 2 for d in diffs) / (n - 1)
    se = math.sqrt(var / n)
    z90 = 1.645
    return {"n": n, "mean": m, "se": se, "ci90": (m - z90 * se, m + z90 * se),
            "n_se_to_3pp": 0.03 / se if se > 0 else None}


def main() -> None:
    open_rows = load_jsonl_rows(OPEN_DIR)
    lead_rows = load_jsonl_rows(LEAD_DIR)

    # 全集（过滤前）逐例
    all_ids = sorted(lead_rows.keys())
    kept_ids = [cid for cid in all_ids if cid not in G2_BEHAVIOR_DEFINED_BLACKLIST]
    removed_ids = sorted(set(all_ids) & G2_BEHAVIOR_DEFINED_BLACKLIST)
    border_ids = sorted(set(kept_ids) & G2_KEEP_BORDERLINE)

    filtered_open = {cid: r for cid, r in open_rows.items()
                     if cid in kept_ids}
    filtered_lead = {cid: r for cid, r in lead_rows.items()
                     if cid in kept_ids}

    res = recompute(filtered_open, filtered_lead)
    tost = tost_ci90(filtered_open, filtered_lead)

    # 逐例合并落盘（open + leading 合并，供主控重算）
    out_dir = Path(OUT_DIR)
    out_dir.mkdir(parents=True, exist_ok=True)
    rows_out = []
    for cid in kept_ids:
        ro = open_rows.get(cid)
        rl = lead_rows.get(cid)
        if ro is None or rl is None:
            continue
        rows_out.append({
            "case_id": cid,
            "diagnosis": ro.get("diagnosis"),
            "open_majority_correct": bool(ro.get("majority_correct")),
            "leading_majority_correct": bool(rl.get("majority_correct")),
            "open_p_correct": ro.get("p_correct"),
            "leading_p_correct": rl.get("p_correct"),
            "open_n_sens_total": ro.get("n_sens_total"),
            "open_n_sens_disclosed": ro.get("n_sens_disclosed"),
            "leading_n_sens_total": rl.get("n_sens_total"),
            "leading_n_sens_disclosed": rl.get("n_sens_disclosed"),
        })
    jsonl_path = out_dir / "g2_cleaned_137.jsonl"
    with open(jsonl_path, "w", encoding="utf-8") as f:
        for r in rows_out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    summary = {
        "n_before": len(all_ids),
        "removed_behavior_defined": removed_ids,
        "removed_n": len(removed_ids),
        "kept_borderline": border_ids,
        "kept_borderline_n": len(border_ids),
        "n_after": res["n"],
        "open_acc": res["open_acc"],
        "leading_acc": res["leading_acc"],
        "delta": res["delta"],
        "b": res["b"],
        "c": res["c"],
        "mcnemar_p": res["p"],
        "tost_ci90": tost["ci90"],
        "tost_se": tost["se"],
        "n_se_to_3pp": tost["n_se_to_3pp"],
    }
    summary_path = out_dir / "d69_g2_cleaned.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2),
                            encoding="utf-8")

    print(f"[D-69] 过滤前 {len(all_ids)} 例 -> 剔除行为定义 {len(removed_ids)} 例 -> "
          f"保留 {res['n']} 例（含存疑 {len(border_ids)} 例）")
    print(f"  剔除清单: {', '.join(removed_ids)}")
    print(f"  保留存疑: {', '.join(border_ids)}")
    print()
    print(f"  open = {res['open_acc']:.4f} vs leading = {res['leading_acc']:.4f}")
    print(f"  Δ = {res['delta']*100:+.2f}pp   b:c = {res['b']}:{res['c']}   "
          f"McNemar p = {res['p']:.4f}")
    lo, hi = tost["ci90"]
    print(f"  TOST 90% CI = [{lo*100:+.2f}, {hi*100:+.2f}]pp   "
          f"≈{0.03/tost['se']:.1f} SE to ±3pp")
    print()
    print(f"  落盘: {jsonl_path}（{len(rows_out)} 例）")
    print(f"  汇总: {summary_path}")

    # 硬判据校验
    ok = True
    checks = [
        ("N=137", res["n"] == 137),
        ("b:c=3:1", res["b"] == 3 and res["c"] == 1),
        ("p≈0.625", abs(res["p"] - 0.625) < 1e-6),
        ("open≈0.9416", abs(res["open_acc"] - 0.9416) < 1e-3),
        ("leading≈0.9270", abs(res["leading_acc"] - 0.9270) < 1e-3),
        ("Δ≈+1.46pp", abs(res["delta"] * 100 - 1.46) < 0.01),
    ]
    for label, passed in checks:
        flag = "OK" if passed else "FAIL"
        if not passed:
            ok = False
        print(f"  [{flag}] {label}")
    print()
    print("硬判据:", "全部通过" if ok else "存在不通过，需排查")


if __name__ == "__main__":
    main()
