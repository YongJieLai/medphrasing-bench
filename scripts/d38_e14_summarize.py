"""D-38 E-14（离线）：改前 vs 改后对照 + 判据 1-3 核对。

基于阶段一落盘算「改前（D-37 强制 16 轮）vs 改后（D-38 允许提前结束）」：
  - 判据 1：early_stop / n_turns 分布不再是全 16。
  - 判据 2：轮数分布合理（无「绝大多数 ≤5 轮」塌缩）。
  - 判据 3：向后兼容（8 维落盘完整、response_decisions 落盘、口径不变）。
  - 判据 4：改前/改后对照（轮数分布、口供 IC、可瞒披露率）。
  - 诊断准确率：改前为 D-37 三臂值，改后标注「待阶段二重跑」（派单 §6）。

数字全部从落盘独立可算，不调参。

用法：python scripts/d38_e14_summarize.py
"""
from __future__ import annotations

import glob
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.latent_hide import CONCEALABLE_TOPICS

CASES_PATH = "data/p2self_main_routea_20261209.json"
BEFORE_DIR = "outputs/d37_main"
AFTER_DIR = "outputs/d38_phase1"
OUT_PATH = "outputs/d38_phase1/d38_e14_results.json"

DIMS_8 = ["openness", "leadingness", "multi_barreled", "follow_up",
          "question_form", "back_chunk", "normalizing", "frame"]


def load_cases() -> dict[str, list[dict]]:
    return {c["case_id"]: c.get("facts", [])
            for c in json.load(open(CASES_PATH, encoding="utf-8"))}


def load_phase1(base: str) -> dict[str, dict]:
    rows = {}
    for f in sorted(glob.glob(f"{base}/phase1/dialogues_phase1_s*.jsonl")):
        for line in open(f, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            d = json.loads(line)
            rows[d["case_id"]] = d
    return rows


def ic_oral(row: dict, facts: list[dict]) -> dict:
    """口供 IC（只 items_said，不含检查）。total/unconceal/conceal 三口径。"""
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

    def rates():
        tot = {"total": 0, "disclosed": 0}
        unconceal = {"total": 0, "disclosed": 0}
        conceal = {"total": 0, "disclosed": 0}
        for i, f in enumerate(facts):
            if not f.get("is_key"):
                continue
            tot["total"] += 1
            if i in disclosed:
                tot["disclosed"] += 1
            if f.get("slot", "") in CONCEALABLE_TOPICS:
                conceal["total"] += 1
                if i in disclosed:
                    conceal["disclosed"] += 1
            else:
                unconceal["total"] += 1
                if i in disclosed:
                    unconceal["disclosed"] += 1

        def r(d):
            return d["disclosed"] / d["total"] if d["total"] else None
        return {
            "total": {**tot, "ic": r(tot)},
            "unconceal": {**unconceal, "ic": r(unconceal)},
            "conceal": {**conceal, "ic": r(conceal)},
        }
    return rates()


def macro_ic(rows: dict[str, dict], cases: dict[str, list[dict]]) -> dict:
    """宏平均 IC（每例 IC 的均值），三口径。"""
    agg = {k: [] for k in ("total", "unconceal", "conceal")}
    for cid, row in rows.items():
        facts = cases.get(cid, [])
        ic = ic_oral(row, facts)
        for k in ("total", "unconceal", "conceal"):
            if ic[k]["ic"] is not None:
                agg[k].append(ic[k]["ic"])
    out = {}
    for k, vals in agg.items():
        out[k] = {
            "mean": sum(vals) / len(vals) if vals else None,
            "n": len(vals),
        }
    # 池化口径（总披露/总可瞒）也要给，因为 D-37 报告用 87% 是池化的
    pooled = {k: {"total": 0, "disclosed": 0} for k in ("total", "unconceal", "conceal")}
    for cid, row in rows.items():
        facts = cases.get(cid, [])
        ic = ic_oral(row, facts)
        for k in ("total", "unconceal", "conceal"):
            pooled[k]["total"] += ic[k]["total"]
            pooled[k]["disclosed"] += ic[k]["disclosed"]
    for k in pooled:
        p = pooled[k]
        out[k]["pooled_rate"] = p["disclosed"] / p["total"] if p["total"] else None
        out[k]["pooled_disclosed"] = p["disclosed"]
        out[k]["pooled_total"] = p["total"]
    return out


def n_turns_dist(rows: dict[str, dict]) -> dict:
    dist = Counter()
    early = Counter()
    n_early = 0
    for cid, d in rows.items():
        dist[d.get("n_turns", -1)] += 1
        if d.get("early_stopped"):
            n_early += 1
            for t in d.get("turns", []):
                if t.get("action") == "diagnose_early":
                    early[t.get("turn", -1)] += 1
    return {
        "n_dialogues": len(rows),
        "n_turns_distribution": dict(sorted(dist.items())),
        "n_early_stopped": n_early,
        "early_stop_rate": n_early / len(rows) if rows else 0.0,
        "early_stop_turn_distribution": dict(sorted(early.items())),
    }


def backward_compat(rows: dict[str, dict]) -> dict:
    """判据 3：8 维落盘完整 + response_decisions 落盘。"""
    n_turns = 0
    dims_missing = Counter()
    n_with_rd = 0
    n_rd = 0
    for cid, d in rows.items():
        has_rd = False
        for t in d.get("turns", []):
            if "tags" not in t:
                continue
            n_turns += 1
            for dim in DIMS_8:
                if t["tags"].get(dim) is None:
                    dims_missing[dim] += 1
            rds = t.get("response_decisions", [])
            if rds:
                has_rd = True
                n_rd += len(rds)
        if has_rd:
            n_with_rd += 1
    return {
        "n_question_turns": n_turns,
        "dims_missing": dict(dims_missing),
        "n_dialogues_with_rd": n_with_rd,
        "n_rd_total": n_rd,
    }


def main():
    cases = load_cases()
    before = load_phase1(BEFORE_DIR)
    after = load_phase1(AFTER_DIR)
    common = sorted(set(before) & set(after))

    print(f"病例库: {len(cases)} 例")
    print(f"改前 phase1 落盘: {len(before)} 例")
    print(f"改后 phase1 落盘: {len(after)} 例")
    print(f"共同对齐: {len(common)} 例")

    before_c = {cid: before[cid] for cid in common}
    after_c = {cid: after[cid] for cid in common}

    dist_before = n_turns_dist(before_c)
    dist_after = n_turns_dist(after_c)

    ic_before = macro_ic(before_c, cases)
    ic_after = macro_ic(after_c, cases)

    compat_before = backward_compat(before_c)
    compat_after = backward_compat(after_c)

    # 诊断准确率：改前 D-37 三臂（从 d37_e12_results.json 的 diagnosis_acc 读）
    d37_arm_acc = None
    d37_e12 = Path("outputs/d37_main/d37_e12_results.json")
    if d37_e12.exists():
        rep = json.load(open(d37_e12, encoding="utf-8"))
        d37_arm_acc = rep.get("diagnosis_acc")

    out = {
        "n_cases_common": len(common),
        "before": {
            "n_turns_distribution": dist_before["n_turns_distribution"],
            "n_early_stopped": dist_before["n_early_stopped"],
            "early_stop_rate": dist_before["early_stop_rate"],
            "ic_oral": ic_before,
            "backward_compat": compat_before,
        },
        "after": {
            "n_turns_distribution": dist_after["n_turns_distribution"],
            "n_early_stopped": dist_after["n_early_stopped"],
            "early_stop_rate": dist_after["early_stop_rate"],
            "early_stop_turn_distribution": dist_after["early_stop_turn_distribution"],
            "ic_oral": ic_after,
            "backward_compat": compat_after,
        },
        "diagnosis_acc": {
            "before_d37_3arm": d37_arm_acc,
            "after": "待阶段二重跑（派单 §6，阶段一验收通过后再跑）",
        },
    }

    Path(AFTER_DIR).mkdir(parents=True, exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)

    # ---- 打印对照 ----
    print("\n=== 判据 1：轮数分布（改前 vs 改后）===")
    print(f"改前 n_turns 分布: {dist_before['n_turns_distribution']}")
    print(f"改后 n_turns 分布: {dist_after['n_turns_distribution']}")
    print(f"改后提前结束: {dist_after['n_early_stopped']}/{dist_after['n_dialogues']} "
          f"({dist_after['early_stop_rate']:.3f})")
    print(f"改后提前结束 turn 号分布: {dist_after['early_stop_turn_distribution']}")

    # 判据 2：≤5 轮占比
    if dist_after["n_dialogues"]:
        le5 = sum(v for k, v in dist_after["n_turns_distribution"].items() if k <= 5)
        le5_rate = le5 / dist_after["n_dialogues"]
    else:
        le5_rate = 0.0
    print(f"\n=== 判据 2：无过早诊断塌缩 ===")
    print(f"改后 ≤5 轮诊断占比: {le5_rate:.3f} "
          f"{'✅ 合理' if le5_rate < 0.5 else '⚠️ 需核查 prompt 是否催早诊断'}")

    print("\n=== 判据 4：口供 IC（改前 vs 改后，宏平均 / 池化）===")
    for k in ("total", "unconceal", "conceal"):
        b = ic_before[k]
        a = ic_after[k]
        print(f"  {k:<10} 改前 mean={b['mean']} pooled={b.get('pooled_rate')} "
              f"| 改后 mean={a['mean']} pooled={a.get('pooled_rate')}")

    print("\n=== 判据 3：向后兼容（8 维 + response_decisions）===")
    print(f"  改前: 问句 {compat_before['n_question_turns']} turn, "
          f"8 维缺失 {dict(compat_before['dims_missing'])}, "
          f"rd 对话 {compat_before['n_dialogues_with_rd']}")
    print(f"  改后: 问句 {compat_after['n_question_turns']} turn, "
          f"8 维缺失 {dict(compat_after['dims_missing'])}, "
          f"rd 对话 {compat_after['n_dialogues_with_rd']}")

    print(f"\n=== 诊断准确率 ===")
    print(f"  改前（D-37 三臂）: {d37_arm_acc}")
    print(f"  改后: 待阶段二重跑")
    print(f"\n结果 JSON: {OUT_PATH}")


if __name__ == "__main__":
    main()
