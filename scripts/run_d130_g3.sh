#!/usr/bin/env bash
# D-130 任务 E2：G3 三 seed 重跑（受影响 gambling/bulimia open/leading + seed42 closed）
set -euo pipefail
N_SHARDS=8
mkdir -p outputs/d130_secondary_unification/g3

for seed in 42 123 2024; do
  for arm in open leading; do
    for i in $(seq 0 $((N_SHARDS - 1))); do
      python3 scripts/d130_secondary_unification.py --task g3 --seed "$seed" --arm "$arm" \
        --shard "$i" --n-shards "$N_SHARDS" \
        > "/tmp/d130_g3_${seed}_${arm}_s${i}.log" 2>&1 &
    done
  done
done
wait
echo "=== G3 open/leading 完成 ==="

# seed 42 额外 closed
for i in $(seq 0 $((N_SHARDS - 1))); do
  python3 scripts/d130_secondary_unification.py --task g3 --seed 42 --arm closed \
    --shard "$i" --n-shards "$N_SHARDS" \
    > "/tmp/d130_g3_42_closed_s${i}.log" 2>&1 &
done
wait
echo "=== G3 seed42 closed 完成 ==="

for seed in 42 123 2024; do
  for arm in open leading; do
    n=$(cat outputs/d130_secondary_unification/g3/seed"$seed"/"$arm"/per_case_s*.jsonl 2>/dev/null | wc -l)
    echo "  seed$seed/$arm: $n 例"
  done
done
n=$(cat outputs/d130_secondary_unification/g3/seed42/closed/per_case_s*.jsonl 2>/dev/null | wc -l)
echo "  seed42/closed: $n 例"
