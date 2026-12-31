#!/usr/bin/env python3
"""D-129: offline integration of D-127/D-128 for the paper.

No model calls. Reads the two execution archives, verifies their summaries,
merges the corrected 67 cases with the unchanged 331 cases, and recomputes:
  * G1 per-template/family statistics, clustered bootstrap and G1-G2 interaction;
  * observational concealed-fact dose decomposition;
  * the 150-case direct-deletion curves with corrected gambling/bulimia cases;
  * per-diagnosis criterion gaps for all three judges and both deletion orders;
  * the 398-case deterministic rule curve used by Figure 4c.

Usage (from repository root):
  python scripts/d129_paper_integration.py
"""
from __future__ import annotations

import json
import math
import random
import tarfile
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
D127 = ROOT / "data/d127_majority_metric_unification.tar.gz"
D128 = ROOT / "data/d128_rulefix.tar.gz"
OUTDIR = ROOT / "outputs/d129_paper_integration"
JUDGES = ["qwen-max", "qwen-plus", "deepseek-chat"]
ORDERS = ["most_first", "least_first"]
CORRECTED_DX = {"Gambling disorder", "Bulimia nervosa"}
CRITERION_N = {
    "substance_use_disorder": 2,
    "Gaming disorder": 3,
    "Gambling disorder": 4,
    "Bulimia nervosa": 4,
}


def read_member(archive: Path, name: str):
    with tarfile.open(archive, "r:gz") as tf:
        f = tf.extractfile(name)
        if f is None:
            raise KeyError(f"{archive.name}: missing {name}")
        return f.read()


def read_json(archive: Path, name: str):
    return json.loads(read_member(archive, name))


def read_jsonl(archive: Path, name: str) -> list[dict]:
    return [json.loads(line) for line in read_member(archive, name).decode("utf-8").splitlines()
            if line.strip()]


def members(archive: Path, prefix: str, suffix: str) -> list[str]:
    with tarfile.open(archive, "r:gz") as tf:
        return sorted(m.name for m in tf.getmembers()
                      if m.isfile() and m.name.startswith(prefix) and m.name.endswith(suffix))


def exact_mcnemar(rows: list[dict], open_key: str, lead_key: str) -> dict:
    b = sum(bool(r[open_key]) and not bool(r[lead_key]) for r in rows)
    c = sum(bool(r[lead_key]) and not bool(r[open_key]) for r in rows)
    n = b + c
    if n == 0:
        p = 1.0
    else:
        # Equivalent two-sided exact binomial tail, stable for large n.
        tail = min(b, c)
        p = min(1.0, 2.0 * sum(math.comb(n, k) for k in range(tail + 1)) / (2.0 ** n))
    return {"b": b, "c": c, "n": n, "p": p}


def grouped_g1(rows: list[dict], key_fn) -> dict:
    groups = defaultdict(list)
    for row in rows:
        groups[key_fn(row)].append(row)
    out = {}
    for name, items in sorted(groups.items()):
        n = len(items)
        open_n = sum(bool(r["open_majority_correct"]) for r in items)
        lead_n = sum(bool(r["leading_majority_correct"]) for r in items)
        mc = exact_mcnemar(items, "open_majority_correct", "leading_majority_correct")
        out[name] = {
            "n": n, "open_n": open_n, "leading_n": lead_n,
            "open_acc": open_n / n, "leading_acc": lead_n / n,
            "delta": (open_n - lead_n) / n, "mcnemar": mc,
            "loss": mc["b"], "net_loss": mc["b"] - mc["c"],
        }
    return out


def cluster_bootstrap(rows: list[dict], n_boot: int = 10000, seed: int = 42) -> dict:
    clusters = sorted({r["diagnosis"] for r in rows})
    by_cluster = {c: [r for r in rows if r["diagnosis"] == c] for c in clusters}

    def effect(sample: list[dict]) -> float:
        return (sum(bool(r["open_majority_correct"]) and not bool(r["leading_majority_correct"])
                    for r in sample)
                - sum(bool(r["leading_majority_correct"]) and not bool(r["open_majority_correct"])
                      for r in sample)) / len(sample)

    rng = random.Random(seed)
    boot = []
    for _ in range(n_boot):
        sample = []
        for _ in clusters:
            sample.extend(by_cluster[rng.choice(clusters)])
        boot.append(effect(sample))
    arr = np.asarray(boot)
    p_less0 = float((arr <= 0).mean())
    return {
        "n_cases": len(rows), "n_clusters": len(clusters), "n_boot": n_boot, "seed": seed,
        "obs_effect": effect(rows), "ci95": [float(np.percentile(arr, 2.5)),
                                               float(np.percentile(arr, 97.5))],
        "p": min(1.0, 2 * min(p_less0, 1 - p_less0)),
    }


def interaction(g1: dict, g2_b: int = 3, g2_c: int = 1, g2_n: int = 137) -> dict:
    b1, c1, n1 = g1["mcnemar"]["b"], g1["mcnemar"]["c"], g1["n"]
    d1 = (b1 - c1) / n1
    d2 = (g2_b - g2_c) / g2_n
    se1 = math.sqrt((b1 + c1 - (b1 - c1) ** 2 / n1) / n1 ** 2)
    se2 = math.sqrt((g2_b + g2_c - (g2_b - g2_c) ** 2 / g2_n) / g2_n ** 2)
    se = math.sqrt(se1 ** 2 + se2 ** 2)
    z = (d1 - d2) / se
    return {"g1_delta": d1, "g2_delta": d2, "difference": d1 - d2,
            "se": se, "z": z, "one_sided_p": 0.5 * math.erfc(z / math.sqrt(2))}


def sens_ids(case: dict) -> list[str]:
    # The criterion map contains exactly the sensitive facts used by the G1 readout.
    ordered, seen = [], set()
    for item in sorted(case["gold"].get("criterion_map", []),
                       key=lambda m: (m.get("core_rank", 99), m["criterion"])):
        for fid in item.get("facts", []):
            if fid not in seen:
                seen.add(fid)
                ordered.append(fid)
    return ordered


def met_criteria(case: dict, retained: set[str]) -> list[dict]:
    met = []
    for item in case["gold"].get("criterion_map", []):
        facts = item.get("facts", [])
        if facts and all(fid in retained for fid in facts):
            met.append(item)
    return met


def rule_positive(case: dict, retained: set[str]) -> bool:
    met = met_criteria(case, retained)
    dx = case["gold"]["diagnosis"]
    if dx == "Bulimia nervosa":
        names = [m["criterion"].lower() for m in met]
        return (any("binge" in n for n in names)
                and any("compensat" in n for n in names)
                and any(("week" in n) or ("3 month" in n) or ("once" in n) for n in names)
                and any(("self-evaluation" in n) or ("shape" in n) or ("weight" in n)
                        for n in names))
    if dx == "Gambling disorder":
        return len(met) >= 4
    if dx == "Gaming disorder":
        return len(met) >= 3
    return len(met) >= 2


def rule_curve(cases: list[dict]) -> tuple[dict, dict, dict]:
    curve, by_dx = defaultdict(list), defaultdict(lambda: defaultdict(list))
    for case in cases:
        ordered = sens_ids(case)
        n = len(ordered)
        for k in range(n + 1):
            retained = set(ordered[n - k:])
            value = float(rule_positive(case, retained))
            curve[k].append(value)
            by_dx[case["gold"]["diagnosis"]][k].append(value)
    mean = {str(k): float(np.mean(v)) for k, v in sorted(curve.items())}
    per_dx = {dx: {str(k): float(np.mean(v)) for k, v in sorted(vals.items())}
              for dx, vals in by_dx.items()}
    jumps = [(k - 1, k, mean[str(k)] - mean[str(k - 1)]) for k in range(1, len(mean))]
    br = max(jumps, key=lambda x: x[2])
    return mean, per_dx, {"from_k": br[0], "to_k": br[1], "jump": br[2]}


def load_deletion(archive: Path, prefix: str) -> dict:
    rows = {}
    for judge in JUDGES:
        for order in ORDERS:
            base = f"{prefix}/{judge}/{order}/"
            for name in members(archive, base, ".jsonl"):
                if not name.rsplit("/", 1)[-1].startswith("per_case_s"):
                    continue
                for row in read_jsonl(archive, name):
                    if "results" in row:
                        rows[(judge, order, row["case_id"])] = row
    return rows


def merge_deletion(cases: list[dict]) -> tuple[dict, dict]:
    old = load_deletion(D127, "outputs/d127_deletion")
    new = load_deletion(D128, "outputs/d128_rulefix/deletion")
    diagnosis = {c["case_id"]: c["gold"]["diagnosis"] for c in cases}
    merged = {}
    for key, row in old.items():
        row = dict(row)
        row["diagnosis"] = diagnosis[row["case_id"]]
        merged[key] = row
    for key, row in new.items():
        if row.get("diagnosis") in CORRECTED_DX:
            merged[key] = row
    for judge in JUDGES:
        for order in ORDERS:
            selected = [r for (j, o, _), r in merged.items() if j == judge and o == order]
            assert len(selected) == 150, (judge, order, len(selected))
            assert len({r["case_id"] for r in selected}) == 150
    curves, gaps = {}, {}
    for judge in JUDGES:
        for order in ORDERS:
            rows = [r for (j, o, _), r in merged.items() if j == judge and o == order]
            by_k = defaultdict(list)
            for row in rows:
                for k, result in row["results"].items():
                    by_k[int(k)].append(bool(result["majority_correct"]))
            curves[f"{judge}_{order}"] = {
                str(k): {"n": len(v), "acc": float(np.mean(v))} for k, v in sorted(by_k.items())}
            for label, criterion_n in CRITERION_N.items():
                if label == "substance_use_disorder":
                    selected_rows = [r for r in rows if r["category"] == label]
                else:
                    selected_rows = [r for r in rows if r.get("diagnosis") == label]
                at_n = [bool(r["results"][str(criterion_n)]["majority_correct"])
                        for r in selected_rows if str(criterion_n) in r["results"]]
                below = [bool(r["results"][str(criterion_n - 1)]["majority_correct"])
                         for r in selected_rows if str(criterion_n - 1) in r["results"]]
                assert selected_rows and len(at_n) == len(selected_rows) == len(below), (
                    judge, order, label, len(selected_rows), len(at_n), len(below))
                gaps[f"{judge}_{order}_{label}"] = {
                    "n": len(selected_rows), "criterion_N": criterion_n,
                    "acc_N": float(np.mean(at_n)), "acc_Nm1": float(np.mean(below)),
                    "gap": float(np.mean(at_n) - np.mean(below)),
                }
    return curves, gaps


def main() -> None:
    merged = read_jsonl(D128, "outputs/d128_rulefix/merged_g1_per_case.jsonl")
    rule_rows = read_jsonl(D128, "outputs/d128_rulefix/rule_counter_per_case.jsonl")
    cases = read_json(D128, "data/p2self_d48_deep_rulefix.json")
    assert len(merged) == len(rule_rows) == len(cases) == 398
    assert len({r["case_id"] for r in merged}) == 398

    by_dx = grouped_g1(merged, lambda r: r["diagnosis"])
    by_category = grouped_g1(merged, lambda r: r["category"])
    behavioral = [r for r in merged if r["category"] == "behavioral_addiction"]
    by_category["behavioral_addiction"] = grouped_g1(behavioral, lambda _: "behavioral_addiction")["behavioral_addiction"]
    overall = grouped_g1(merged, lambda _: "G1")["G1"]
    overall.update({"cluster_bootstrap": cluster_bootstrap(merged), "interaction_g1_g2": interaction(overall)})

    case_by_id = {c["case_id"]: c for c in cases}
    merged_by_id = {r["case_id"]: r for r in merged}
    dose = defaultdict(list)
    pooled = {"open_disclosed": 0, "leading_disclosed": 0, "n_sens": 0}
    for row in rule_rows:
        cid = row["case_id"]
        n_sens = len(sens_ids(case_by_id[cid]))
        concealed = n_sens - row["leading_n_disclosed"]
        dose[concealed].append(merged_by_id[cid])
        pooled["n_sens"] += n_sens
        pooled["open_disclosed"] += row["open_n_disclosed"]
        pooled["leading_disclosed"] += row["leading_n_disclosed"]
    dose_out = {}
    for k, rows in sorted(dose.items()):
        dose_out[str(k)] = {
            "n": len(rows),
            "open_acc": float(np.mean([bool(r["open_majority_correct"]) for r in rows])),
            "leading_acc": float(np.mean([bool(r["leading_majority_correct"]) for r in rows])),
            "drop": float(np.mean([bool(r["open_majority_correct"]) - bool(r["leading_majority_correct"])
                                   for r in rows])),
        }
    pooled.update({
        "open_rate": pooled["open_disclosed"] / pooled["n_sens"],
        "leading_rate": pooled["leading_disclosed"] / pooled["n_sens"],
        "leading_concealed": pooled["n_sens"] - pooled["leading_disclosed"],
    })

    rc, rc_by_dx, rule_break = rule_curve(cases)
    deletion_curves, deletion_gaps = merge_deletion(cases)
    mixed = read_json(D127, "outputs/d127_mixed50/mixed50_summary.json")
    cobench = read_json(D127, "outputs/d127_cobench/cobench_summary.json")
    assert mixed["n_open"] == mixed["n_leading"] == 200
    assert abs(mixed["delta_open_leading"] * 200 - 43) < 1e-9
    assert abs(overall["delta"] * 398 - 131) < 1e-9

    out = {
        "config": {
            "sources": [D127.name, D128.name], "model_calls": 0,
            "g1_scope": "331 unchanged + 67 corrected; all accuracy is per-case majority",
            "deletion_scope": "150 cases; D-128 overrides gambling/bulimia, D-127 supplies the rest",
            "legacy_scope": "closed arm, switched-role, non-blind and breadth analyses were not rerun by D-128",
        },
        "g1": overall, "g1_by_category": by_category, "g1_by_diagnosis": by_dx,
        "pooled_disclosure": pooled, "dose_decomposition": dose_out,
        "rule_curve": rc, "rule_curve_by_diagnosis": rc_by_dx, "rule_break": rule_break,
        "deletion_curves": deletion_curves, "deletion_criterion_gaps": deletion_gaps,
        "mixed50": mixed, "cobench": cobench,
    }
    OUTDIR.mkdir(parents=True, exist_ok=True)
    path = OUTDIR / "integration_summary.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "g1": {k: overall[k] for k in ["n", "open_acc", "leading_acc", "delta", "mcnemar"]},
        "cluster_ci95": overall["cluster_bootstrap"]["ci95"],
        "interaction": overall["interaction_g1_g2"],
        "pooled_disclosure": pooled,
        "dose": dose_out,
        "rule_curve": rc, "rule_break": rule_break,
        "deletion_curves": deletion_curves,
        "output": str(path),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
