"""D-40（执行侧，P1）：阶段二重跑——A/B1/B2 三臂诊断，基于 D-38 改后阶段一落盘。

只读 D-38 阶段一落盘（outputs/d38_phase1/phase1/），对每个 case 分别以 arm=B1/B2/A
调 run_routea_phase2（复用 D-36/D-37 逻辑，已含 diagnose_early 过滤），补跑阶段二诊断。

三臂口径（派单 §1，写死）：
  - B1 全开：遍历 test_catalog 全部检查项，拿全 L3 铁证再诊断（诊断上限）
  - B2 禁开：不开检查，只凭阶段一口供直接诊断（诊断下限）
  - A 自由：LLM 自主决定开哪些检查（test_phase_max=5），再诊断（真实门诊）

判据（派单 §4）：铁证只经开单返回（B1 全有 / B2 全无，硬泄漏 0）；口径不变
（disease=qwen / etiology=deepseek）；可重算（打包）；诚实对照（改前 vs 改后）。

用法：
  python scripts/d40_phase2_run.py --arm B1 --shard 0 --n-shards 6
  python scripts/d40_phase2_run.py --arm B2 --shard 0 --n-shards 6
  python scripts/d40_phase2_run.py --arm A  --shard 0 --n-shards 6
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv

from src.m3_2_harness import MAX_TURNS

from scripts.d36_routea_run import run_routea_phase2

load_dotenv()

SEED = 42
ARMS = ["A", "B1", "B2"]

CASES_PATH = "data/p2self_main_routea_20261209.json"
PHASE1_DIR = Path("outputs/d38_phase1/phase1")


def load_phase1() -> dict[str, dict]:
    rows: dict[str, dict] = {}
    for fp in sorted(PHASE1_DIR.glob("dialogues_phase1_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if line:
                r = json.loads(line)
                rows[r["case_id"]] = r
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", default=CASES_PATH)
    ap.add_argument("--out", default="outputs/d40_phase2")
    ap.add_argument("--arm", required=True, choices=ARMS)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--max-turns", type=int, default=MAX_TURNS)
    ap.add_argument("--test-phase-max", type=int, default=5)
    args = ap.parse_args()

    cases = json.load(open(args.cases, encoding="utf-8"))
    phase1_map = load_phase1()

    # 只对 D-38 已落盘阶段一的例跑（188 例，B-CHL-0087 已剔除）
    picked = [c for c in cases if c["case_id"] in phase1_map]
    shard = picked[args.shard::args.n_shards]

    arm_dir = Path(args.out) / args.arm
    arm_dir.mkdir(parents=True, exist_ok=True)
    out_path = arm_dir / f"dialogues_{args.arm}_s{args.shard}.jsonl"

    completed = set()
    if out_path.exists():
        for line in open(out_path, encoding="utf-8"):
            line = line.strip()
            if line:
                completed.add(json.loads(line)["case_id"])

    print(f"[{args.arm}] shard {args.shard}/{args.n_shards}：{len(shard)} 例 "
          f"（已跳过 {len(completed)} 例）", flush=True)
    t0 = time.time()
    n_done = 0
    with open(out_path, "a", encoding="utf-8") as f:
        for c in shard:
            if c["case_id"] in completed:
                continue
            p1 = phase1_map.get(c["case_id"])
            if p1 is None:
                print(f"  [skip] {c['case_id']}: 缺 D-38 阶段一结果", flush=True)
                continue
            try:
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
                print(f"  [{args.arm}] {n_done}/{len(shard)} {el:.0f}s "
                      f"({el/n_done:.1f}s/对话)", flush=True)
    print(f"[{args.arm}] shard {args.shard} 完成 {n_done} 例", flush=True)


if __name__ == "__main__":
    main()
