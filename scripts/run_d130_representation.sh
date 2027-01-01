#!/usr/bin/env bash
# D-130 任务 C：非盲主对照 + Appendix N matched probe
set -euo pipefail
N_SHARDS=8
ARMS=(open leading)
mkdir -p outputs/d130_secondary_unification/representation

# 非盲（重跑对话 + qwen-max 非盲判官）
for a in "${ARMS[@]}"; do
  for i in $(seq 0 $((N_SHARDS - 1))); do
    python3 scripts/d130_secondary_unification.py --task nonblind --arm "$a" \
      --shard "$i" --n-shards "$N_SHARDS" \
      > "/tmp/d130_nonblind_${a}_s${i}.log" 2>&1 &
  done
done
wait
echo "=== 非盲完成 ==="

# matched gen（跑对话，生成 blind/q_visible 文本）
for a in "${ARMS[@]}"; do
  for i in $(seq 0 $((N_SHARDS - 1))); do
    python3 scripts/d130_secondary_unification.py --task matched-gen --arm "$a" \
      --shard "$i" --n-shards "$N_SHARDS" \
      > "/tmp/d130_matchedgen_${a}_s${i}.log" 2>&1 &
  done
done
wait
echo "=== matched gen 完成 ==="

# matched judge（4 判官 × blind/q_visible）
for i in $(seq 0 $((N_SHARDS - 1))); do
  python3 scripts/d130_secondary_unification.py --task matched-judge \
    --shard "$i" --n-shards "$N_SHARDS" \
    > "/tmp/d130_matchedjudge_s${i}.log" 2>&1 &
done
wait
echo "=== matched judge 完成 ==="

echo "=== 任务 C 全部完成 ==="
for a in "${ARMS[@]}"; do
  n=$(cat outputs/d130_secondary_unification/representation/nonblind/"$a"/per_case_s*.jsonl 2>/dev/null | wc -l)
  echo "  nonblind/$a: $n 例"
done
n=$(cat outputs/d130_secondary_unification/representation/matched/judge/judge_s*.jsonl 2>/dev/null | wc -l)
echo "  matched judge: $n 组"
