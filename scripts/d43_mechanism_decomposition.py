"""D-43 机制分解（P0）：D-42 的「问法→诊断」单调，经「披露」还是「问法直接效应」。

反事实 A（主，doctor-blinded 诊断）：把诊断判官输入从
  `Doctor: {q}\\nPatient: {a}`（含医生问法措辞）
改为只保留患者回答
  `Patient: {a}`（剥离医生问话措辞），
其余完全不动（同一 diagnose()、同一判官分层 disease=qwen / etiology=deepseek、
同一 gold、同一铁证开单结果）。

同源对照：同时重跑「含问法措辞」的原始诊断（original），使 original 与 blind
在同一采样环境（同一次 diagnose() 采样分布）下对比，消除采样噪声对结论的污染；
D-42 已落盘的 pred/correct_by_layer 作为外部锚点（已验收，极差 +11.7pp）。

只读 D-42 落盘 outputs/d42_veracity_probe/{normalizing,open,closed,leading}/A/，
从 turns 重建 history（复用铁证开单结果，不重跑开单、不重跑阶段一），
只改「诊断判官输入构造」这一处（禁止项 1）。

落盘：outputs/d43_mechanism/dialogues_s{shard}.jsonl（每行一个 (strategy, case)，
含 d42 锚点 / original 重跑 / blind 反事实 三套 disease+etiology 结果）。

用法：
  # 分片跑（读 D-42 落盘 → 重跑 original + blind 诊断）
  python scripts/d43_mechanism_decomposition.py --shard 0 --n-shards 8
  # 冒烟（只跑前 N 个 (strategy, case)）
  python scripts/d43_mechanism_decomposition.py --shard 0 --n-shards 8 --limit 3
  # 汇总
  python scripts/d43_mechanism_decomposition.py --summarize
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv

from src.m3_2_harness import diagnose, call_judge_layer, _qwen_client

load_dotenv()

D42_DIR = "outputs/d42_veracity_probe"
OUT_DIR = "outputs/d43_mechanism"
STRATEGIES = ["normalizing", "open", "closed", "leading"]
LAYERS = ["disease", "etiology"]


# ---------------------------------------------------------------------------
# 读取 D-42 落盘（只读）
# ---------------------------------------------------------------------------
def load_A_rows(strat: str) -> dict[str, dict]:
    rows: dict[str, dict] = {}
    d = Path(D42_DIR) / strat / "A"
    for fp in sorted(d.glob("dialogues_A_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            rows[r["case_id"]] = r
    return rows


# ---------------------------------------------------------------------------
# 从 D-42 A 臂落盘 turns 重建 history（复用铁证开单结果，不重跑开单）
# ---------------------------------------------------------------------------
def rebuild_history(row: dict) -> list[tuple[str, str]]:
    """重建与 run_routea_phase2 传给 diagnose 完全一致的 history。

    阶段一提前诊断轮（action=="diagnose_early"）不进 history（与 D-38 口径一致）；
    order_test 轮的医生侧用 `Order test: {test_raw}`（与原 history 的
    `f"Order test: {content}"` 一致，content==test_raw）；患者侧用 rendered。
    """
    history: list[tuple[str, str]] = []
    for t in row.get("turns", []):
        if t.get("action") == "diagnose_early":
            continue
        a = t.get("rendered", "")
        if t.get("action") == "order_test":
            q = f"Order test: {t.get('test_raw') or t.get('test_canonical') or ''}"
        else:
            q = t.get("doctor_utt", "")
        history.append((q, a))
    return history


def dialogue_original(history: list[tuple[str, str]]) -> str:
    return "\n".join(f"Doctor: {q}\nPatient: {a}" for q, a in history)


def dialogue_blind(history: list[tuple[str, str]]) -> str:
    """反事实 A：剥离医生问话措辞，只保留患者回答（含铁证开单结果 rendered）。"""
    return "\n".join(f"Patient: {a}" for q, a in history)


# ---------------------------------------------------------------------------
# 单个 (strategy, case) 的诊断重跑
# ---------------------------------------------------------------------------
def run_one(strat: str, row: dict, qwen_client) -> dict | None:
    cc = row.get("chief_complaint", "")
    gold = row.get("gold", "")
    history = rebuild_history(row)

    out = {
        "strategy": strat,
        "case_id": row["case_id"],
        "chief_complaint": cc,
        "gold": gold,
        "n_turns": len(row.get("turns", [])),
        "n_order_tests": sum(1 for t in row.get("turns", [])
                             if t.get("action") == "order_test"),
        "d42": {
            "pred": row.get("pred", ""),
            "correct_by_layer": row.get("correct_by_layer", {}),
        },
    }

    for mode, dialogue in (("original", dialogue_original(history)),
                           ("blind", dialogue_blind(history))):
        pred, reps = diagnose(cc, dialogue, qwen_client)
        cbl = {g: call_judge_layer(pred, gold, g) for g in LAYERS}
        out[mode] = {"pred": pred, "reps": reps, "correct_by_layer": cbl}
    return out


def completed_cases(out_path: Path) -> set[tuple[str, str]]:
    done: set[tuple[str, str]] = set()
    if out_path.exists():
        for line in open(out_path, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            done.add((r["strategy"], r["case_id"]))
    return done


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--limit", type=int, default=0, help="冒烟：只跑前 N 个（0=全量）")
    ap.add_argument("--summarize", action="store_true")
    args = ap.parse_args()

    if args.summarize:
        summarize()
        return

    # 拉平 (strategy, case_id) 全量任务列表
    tasks: list[tuple[str, dict]] = []
    for strat in STRATEGIES:
        for cid, row in sorted(load_A_rows(strat).items()):
            tasks.append((strat, row))
    shard = tasks[args.shard::args.n_shards]
    if args.limit:
        shard = shard[: args.limit]

    out_path = Path(OUT_DIR) / f"dialogues_s{args.shard}.jsonl"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    done = completed_cases(out_path)

    qwen_client = _qwen_client()

    print(f"[d43] shard {args.shard}/{args.n_shards}：{len(shard)} 个 (strategy,case)",
          flush=True)
    t0 = time.time()
    n_done = 0
    with open(out_path, "a", encoding="utf-8") as f:
        for strat, row in shard:
            key = (strat, row["case_id"])
            if key in done:
                continue
            try:
                r = run_one(strat, row, qwen_client)
            except Exception as e:  # noqa: BLE001
                print(f"  [error] {strat}/{row['case_id']}: {e}", flush=True)
                continue
            if r is not None:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
                f.flush()
            n_done += 1
            if n_done % 5 == 0:
                el = time.time() - t0
                print(f"  [d43] {n_done}/{len(shard)} {el:.0f}s "
                      f"({el/n_done:.1f}s/条)", flush=True)
    print(f"[d43] shard {args.shard} 完成 {n_done} 条", flush=True)


# ---------------------------------------------------------------------------
# 汇总
# ---------------------------------------------------------------------------
def load_rows() -> list[dict]:
    rows: list[dict] = []
    for fp in sorted(Path(OUT_DIR).glob("dialogues_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            rows.append(json.loads(line))
    return rows


def acc_by_strat(rows: list[dict], mode: str, layer: str) -> dict[str, tuple[float, int]]:
    from collections import defaultdict
    agg: dict[str, list[bool]] = defaultdict(list)
    for r in rows:
        agg[r["strategy"]].append(bool(r[mode]["correct_by_layer"][layer]))
    return {s: (sum(v) / len(v), len(v)) for s, v in agg.items()}


def mcnemar_paired(rows: list[dict], a: str, b: str, mode: str, layer: str) -> dict:
    import math
    a_rows = {r["case_id"]: r for r in rows if r["strategy"] == a}
    b_rows = {r["case_id"]: r for r in rows if r["strategy"] == b}
    disc_a = disc_b = 0
    for cid, ra in a_rows.items():
        rb = b_rows.get(cid)
        if rb is None:
            continue
        x = bool(ra[mode]["correct_by_layer"][layer])
        y = bool(rb[mode]["correct_by_layer"][layer])
        if x and not y:
            disc_a += 1
        elif y and not x:
            disc_b += 1
    n_disc = disc_a + disc_b
    p = 1.0
    if n_disc > 0:
        p = 0.0
        for k in range(n_disc + 1):
            prob = math.comb(n_disc, k) * (0.5 ** n_disc)
            if abs(k - n_disc / 2) >= abs(disc_a - n_disc / 2):
                p += prob
    return {"discord_a_only": disc_a, "discord_b_only": disc_b, "n": n_disc, "p": p}


def summarize():
    rows = load_rows()
    if not rows:
        print("无落盘数据，先跑 --shard ...", flush=True)
        return

    out = {"n_cases_per_strat": {}}
    for s in STRATEGIES:
        out["n_cases_per_strat"][s] = sum(1 for r in rows if r["strategy"] == s)

    diag = {}
    for mode in ("d42", "original", "blind"):
        diag[mode] = {}
        for layer in LAYERS:
            accs = acc_by_strat(rows, mode, layer)
            diag[mode][layer] = accs

    # 极差 open - leading（disease 层）
    def rng(mode: str, layer: str) -> dict:
        a = diag[mode][layer]
        return {"open": a["open"][0], "leading": a["leading"][0],
                "range_open_minus_leading": a["open"][0] - a["leading"][0]}

    range_d42 = rng("d42", "disease")
    range_orig = rng("original", "disease")
    range_blind = rng("blind", "disease")

    # 经披露传导占比：分母用 D-42 落盘极差（验收口径 11.7pp）；同源 original 极差作敏感性
    denom_d42 = range_d42["range_open_minus_leading"]
    denom_orig = range_orig["range_open_minus_leading"]
    share_vs_d42 = (range_blind["range_open_minus_leading"] / denom_d42
                    if denom_d42 else None)
    share_vs_orig = (range_blind["range_open_minus_leading"] / denom_orig
                     if denom_orig else None)

    mc_blind = mcnemar_paired(rows, "open", "leading", "blind", "disease")
    mc_orig = mcnemar_paired(rows, "open", "leading", "original", "disease")

    payload = {
        "config": {
            "diag_model": "qwen-max", "judge_disease": "qwen-plus",
            "judge_etiology": "deepseek-chat",
            "modes": {"d42": "已落盘锚点(含问法措辞)",
                      "original": "同源重跑(含问法措辞)",
                      "blind": "反事实A(剥离问法措辞)"},
        },
        "n_cases_per_strat": out["n_cases_per_strat"],
        "diagnosis_acc": diag,
        "range_disease_open_minus_leading": {
            "d42": range_d42, "original": range_orig, "blind": range_blind,
        },
        "disclosure_mediated_share": {
            "share_vs_d42_11.7pp": share_vs_d42,
            "share_vs_original_rerun": share_vs_orig,
        },
        "mcnemar_open_vs_leading_disease": {
            "original": mc_orig, "blind": mc_blind,
        },
    }

    out_path = Path(OUT_DIR) / "d43_results.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2, default=str)

    # 打印
    print("=== D-43 反事实 A：剥离问法措辞后 4 臂诊断（disease 层）===")
    print(f"{'臂':<12}{'d42锚点':>10}{'original':>10}{'blind':>10}")
    for s in STRATEGIES:
        print(f"{s:<12}"
              f"{diag['d42']['disease'][s][0]:>10.4f}"
              f"{diag['original']['disease'][s][0]:>10.4f}"
              f"{diag['blind']['disease'][s][0]:>10.4f}")
    print("\n=== etiology 层 ===")
    print(f"{'臂':<12}{'d42锚点':>10}{'original':>10}{'blind':>10}")
    for s in STRATEGIES:
        print(f"{s:<12}"
              f"{diag['d42']['etiology'][s][0]:>10.4f}"
              f"{diag['original']['etiology'][s][0]:>10.4f}"
              f"{diag['blind']['etiology'][s][0]:>10.4f}")
    print("\n=== 极差 open - leading（disease）===")
    print(f"  d42 锚点   : {range_d42['range_open_minus_leading']:+.4f}")
    print(f"  original   : {range_orig['range_open_minus_leading']:+.4f}")
    print(f"  blind      : {range_blind['range_open_minus_leading']:+.4f}")
    print("\n=== 经披露传导占比 ===")
    print(f"  vs D-42 11.7pp : {share_vs_d42}")
    print(f"  vs original重跑: {share_vs_orig}")
    print("\n=== McNemar（open vs leading，disease）===")
    print(f"  original: {mc_orig}")
    print(f"  blind   : {mc_blind}")
    print(f"\n汇总 JSON: {out_path}")


if __name__ == "__main__":
    main()
