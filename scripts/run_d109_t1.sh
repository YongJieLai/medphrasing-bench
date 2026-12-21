#!/usr/bin/env bash
# D-109 T1：P_HIDE 分离实验（M1_P_HIDE=0，剥离动机成分，只留结构性抑制）
# 重跑 open/leading 两臂（160 例 × 2），复用 d73_m1_rerun.py 的 --p-hide 参数。
# 落盘独立目录 outputs/d109_t1_phide0/m1（不覆盖 D-73 旧结果 P_HIDE=0.37）。
set -euo pipefail
cd "$(dirname "$0")/.."

OUTDIR="outputs/d109_t1_phide0/m1"
N_SHARDS=4

# 清理旧落盘
rm -rf "$OUTDIR"
mkdir -p "$OUTDIR"

run_shard() {
  local arm=$1 shard=$2
  python3 scripts/d73_m1_rerun.py --arm "$arm" --shard "$shard" \
    --n-shards "$N_SHARDS" --p-hide 0 --outdir "$OUTDIR" \
    >> "/tmp/d109_t1_${arm}_s${shard}.log" 2>&1
  echo "[done] $arm s$shard"
}
export -f run_shard
export OUTDIR N_SHARDS

# 8 个任务（2 臂 × 4 分片），并发 4
for arm in open leading; do
  for shard in $(seq 0 $((N_SHARDS - 1))); do
    echo "$arm $shard"
  done
done | xargs -P 4 -n 2 bash -c 'run_shard "$0" "$1"'

echo "=== T1 全量完成，分析 ==="
python3 scripts/d73_m1_rerun.py --analyze --outdir "$OUTDIR"
