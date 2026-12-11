#!/bin/bash
# D-63R M4 正确机制重做：全量分片跑（4 配置 × 4 片 = 16 任务，并发 8）
set -u
cd /workspace/medphrasing-bench

CONFIGS="closed_baseline closed_anchor_058 closed_mid_040 closed_low_022"
N_SHARDS=4

# 预建输出与日志目录
for cfg in $CONFIGS; do
  mkdir -p "outputs/d63r_m4_sensitivity/${cfg}"
done
mkdir -p /tmp/d63r_logs

# 生成任务列表（config shard）
JOBS=$(mktemp)
for cfg in $CONFIGS; do
  for s in $(seq 0 $((N_SHARDS-1))); do
    echo "$cfg $s" >> "$JOBS"
  done
done

echo "任务总数: $(wc -l < "$JOBS")，并发 8"
cat "$JOBS" | xargs -P 8 -n 2 bash -c '
  cfg="$0"; s="$1"
  python3 scripts/d63r_m4_sensitivity.py --config "$cfg" --shard "$s" --n-shards 4 \
    > "/tmp/d63r_logs/${cfg}_s${s}.log" 2>&1
  echo "[done] $cfg shard $s exit=$?"
'

echo "=== 全部完成 ==="
rm -f "$JOBS"
