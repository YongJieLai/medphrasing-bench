"""D-42 汇总（离线）：4 臂可瞒披露梯度 + 诊断端到端 + 标签落点核查 + 羞耻/非羞耻分层。

读 outputs/d42_veracity_probe/{normalizing,open,closed,leading}/ 落盘，算：

1. 机制检查（不是发现）：羞耻型可瞒披露率 IC_conceal_shame 的 4 臂梯度（预期
   normalizing ≈ open > closed > leading）。
2. 关键结局（真检验）：disease / etiology 层诊断准确率是否随臂梯度单调变化。
3. 标签落点核查（判据 1）：每臂目标判别器标签占比达标。
4. 分层观察（卖点）：羞耻型 vs 非羞耻型话题，各自披露率随臂的变化方向。

口径：披露 = 阶段一口供 items_said（oral，不含 test_revealed，同 D-41）；诊断 = A 臂
correct_by_layer。

用法：python scripts/d42_veracity_probe_summarize.py
"""
from __future__ import annotations

import glob
import json
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.latent_hide import SHAME_TOPICS, NON_SHAME_TOPICS

OUTDIR = "outputs/d42_veracity_probe"
STRATEGIES = ["normalizing", "open", "closed", "leading"]
CASES_PATH = "data/p2self_main_routea_20261209.json"

# 每臂目标标签落点（判据 1 核查）
TARGET_TAGS = {
    "normalizing": ("normalizing", {"1"}),
    "open": ("openness", {"open"}),
    "closed": ("openness", {"closed"}),
    "leading": ("leadingness", {"strong", "mild"}),
}


def load_cases() -> dict[str, list[dict]]:
    return {c["case_id"]: c.get("facts", [])
            for c in json.load(open(CASES_PATH, encoding="utf-8"))}


def load_rows(dir_: str, key: str) -> dict[str, dict]:
    rows = {}
    for f in sorted(glob.glob(f"{dir_}/{key}/dialogues_{key}_s*.jsonl")):
        for line in open(f, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            d = json.loads(line)
            rows[d["case_id"]] = d
    return rows


def ic_by_topic(row: dict, facts: list[dict]) -> dict:
    """口供披露（items_said，不含 test_revealed），按话题三分层。"""
    id_to_idx = {f["id"]: i for i, f in enumerate(facts)}
    disclosed: set[int] = set()
    for i, f in enumerate(facts):
        if f.get("slot") == "chief_complaint":
            disclosed.add(i)
    for t in row.get("turns", []):
        for fid in t.get("items_said", []):
            idx = id_to_idx.get(fid)
            if idx is not None:
                disclosed.add(idx)

    groups = {"shame": {"total": 0, "disclosed": 0},
              "nonshame": {"total": 0, "disclosed": 0},
              "unconceal": {"total": 0, "disclosed": 0}}
    for i, f in enumerate(facts):
        if not f.get("is_key"):
            continue
        slot = f.get("slot", "")
        if slot in SHAME_TOPICS:
            g = "shame"
        elif slot in NON_SHAME_TOPICS:
            g = "nonshame"
        else:
            g = "unconceal"
        groups[g]["total"] += 1
        if i in disclosed:
            groups[g]["disclosed"] += 1
    return groups


def pooled_rate(groups: list[dict], key: str) -> float | None:
    tot = sum(g[key]["total"] for g in groups)
    disc = sum(g[key]["disclosed"] for g in groups)
    return disc / tot if tot else None


def tag_rates(phase1_rows: dict[str, dict]) -> dict:
    """统计各判别器标签占比（逐 turn 池化）。"""
    from collections import Counter
    cnt = Counter()
    n = 0
    for cid, r in phase1_rows.items():
        for t in r.get("turns", []):
            if "tags" not in t:
                continue
            n += 1
            for d, v in t["tags"].items():
                if v is not None:
                    cnt[f"{d}={v}"] += 1
    return {k: v / n if n else 0.0 for k, v in cnt.items()}


def main():
    cases = load_cases()
    out = {"n_cases": len(cases)}

    # 每臂读 phase1 + A
    strat_phase1 = {}
    strat_A = {}
    for s in STRATEGIES:
        strat_phase1[s] = load_rows(f"{OUTDIR}/{s}", "phase1")
        strat_A[s] = load_rows(f"{OUTDIR}/{s}", "A")
        print(f"{s}: phase1 {len(strat_phase1[s])} 例, A 臂 {len(strat_A[s])} 例")

    # 1. 可瞒披露梯度（羞耻型 + 非羞耻型 + 不可瞒）
    print("\n=== 1. 可瞒披露梯度（机制检查，口供 IC）===")
    print(f"{'臂':<12}{'羞耻型披露':>12}{'非羞耻型披露':>14}{'不可瞒披露':>12}")
    ic_grad = {}
    for s in STRATEGIES:
        groups = []
        for cid, r in strat_phase1[s].items():
            facts = cases.get(cid, [])
            if facts:
                groups.append(ic_by_topic(r, facts))
        shame = pooled_rate(groups, "shame")
        nonshame = pooled_rate(groups, "nonshame")
        unconceal = pooled_rate(groups, "unconceal")
        ic_grad[s] = {"shame": shame, "nonshame": nonshame, "unconceal": unconceal}
        print(f"{s:<12}{shame if shame is None else f'{shame:.3f}':>12}"
              f"{nonshame if nonshame is None else f'{nonshame:.3f}':>14}"
              f"{unconceal if unconceal is None else f'{unconceal:.3f}':>12}")

    # 2. 诊断端到端（关键结局）
    print("\n=== 2. 诊断准确率是否随臂梯度单调（关键结局）===")
    print(f"{'臂':<12}{'disease acc':>14}{'etiology acc':>15}")
    diag = {}
    for s in STRATEGIES:
        rows = strat_A[s]
        d_acc = float(np.mean([bool(r["correct_by_layer"]["disease"])
                               for r in rows.values()])) if rows else 0.0
        e_acc = float(np.mean([bool(r["correct_by_layer"]["etiology"])
                               for r in rows.values()])) if rows else 0.0
        diag[s] = {"disease": d_acc, "etiology": e_acc, "n": len(rows)}
        print(f"{s:<12}{d_acc:>14.4f}{e_acc:>15.4f}")

    # 3. 标签落点核查（判据 1）
    print("\n=== 3. 判别器标签落点核查（判据 1）===")
    tag_check = {}
    for s in STRATEGIES:
        dim, target_vals = TARGET_TAGS[s]
        rates = tag_rates(strat_phase1[s])
        # 目标维度占比
        hit = sum(v for k, v in rates.items()
                  if k.startswith(f"{dim}=") and k.split("=", 1)[1] in target_vals)
        all_dim = sum(v for k, v in rates.items() if k.startswith(f"{dim}="))
        tag_check[s] = {"dim": dim, "target_rate": hit, "dim_total": all_dim}
        print(f"  {s}: {dim} 目标占比 = {hit:.3f}（维度总占比 {all_dim:.3f}）")

    # 4. 早停统计
    print("\n=== 4. 提前结束统计 ===")
    early = {}
    for s in STRATEGIES:
        rows = strat_phase1[s]
        n_early = sum(1 for r in rows.values() if r.get("early_stopped"))
        n_turns = [r.get("n_turns", 0) for r in rows.values()]
        early[s] = {"early_stopped": n_early, "n": len(rows),
                    "median_turns": int(np.median(n_turns)) if n_turns else 0}
        print(f"  {s}: 提前结束 {n_early}/{len(rows)}, 中位轮数 {early[s]['median_turns']}")

    # 输出 JSON
    os.makedirs(OUTDIR, exist_ok=True)
    payload = {
        "ic_gradient": ic_grad,
        "diagnosis_acc": diag,
        "tag_check": tag_check,
        "early_stop": early,
    }
    out_path = f"{OUTDIR}/d42_results.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n结果 JSON: {out_path}")
    return payload


if __name__ == "__main__":
    main()
