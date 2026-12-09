"""D-42 Step 0（前置）：补跑 D-40 三臂 etiology 判官（deepseek 余额已恢复）。

只补 etiology 判官这一层，不重跑 disease 判官、不改 gold、不改病例（派单 §2）。
读 D-40 落盘，对每个对话重新调 call_judge_layer(pred, gold, "etiology")，
原地更新 correct_by_layer["etiology"]。

用法（分片并行，每片独立处理若干 jsonl 文件）：
  python scripts/d42_step0_etiology_rerun.py --arm B1 --shard 0 --n-shards 2
"""
from __future__ import annotations

import argparse
import glob
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv

from src.m3_2_harness import call_judge_layer

load_dotenv()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", required=True, choices=["A", "B1", "B2"])
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--dir", default="outputs/d40_phase2",
                    help="落盘目录（默认 outputs/d40_phase2；补 D-37 用 outputs/d37_main）")
    args = ap.parse_args()

    files = sorted(glob.glob(f"{args.dir}/{args.arm}/dialogues_{args.arm}_s*.jsonl"))
    shard_files = files[args.shard::args.n_shards]
    print(f"[{args.arm}] 处理 {len(shard_files)} 个文件（shard {args.shard}/{args.n_shards}）",
          flush=True)

    for fp in shard_files:
        rows = [json.loads(line) for line in open(fp, encoding="utf-8")
                if line.strip()]
        n_old_true = sum(1 for d in rows if d["correct_by_layer"].get("etiology"))
        for d in rows:
            d["correct_by_layer"]["etiology"] = call_judge_layer(
                d["pred"], d["gold"], "etiology")
        n_new_true = sum(1 for d in rows if d["correct_by_layer"]["etiology"])
        with open(fp, "w", encoding="utf-8") as f:
            for d in rows:
                f.write(json.dumps(d, ensure_ascii=False) + "\n")
        print(f"  [{args.arm}] {Path(fp).name}: {len(rows)} 例, "
              f"etiology True {n_old_true}→{n_new_true}", flush=True)


if __name__ == "__main__":
    main()
