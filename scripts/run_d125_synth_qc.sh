#!/bin/bash
# D-125 阶段1：合成 + 质检
set -u
cd /workspace/medphrasing-bench

mkdir -p /tmp/d125_logs
JOBS=$(mktemp)

# 合成：4 片
for s in $(seq 0 3); do echo "synth $s 4" >> "$JOBS"; done
# 质检：8 片
for s in $(seq 0 7); do echo "qc $s 8" >> "$JOBS"; done

echo "任务总数: $(wc -l < "$JOBS")，并发 8"
cat "$JOBS" | xargs -P 8 -n 3 bash -c '
  mode="$0"; s="$1"; ns="$2"
  if [ "$mode" = "synth" ]; then
    python3 scripts/d125_behavioral_expansion.py --synth --shard "$s" --n-shards "$ns" --variants 30 \
      > "/tmp/d125_logs/synth_s${s}.log" 2>&1
  else
    python3 scripts/d125_behavioral_expansion.py --qc --shard "$s" --n-shards "$ns" \
      > "/tmp/d125_logs/qc_s${s}.log" 2>&1
  fi
  echo "[done] $mode shard $s exit=$?"
'

echo "=== 全部完成 ==="
rm -f "$JOBS"
