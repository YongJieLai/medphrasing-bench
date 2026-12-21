#!/usr/bin/env bash
# D-109 T2：M1 负框架对照（non_shame 方向反转）
# neg_framed（诱导披露）vs pos_framed（诱导隐瞒），160 例 × 2 臂。
set -euo pipefail
cd "$(dirname "$0")/.."

OUTDIR="outputs/d109_t2_negframe/m1"
N_SHARDS=4

rm -rf "$OUTDIR"
mkdir -p "$OUTDIR"

run_shard() {
  local arm=$1 shard=$2
  python3 scripts/d109_t2_negframe.py --arm "$arm" --shard "$shard" \
    --n-shards "$N_SHARDS" --outdir "$OUTDIR" \
    >> "/tmp/d109_t2_${arm}_s${shard}.log" 2>&1
  echo "[done] $arm s$shard"
}
export -f run_shard
export OUTDIR N_SHARDS

for arm in neg_framed pos_framed; do
  for shard in $(seq 0 $((N_SHARDS - 1))); do
    echo "$arm $shard"
  done
done | xargs -P 4 -n 2 bash -c 'run_shard "$0" "$1"'

echo "=== T2 全量完成，分析 ==="
python3 scripts/d109_t2_negframe.py --analyze --outdir "$OUTDIR"
