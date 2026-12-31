#!/usr/bin/env bash
# D-128 任务 B：67 例（gambling 34 + bulimia 33）open/leading 重跑
set -e
cd "$(dirname "$0")/.."

mkdir -p /tmp/d128_logs

echo "=== open + leading 两臂分片并行（各 67 例，8 分片）==="
JOBS=$(mktemp)
for arm in open leading; do
  for s in $(seq 0 7); do
    echo "$arm $s 8" >> "$JOBS"
  done
done
cat "$JOBS" | xargs -P 8 -n 3 bash -c \
  'python3 scripts/d128_rerun.py --arm "$0" --shard "$1" --n-shards "$2" > "/tmp/d128_logs/rerun_${0}_s${1}.log" 2>&1; echo "[done] $0 s$1 exit=$?"'
rm -f "$JOBS"
echo "=== 两臂完成 ==="

python3 scripts/d128_rerun.py --analyze
echo "=== D-128 任务 B 全部完成 ==="
