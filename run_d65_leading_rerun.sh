#!/bin/bash
# D-65 任务一：leading 臂 force_wording={'shame':'leading'} 重跑，全量分片
# G1 8 片 + G2 4 片 + G3 8 片 = 20 任务，并发 8（open 臂复用 D-64 不重跑）
set -u
cd /workspace/medphrasing-bench

mkdir -p /tmp/d65_logs
JOBS=$(mktemp)

# G1 398 例：8 片
for s in $(seq 0 7); do
  echo "g1 $s 8" >> "$JOBS"
done
# G2 150 例：4 片
for s in $(seq 0 3); do
  echo "g2 $s 4" >> "$JOBS"
done
# G3 1000 例：8 片
for s in $(seq 0 7); do
  echo "g3 $s 8" >> "$JOBS"
done

echo "任务总数: $(wc -l < "$JOBS")，并发 8"
cat "$JOBS" | xargs -P 8 -n 3 bash -c '
  g="$0"; s="$1"; ns="$2"
  python3 scripts/d65_leading_rerun.py --group "$g" --shard "$s" --n-shards "$ns" \
    > "/tmp/d65_logs/${g}_s${s}.log" 2>&1
  echo "[done] $g shard $s exit=$?"
'

echo "=== 全部完成 ==="
rm -f "$JOBS"
