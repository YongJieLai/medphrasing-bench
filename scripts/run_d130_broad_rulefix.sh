#!/usr/bin/env bash
# D-130 E1：broad 池 bulimia 频率/排除 fact 生成（16 分片并行）
set -euo pipefail
N_SHARDS=16
mkdir -p outputs/d130_secondary_unification

for i in $(seq 0 $((N_SHARDS - 1))); do
  python3 scripts/d130_broad_rulefix.py --stage bulimia-facts \
    --shard "$i" --n-shards "$N_SHARDS" \
    > "/tmp/d130_bulimia_s${i}.log" 2>&1 &
done
wait
echo "全部 16 分片完成"
grep -h "完成" /tmp/d130_bulimia_s*.log || true
