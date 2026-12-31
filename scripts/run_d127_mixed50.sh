#!/usr/bin/env bash
# D-127 任务 A：50/50 混合池 open+leading majority 重跑（200 例 × 2 臂）
set -e
cd "$(dirname "$0")/.."

mkdir -p /tmp/d127_logs

echo "=== open + leading 两臂分片并行（各 200 例，8 分片）==="
JOBS=$(mktemp)
for arm in open leading; do
  for s in $(seq 0 7); do
    echo "$arm $s 8" >> "$JOBS"
  done
done
cat "$JOBS" | xargs -P 8 -n 3 bash -c \
  'python3 scripts/d127_mixed50.py --arm "$0" --shard "$1" --n-shards "$2" > "/tmp/d127_logs/${0}_s${1}.log" 2>&1; echo "[done] $0 s$1 exit=$?"'
rm -f "$JOBS"
echo "=== 两臂完成 ==="

python3 scripts/d127_mixed50.py --analyze
echo "=== D-127 任务 A 全部完成 ==="
