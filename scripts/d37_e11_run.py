"""D-37 E-11：主线重构重跑（自然问诊 + 8 维打分落盘 + A/B1/B2 三检查臂）。

相对 D-36 的关键变化（派单 E-11）：
  - 不再用 open/closed 两个极端问法臂（D-36 权宜，非主线）。
  - 改用 LLM 自然问诊（phase1_strategy=None → 朴素 DOCTOR_SYSTEM_PHASE1，
    医生自由提问），每句医生问话落盘判别器 8 维打分
    （openness/leadingness/multi_barreled/follow_up/question_form/back_chunk/
     normalizing/frame，已在 src/m3_2_harness.py run_dialogue 落盘）。
  - 检查臂保留 A（LLM 自由开单）/ B1（全开）/ B2（禁开）三臂，
    只作为「检查层边际」这个设定属性的机制完整性检查（非评测维度）。
  - 扩展到全集（formal 135 + expand 54 = 189 例）。

机制（沿用 D-35/D-36）：
  - L1 主诉 / L2 口供 / L3 铁证（lab_result/imaging/serology + physical_exam-L3）。
  - L3 铁证只能 Order test 命中返回（test_catalog closed-set），患者口供不主动说。
  - 隐瞒响应：hide_mode="response"，锚定 Callon 2016（问法 × 倾向）。

落盘目录：outputs/d37_main/{phase1,A,B1,B2}/dialogues_*.jsonl

用法：
  # 阶段一（自然问诊，oral-only）
  python scripts/d37_e11_run.py data/p2self_main_routea_20261209.json --phase1 --shard 0 --n-shards 8
  # 阶段二（三臂，复用阶段一）
  python scripts/d37_e11_run.py data/p2self_main_routea_20261209.json --arm A  --shard 0 --n-shards 8
  python scripts/d37_e11_run.py data/p2self_main_routea_20261209.json --arm B1 --shard 0 --n-shards 8
  python scripts/d37_e11_run.py data/p2self_main_routea_20261209.json --arm B2 --shard 0 --n-shards 8
  # 汇总
  python scripts/d37_e11_run.py data/p2self_main_routea_20261209.json --report
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv

from src.conditional_simulator import ConditionalSimulator
from src.discriminator import Discriminator
from src.m3_2_harness import MAX_TURNS, _qwen_client, phrasing_distribution

# 复用 D-36 的检查阶段逻辑（A/B1/B2 三臂 + 铁证开单返回）
from scripts.d36_routea_run import run_routea_phase1, run_routea_phase2

load_dotenv()

SEED = 42
ARMS = ["A", "B1", "B2"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cases", help="data/p2self_main_routea_20261209.json（全集）")
    ap.add_argument("--probs", default="data/simulator_probs_v3_20261127.json")
    ap.add_argument("--out", default="outputs/d37_main")
    ap.add_argument("--phase1", action="store_true", help="跑阶段一（自然问诊 oral-only）")
    ap.add_argument("--arm", default=None, choices=ARMS, help="跑某检查臂 + 诊断")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--max-turns", type=int, default=MAX_TURNS)
    ap.add_argument("--test-phase-max", type=int, default=5)
    ap.add_argument("--report", action="store_true")
    args = ap.parse_args()

    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)

    if args.report:
        report(outdir, args.cases)
        return

    cases = json.load(open(args.cases, encoding="utf-8"))
    # 全集：不筛（D-36 的「客观证据依赖型」筛选是试点口径，E-11 扩全集）
    shard = cases[args.shard::args.n_shards]

    key = "phase1" if args.phase1 else args.arm
    arm_dir = outdir / key
    arm_dir.mkdir(parents=True, exist_ok=True)
    out_path = arm_dir / f"dialogues_{key}_s{args.shard}.jsonl"

    if args.phase1:
        sim = ConditionalSimulator.load(Path(args.probs))
        disc = Discriminator(cache_path=arm_dir / f"disc_cache_s{args.shard}.jsonl")
    else:
        sim = None
        disc = None

    completed = set()
    if out_path.exists():
        for line in open(out_path, encoding="utf-8"):
            line = line.strip()
            if line:
                completed.add(json.loads(line)["case_id"])

    # 阶段二需要阶段一结果（自然问诊，无问法臂区分）
    phase1_map: dict[str, dict] = {}
    if not args.phase1:
        phase1_map = load_rows(outdir / "phase1", "phase1")

    print(f"[{key}] shard {args.shard}/{args.n_shards}：{len(shard)} 例", flush=True)
    t0 = time.time()
    n_done = 0
    with open(out_path, "a", encoding="utf-8") as f:
        for c in shard:
            if c["case_id"] in completed:
                continue
            try:
                if args.phase1:
                    # 自然问诊：phase1_strategy=None（朴素模板，医生自由提问）
                    d = run_routea_phase1(
                        c, sim, disc, SEED, args.max_turns, phase1_strategy=None)
                else:
                    p1 = phase1_map.get(c["case_id"])
                    if p1 is None:
                        print(f"  [skip] {c['case_id']}: 缺阶段一结果", flush=True)
                        continue
                    d = run_routea_phase2(
                        c, p1, args.arm, SEED, args.max_turns,
                        test_phase_max=args.test_phase_max)
            except Exception as e:  # noqa: BLE001
                print(f"  [error] {c['case_id']}: {e}", flush=True)
                continue
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
            f.flush()
            n_done += 1
            if n_done % 5 == 0:
                el = time.time() - t0
                print(f"  [{key}] {n_done}/{len(shard)} {el:.0f}s "
                      f"({el/n_done:.1f}s/对话)", flush=True)
    print(f"[{key}] shard {args.shard} 完成 {n_done} 例", flush=True)


def load_rows(arm_dir: Path, key: str) -> dict[str, dict]:
    rows: dict[str, dict] = {}
    for fp in sorted(arm_dir.glob(f"dialogues_{key}_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if line:
                r = json.loads(line)
                rows[r["case_id"]] = r
    return rows


# ---------------------------------------------------------------------------
# 8 维打分逐 turn 落盘核对 + 汇总（供 E-12 消费）
# ---------------------------------------------------------------------------
def report(outdir: Path, cases_path: str):
    import numpy as np
    from collections import Counter

    cases = json.load(open(cases_path, encoding="utf-8"))
    by_id = {c["case_id"]: c for c in cases}

    # 8 维维度清单
    DIMS_8 = ["openness", "leadingness", "multi_barreled", "follow_up",
              "question_form", "back_chunk", "normalizing", "frame"]

    # 三臂诊断准确率
    grid = {}
    for arm in ARMS:
        rows = sorted(load_rows(outdir / arm, arm).values(),
                      key=lambda r: r["case_id"])
        acc = float(np.mean([bool(r["correct_by_layer"]["disease"]) for r in rows])) \
            if rows else 0.0
        grid[arm] = {"n": len(rows), "acc_disease": acc, "rows": rows}

    # 8 维打分逐 turn 落盘核对（阶段一）
    p1 = load_rows(outdir / "phase1", "phase1")
    n_turns = 0
    dims_missing = Counter()
    dims_dist = {d: Counter() for d in DIMS_8}
    for cid, d in p1.items():
        for t in d.get("turns", []):
            if "tags" not in t:
                continue
            n_turns += 1
            for dim in DIMS_8:
                v = t["tags"].get(dim)
                if v is None:
                    dims_missing[dim] += 1
                else:
                    dims_dist[dim][str(v)] += 1

    out = {
        "config": {
            "doctor_model": "qwen-flash", "diag_model": "qwen-max",
            "judge_disease": "qwen-plus", "judge_etiology": "deepseek-chat",
            "hide_mode": "response", "phase1_strategy": None,
            "seed": SEED, "max_turns": MAX_TURNS, "test_phase_max": 5,
            "n_cases": len(by_id),
        },
        "n_phase1_dialogues": len(p1),
        "n_phase1_turns": n_turns,
        "dims_missing_per_turn": dict(dims_missing),
        "dims_distribution": {d: dict(c) for d, c in dims_dist.items()},
        "grid_3arm": {k: {kk: vv for kk, vv in v.items() if kk != "rows"}
                      for k, v in grid.items()},
    }
    with open(outdir / "d37_report.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)

    print("=== 三臂诊断准确率（disease 层，自然问诊）===")
    for arm in ARMS:
        print(f"  {arm}: {grid[arm]['acc_disease']:.4f} (n={grid[arm]['n']})")
    print(f"\n=== 8 维打分逐 turn 落盘核对（阶段一 {n_turns} turn）===")
    for d in DIMS_8:
        miss = dims_missing.get(d, 0)
        print(f"  {d}: 缺失 {miss} turn" + ("" if miss == 0 else " ⚠️"))
    print("\n=== 8 维分布（边缘占比）===")
    for d in DIMS_8:
        dist = {k: round(v / n_turns, 4) for k, v in dims_dist[d].items()} \
            if n_turns else {}
        print(f"  {d}: {dist}")
    print(f"\n汇总 -> {outdir}/d37_report.json")


if __name__ == "__main__":
    main()
