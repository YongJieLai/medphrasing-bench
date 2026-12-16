#!/bin/bash
# D-78 任务一：三臂（open/closed/leading）保留 turns 重跑，全量分片
# G1 8 片 + G2 4 片，3 臂 = 36 任务，并发 8
set -u
cd /workspace/medphrasing-bench

mkdir -p /tmp/d78_logs
JOBS=$(mktemp)

ARMS="open closed leading"

for a in $ARMS; do
  # G1 398 例：8 片
  for s in $(seq 0 7); do
    echo "g1 $a $s 8" >> "$JOBS"
  done
  # G2 137 例：4 片
  for s in $(seq 0 3); do
    echo "g2 $a $s 4" >> "$JOBS"
  done
done

echo "任务总数: $(wc -l < "$JOBS")，并发 8"
cat "$JOBS" | xargs -P 8 -n 4 bash -c '
  g="$0"; a="$1"; s="$2"; ns="$3"
  python3 scripts/d78_agree_outlet.py --group "$g" --arm "$a" --shard "$s" --n-shards "$ns" \
    > "/tmp/d78_logs/${g}_${a}_s${s}.log" 2>&1
  echo "[done] $g/$a shard $s exit=$?"
'

echo "=== 全部完成 ==="
rm -f "$JOBS"
