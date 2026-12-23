#!/bin/bash
# D-119：patient backbone → glm-4-plus（判官 qwen-max）
# G1(398) 8 片 + G2(137) 4 片，open/leading 两臂 = 24 任务，并发 8
set -u
cd /workspace/medphrasing-bench

mkdir -p /tmp/d119_logs
JOBS=$(mktemp)

for a in open leading; do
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
  python3 scripts/d119_patient_glm.py --group "$g" --arm "$a" --shard "$s" --n-shards "$ns" \
    > "/tmp/d119_logs/${g}_${a}_s${s}.log" 2>&1
  echo "[done] $g/$a shard $s exit=$?"
'

echo "=== 全部完成 ==="
rm -f "$JOBS"
