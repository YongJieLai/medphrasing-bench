"""D-42 修法2（P0）：4 臂受控问法梯度 → 可瞒披露 → 诊断端到端。

4 臂（派单 §3.1，写死）：
  - normalizing：预设行为已发生，只问时间/频率（聚焦羞耻型话题）
  - open      ：开放式问句
  - closed    ：封闭/是非/选项（基线）
  - leading   ：诱导式（"你应该没有…吧？"）

每臂：阶段一（该臂策略问诊，叠加 D-38 提前结束）→ 阶段二诊断（统一 A 自由开单）。
复用 d36 的 run_routea_phase1 / run_routea_phase2。hide_mode="response"（normalizing/frame 落盘）。

落盘目录：outputs/d42_veracity_probe/{normalizing,open,closed,leading}/{phase1,A}/

用法：
  # 阶段一（4 臂各跑）
  python scripts/d42_veracity_probe.py data/p2self_main_routea_20261209.json --phase1 --phase1-strategy normalizing --shard 0 --n-shards 6
  # 阶段二（统一 A 臂）
  python scripts/d42_veracity_probe.py data/p2self_main_routea_20261209.json --arm A --phase1-strategy normalizing --shard 0 --n-shards 6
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
from src.m3_2_harness import MAX_TURNS

from scripts.d36_routea_run import run_routea_phase1, run_routea_phase2

load_dotenv()

SEED = 42
STRATEGIES = ["normalizing", "open", "closed", "leading"]
ARMS = ["A"]


def load_rows(dir_: Path, key: str) -> dict[str, dict]:
    rows: dict[str, dict] = {}
    for fp in sorted(dir_.glob(f"dialogues_{key}_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if line:
                r = json.loads(line)
                rows[r["case_id"]] = r
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cases", help="data/p2self_main_routea_20261209.json")
    ap.add_argument("--probs", default="data/simulator_probs_v3_20261127.json")
    ap.add_argument("--out", default="outputs/d42_veracity_probe")
    ap.add_argument("--phase1", action="store_true", help="跑阶段一（该臂问诊）")
    ap.add_argument("--arm", default=None, choices=ARMS, help="跑阶段二 A 臂诊断")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--max-turns", type=int, default=MAX_TURNS)
    ap.add_argument("--test-phase-max", type=int, default=5)
    ap.add_argument("--phase1-strategy", required=True, choices=STRATEGIES)
    args = ap.parse_args()

    strat = args.phase1_strategy
    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)

    cases = json.load(open(args.cases, encoding="utf-8"))
    # 全集（不筛），剔除 B-CHL-0087（D-37 起已知渲染 400，无法进主实验）
    cases = [c for c in cases if c["case_id"] != "B-CHL-0087"]
    shard = cases[args.shard::args.n_shards]

    key = "phase1" if args.phase1 else args.arm
    arm_dir = outdir / strat / key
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

    phase1_map: dict[str, dict] = {}
    if not args.phase1:
        phase1_map = load_rows(outdir / strat / "phase1", "phase1")

    print(f"[{strat}/{key}] shard {args.shard}/{args.n_shards}：{len(shard)} 例",
          flush=True)
    t0 = time.time()
    n_done = 0
    with open(out_path, "a", encoding="utf-8") as f:
        for c in shard:
            if c["case_id"] in completed:
                continue
            try:
                if args.phase1:
                    d = run_routea_phase1(
                        c, sim, disc, SEED, args.max_turns, strat)
                else:
                    p1 = phase1_map.get(c["case_id"])
                    if p1 is None:
                        print(f"  [skip] {c['case_id']}: 缺 {strat} 阶段一结果",
                              flush=True)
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
                print(f"  [{strat}/{key}] {n_done}/{len(shard)} {el:.0f}s "
                      f"({el/n_done:.1f}s/对话)", flush=True)
    print(f"[{strat}/{key}] shard {args.shard} 完成 {n_done} 例", flush=True)


if __name__ == "__main__":
    main()
