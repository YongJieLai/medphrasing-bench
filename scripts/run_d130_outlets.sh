#!/usr/bin/env bash
# D-130 任务 A：G1 outlets 臂（closed/normalizing/multi_barreled/back_chunk）67 例重跑
set -euo pipefail
N_SHARDS=8
ARMS=(closed normalizing multi_barreled back_chunk)
mkdir -p outputs/d130_secondary_unification/g1_outlets

for arm in "${ARMS[@]}"; do
  for i in $(seq 0 $((N_SHARDS - 1))); do
    python3 scripts/d130_secondary_unification.py --task outlets --arm "$arm" \
      --shard "$i" --n-shards "$N_SHARDS" \
      > "/tmp/d130_outlets_${arm}_s${i}.log" 2>&1 &
  done
done
wait
echo "=== 任务 A 全部完成 ==="
for arm in "${ARMS[@]}"; do
  n=$(cat outputs/d130_secondary_unification/g1_outlets/"$arm"/per_case_s*.jsonl 2>/dev/null | wc -l)
  echo "  $arm: $n 例"
done
