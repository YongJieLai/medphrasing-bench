#!/bin/bash
# D-115：judge → glm-4-plus（判等层 qwen-plus，复用 D-64/D-65 evidence_text）
# G1 398 例，open/leading 两臂，8 片 = 16 任务，并发 8
set -u
cd /workspace/medphrasing-bench

mkdir -p /tmp/d115_logs
JOBS=$(mktemp)

for a in open leading; do
  for s in $(seq 0 7); do
    echo "$a $s 8" >> "$JOBS"
  done
done

echo "任务总数: $(wc -l < "$JOBS")，并发 8"
cat "$JOBS" | xargs -P 8 -n 3 bash -c '
  a="$0"; s="$1"; ns="$2"
  python3 scripts/d115_glm_judge.py --task c --judge glm-4-plus --arm "$a" --shard "$s" --n-shards "$ns" \
    > "/tmp/d115_logs/${a}_s${s}.log" 2>&1
  echo "[done] $a shard $s exit=$?"
'

echo "=== 全部完成 ==="
rm -f "$JOBS"
