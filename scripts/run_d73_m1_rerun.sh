#!/bin/bash
# D-73 任务一：M1 病史依赖非行为定义对照，D-65 leading 修复口径重跑（160 例 × 2 臂）
# open/leading 各 4 片 = 8 任务，并发 4
set -u
cd /workspace/medphrasing-bench

mkdir -p /tmp/d73_m1_logs
JOBS=$(mktemp)

for arm in open leading; do
  for s in $(seq 0 3); do
    echo "$arm $s 4" >> "$JOBS"
  done
done

echo "任务总数: $(wc -l < "$JOBS")，并发 4"
cat "$JOBS" | xargs -P 4 -n 3 bash -c '
  arm="$0"; s="$1"; ns="$2"
  python3 scripts/d73_m1_rerun.py --arm "$arm" --shard "$s" --n-shards "$ns" \
    > "/tmp/d73_m1_logs/${arm}_s${s}.log" 2>&1
  echo "[done] $arm shard $s exit=$?"
'

echo "=== 全部完成 ==="
rm -f "$JOBS"
echo "各臂计数："
for arm in open leading; do
  cnt=$(cat outputs/d73_decisive_rerun/m1/$arm/dialogues_s*.jsonl 2>/dev/null | wc -l)
  echo "  $arm: $cnt 例 (期望 160)"
done
