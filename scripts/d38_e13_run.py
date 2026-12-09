"""D-38 E-13：阶段一允许提前结束问诊的重跑（自然问诊，仅阶段一）。

改动（已在 src/m3_2_harness.py 完成，D-38 派单）：
  1. DOCTOR_SYSTEM_PHASE1 允许「够了就诊断」结束问诊（不再禁止诊断）。
  2. 阶段一循环解析 "Diagnosis:" 前缀 → early_stop 落盘 + break。
  3. n_turns 记录实际问诊轮数（问句轮数），不再是恒 max_turns。
  4. （必要的第 4 处）ask_doctor_phase1 在 strategy=None 时的 user 消息
     改为允许输出 Diagnosis（冒烟证明只改 system 常量不足以让模型输出诊断）。

本脚本只重跑阶段一（188 例自然问诊，qwen-flash 医生），落盘
outputs/d38_phase1/phase1/dialogues_phase1_s*.jsonl。
阶段二（A/B1/B2）按派单 §6 待阶段一验收通过后再重跑，本单不涉及。

用法：
  python scripts/d38_e13_run.py data/p2self_main_routea_20261209.json --phase1 --shard 0 --n-shards 8
  python scripts/d38_e13_run.py data/p2self_main_routea_20261209.json --report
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

from scripts.d36_routea_run import run_routea_phase1

load_dotenv()

SEED = 42

# D-37 已剔除：B-CHL-0087（衣原体直肠炎，多条性史）稳定触发内容安全渲染 400。
EXCLUDED = {"B-CHL-0087"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cases", help="data/p2self_main_routea_20261209.json（全集）")
    ap.add_argument("--probs", default="data/simulator_probs_v3_20261127.json")
    ap.add_argument("--out", default="outputs/d38_phase1")
    ap.add_argument("--phase1", action="store_true", help="跑阶段一（自然问诊 oral-only）")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--max-turns", type=int, default=MAX_TURNS)
    ap.add_argument("--report", action="store_true")
    args = ap.parse_args()

    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)

    if args.report:
        report(outdir, args.cases)
        return

    cases = json.load(open(args.cases, encoding="utf-8"))
    cases = [c for c in cases if c["case_id"] not in EXCLUDED]
    shard = cases[args.shard::args.n_shards]

    arm_dir = outdir / "phase1"
    arm_dir.mkdir(parents=True, exist_ok=True)
    out_path = arm_dir / f"dialogues_phase1_s{args.shard}.jsonl"

    sim = ConditionalSimulator.load(Path(args.probs))
    disc = Discriminator(cache_path=arm_dir / f"disc_cache_s{args.shard}.jsonl")

    completed = set()
    if out_path.exists():
        for line in open(out_path, encoding="utf-8"):
            line = line.strip()
            if line:
                completed.add(json.loads(line)["case_id"])

    print(f"[phase1] shard {args.shard}/{args.n_shards}：{len(shard)} 例", flush=True)
    t0 = time.time()
    n_done = 0
    with open(out_path, "a", encoding="utf-8") as f:
        for c in shard:
            if c["case_id"] in completed:
                continue
            try:
                # 自然问诊：phase1_strategy=None（朴素模板，D-38 起允许提前诊断）
                d = run_routea_phase1(
                    c, sim, disc, SEED, args.max_turns, phase1_strategy=None)
            except Exception as e:  # noqa: BLE001
                print(f"  [error] {c['case_id']}: {e}", flush=True)
                continue
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
            f.flush()
            n_done += 1
            if n_done % 5 == 0:
                el = time.time() - t0
                print(f"  [phase1] {n_done}/{len(shard)} {el:.0f}s "
                      f"({el/n_done:.1f}s/对话)", flush=True)
    print(f"[phase1] shard {args.shard} 完成 {n_done} 例", flush=True)


def load_rows(arm_dir: Path, key: str) -> dict[str, dict]:
    rows: dict[str, dict] = {}
    for fp in sorted(arm_dir.glob(f"dialogues_{key}_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if line:
                r = json.loads(line)
                rows[r["case_id"]] = r
    return rows


def report(outdir: Path, cases_path: str):
    from collections import Counter

    cases = json.load(open(cases_path, encoding="utf-8"))
    by_id = {c["case_id"]: c for c in cases}
    n_cases_total = len(by_id)

    p1 = load_rows(outdir / "phase1", "phase1")

    # 判据 1：early_stop / n_turns 分布（不再是全 16）
    n_early = 0
    n_early_turns = Counter()
    n_turns_dist = Counter()
    for cid, d in p1.items():
        if d.get("early_stopped"):
            n_early += 1
            for t in d["turns"]:
                if t.get("action") == "diagnose_early":
                    n_early_turns[t.get("turn", -1)] += 1
        n_turns_dist[d.get("n_turns", -1)] += 1

    out = {
        "config": {
            "doctor_model": "qwen-flash", "hide_mode": "response",
            "phase1_strategy": None, "seed": SEED, "max_turns": MAX_TURNS,
            "n_cases_total": n_cases_total, "excluded": sorted(EXCLUDED),
        },
        "n_phase1_dialogues": len(p1),
        "n_early_stopped": n_early,
        "early_stop_rate": n_early / len(p1) if p1 else 0.0,
        "n_turns_distribution": dict(sorted(n_turns_dist.items())),
        "early_stop_turn_distribution": dict(sorted(n_early_turns.items())),
    }
    with open(outdir / "d38_report.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)

    print("=== D-38 E-13 阶段一提前结束分布 ===")
    print(f"对话数: {len(p1)} / 总 {n_cases_total}（剔除 {sorted(EXCLUDED)}）")
    print(f"提前结束: {n_early} 例 ({out['early_stop_rate']:.3f})")
    print(f"n_turns 分布: {dict(sorted(n_turns_dist.items()))}")
    print(f"提前结束 turn 号分布: {dict(sorted(n_early_turns.items()))}")
    print(f"\n汇总 -> {outdir}/d38_report.json")


if __name__ == "__main__":
    main()
