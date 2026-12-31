#!/usr/bin/env bash
# D-127 任务 B：删除实验 3 判官 × 2 顺序重判（150 例）
set -e
cd "$(dirname "$0")/.."

mkdir -p /tmp/d127_logs

echo "=== 3 判官 × 2 顺序 × 8 分片（48 路）==="
JOBS=$(mktemp)
for judge in qwen-max qwen-plus deepseek-chat; do
  for order in most_first least_first; do
    for s in $(seq 0 7); do
      echo "$judge $order $s 8" >> "$JOBS"
    done
  done
done
cat "$JOBS" | xargs -P 8 -n 4 bash -c \
  'python3 scripts/d127_deletion.py --judge "$0" --order "$1" --shard "$2" --n-shards "$3" > "/tmp/d127_logs/del_${0}_${1}_s${2}.log" 2>&1; echo "[done] $0/$1 s$2 exit=$?"'
rm -f "$JOBS"
echo "=== 任务 B 完成 ==="

python3 scripts/d127_deletion.py --analyze
echo "=== D-127 任务 B 全部完成 ==="
