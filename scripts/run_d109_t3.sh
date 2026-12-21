#!/usr/bin/env bash
# D-109 T3：披露率锚定扰动（open 下探 3 档 + leading 上探 3 档），398 例主池。
set -euo pipefail
cd "$(dirname "$0")/.."

OUTDIR="outputs/d109_t3_disclosure"
N_SHARDS=8
CONFIGS=(open_down_1 open_down_2 open_down_3 leading_up_1 leading_up_2 leading_up_3)

rm -rf "$OUTDIR"
mkdir -p "$OUTDIR"

run_one() {
  local config=$1 shard=$2
  python3 scripts/d109_t3_disclosure.py --config "$config" --shard "$shard" \
    --n-shards "$N_SHARDS" >> "/tmp/d109_t3_${config}_s${shard}.log" 2>&1
  echo "[done] $config s$shard"
}
export -f run_one
export N_SHARDS

for config in "${CONFIGS[@]}"; do
  for shard in $(seq 0 $((N_SHARDS - 1))); do
    echo "$config $shard"
  done
done | xargs -P 6 -n 2 bash -c 'run_one "$0" "$1"'

echo "=== T3 全量完成，分析 ==="
python3 scripts/d109_t3_disclosure.py --analyze
