#!/bin/bash
# D-64 任务二：M4 敏感性正确版本（p0=0.95 不动，p1 单调降）
# closed_p1_005 复用 D-63R closed_baseline；新跑 closed_p1_003/001/000 三档
# 3 档 × 4 片 = 12 任务，并发 4（与任务一共存，避免 API 过载）
set -u
cd /workspace/medphrasing-bench

mkdir -p /tmp/d64m4_logs
JOBS=$(mktemp)

for cfg in closed_p1_003 closed_p1_001 closed_p1_000; do
  for s in $(seq 0 3); do
    echo "$cfg $s 4" >> "$JOBS"
  done
done

echo "任务总数: $(wc -l < "$JOBS")，并发 4"
cat "$JOBS" | xargs -P 4 -n 3 bash -c '
  cfg="$0"; s="$1"; ns="$2"
  python3 scripts/d64_m4_sensitivity.py --config "$cfg" --shard "$s" --n-shards "$ns" \
    > "/tmp/d64m4_logs/${cfg}_s${s}.log" 2>&1
  echo "[done] $cfg shard $s exit=$?"
'

echo "=== 全部完成 ==="
rm -f "$JOBS"
