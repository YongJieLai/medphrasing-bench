#!/bin/bash
# D-64 任务一：主实验 open vs leading 重跑（修复后 harness），全量分片
# G1 8 片 × 2 臂 + G2 4 片 × 2 臂 + G3 8 片 × 2 臂 = 40 任务，并发 8
set -u
cd /workspace/medphrasing-bench

mkdir -p /tmp/d64_logs
JOBS=$(mktemp)

# G1 398 例：8 片
for s in $(seq 0 7); do
  echo "g1 open $s 8" >> "$JOBS"
  echo "g1 leading $s 8" >> "$JOBS"
done
# G2 150 例：4 片
for s in $(seq 0 3); do
  echo "g2 open $s 4" >> "$JOBS"
  echo "g2 leading $s 4" >> "$JOBS"
done
# G3 1000 例：8 片
for s in $(seq 0 7); do
  echo "g3 open $s 8" >> "$JOBS"
  echo "g3 leading $s 8" >> "$JOBS"
done

echo "任务总数: $(wc -l < "$JOBS")，并发 8"
cat "$JOBS" | xargs -P 8 -n 4 bash -c '
  g="$0"; a="$1"; s="$2"; ns="$3"
  python3 scripts/d64_main_rerun.py --group "$g" --arm "$a" --shard "$s" --n-shards "$ns" \
    > "/tmp/d64_logs/${g}_${a}_s${s}.log" 2>&1
  echo "[done] $g/$a shard $s exit=$?"
'

echo "=== 全部完成 ==="
rm -f "$JOBS"
