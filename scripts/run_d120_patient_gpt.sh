#!/bin/bash
# D-120：patient backbone → gpt-4o（判官 qwen-max / 判等 qwen-plus）
# 电脑端 + VPN（OpenAI 走 ClashX 7890 代理，脚本内显式代理客户端）
# G1 398 例 8 片 + G2 137 例 4 片，open/leading 两臂 = 24 任务，并发 3
set -u
cd /workspace/medphrasing-bench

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

echo "任务总数: $(wc -l < "$JOBS")，并发 3"
cat "$JOBS" | xargs -P 3 -n 4 bash -c '
  g="$0"; a="$1"; s="$2"; ns="$3"
  env -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY -u http_proxy -u https_proxy -u all_proxy \
    python3 scripts/d120_patient_gpt.py --group "$g" --arm "$a" --shard "$s" --n-shards "$ns"
  echo "[done] $g/$a shard $s exit=$?"
'
rm -f "$JOBS"

echo "=== 全部完成，汇总 ==="
env -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY -u http_proxy -u https_proxy -u all_proxy \
  python3 scripts/d120_patient_gpt.py --summarize
