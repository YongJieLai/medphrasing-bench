#!/usr/bin/env bash
# D-130 任务 B：replication 12 单元格（judge/clinician/patient × 4 model × open/leading）
set -euo pipefail
N_SHARDS=8
MODELS=(qwen-plus deepseek-chat glm-4-plus gpt-4o)
ARMS=(open leading)
mkdir -p outputs/d130_secondary_unification/replication

# judge 替换（只重判，快）
for m in "${MODELS[@]}"; do
  for a in "${ARMS[@]}"; do
    for i in $(seq 0 $((N_SHARDS - 1))); do
      python3 scripts/d130_secondary_unification.py --task rep-judge --model "$m" --arm "$a" \
        --shard "$i" --n-shards "$N_SHARDS" \
        > "/tmp/d130_repjudge_${m}_${a}_s${i}.log" 2>&1 &
    done
  done
done
wait
echo "=== judge 替换完成 ==="

# clinician 替换（重跑对话，慢）
for m in "${MODELS[@]}"; do
  for a in "${ARMS[@]}"; do
    for i in $(seq 0 $((N_SHARDS - 1))); do
      python3 scripts/d130_secondary_unification.py --task rep-clinician --model "$m" --arm "$a" \
        --shard "$i" --n-shards "$N_SHARDS" \
        > "/tmp/d130_repclin_${m}_${a}_s${i}.log" 2>&1 &
    done
  done
done
wait
echo "=== clinician 替换完成 ==="

# patient 替换（重跑对话，慢）
for m in "${MODELS[@]}"; do
  for a in "${ARMS[@]}"; do
    for i in $(seq 0 $((N_SHARDS - 1))); do
      python3 scripts/d130_secondary_unification.py --task rep-patient --model "$m" --arm "$a" \
        --shard "$i" --n-shards "$N_SHARDS" \
        > "/tmp/d130_reppat_${m}_${a}_s${i}.log" 2>&1 &
    done
  done
done
wait
echo "=== patient 替换完成 ==="

echo "=== 任务 B 全部完成 ==="
for cell in judge clinician patient; do
  for m in "${MODELS[@]}"; do
    for a in "${ARMS[@]}"; do
      n=$(cat outputs/d130_secondary_unification/replication/"$cell"/"$m"/"$a"/per_case_s*.jsonl 2>/dev/null | wc -l)
      echo "  $cell/$m/$a: $n 例"
    done
  done
done
