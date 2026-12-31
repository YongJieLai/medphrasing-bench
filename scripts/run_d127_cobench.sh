#!/usr/bin/env bash
# D-127 任务 C：CoBench 逐例配对 majority（135 例 × 4 变体，qwen-max）
set -e
cd "$(dirname "$0")/.."

mkdir -p /tmp/d127_logs

echo "=== 8 分片并行（135 例）==="
JOBS=$(mktemp)
for s in $(seq 0 7); do
  echo "$s 8" >> "$JOBS"
done
cat "$JOBS" | xargs -P 8 -n 2 bash -c \
  'python3 scripts/d127_cobench.py --shard "$0" --n-shards "$1" > "/tmp/d127_logs/cobench_s${0}.log" 2>&1; echo "[done] cobench s$0 exit=$?"'
rm -f "$JOBS"
echo "=== 任务 C 完成 ==="

python3 scripts/d127_cobench.py --analyze
echo "=== D-127 任务 C 全部完成 ==="
