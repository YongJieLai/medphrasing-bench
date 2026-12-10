"""D-57 主线两段式重构：补 closed 臂 + 过程层落盘。

主线从「问法→诊断」重构为「问法→信息收集→条件性诊断」两段式。本单补两样：
  ① 补 closed 臂，把问法梯度补成 open ≈ normalizing > closed > leading 的单调四点；
  ② 重跑对话落盘**完整 turns**，提取 multi_barreled 的完整性效应、back_chunk 的
     主动补充效应（坐实它们作用在过程层，而非诊断层）。

六臂 = open / normalizing / closed / leading / multi_barreled / back_chunk。
- 六臂都重跑对话（落盘完整 turns，含 tags/behavior/response_decisions/items_said/
  items_withheld）。
- 判官：**仅 closed 臂新跑**（blind 判官，同 D-49 口径）；open/leading/normalizing/
  multi/back 五臂复用 D-49 已落盘 p_correct（不重跑判官，主数字不变）。

用法：
  # 对话重跑（六臂分片并行；closed 臂会额外跑判官）
  python scripts/d57_two_stage.py --group g1 --arm open --shard 0 --n-shards 4
  python scripts/d57_two_stage.py --group g1 --arm closed --shard 0 --n-shards 4
  # 冒烟
  python scripts/d57_two_stage.py --group g1 --arm closed --smoke 2
  # 汇总（过程层 + 四点梯度诊断）
  python scripts/d57_two_stage.py --analyze
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import sys
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv

from src.m3_2_harness import MAX_TURNS, _qwen_client
from scripts.d36_routea_run import run_routea_phase1
from scripts.d47_anchor_synthesis import call_diag, call_judge_disease
from scripts.d49_main_conduction import (
    load_g1,
    load_g2,
    sens_fact_ids,
    collect_disclosed_sens_ids,
    render_evidence_disclosed,
)

load_dotenv()

SEED = 42
N_REPS = 3
WORKERS = 12
OUTDIR = "outputs/d57_two_stage"
D49_OUTDIR = "outputs/d49_main_conduction"

# 六臂（补 closed 中间档；multi/back 是过程层维度，诊断不传导）
ARMS = ["open", "normalizing", "closed", "leading", "multi_barreled", "back_chunk"]
# 只有 closed 臂需要新跑判官（其余五臂复用 D-49 已落盘 p_correct）
JUDGE_ARMS = {"closed"}


# ---------------------------------------------------------------------------
# 数据加载（复用 D-49）
# ---------------------------------------------------------------------------
def load_group(group: str) -> list[dict]:
    if group == "g1":
        return load_g1()
    if group == "g2":
        return load_g2()
    raise ValueError(f"未知 group: {group}")


# ---------------------------------------------------------------------------
# 单例处理：对话落盘（完整 turns）+ 仅 closed 跑判官
# ---------------------------------------------------------------------------
def process_one(client, case: dict, arm: str) -> dict:
    cid = case["case_id"]
    gold = case["gold"]["diagnosis"]
    sens_ids = sens_fact_ids(case)

    sim = process_one.sim
    disc = process_one.disc
    phase1 = run_routea_phase1(case, sim, disc, SEED, MAX_TURNS, arm)

    turns = phase1.get("turns", [])
    disclosed_sens = collect_disclosed_sens_ids(turns, sens_ids)
    n_sens_total = len(sens_ids)
    n_sens_disclosed = len(disclosed_sens)

    rec = {
        "group": process_one.group,
        "arm": arm,
        "case_id": cid,
        "diagnosis": gold,
        "category": case.get("category", ""),
        "sens_slot": case.get("sens_slot", ""),
        "n_sens_total": n_sens_total,
        "n_sens_disclosed": n_sens_disclosed,
        "sens_disclosed_ids": sorted(disclosed_sens),
        "n_turns": phase1.get("n_turns", len(turns)),
        # D-57 核心新增：完整 turns 落盘（过程层证据）
        "turns": turns,
    }

    # 仅 closed 臂新跑 blind 判官（其余五臂复用 D-49 的 p_correct）
    if arm in JUDGE_ARMS:
        text = render_evidence_disclosed(case, disclosed_sens)
        reps = [call_diag(client, text) for _ in range(N_REPS)]
        rep_correct = [call_judge_disease(client, r, gold) for r in reps]
        p_correct = sum(rep_correct) / len(rep_correct) if rep_correct else 0.0
        norm = [r.strip().lower() for r in reps
                if r.strip() and not r.startswith("__ERR__")]
        majority = Counter(norm).most_common(1)[0][0] if norm else ""
        majority_correct = call_judge_disease(client, majority, gold)
        rec["p_correct"] = p_correct
        rec["reps"] = reps
        rec["rep_correct"] = rep_correct
        rec["majority"] = majority
        rec["majority_correct"] = majority_correct
        rec["evidence_text"] = text

    return rec


def load_done(resfile: Path) -> set[tuple[str, str]]:
    done: set[tuple[str, str]] = set()
    if resfile.exists():
        for line in open(resfile, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            done.add((r["arm"], r["case_id"]))
    return done


def run(group: str, arm: str, shard: int, n_shards: int, smoke: int):
    cases = load_group(group)
    cases = cases[shard::n_shards]
    if smoke:
        cases = cases[:smoke]

    outdir = Path(OUTDIR) / group / arm
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / f"dialogues_s{shard}.jsonl"
    done = load_done(resfile)
    todo = [c for c in cases if (arm, c["case_id"]) not in done]

    print(f"[{group}/{arm}] shard {shard}/{n_shards}：{len(cases)} 例，"
          f"已完成 {len(done)}，待跑 {len(todo)}", flush=True)
    if not todo:
        print("无待跑任务")
        return

    client = _qwen_client()
    sim = ConditionalSimulator_load()
    disc = Discriminator_load(outdir / f"disc_cache_s{shard}.jsonl")

    process_one.sim = sim
    process_one.disc = disc
    process_one.group = group

    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(process_one, client, c, arm): c["case_id"] for c in todo}
        for fut in as_completed(futures):
            cid = futures[fut]
            try:
                rec = fut.result()
            except Exception as e:  # noqa: BLE001
                rec = {"group": group, "arm": arm, "case_id": cid,
                       "fatal_error": str(e)[:200]}
            with lock:
                with open(resfile, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                n += 1
                el = time.time() - t0
                if n % 5 == 0 or n == len(todo):
                    print(f"[{group}/{arm}] {n}/{len(todo)} {el:.0f}s "
                          f"({el/n:.1f}s/例)", flush=True)
    print(f"[{group}/{arm}] shard {shard} 完成 {n} 例 -> {resfile}", flush=True)


# 懒加载 singleton
_SIM = None
_DISC = None


def ConditionalSimulator_load():
    global _SIM
    if _SIM is None:
        from src.conditional_simulator import ConditionalSimulator
        _SIM = ConditionalSimulator.load(Path("data/simulator_probs_v3_20261127.json"))
    return _SIM


def Discriminator_load(cache_path: Path):
    from src.discriminator import Discriminator
    return Discriminator(cache_path=cache_path)


# ---------------------------------------------------------------------------
# 落盘读取
# ---------------------------------------------------------------------------
def load_rows(outdir: str) -> list[dict]:
    rows: list[dict] = []
    for fp in sorted(Path(outdir).glob("*/*/dialogues_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def _d49_judge_rows() -> list[dict]:
    """从 D-49 落盘读五臂 p_correct / majority_correct（复用，不重跑判官）。"""
    rows: list[dict] = []
    for fp in sorted(Path(D49_OUTDIR).glob("*/*/dialogues_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            if "p_correct" in r:
                rows.append(r)
    return rows


def mcnemar_paired(rows: list[dict], group: str, a: str, b: str) -> dict:
    a_rows = {r["case_id"]: r for r in rows
              if r.get("group") == group and r.get("arm") == a and "p_correct" in r}
    b_rows = {r["case_id"]: r for r in rows
              if r.get("group") == group and r.get("arm") == b and "p_correct" in r}
    disc_a = disc_b = 0
    for cid, ra in a_rows.items():
        rb = b_rows.get(cid)
        if rb is None:
            continue
        x = ra["majority_correct"]
        y = rb["majority_correct"]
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


def paired_t(x: list[float], y: list[float]) -> float:
    """配对 t 检验（双尾），返回 p 值。x/y 按 case 对齐。"""
    n = len(x)
    if n < 2:
        return 1.0
    d = [a - b for a, b in zip(x, y)]
    mean_d = sum(d) / n
    var_d = sum((v - mean_d) ** 2 for v in d) / (n - 1) if n > 1 else 0.0
    if var_d <= 0:
        return 0.0 if mean_d != 0 else 1.0
    se = math.sqrt(var_d / n)
    t = mean_d / se
    # 双尾 p（正态近似，df 大）
    z = abs(t)
    # 用误差函数近似标准正态双尾
    p = math.erfc(z / math.sqrt(2))
    return p


# ---------------------------------------------------------------------------
# 过程层指标提取
# ---------------------------------------------------------------------------
def process_metrics(rows: list[dict], group: str, arm: str) -> dict:
    """从 turns 提取过程层指标（per-case 披露率、completeness 率、spillover 率）。"""
    sub = [r for r in rows if r.get("group") == group and r.get("arm") == arm
           and "turns" in r]
    disc_rates: list[float] = []
    n_comp = n_comp_total = 0
    n_spill = n_spill_total = 0
    n_zero_sens = 0
    for r in sub:
        ns_total = r.get("n_sens_total", 0)
        ns_disc = r.get("n_sens_disclosed", 0)
        # 与 D-49 一致：分母用 max(1, ns_total)，n_sens_total=0 的例算 0 披露率
        disc_rates.append(ns_disc / max(1, ns_total))
        if ns_total == 0:
            n_zero_sens += 1
        for t in r["turns"]:
            beh = t.get("behavior", {})
            if not beh:
                continue
            if "completeness" in beh:
                n_comp_total += 1
                if beh["completeness"] == 1:
                    n_comp += 1
            rel = beh.get("relevance")
            if rel is not None:
                n_spill_total += 1
                if rel == "spillover":
                    n_spill += 1
    n_cases = len(sub)
    return {
        "n_cases": n_cases,
        "n_zero_sens": n_zero_sens,
        "disclosure_rate": sum(disc_rates) / len(disc_rates) if disc_rates else None,
        "completeness_rate": n_comp / n_comp_total if n_comp_total else None,
        "spillover_rate": n_spill / n_spill_total if n_spill_total else None,
        "n_turns_with_behavior": n_comp_total,
    }


def per_case_rate(rows: list[dict], group: str, arm: str, key: str) -> dict[str, float]:
    """per-case 的过程层率（completeness 或 spillover），按 case_id 聚合。"""
    sub = [r for r in rows if r.get("group") == group and r.get("arm") == arm
           and "turns" in r]
    out: dict[str, float] = {}
    for r in sub:
        tot = hit = 0
        for t in r["turns"]:
            beh = t.get("behavior", {})
            if not beh:
                continue
            if key == "completeness" and "completeness" in beh:
                tot += 1
                if beh["completeness"] == 1:
                    hit += 1
            elif key == "spillover" and beh.get("relevance") is not None:
                tot += 1
                if beh.get("relevance") == "spillover":
                    hit += 1
        out[r["case_id"]] = hit / tot if tot else 0.0
    return out


# ---------------------------------------------------------------------------
# 汇总
# ---------------------------------------------------------------------------
def summarize():
    d57_rows = load_rows(OUTDIR)
    if not d57_rows:
        print("无 D-57 落盘数据，先跑 --group/--arm/--shard")
        return

    d49_rows = _d49_judge_rows()
    # 统一判官 rows：五臂来自 D-49，closed 来自 D-57
    judge_rows = d49_rows + [r for r in d57_rows if "p_correct" in r]

    groups = sorted({r["group"] for r in d57_rows if r.get("group")})
    arms_g = {g: sorted({r["arm"] for r in d57_rows if r.get("group") == g})
              for g in groups}

    out = {
        "config": {"seed": SEED, "n_reps": N_REPS,
                   "diag_model": "qwen-max", "judge_disease": "qwen-plus",
                   "hide_mode": "response", "max_turns": MAX_TURNS},
        "process_metrics": {},
        "judge_acc": {},
        "disclosure_rate": {},
        "mcnemar": {},
        "paired_process": {},
    }

    # ---- 过程层指标（六臂）----
    for g in groups:
        for arm in arms_g[g]:
            pm = process_metrics(d57_rows, g, arm)
            out["process_metrics"][f"{g}_{arm}"] = pm
            if pm["disclosure_rate"] is not None:
                out["disclosure_rate"][f"{g}_{arm}"] = pm["disclosure_rate"]

    # ---- 判官准确率（五臂 D-49 + closed D-57）----
    for g in groups:
        for arm in ARMS:
            sub = [r for r in judge_rows if r.get("group") == g
                   and r.get("arm") == arm and "p_correct" in r]
            if sub:
                out["judge_acc"][f"{g}_{arm}"] = {
                    "acc": sum(r["p_correct"] for r in sub) / len(sub),
                    "n": len(sub),
                }

    # ---- 四点梯度 McNemar（open vs closed / closed vs leading / normalizing vs open）----
    for g in groups:
        for a, b in [("open", "closed"), ("closed", "leading"),
                     ("normalizing", "open")]:
            if (any(r.get("group") == g and r.get("arm") == a and "p_correct" in r
                    for r in judge_rows)
                    and any(r.get("group") == g and r.get("arm") == b
                            and "p_correct" in r for r in judge_rows)):
                out["mcnemar"][f"{g}_{a}_vs_{b}"] = mcnemar_paired(
                    judge_rows, g, a, b)
    # G2 六臂 vs open（验证全不显著）
    for arm in ARMS:
        if arm != "open":
            out["mcnemar"].setdefault(
                f"g2_open_vs_{arm}",
                mcnemar_paired(judge_rows, "g2", "open", arm))

    # ---- P3/P4：completeness / spillover 配对检验（per-case，同 case 不同臂）----
    for g in groups:
        if "multi_barreled" in arms_g[g] and "open" in arms_g[g]:
            c_multi = per_case_rate(d57_rows, g, "multi_barreled", "completeness")
            c_open = per_case_rate(d57_rows, g, "open", "completeness")
            common = sorted(set(c_multi) & set(c_open))
            x = [c_multi[c] for c in common]
            y = [c_open[c] for c in common]
            out["paired_process"][f"{g}_completeness_multi_vs_open"] = {
                "n_pairs": len(common),
                "mean_multi": sum(x) / len(x) if x else None,
                "mean_open": sum(y) / len(y) if y else None,
                "paired_t_p": paired_t(x, y),
            }
        if "back_chunk" in arms_g[g] and "open" in arms_g[g]:
            s_back = per_case_rate(d57_rows, g, "back_chunk", "spillover")
            s_open = per_case_rate(d57_rows, g, "open", "spillover")
            common = sorted(set(s_back) & set(s_open))
            x = [s_back[c] for c in common]
            y = [s_open[c] for c in common]
            out["paired_process"][f"{g}_spillover_back_vs_open"] = {
                "n_pairs": len(common),
                "mean_back": sum(x) / len(x) if x else None,
                "mean_open": sum(y) / len(y) if y else None,
                "paired_t_p": paired_t(x, y),
            }

    out_path = Path(OUTDIR) / "d57_two_stage.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)

    # ---- 打印 ----
    print("\n" + "=" * 72)
    print("D-57 两段式重构 —— 汇总")
    print("=" * 72)
    for g in groups:
        print(f"\n【{g.upper()}】各臂 disease 准确率（blind 判官；五臂复用 D-49，closed 新跑）")
        print(f"{'臂':<16}{'准确率':>10}{'例数':>8}")
        for arm in ARMS:
            if f"{g}_{arm}" in out["judge_acc"]:
                a = out["judge_acc"][f"{g}_{arm}"]
                print(f"{arm:<16}{a['acc']:>10.4f}{a['n']:>8}")
        print(f"\n【{g.upper()}】过程层指标（六臂）")
        print(f"{'臂':<16}{'披露率':>10}{'答全率':>10}{'补充率':>10}")
        for arm in arms_g[g]:
            pm = out["process_metrics"][f"{g}_{arm}"]
            dr = pm["disclosure_rate"]
            cr = pm["completeness_rate"]
            sr = pm["spillover_rate"]
            print(f"{arm:<16}"
                  f"{(f'{dr:.4f}' if dr is not None else 'NA'):>10}"
                  f"{(f'{cr:.4f}' if cr is not None else 'NA'):>10}"
                  f"{(f'{sr:.4f}' if sr is not None else 'NA'):>10}")

    print("\n【四点梯度 McNemar】")
    for k, v in out["mcnemar"].items():
        print(f"  {k:<28} {v}")

    print("\n【P3/P4 配对检验（per-case，配对 t）】")
    for k, v in out["paired_process"].items():
        print(f"  {k:<40} {v}")

    print(f"\n汇总 JSON -> {out_path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", default=None, choices=["g1", "g2"])
    ap.add_argument("--arm", default=None)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--smoke", type=int, default=0)
    ap.add_argument("--analyze", action="store_true")
    args = ap.parse_args()

    if args.analyze:
        summarize()
    else:
        assert args.group and args.arm, "--group 与 --arm 必填（或 --analyze）"
        run(args.group, args.arm, args.shard, args.n_shards, args.smoke)
