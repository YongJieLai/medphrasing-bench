#!/usr/bin/env bash
# D-128 任务 C（部分）：gambling/bulimia 63 例 × 3 判官 × 2 顺序删除实验
set -e
cd "$(dirname "$0")/.."

mkdir -p /tmp/d128_logs

echo "=== 3 判官 × 2 顺序 × 8 分片 ==="
JOBS=$(mktemp)
for judge in qwen-max qwen-plus deepseek-chat; do
  for order in most_first least_first; do
    for s in $(seq 0 7); do
      echo "$judge $order $s 8" >> "$JOBS"
    done
  done
done
cat "$JOBS" | xargs -P 8 -n 4 bash -c \
  'python3 scripts/d128_deletion.py --judge "$0" --order "$1" --shard "$2" --n-shards "$3" > "/tmp/d128_logs/del_${0}_${1}_s${2}.log" 2>&1; echo "[done] $0/$1 s$2 exit=$?"'
rm -f "$JOBS"
echo "=== 删除实验完成 ==="

python3 scripts/d128_deletion.py --analyze
echo "=== D-128 任务 C 删除实验全部完成 ==="
