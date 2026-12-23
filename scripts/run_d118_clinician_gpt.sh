#!/bin/bash
# D-118：clinician backbone → gpt-4o（判官 qwen-max / 判等 qwen-plus）
# 电脑端 + VPN（OpenAI 走 ClashX 7890 代理，脚本内显式代理客户端）
# G1 深度池 398 例，open/leading 两臂，8 片 = 16 任务，并发 3
set -u
cd /workspace/medphrasing-bench

JOBS=$(mktemp)
for a in open leading; do
  for s in $(seq 0 7); do
    echo "$a $s 8" >> "$JOBS"
  done
done

echo "任务总数: $(wc -l < "$JOBS")，并发 3"
cat "$JOBS" | xargs -P 3 -n 3 bash -c '
  a="$0"; s="$1"; ns="$2"
  env -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY -u http_proxy -u https_proxy -u all_proxy \
    python3 scripts/d118_clinician_gpt.py --task d --arm "$a" --shard "$s" --n-shards "$ns"
  echo "[done] $a shard $s exit=$?"
'
rm -f "$JOBS"

echo "=== 全部完成，汇总 ==="
env -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY -u http_proxy -u https_proxy -u all_proxy \
  python3 scripts/d118_clinician_gpt.py --analyze
