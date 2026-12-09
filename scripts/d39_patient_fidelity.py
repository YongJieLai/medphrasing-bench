"""D-39 患者忠实性敏感性（选项 1，纯离线）：反事实重放。

不重跑 API、不碰概率表文件、不碰隐瞒先验（latent_hide / 37%/16%/0%）、不碰 hide_mode。
只对「统计层行为」做反事实：把 spillover 归零、把敏感史（可瞒）completeness 降档，
重放落盘，重算 IC 主证据 / 可瞒披露率 / 诊断次证据边界，对照原结论看是否稳健。

反事实三档（从轻到重）：
  F0（原）        ：原始披露集合（baseline）。
  F1（spillover 归零）：移除 behavior.relevance=="spillover" 轮的 items_said（患者不主动补充）。
  F2（spillover 归零 + 敏感史降档）：F1 基础上，再移除可瞒敏感史（slot ∈ CONCEALABLE_TOPICS）
                    的 items_said（患者对敏感史含糊「完整→部分」，医生拿不到完整信息）。
                    F2 是保守下界（敏感史全含糊）。

数据源：
  - D-38 自然问诊落盘（188 例）→ IC 主证据（8 维→IC Spearman）敏感性。
  - D-42 4 臂落盘（751 例）→ 可瞒披露率梯度敏感性。

诊断次证据：选项 1 不重跑判官，只报「反事实下少披露的关键证据数」，并在报告用
已坐实剂量-反应（CoBench 删 1 条关键证据 −2.22pp）做边界推断（非新跑批）。

用法：python scripts/d39_patient_fidelity.py
"""
from __future__ import annotations

import glob
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.latent_hide import (CONCEALABLE_TOPICS, SHAME_TOPICS, NON_SHAME_TOPICS)

CASES_PATH = "data/p2self_main_routea_20261209.json"
D38_DIR = "outputs/d38_phase1"
D42_DIR = "outputs/d42_veracity_probe"
OUTDIR = "outputs/d39_patient_fidelity"
STRATEGIES = ["normalizing", "open", "closed", "leading"]

DIMS_8 = ["openness", "leadingness", "multi_barreled", "follow_up",
          "question_form", "back_chunk", "normalizing", "frame"]
DIM_VALUES = {
    "openness": ["open", "semi", "closed"],
    "leadingness": ["neutral", "mild", "strong"],
    "multi_barreled": ["single", "multi"],
    "follow_up": ["surface", "deepen", "new", "n/a"],
    "question_form": ["yesno", "wh", "option", "imperative"],
    "back_chunk": ["1"],
    "normalizing": ["1"],
    "frame": ["negative", "positive", "neutral"],
}


def load_cases() -> dict[str, list[dict]]:
    return {c["case_id"]: c.get("facts", [])
            for c in json.load(open(CASES_PATH, encoding="utf-8"))}


def load_rows(dir_: str, key: str = "phase1") -> dict[str, dict]:
    rows: dict[str, dict] = {}
    for fp in sorted(glob.glob(f"{dir_}/{key}/dialogues_{key}_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            d = json.loads(line)
            rows[d["case_id"]] = d
    return rows


# ---------------------------------------------------------------------------
# 反事实重放：从落盘 turns 重建「披露集合」（fact 索引集）
# ---------------------------------------------------------------------------
def disclose_sets(row: dict, facts: list[dict]) -> dict[str, set[int]]:
    """返回 F0/F1/F2 三档披露集合（fact 索引）。

    F0 = 全部 items_said（含 spillover 轮）。
    F1 = 排除 relevance=="spillover" 轮的 items_said。
    F2 = F1 基础上再排除可瞒敏感史 fact。
    """
    id_to_idx = {f["id"]: i for i, f in enumerate(facts)}
    f0: set[int] = set()
    f1: set[int] = set()
    for t in row.get("turns", []):
        spill = (t.get("behavior", {}).get("relevance") == "spillover")
        for fid in t.get("items_said", []):
            idx = id_to_idx.get(fid)
            if idx is None:
                continue
            f0.add(idx)
            if not spill:
                f1.add(idx)
    f2 = {i for i in f1 if facts[i].get("slot") not in CONCEALABLE_TOPICS}
    return {"F0": f0, "F1": f1, "F2": f2}


def ic_from_disclosed(disclosed: set[int], facts: list[dict]) -> dict:
    """从披露集合算 IC 三口径（total / unconceal / conceal），对齐 D-41 ic_of 口径。"""
    for i, f in enumerate(facts):
        if f.get("slot") == "chief_complaint":
            disclosed = disclosed | {i}

    def rates(group_filter):
        tot = disc = 0
        for i, f in enumerate(facts):
            if not f.get("is_key"):
                continue
            if not group_filter(f):
                continue
            tot += 1
            if i in disclosed:
                disc += 1
        return {"total": tot, "disclosed": disc, "ic": disc / tot if tot else None}

    return {
        "total": rates(lambda f: True),
        "unconceal": rates(lambda f: f.get("slot") not in CONCEALABLE_TOPICS),
        "conceal": rates(lambda f: f.get("slot") in CONCEALABLE_TOPICS),
    }


def topic_disclose(disclosed: set[int], facts: list[dict]) -> dict:
    """可瞒披露率三分层（羞耻/非羞耻/不可瞒），对齐 D-42 ic_by_topic 口径。"""
    for i, f in enumerate(facts):
        if f.get("slot") == "chief_complaint":
            disclosed = disclosed | {i}
    groups = {"shame": [0, 0], "nonshame": [0, 0], "unconceal": [0, 0]}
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
        groups[g][0] += 1
        if i in disclosed:
            groups[g][1] += 1
    return {g: {"total": v[0], "disclosed": v[1],
                "rate": v[1] / v[0] if v[0] else None}
            for g, v in groups.items()}


def phrasing_features(phase1: dict) -> dict:
    q_turns = [t for t in phase1.get("turns", []) if "tags" in t]
    n = len(q_turns) or 1
    cnt = {d: Counter() for d in DIMS_8}
    for t in q_turns:
        for d in DIMS_8:
            v = t["tags"].get(d)
            if v is not None:
                cnt[d][str(v)] += 1
    feats = {}
    for d, vals in DIM_VALUES.items():
        for v in vals:
            feats[f"{d}_{v}"] = cnt[d].get(v, 0) / n
    feats["n_turns"] = n
    return feats


def spearman(x, y):
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    mask = ~(np.isnan(x) | np.isnan(y))
    x, y = x[mask], y[mask]
    if len(x) < 3 or np.std(x) == 0 or np.std(y) == 0:
        return None
    rho, p = stats.spearmanr(x, y)
    return {"n": int(len(x)), "rho": float(rho), "p": float(p)}


# ---------------------------------------------------------------------------
# D-38 自然问诊：IC 主证据（8 维→IC Spearman）敏感性
# ---------------------------------------------------------------------------
def run_d38(cases: dict[str, list[dict]]) -> dict:
    rows = load_rows(D38_DIR, "phase1")
    out = {"n": len(rows)}
    feats_list = []
    per_tier = {"F0": [], "F1": [], "F2": []}
    for cid in sorted(set(rows) & set(cases)):
        facts = cases[cid]
        sets = disclose_sets(rows[cid], facts)
        feats_list.append(phrasing_features(rows[cid]))
        for tier in per_tier:
            ic = ic_from_disclosed(sets[tier], facts)
            per_tier[tier].append(ic["total"]["ic"])

    corr = {}
    for tier, ic_vals in per_tier.items():
        table = {}
        for key in [f"{d}_{v}" for d in DIMS_8 for v in DIM_VALUES[d]]:
            feat_vals = [f.get(key, 0.0) for f in feats_list]
            res = spearman(feat_vals, ic_vals)
            if res is not None:
                res["bonf_p"] = min(1.0, res["p"] * 19)
                table[key] = res
        corr[tier] = table

    out["ic_corr_by_tier"] = corr
    # 关键单点：openness_open → IC_total（D-41 主证据 open→IC rho≈0.5）
    out["open_effect"] = {
        tier: corr[tier].get("openness_open", {}).get("rho")
        for tier in ("F0", "F1", "F2")
    }
    print("\n=== D-38 自然问诊：openness_open → IC_total（主证据敏感性）===")
    for tier in ("F0", "F1", "F2"):
        r = corr[tier].get("openness_open", {})
        print(f"  {tier}: rho={r.get('rho'):+.3f} p={r.get('p'):.4g} n={r.get('n')}")
    return out


# ---------------------------------------------------------------------------
# D-42 4 臂：可瞒披露率梯度敏感性
# ---------------------------------------------------------------------------
def run_d42(cases: dict[str, list[dict]]) -> dict:
    out = {}
    for s in STRATEGIES:
        rows = load_rows(f"{D42_DIR}/{s}", "phase1")
        strat_out = {"n": len(rows), "disclose_by_tier": {}}
        for tier in ("F0", "F1", "F2"):
            pool = {"shame": [0, 0], "nonshame": [0, 0], "unconceal": [0, 0]}
            for cid, r in rows.items():
                facts = cases.get(cid)
                if not facts:
                    continue
                sets = disclose_sets(r, facts)
                d = topic_disclose(sets[tier], facts)
                for g in pool:
                    pool[g][0] += d[g]["total"]
                    pool[g][1] += d[g]["disclosed"]
            strat_out["disclose_by_tier"][tier] = {
                g: {"total": v[0], "disclosed": v[1],
                    "rate": v[1] / v[0] if v[0] else None}
                for g, v in pool.items()
            }
        out[s] = strat_out

    print("\n=== D-42 4 臂：羞耻型可瞒披露率（敏感性）===")
    print(f"{'臂':<12}" + "".join(f"{t:>10}" for t in ("F0", "F1", "F2")))
    for s in STRATEGIES:
        vals = [out[s]["disclose_by_tier"][t]["shame"]["rate"] for t in ("F0", "F1", "F2")]
        print(f"{s:<12}" + "".join(f"{v:>10.4f}" if v is not None else f"{'-':>10}" for v in vals))
    return out


def main():
    cases = load_cases()
    Path(OUTDIR).mkdir(parents=True, exist_ok=True)

    d38 = run_d38(cases)
    d42 = run_d42(cases)

    # 诊断次证据边界：反事实下少披露的关键证据数（平均每例）
    print("\n=== 诊断次证据边界：反事实下少披露的关键证据（is_key）数 ===")
    for s in STRATEGIES:
        rows = load_rows(f"{D42_DIR}/{s}", "phase1")
        delta_f1 = delta_f2 = 0
        n = 0
        for cid, r in rows.items():
            facts = cases.get(cid)
            if not facts:
                continue
            sets = disclose_sets(r, facts)
            key = {i for i, f in enumerate(facts) if f.get("is_key")}
            delta_f1 += len((sets["F0"] - sets["F1"]) & key)
            delta_f2 += len((sets["F0"] - sets["F2"]) & key)
            n += 1
        print(f"  {s}: F1 少 {delta_f1/n:.2f} 条/例，F2 少 {delta_f2/n:.2f} 条/例")

    payload = {"d38": d38, "d42": d42}
    out_path = Path(OUTDIR) / "d39_results.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n结果 JSON: {out_path}")


if __name__ == "__main__":
    main()
