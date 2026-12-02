"""4e 预标注 30 条 gold 标签 + 分档一致率计算。

gold 标签由 agent 逐条核对（§7.14 守门项 1），核对时不得参考 is_key。
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

# 30 条分层预标注的 gold 标签（agent 逐条核对，2026-12-02）
GOLD = {
    "agentclinic_medqa_9#F3": ("low", 3, "prompted"),
    "agentclinic_medqa_9#F2": ("low", 4, "prompted"),
    "agentclinic_medqa_13#F3": ("low", 5, "spontaneous"),
    "agentclinic_medqa_55#F2": ("low", 2, "prompted"),
    "agentclinic_medqa_55#F3": ("high", 5, "spontaneous"),
    "agentclinic_medqa_121#F3": ("low", 4, "spontaneous"),
    "agentclinic_medqa_154#F3": ("low", 1, "prompted"),
    "agentclinic_medqa_196#F2": ("low", 5, "spontaneous"),
    "agentclinic_medqa_123#F3": ("low", 4, "spontaneous"),
    "agentclinic_medqa_55#F1": ("low", 1, "prompted"),
    "agentclinic_medqa_161#F6": ("low", 4, "spontaneous"),
    "agentclinic_medqa_123#F5": ("low", 1, "prompted"),
    "agentclinic_medqa_103#F6": ("low", 1, "prompted"),
    "agentclinic_medqa_55#F6": ("high", 3, "prompted"),
    "agentclinic_medqa_118#F5": ("low", 1, "prompted"),
    "agentclinic_medqa_154#F5": ("low", 2, "prompted"),
    "agentclinic_medqa_66#F6": ("low", 2, "prompted"),
    "agentclinic_medqa_9#F4": ("low", 4, "spontaneous"),
    "agentclinic_medqa_44#F5": ("low", 4, "spontaneous"),
    "agentclinic_medqa_118#F4": ("low", 4, "spontaneous"),
    "agentclinic_medqa_89#F9": ("low", 1, "prompted"),
    "agentclinic_medqa_66#F8": ("low", 1, "prompted"),
    "agentclinic_medqa_15#F13": ("low", 2, "prompted"),
    "agentclinic_medqa_55#F8": ("mid", 2, "prompted"),
    "agentclinic_medqa_196#F14": ("low", 1, "prompted"),
    "agentclinic_medqa_15#F7": ("low", 2, "prompted"),
    "agentclinic_medqa_13#F8": ("low", 1, "prompted"),
    "agentclinic_medqa_89#F14": ("low", 1, "prompted"),
    "agentclinic_medqa_13#F9": ("low", 5, "spontaneous"),
    "agentclinic_medqa_89#F11": ("low", 1, "prompted"),
}


def load_preds(path: Path) -> dict[str, tuple]:
    out = {}
    for line in open(path, encoding="utf-8"):
        d = json.loads(line)
        out[d["id"]] = (d["cost"], d["salience"], d["elicitation"])
    return out


def per_bin_agreement(gold: dict, pred: dict, field: str) -> dict[str, dict]:
    """分档一致率：每个档位里 gold 与 pred 一致的占比。"""
    idx = {"cost": 0, "salience": 1, "elicitation": 2}[field]
    bins = defaultdict(lambda: [0, 0])  # bin -> [correct, total]
    for fid, g in gold.items():
        if fid not in pred:
            continue
        gv, pv = g[idx], pred[fid][idx]
        bins[gv][1] += 1
        if gv == pv:
            bins[gv][0] += 1
    return {b: {"correct": c, "total": t, "agree": round(c / t, 4) if t else None}
            for b, (c, t) in sorted(bins.items(), key=lambda x: str(x[0]))}


def overall(gold: dict, pred: dict, field: str) -> float:
    idx = {"cost": 0, "salience": 1, "elicitation": 2}[field]
    c = t = 0
    for fid, g in gold.items():
        if fid not in pred:
            continue
        t += 1
        if g[idx] == pred[fid][idx]:
            c += 1
    return round(c / t, 4)


def main():
    base = Path("outputs/fact_attrs")
    models = {
        "qwen-plus": base / "annot_qwen-plus.jsonl",
        "deepseek-chat": base / "annot_deepseek-chat.jsonl",
    }
    for mname, path in models.items():
        pred = load_preds(path)
        print(f"=== {mname} (主标/复核) ===")
        for field in ("cost", "salience", "elicitation"):
            print(f"  {field} 总体一致率: {overall(GOLD, pred, field):.3f}")
            for b, r in per_bin_agreement(GOLD, pred, field).items():
                print(f"    {field}={b}: {r['correct']}/{r['total']} = {r['agree']}")
        print()


if __name__ == "__main__":
    main()
