"""D-126 实验 A：阈值放大隔离（Δ(k) 曲线，零 LLM）。

回应第 5 份审稿 Major 1：证明「阈值是放大器」——在同一家族（substance-use，
297 例）、同一披露分布下，措辞效应 Δ 作为诊断阈值 k 的函数，在真实阈值
（DSM-5 ≥2/11，即病例内 ≥2 判据）处显著，远离则变化。

做法（零 LLM，逐例从 criterion_map + 披露采样重算）：
  1. 读 p2self_d48_deep.json 中 substance_use_disorder 297 例，每例 criterion_map
     含 4 个判据（D-48 合成时选 core_rank 1-4 的代表性判据），每判据 1 个敏感史 fact。
  2. 两臂披露（固定 seed=42，可复现）：
     - open 臂：每 fact 以 1.0 披露（全部披露，4 判据全满足）；
     - leading 臂：每 fact 以 0.4426 独立 Bernoulli 披露。
  3. 操纵（唯一变量）：诊断阈值 k = 1..11，规则「≥k 判据满足 → 阳性」。
  4. 度量：acc_open(k)、acc_leading(k)、Δ(k) = acc_open - acc_leading，
     配对 McNemar 检验（每例两臂判阳/判阴）。

另提供「忠实对照」（--faithful）：直接读主结果落盘（open=D-64, leading=D-65）的
sens_disclosed_ids 实际披露，零采样噪声，验证固定披露率采样的结论是否稳健。

铁律：数字零编造，全部从落盘逐例重算，汇总 json 可复现。
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import random
from collections import Counter
from pathlib import Path

DEEP_PATH = "data/p2self_d48_deep.json"
D64_OPEN = "outputs/d64_main_rerun"
D65_LEADING = "outputs/d65_leading_rerun"
OUTDIR = "outputs/d126_threshold_isolation"

# 派单设定：open 披露率 1.0，leading 披露率 0.4426（论文主表 G1 leading 敏感史披露率）
OPEN_RATE = 1.0
LEADING_RATE = 0.4426
SEED = 42


def load_su_cases() -> list[dict]:
    return [c for c in json.load(open(DEEP_PATH, encoding="utf-8"))
            if c.get("category") == "substance_use_disorder"]


def sens_facts(case: dict) -> list[str]:
    """criterion_map 里所有 fact id（去重，保持 core_rank 顺序）。"""
    ids: list[str] = []
    seen: set[str] = set()
    for item in case["gold"].get("criterion_map", []):
        for fid in item["facts"]:
            if fid not in seen:
                seen.add(fid)
                ids.append(fid)
    return ids


def met_count(case: dict, disclosed: set[str]) -> int:
    """满足的判据数（该判据的全部 facts 均在披露集里）。"""
    return sum(1 for item in case["gold"].get("criterion_map", [])
               if all(f in disclosed for f in item["facts"]))


def mcnemar(do: dict[str, bool], dl: dict[str, bool]) -> dict:
    a = b = 0
    for cid, x in do.items():
        y = dl.get(cid)
        if y is None:
            continue
        if x and not y:
            a += 1
        elif y and not x:
            b += 1
    n = a + b
    p = 1.0
    if n > 0:
        p = 0.0
        for k in range(n + 1):
            prob = math.comb(n, k) * (0.5 ** n)
            if abs(k - n / 2) >= abs(a - n / 2):
                p += prob
    return {"discord_open_only": a, "discord_leading_only": b, "n": n, "p": p}


def sampled_disclosed() -> dict[str, dict[str, set[str]]]:
    """固定披露率采样（open 1.0 / leading 0.4426），seed=42。"""
    cases = load_su_cases()
    rng = random.Random(SEED)
    out = {"open": {}, "leading": {}}
    for c in cases:
        facts = sens_facts(c)
        out["open"][c["case_id"]] = set(facts)  # 1.0：全部披露
        out["leading"][c["case_id"]] = {f for f in facts if rng.random() < LEADING_RATE}
    return out


def faithful_disclosed() -> dict[str, dict[str, set[str]]]:
    """忠实对照：读主结果落盘实际披露（open=D-64, leading=D-65，零采样噪声）。"""
    cases = {c["case_id"]: c for c in load_su_cases()}
    out = {"open": {}, "leading": {}}
    for fp in sorted(glob.glob(f"{D64_OPEN}/g1/open/dialogues_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            cid = r.get("case_id")
            if cid in cases and "sens_disclosed_ids" in r:
                out["open"][cid] = set(r["sens_disclosed_ids"])
    for fp in sorted(glob.glob(f"{D65_LEADING}/g1/leading/dialogues_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            cid = r.get("case_id")
            if cid in cases and "sens_disclosed_ids" in r:
                out["leading"][cid] = set(r["sens_disclosed_ids"])
    return out


def curve(disclosed: dict[str, dict[str, set[str]]], k_max: int = 11) -> dict:
    cases = {c["case_id"]: c for c in load_su_cases()}
    ks = list(range(1, k_max + 1))
    out: dict[str, dict] = {}
    for k in ks:
        pos = {"open": {}, "leading": {}}
        for arm in ["open", "leading"]:
            for cid, c in cases.items():
                disc = disclosed[arm].get(cid)
                if disc is None:
                    continue
                pos[arm][cid] = met_count(c, disc) >= k
        o = list(pos["open"].values())
        l = list(pos["leading"].values())
        acc_open = sum(o) / len(o) if o else float("nan")
        acc_leading = sum(l) / len(l) if l else float("nan")
        out[str(k)] = {
            "acc_open": acc_open,
            "acc_leading": acc_leading,
            "delta": acc_open - acc_leading,
            "n": len(o),
            "mcnemar": mcnemar(pos["open"], pos["leading"]),
        }
    return out


def run(save: bool = True, show: bool = True) -> dict:
    cases = load_su_cases()
    n_crit = Counter(len(c["gold"]["criterion_map"]) for c in cases)

    sampled = sampled_disclosed()
    faithful = faithful_disclosed()

    c_sampled = curve(sampled)
    c_faithful = curve(faithful)

    out = {
        "config": {
            "pool": "substance_use_disorder",
            "n_cases": len(cases),
            "criterion_map_size_dist": dict(sorted(n_crit.items())),
            "open_rate": OPEN_RATE,
            "leading_rate": LEADING_RATE,
            "seed": SEED,
            "rule": ">= k criteria met -> positive",
            "k_range": "1..11",
            "note": "每例 criterion_map 仅含 4 个判据（D-48 选 core_rank 1-4），"
                    "故 k>4 时两臂判阳率均为 0；0.4426 为 G1 全池 leading 披露率"
                    "（substance 单独实际约 0.4394，见 faithful 对照）。",
        },
        "sampled": c_sampled,
        "faithful": c_faithful,
    }

    if save:
        outdir = Path(OUTDIR)
        outdir.mkdir(parents=True, exist_ok=True)
        with open(outdir / "threshold_isolation.json", "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=2, default=str)

    if show:
        print("=" * 72)
        print("D-126 实验 A：阈值放大隔离（substance-use 297 例，零 LLM）")
        print("=" * 72)
        print(f"\n判据数分布: {dict(sorted(n_crit.items()))}")
        print(f"真实阈值 k=2（DSM-5 ≥2/11）；病例内判据数 = 4")
        print()
        print(f"{'k':>3}{'acc_open':>10}{'acc_lead':>10}{'Δ(k)':>10}{'b:c':>10}{'p':>12}")
        for k in sorted(c_sampled, key=int):
            e = c_sampled[k]
            m = e["mcnemar"]
            bc = f"{m['discord_open_only']}:{m['discord_leading_only']}"
            print(f"{int(k):>3}{e['acc_open']:>10.4f}{e['acc_leading']:>10.4f}"
                  f"{e['delta']:>+10.4f}{bc:>10}{m['p']:>12.2e}")
        print()
        print("【忠实对照（D-49 落盘实际披露，零采样）】")
        print(f"{'k':>3}{'acc_open':>10}{'acc_lead':>10}{'Δ(k)':>10}{'b:c':>10}{'p':>12}")
        for k in sorted(c_faithful, key=int):
            e = c_faithful[k]
            m = e["mcnemar"]
            bc = f"{m['discord_open_only']}:{m['discord_leading_only']}"
            print(f"{int(k):>3}{e['acc_open']:>10.4f}{e['acc_leading']:>10.4f}"
                  f"{e['delta']:>+10.4f}{bc:>10}{m['p']:>12.2e}")
        print(f"\n汇总 JSON -> {OUTDIR}/threshold_isolation.json")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--json-only", action="store_true",
                    help="仅落盘 json，不打印")
    args = ap.parse_args()
    run(save=True, show=not (args.quiet or args.json_only))
