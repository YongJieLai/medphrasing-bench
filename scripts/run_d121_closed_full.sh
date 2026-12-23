#!/bin/bash
# D-121：closed 臂全池补跑（G1/G2/G3/M1），判官 qwen-max
# G1 8 片 + G2 4 片 + G3 16 片 + M1 4 片 = 32 任务，并发 8
set -u
cd /workspace/medphrasing-bench

mkdir -p /tmp/d121_logs
JOBS=$(mktemp)

# G1 398 例：8 片
for s in $(seq 0 7); do echo "g1 $s 8" >> "$JOBS"; done
# G2 137 例：4 片
for s in $(seq 0 3); do echo "g2 $s 4" >> "$JOBS"; done
# G3 1000 例：16 片
for s in $(seq 0 15); do echo "g3 $s 16" >> "$JOBS"; done
# M1 160 例：4 片
for s in $(seq 0 3); do echo "m1 $s 4" >> "$JOBS"; done

echo "任务总数: $(wc -l < "$JOBS")，并发 8"
cat "$JOBS" | xargs -P 8 -n 3 bash -c '
  p="$0"; s="$1"; ns="$2"
  python3 scripts/d121_closed_full.py --pool "$p" --shard "$s" --n-shards "$ns" \
    > "/tmp/d121_logs/${p}_s${s}.log" 2>&1
  echo "[done] $p shard $s exit=$?"
'

echo "=== 全部完成 ==="
rm -f "$JOBS"
