"""D-78 任务一：重跑三臂（open/closed/leading）保留 turns，提取 agree 率。

背景（D-78 派单）：
  论文 §4.2 需补第四 outlet「agree（附和）」。模拟器 conditional_simulator.py
  已建模 definiteness ∈ {exact, vague, agree}，agree 轮 iu=0（附和不计披露）。
  但 D-64/D-65 落盘只存对话级汇总、无 turns，无法提取逐轮 definiteness。
  需复用 D-65 修复后 harness 重跑三臂，唯一改动：落盘保留 turns。

三臂 harness 设置（全部复用既有口径，不自编）：
  open    : phase1_strategy="open",    force_wording=None
  closed  : phase1_strategy="closed",  force_wording="closed"（D-63R 口径，消除 normalizing 污染）
  leading : phase1_strategy="leading", force_wording={"shame": "leading"}（D-65 口径）

规模：G1 深度池 398 + G2 器质对照 137（D-69 清洗后）= 535 例/臂。

agree 率口径（结果里写清，两种并存）：
  口径 A（敏感史提问轮）：agree 轮数 / 敏感史提问轮数（response_decisions 含 sens 事实的轮）。
  口径 B（全体问句轮）：agree 轮数 / 全体问句轮数（带 tags 的轮）。
  agree 轮 = behavior.definiteness == "agree"。

用法：
  python scripts/d78_agree_outlet.py --group g1 --arm leading --shard 0 --n-shards 8
  python scripts/d78_agree_outlet.py --summarize
"""
from __future__ import annotations

import argparse
import json
import sys
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv

from src.m3_2_harness import MAX_TURNS, _qwen_client
from scripts.d36_routea_run import run_routea_phase1
from scripts.d47_anchor_synthesis import call_diag, call_judge_disease
from scripts.d49_main_conduction import (
    load_group,
    sens_fact_ids,
    collect_disclosed_sens_ids,
    render_evidence_disclosed,
)

load_dotenv()

SEED = 42
N_REPS = 3
WORKERS = 8
OUTDIR = "outputs/d78_agree_outlet"

# 三臂 -> force_wording 映射（全部沿用既有口径）。
ARMS_FORCE = {
    "open": None,
    "closed": "closed",
    "leading": {"shame": "leading"},
}

# 懒加载 singleton（线程池内复用 sim）
_SIM = None


def sim_load():
    global _SIM
    if _SIM is None:
        from src.conditional_simulator import ConditionalSimulator
        _SIM = ConditionalSimulator.load(Path("data/simulator_probs_v3_20261127.json"))
    return _SIM


def disc_load(cache_path: Path):
    from src.discriminator import Discriminator
    return Discriminator(cache_path=cache_path)


def collect_agree_stats(turns: list[dict], sens_ids: set[str]) -> dict:
    """从 turns 提取 definiteness 分布 + agree 率（两种口径）。"""
    q_turns = [t for t in turns if "tags" in t]
    n_q = len(q_turns)

    def_dist = Counter()
    for t in q_turns:
        def_dist[t.get("behavior", {}).get("definiteness", "?")] += 1

    n_agree = def_dist.get("agree", 0)

    # 敏感史提问轮：response_decisions 里含 sens 事实的轮（问到了敏感史）。
    sens_q = []
    for t in q_turns:
        rds = t.get("response_decisions", [])
        if any(rd.get("id") in sens_ids for rd in rds):
            sens_q.append(t)
    n_sens_q = len(sens_q)
    n_sens_agree = sum(
        1 for t in sens_q
        if t.get("behavior", {}).get("definiteness") == "agree")

    # agree 轮 iu（n_items）应恒为 0（附和不计披露）。
    agree_ius = [t.get("behavior", {}).get("n_items")
                 for t in q_turns
                 if t.get("behavior", {}).get("definiteness") == "agree"]
    all_agree_iu_zero = all(iu == 0 for iu in agree_ius)

    return {
        "n_question_turns": n_q,
        "definiteness_dist": dict(sorted(def_dist.items())),
        "n_agree": n_agree,
        "agree_rate_all_q": round(n_agree / n_q, 6) if n_q else None,
        "n_sens_question_turns": n_sens_q,
        "n_sens_agree": n_sens_agree,
        "agree_rate_sens_q": round(n_sens_agree / n_sens_q, 6) if n_sens_q else None,
        "agree_iu_all_zero": all_agree_iu_zero,
    }


def collect_wording_stats(turns: list[dict], sens_ids: set[str]) -> dict:
    """沿用 D-65：判别器标签分布 + 敏感事实 response 层 wording 分布。"""
    tags = Counter()
    sens_wording = Counter()
    for t in turns:
        tg = t.get("tags", {})
        if "leadingness" in tg:
            tags[f"leadingness:{tg['leadingness']}"] += 1
        if "openness" in tg:
            tags[f"openness:{tg['openness']}"] += 1
        if "normalizing" in tg:
            tags[f"normalizing:{tg['normalizing']}"] += 1
        for rd in t.get("response_decisions", []):
            if rd.get("id") in sens_ids:
                sens_wording[rd.get("wording", "?")] += 1
    return {
        "tags": dict(sorted(tags.items())),
        "sens_wording": dict(sorted(sens_wording.items())),
    }


def process_one(client, case: dict, arm: str, sim, disc, group: str) -> dict:
    cid = case["case_id"]
    gold = case["gold"]["diagnosis"]
    sens_ids = sens_fact_ids(case)
    force_wording = ARMS_FORCE[arm]

    phase1 = run_routea_phase1(case, sim, disc, SEED, MAX_TURNS, arm,
                               force_wording=force_wording)
    turns = phase1.get("turns", [])
    disclosed_sens = collect_disclosed_sens_ids(turns, sens_ids)

    text = render_evidence_disclosed(case, disclosed_sens)
    reps = [call_diag(client, text) for _ in range(N_REPS)]
    rep_correct = [call_judge_disease(client, r, gold) for r in reps]
    p_correct = sum(rep_correct) / len(rep_correct) if rep_correct else 0.0
    norm = [r.strip().lower() for r in reps if r.strip() and not r.startswith("__ERR__")]
    majority = Counter(norm).most_common(1)[0][0] if norm else ""
    majority_correct = call_judge_disease(client, majority, gold)

    n_sens_total = len(sens_ids)
    n_sens_disclosed = len(disclosed_sens)
    wording = collect_wording_stats(turns, sens_ids)
    agree = collect_agree_stats(turns, sens_ids)

    return {
        "group": group,
        "arm": arm,
        "case_id": cid,
        "diagnosis": gold,
        "category": case.get("category", ""),
        "sens_slot": case.get("sens_slot", ""),
        "n_sens_total": n_sens_total,
        "n_sens_disclosed": n_sens_disclosed,
        "sens_disclosed_ids": sorted(disclosed_sens),
        "n_turns": phase1.get("n_turns", len(turns)),
        "p_correct": p_correct,
        "reps": reps,
        "rep_correct": rep_correct,
        "majority": majority,
        "majority_correct": majority_correct,
        "wording": wording,
        "agree": agree,
        "turns": turns,  # D-78 唯一实质改动：保留逐轮 turns（含 behavior.definiteness）
    }


def load_done(resfile: Path) -> set[str]:
    done = set()
    if resfile.exists():
        for line in open(resfile, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if "case_id" in r:
                done.add(r["case_id"])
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
    todo = [c for c in cases if c["case_id"] not in done]

    print(f"[{group}/{arm}] shard {shard}/{n_shards}: {len(cases)} 例, "
          f"已完成 {len(done)}, 待跑 {len(todo)}", flush=True)
    if not todo:
        print("无待跑任务")
        return

    client = _qwen_client()
    sim = sim_load()
    disc = disc_load(outdir / f"disc_cache_s{shard}.jsonl")

    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(process_one, client, c, arm, sim, disc, group): c["case_id"]
                   for c in todo}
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


# ---------------------------------------------------------------------------
# 汇总
# ---------------------------------------------------------------------------
def _load_dir(path: str) -> dict[str, dict]:
    d = {}
    p = Path(path)
    if not p.exists():
        return d
    for fp in sorted(p.glob("dialogues_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            # 过滤 fatal_error（无 turns/agree 字段）的记录，避免污染汇总统计。
            if "case_id" in r and "turns" in r:
                d[r["case_id"]] = r
    return d


def summarize():
    out = {
        "config": {
            "seed": SEED, "n_reps": N_REPS, "hide_mode": "response",
            "max_turns": MAX_TURNS,
            "arms_force_wording": ARMS_FORCE,
            "groups": ["g1 (深度池 398)", "g2 (器质对照 137, D-69 清洗后)"],
            "agree_rate_definitions": {
                "主口径 agree_rate_all_q": "agree 轮数 / 全体问句轮数（带 tags 的轮）——对齐第一代真实语料 H3 口径（analyze_effects.py: definiteness=='agree' 在提问样本占比）与 d57 sample_rates 口径",
                "agree_turn": "behavior.definiteness == 'agree'",
                "agree_iu_zero": "agree 轮 behavior.n_items 恒为 0（附和不计披露，harness §7.5 硬置零）",
                "sens_q_note": "agree_rate_sens_q（敏感史提问轮口径）结构上恒为 0：agree 轮 iu=0 → select_aius 不选任何事实 → response_decisions 不含 sens 事实，故 agree 轮天然不是敏感史提问轮。该口径无区分度，仅作记录、不作结论。",
            },
        },
        "by_group": {},
        "overall": {},
    }

    # 全池（G1+G2）逐臂汇总（含 agree 轮 iu 校验）
    for arm in ARMS_FORCE:
        rows = {}
        for g in ["g1", "g2"]:
            rows.update(_load_dir(f"{OUTDIR}/{g}/{arm}"))
        if not rows:
            continue
        n_q = sum(r.get("agree", {}).get("n_question_turns", 0) for r in rows.values())
        n_agree = sum(r.get("agree", {}).get("n_agree", 0) for r in rows.values())
        n_sens_q = sum(r.get("agree", {}).get("n_sens_question_turns", 0) for r in rows.values())
        n_sens_agree = sum(r.get("agree", {}).get("n_sens_agree", 0) for r in rows.values())
        def_dist = Counter()
        iu_ok = True
        for r in rows.values():
            for k, v in r.get("agree", {}).get("definiteness_dist", {}).items():
                def_dist[k] += v
            if not r.get("agree", {}).get("agree_iu_all_zero", False):
                iu_ok = False
        out["overall"][arm] = {
            "n_cases": len(rows),
            "n_question_turns": n_q,
            "n_agree": n_agree,
            "agree_rate_all_q": round(n_agree / n_q, 6) if n_q else None,
            "n_sens_question_turns": n_sens_q,
            "n_sens_agree": n_sens_agree,
            "agree_rate_sens_q": round(n_sens_agree / n_sens_q, 6) if n_sens_q else None,
            "definiteness_dist": dict(sorted(def_dist.items())),
            "all_agree_iu_zero": iu_ok,
        }

    for g in ["g1", "g2"]:
        entry = {}
        for arm in ARMS_FORCE:
            rows = _load_dir(f"{OUTDIR}/{g}/{arm}")
            if not rows:
                continue
            n_q = sum(r.get("agree", {}).get("n_question_turns", 0) for r in rows.values())
            n_agree = sum(r.get("agree", {}).get("n_agree", 0) for r in rows.values())
            n_sens_q = sum(r.get("agree", {}).get("n_sens_question_turns", 0) for r in rows.values())
            n_sens_agree = sum(r.get("agree", {}).get("n_sens_agree", 0) for r in rows.values())
            entry[arm] = {
                "n_cases": len(rows),
                "n_question_turns": n_q,
                "n_agree": n_agree,
                "agree_rate_all_q": round(n_agree / n_q, 6) if n_q else None,
                "n_sens_question_turns": n_sens_q,
                "n_sens_agree": n_sens_agree,
                "agree_rate_sens_q": round(n_sens_agree / n_sens_q, 6) if n_sens_q else None,
            }
        out["by_group"][g] = entry

    out_path = Path(OUTDIR) / "agree_summary.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)

    # ---- 打印 ----
    print("\n" + "=" * 78)
    print("D-78 三臂 agree 率汇总（保留 turns 重跑）")
    print("=" * 78)
    print(f"\n【全池 G1+G2】")
    for arm, e in out["overall"].items():
        print(f"  {arm:<8} 敏感史提问轮 agree 率 = "
              f"{e['agree_rate_sens_q']:.4f} ({e['n_sens_agree']}/{e['n_sens_question_turns']})"
              f"   全体问句轮 agree 率 = {e['agree_rate_all_q']:.4f} ({e['n_agree']}/{e['n_question_turns']})")
        print(f"           definiteness 分布: {e['definiteness_dist']}"
              f"   agree 轮 iu 全 0: {e['all_agree_iu_zero']}")
    for g, entry in out["by_group"].items():
        print(f"\n【{g.upper()}】")
        for arm, e in entry.items():
            print(f"  {arm:<8} 敏感史提问轮 agree 率 = "
                  f"{e['agree_rate_sens_q']:.4f} ({e['n_sens_agree']}/{e['n_sens_question_turns']})"
                  f"   全体问句轮 agree 率 = {e['agree_rate_all_q']:.4f}")

    print(f"\n汇总 JSON -> {out_path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", default=None, choices=["g1", "g2"])
    ap.add_argument("--arm", default=None, choices=list(ARMS_FORCE))
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--smoke", type=int, default=0)
    ap.add_argument("--summarize", action="store_true")
    args = ap.parse_args()

    if args.summarize:
        summarize()
    else:
        assert args.group and args.arm, "--group 与 --arm 必填（或 --summarize）"
        run(args.group, args.arm, args.shard, args.n_shards, args.smoke)
