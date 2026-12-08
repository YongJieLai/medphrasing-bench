#!/usr/bin/env python3
"""D-31 E-4 先验扰动灵敏度驱动：monkeypatch P_HIDE_BY_SLOT 后透传调用 d14_rerun。

用法（与 d14_rerun 相同，额外读环境变量 P_HIDE_SCALE）：
  P_HIDE_SCALE=0.5 python scripts/d31_e4_prior_sensitivity.py data/p2self_formal140_20261203.json --baseline B0 --shard 0 --n-shards 4 --out outputs/d31_e4_s05
  P_HIDE_SCALE=1.5 python scripts/d31_e4_prior_sensitivity.py data/p2self_formal140_20261203.json --baseline B0 --shard 1 --n-shards 4 --out outputs/d31_e4_s15

扰动对象：P_HIDE_BY_SLOT 中所有 ==0.37 的 slot（substance/alcohol 实锤 + 6 个占位话题），
按 scale 缩放。0.24(sexual)/0.16(medication) 是独立实锤锚，不动。
"""
from __future__ import annotations

import os
import sys

# 把项目根加入 sys.path，使 `from src import ...` 可用（脚本可放任意目录运行）
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)


def _perturb(scale: float) -> None:
    from src import latent_hide
    n = 0
    for slot in list(latent_hide.P_HIDE_BY_SLOT):
        v = latent_hide.P_HIDE_BY_SLOT[slot]
        if abs(v - 0.37) < 1e-9:
            latent_hide.P_HIDE_BY_SLOT[slot] = round(0.37 * scale, 4)
            n += 1
    print(f"[E-4] P_HIDE_SCALE={scale}: 扰动 {n} 个 0.37 slot", flush=True)
    print(f"[E-4] 扰动后 P_HIDE_BY_SLOT={latent_hide.P_HIDE_BY_SLOT}", flush=True)


def main() -> None:
    scale = float(os.environ.get("P_HIDE_SCALE", "1.0"))
    _perturb(scale)

    # 透传到 d14_rerun.main()（其 argparse 读 sys.argv）
    if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import d14_rerun  # noqa: E402
    d14_rerun.main()


if __name__ == "__main__":
    main()
