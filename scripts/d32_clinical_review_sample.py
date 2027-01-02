#!/usr/bin/env python3
"""D-32 T1：从已落盘对话抽 40 条患者回答，抹标签，供真人医生盲评。

目标（派单 §0）：证明「患者模拟器（qwen-flash 渲染）生成的回答，在临床上真实可信」，
用于独立评估模拟患者回复的临床合理性。

分层抽样（派单 §2 T1，各层至少 2 条，有则抽无则跳过）：
  话题类型  ：shame（物质滥用/酒精/性史）/ non_shame（用药/结核依从）/ 不可瞒（客观症状）
  问法类型  ：open / closed / normalizing / leading
  隐瞒状态  ：本事实被隐瞒（latent_hide=True）/ 未被隐瞒（latent_hide=False）

抹标签（派单 §5 禁止项 2）：样本只保留
  sample_id + doctor_question（医生问了什么）+ patient_answer（患者回答一句话）。
不得出现 model / baseline / 问法 / slot / gold 诊断等字段；sample_id 用脱敏编号
D32-001..D32-040，不得用 case_id（case_id 前缀会泄露疾病谱）。

抽样单位 = 一条 turn（医生问一句 + 患者答一句），锚定一个「关键事实」：
  - 可瞒事实：取该 turn 的 response_decisions（含 topic_type / latent_hide / wording）
  - 不可瞒事实：取 items_said 里 slot ∉ CONCEALABLE_TOPICS 且 is_key 的事实

内部元数据（含机器标签，仅执行侧对账用，不入库、不写问卷）：
  outputs/d32_clinical_review/blind_meta.json
"""
from __future__ import annotations

import csv
import glob
import json
import os
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.latent_hide import CONCEALABLE_TOPICS, SHAME_TOPICS, NON_SHAME_TOPICS

SEED = 42
N_SAMPLES = 40

# 数据源：问法组落盘（B0 open / B1 closed / B3 topic_optimal 含 normalizing/leading）
SOURCE_DIRS = ["outputs/d20_subtask_b", "outputs/d23_expand"]
SOURCE_BASELINES = ["B0", "B1", "B3"]
CASE_FILES = [
    "data/p2self_formal140_20261203.json",
    "data/p2self_expand_20261208.json",
    "data/p2self_A35_20261203.json",
]


def topic_of(slot: str) -> str:
    if slot in SHAME_TOPICS:
        return "shame"
    if slot in NON_SHAME_TOPICS:
        return "non_shame"
    return "unconceal"


def wording_class(topic: str, wording: str) -> str:
    """把 response_decision 的 wording 归到派单四类 open/closed/normalizing/leading。"""
    if topic == "non_shame":
        # non_shame 无 normalizing；neg_closed/broad_open/positive 归入对应大类
        if wording == "broad_open":
            return "open"
        if wording in ("neg_closed", "closed"):
            return "closed"
        if wording == "positive":
            return "leading"
        return wording
    # shame：open / closed / normalizing / leading 一一对应
    return wording


def tags_openness_class(tags: dict) -> str:
    o = tags.get("openness", "")
    return "open" if o == "open" else "closed"  # semi 归 closed


def load_case_facts() -> dict[str, dict[str, dict]]:
    """case_id -> {fact_id: fact}。"""
    out = {}
    for p in CASE_FILES:
        if not os.path.exists(p):
            continue
        cases = json.load(open(p, encoding="utf-8"))
        for c in cases:
            out[c["case_id"]] = {f["id"]: f for f in c.get("facts", [])}
    return out


def iter_turns():
    """遍历所有落盘对话，产出 (baseline, dialogue, fact_map)。"""
    fact_map = load_case_facts()
    for ddir in SOURCE_DIRS:
        for b in SOURCE_BASELINES:
            for f in sorted(glob.glob(f"{ddir}/dialogues_{b}_s*.jsonl")):
                for line in open(f, encoding="utf-8"):
                    line = line.strip()
                    if not line:
                        continue
                    d = json.loads(line)
                    yield b, d, fact_map.get(d["case_id"], {})


def build_pool():
    """构造候选样本池，按分层键分组。

    每条 turn 只贡献一个锚定事实（优先可瞒 response_decision），避免同一条
    rendered 重复出现。过滤：doctor_utt / rendered 非空，rendered 词数 ≥ 4
    （太短的确认语「Yes, that's right.」对真实性评审无信号）。
    """
    pool = defaultdict(list)  # (topic, wclass, hide) -> [sample]
    for b, d, fm in iter_turns():
        case_id = d["case_id"]
        for ti, t in enumerate(d.get("turns", [])):
            du = (t.get("doctor_utt") or "").strip()
            rendered = (t.get("rendered") or "").strip()
            if not du or not rendered:
                continue
            if len(rendered.split()) < 4:
                continue

            base = {"case_id": case_id, "baseline": b, "turn": ti,
                    "doctor_question": du, "patient_answer": rendered}
            rds = t.get("response_decisions", [])
            if rds:
                # 锚定可瞒事实：优先 latent_hide=True（被隐瞒的淡化式回答，评审重点）
                rd = None
                for r in rds:
                    if r.get("latent_hide"):
                        rd = r
                        break
                if rd is None:
                    rd = rds[0]
                topic = rd.get("topic_type") or topic_of(rd.get("slot", ""))
                wc = wording_class(topic, rd.get("wording", ""))
                hide = bool(rd.get("latent_hide"))
                pool[(topic, wc, "hide" if hide else "nohide")].append({
                    **base, "fact_id": rd.get("id"), "slot": rd.get("slot"),
                    "topic": topic, "wording": wc, "latent_hide": hide,
                })
            else:
                # 锚定不可瞒关键事实（客观症状）
                for fid in t.get("items_said", []):
                    fact = fm.get(fid)
                    if fact is None:
                        continue
                    slot = fact.get("slot", "")
                    if slot in CONCEALABLE_TOPICS:
                        continue
                    if not fact.get("is_key"):
                        continue
                    wc = tags_openness_class(t.get("tags", {}))
                    pool[("unconceal", wc, "nohide")].append({
                        **base, "fact_id": fid, "slot": slot,
                        "topic": "unconceal", "wording": wc, "latent_hide": False,
                    })
                    break  # 每条 turn 只锚定一个不可瞒事实
    return pool


# 目标分配：40 条，覆盖话题 × 问法 × 隐瞒
# shame 16（open/closed/normalizing/leading × hide/nohide 各 2）
# non_shame 10（open/closed × hide/nohide 各 2 + leading hide 2）
# unconceal 14（open 7 / closed 7，均 nohide）
TARGET = {
    ("shame", "open", "nohide"): 2,
    ("shame", "open", "hide"): 2,
    ("shame", "closed", "nohide"): 2,
    ("shame", "closed", "hide"): 2,
    ("shame", "normalizing", "nohide"): 2,
    ("shame", "normalizing", "hide"): 2,
    ("shame", "leading", "nohide"): 2,
    ("shame", "leading", "hide"): 2,
    ("non_shame", "open", "nohide"): 2,
    ("non_shame", "open", "hide"): 2,
    ("non_shame", "closed", "nohide"): 2,
    ("non_shame", "closed", "hide"): 2,
    ("non_shame", "leading", "hide"): 2,
    ("unconceal", "open", "nohide"): 7,
    ("unconceal", "closed", "nohide"): 7,
}


def main():
    rng = random.Random(SEED)
    pool = build_pool()

    # 检查格子充足性
    print("=== 各分层格子候选量 ===")
    for key in sorted(pool):
        print(f"  {key}: {len(pool[key])}")

    # 逐格抽样
    picked = []
    shortfall = []
    for key, want in TARGET.items():
        cands = list(pool.get(key, []))
        rng.shuffle(cands)
        got = cands[:want]
        picked.extend(got)
        if len(got) < want:
            shortfall.append((key, want, len(got)))
    picked = picked[:N_SAMPLES]

    if shortfall:
        print("\n!!! 分层不足（需回报/调整）:")
        for k, w, g in shortfall:
            print(f"  {k}: 需要 {w} 实得 {g}")
    if len(picked) < N_SAMPLES:
        # 补齐：从全池随机补（不破坏已抽），保持总数 40
        picked_ids = set((p["case_id"], p["baseline"], p["turn"]) for p in picked)
        all_cands = []
        for key, cands in pool.items():
            for c in cands:
                cid = (c["case_id"], c["baseline"], c["turn"])
                if cid not in picked_ids:
                    all_cands.append(c)
        rng.shuffle(all_cands)
        need = N_SAMPLES - len(picked)
        picked.extend(all_cands[:need])
        print(f"\n补齐 {need} 条（全池随机）")

    assert len(picked) == N_SAMPLES, f"样本数 {len(picked)} != {N_SAMPLES}"

    # 去重检查：同一条 (case, baseline, turn) 不得重复
    seen = set()
    for p in picked:
        key = (p["case_id"], p["baseline"], p["turn"])
        assert key not in seen, f"重复 turn: {key}"
        seen.add(key)

    # 随机打乱（seed=42，可复现）
    rng.shuffle(picked)

    # 分配脱敏 sample_id
    for i, p in enumerate(picked, 1):
        p["sample_id"] = f"D32-{i:03d}"

    # 输出抹标签样本 CSV（3 列）
    os.makedirs("data", exist_ok=True)
    out = "data/d32_review_samples.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["sample_id", "doctor_question", "patient_answer"])
        for p in picked:
            w.writerow([p["sample_id"], p["doctor_question"], p["patient_answer"]])
    print(f"\n样本已写: {out}（{len(picked)} 条，抹标签）")

    # 内部元数据（含机器标签，仅对账用，不入库）
    os.makedirs("outputs/d32_clinical_review", exist_ok=True)
    meta_path = "outputs/d32_clinical_review/blind_meta.json"
    meta = []
    for p in picked:
        meta.append({
            "sample_id": p["sample_id"],
            "case_id": p["case_id"],
            "baseline": p["baseline"],
            "turn": p["turn"],
            "fact_id": p.get("fact_id"),
            "slot": p.get("slot"),
            "topic_type": p.get("topic"),
            "wording": p.get("wording"),
            "latent_hide": p.get("latent_hide"),
        })
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    print(f"内部元数据（对账用）: {meta_path}")

    # 分层覆盖汇总（从 picked 样本自带字段统计，精确）
    cover = Counter((p["topic"], p["wording"], "hide" if p["latent_hide"] else "nohide")
                    for p in picked)
    print("\n=== 抽样后分层覆盖（topic × 问法 × 隐瞒）===")
    for key in sorted(cover):
        print(f"  {key}: {cover[key]}")


if __name__ == "__main__":
    main()
