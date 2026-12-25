#!/usr/bin/env bash
# D-126 实验 B：表示匹配评审（两阶段：gen 对话 + judge 判官）
set -e
cd "$(dirname "$0")/.."

mkdir -p /tmp/d126_logs

echo "=== 阶段1：生成对话（open + leading 两臂，398 例）==="
JOBS=$(mktemp)
for arm in open leading; do
  for s in $(seq 0 7); do
    echo "$arm $s 8" >> "$JOBS"
  done
done
cat "$JOBS" | xargs -P 8 -n 3 bash -c \
  'python3 scripts/d126_representation_matched.py --stage gen --arm "$0" --shard "$1" --n-shards "$2" > "/tmp/d126_logs/gen_${0}_s${1}.log" 2>&1; echo "[done] gen $0 s$1 exit=$?"'
rm -f "$JOBS"
echo "=== 阶段1 完成 ==="

echo "=== 阶段2：判官（跨 4 模型 × 2 变体，高并发）==="
JOBS=$(mktemp)
for s in $(seq 0 15); do
  echo "$s 16" >> "$JOBS"
done
cat "$JOBS" | xargs -P 8 -n 2 bash -c \
  'python3 scripts/d126_representation_matched.py --stage judge --shard "$0" --n-shards "$1" > "/tmp/d126_logs/judge_s${0}.log" 2>&1; echo "[done] judge s$0 exit=$?"'
rm -f "$JOBS"
echo "=== 阶段2 完成 ==="

python3 scripts/d126_representation_matched.py --analyze
echo "=== D-126 实验 B 全部完成 ==="
