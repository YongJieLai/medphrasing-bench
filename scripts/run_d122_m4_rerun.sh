#!/bin/bash
# D-122：M4 披露率敏感性重跑（3 个扰动配置，closed_baseline 复用 D-121），判官 qwen-max
# 每配置 398 例 × 8 片 = 24 任务，并发 8
set -u
cd /workspace/medphrasing-bench

mkdir -p /tmp/d122_logs
JOBS=$(mktemp)

for cfg in closed_anchor_058 closed_mid_040 closed_low_022; do
  for s in $(seq 0 7); do
    echo "$cfg $s 8" >> "$JOBS"
  done
done

echo "任务总数: $(wc -l < "$JOBS")，并发 8"
cat "$JOBS" | xargs -P 8 -n 3 bash -c '
  cfg="$0"; s="$1"; ns="$2"
  python3 scripts/d122_m4_rerun.py --config "$cfg" --shard "$s" --n-shards "$ns" \
    > "/tmp/d122_logs/${cfg}_s${s}.log" 2>&1
  echo "[done] $cfg shard $s exit=$?"
'

echo "=== 全部完成 ==="
rm -f "$JOBS"
