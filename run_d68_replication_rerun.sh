#!/bin/bash
# D-68 复现实验重算：四组全量分片（非盲判官 / 多种子 / 多判官 / backbone）
# A 非盲   ：G1 398 × 2 臂 = 16 任务（8 片）
# B 多种子 ：G3 1000 × 2 seeds × 2 臂 = 32 任务（8 片）
# C 多判官 ：G1 398 × 2 臂 × 2 judges = 32 任务（8 片，复用 evidence_text 快）
# D backbone：G1 398 × 2 臂 = 16 任务（8 片）
# 共 96 任务，并发 8
set -u
cd /workspace/medphrasing-bench

mkdir -p /tmp/d68_logs
JOBS=$(mktemp)

# 统一 5 字段：task arg1 arg2 arg3 arg4
# A: a <arm> <shard> <nshards> -
for s in $(seq 0 7); do
  echo "a open $s 8 -" >> "$JOBS"
  echo "a leading $s 8 -" >> "$JOBS"
done
# B: b <seed> <arm> <shard> <nshards>
for seed in 123 2024; do
  for s in $(seq 0 7); do
    echo "b $seed open $s 8" >> "$JOBS"
    echo "b $seed leading $s 8" >> "$JOBS"
  done
done
# C: c <judge> <arm> <shard> <nshards>
for judge in qwen-plus deepseek-chat; do
  for s in $(seq 0 7); do
    echo "c $judge open $s 8" >> "$JOBS"
    echo "c $judge leading $s 8" >> "$JOBS"
  done
done
# D: d <arm> <shard> <nshards> -
for s in $(seq 0 7); do
  echo "d open $s 8 -" >> "$JOBS"
  echo "d leading $s 8 -" >> "$JOBS"
done

echo "任务总数: $(wc -l < "$JOBS")，并发 8"
cat "$JOBS" | xargs -P 8 -n 5 bash -c '
  t="$0"; a1="$1"; a2="$2"; a3="$3"; a4="$4"
  case "$t" in
    a) python3 scripts/d68_replication_rerun.py --task a --arm "$a1" --shard "$a2" --n-shards "$a3" \
         > "/tmp/d68_logs/a_${a1}_s${a2}.log" 2>&1
       echo "[done] a/$a1 shard $a2 exit=$?" ;;
    b) python3 scripts/d68_replication_rerun.py --task b --seed "$a1" --arm "$a2" --shard "$a3" --n-shards "$a4" \
         > "/tmp/d68_logs/b_${a1}_${a2}_s${a3}.log" 2>&1
       echo "[done] b/seed$a1/$a2 shard $a3 exit=$?" ;;
    c) python3 scripts/d68_replication_rerun.py --task c --judge "$a1" --arm "$a2" --shard "$a3" --n-shards "$a4" \
         > "/tmp/d68_logs/c_${a1}_${a2}_s${a3}.log" 2>&1
       echo "[done] c/$a1/$a2 shard $a3 exit=$?" ;;
    d) python3 scripts/d68_replication_rerun.py --task d --arm "$a1" --shard "$a2" --n-shards "$a3" \
         > "/tmp/d68_logs/d_${a1}_s${a2}.log" 2>&1
       echo "[done] d/$a1 shard $a2 exit=$?" ;;
  esac
'

echo "=== 全部完成 ==="
rm -f "$JOBS"
