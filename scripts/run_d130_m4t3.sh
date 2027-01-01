#!/usr/bin/env bash
# D-130 任务 D：M4 closed 扰动 + T3 open/leading 扰动
set -euo pipefail
N_SHARDS=8
mkdir -p outputs/d130_secondary_unification/disclosure_sensitivity

# M4（3 配置）
for cfg in closed_anchor_058 closed_mid_040 closed_low_022; do
  for i in $(seq 0 $((N_SHARDS - 1))); do
    python3 scripts/d130_secondary_unification.py --task m4 --config "$cfg" \
      --shard "$i" --n-shards "$N_SHARDS" \
      > "/tmp/d130_m4_${cfg}_s${i}.log" 2>&1 &
  done
done
wait
echo "=== M4 完成 ==="

# T3（6 配置）
for cfg in open_down_1 open_down_2 open_down_3 leading_up_1 leading_up_2 leading_up_3; do
  for i in $(seq 0 $((N_SHARDS - 1))); do
    python3 scripts/d130_secondary_unification.py --task t3 --config "$cfg" \
      --shard "$i" --n-shards "$N_SHARDS" \
      > "/tmp/d130_t3_${cfg}_s${i}.log" 2>&1 &
  done
done
wait
echo "=== T3 完成 ==="

echo "=== 任务 D 全部完成 ==="
for cfg in closed_anchor_058 closed_mid_040 closed_low_022 open_down_1 open_down_2 open_down_3 leading_up_1 leading_up_2 leading_up_3; do
  n=$(cat outputs/d130_secondary_unification/disclosure_sensitivity/"$cfg"/per_case_s*.jsonl 2>/dev/null | wc -l)
  echo "  $cfg: $n 例"
done
