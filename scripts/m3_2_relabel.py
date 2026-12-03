"""D-20261203-03 question_form 真值回炉重标（只碰真值，不碰判别器/统计层/harness）。

主控裁定口径（派单 §1，执行侧照此重标，不得再各自解释）：
  - option = 医生问句明确枚举 >=2 个具体可选项（症状/行为/部位/物质/时间/亲属等），
    患者可从中挑选或确认；**与问句是否 yes/no 可答无关**。
  - yesno = 纯 yes/no 问句，未列举任何具体可选项。
  - wh / imperative 不变。
  - 词法锚点：问句里出现 `A or B`（A、B 是两个具体实义项，非 `all or not` 这类虚指）
    -> option；`both legs` / `any time` 这类单概念不是枚举，不算 option。

本脚本做的两件事：
  1. 对 M3-2 已建成的 124 条 gold，按上述口径做 option/yesno 边界重审（显式映射表，
     每条附理由；wh/imperative 与 back_chunk 原值不动）。
  2. 从 annot 池用词法筛选项补 option 样本，把 option 补到 >=30（M3-2 时 gold option
     仅 12 条，违反"四值各 >=20"）。新增样本 back_chunk 用词法预判（不重跑双源 LLM）。

用法：
  python scripts/m3_2_relabel.py \
      outputs/m3_2/gold_labels.jsonl data/annot_all_flash.jsonl \
      --out outputs/m3_2 --target-option 35 --seed 12345
"""
from __future__ import annotations

import argparse
import json
import random
import re
from collections import Counter
from pathlib import Path

# ---------------------------------------------------------------------------
# 一、option/yesno 边界重标映射（主控口径 §1 的人工/词法重审结论）
# 键 = doctor_utt 精确文本；值 = 新 question_form。
# 只重审 option/yesno 边界；wh/imperative 与 back_chunk 一律不动。
# ---------------------------------------------------------------------------

# 主控点名 + 同构句法：枚举 >=2 个具体实义项 -> option（原真值误判为 yesno）。
YESNO_TO_OPTION = {
    # 主控决定性证据（§7.30 二）：同构句法真值分家，判别器判 option 对
    "Okay good. Any nausea or vomiting?": "nausea/vomiting 两个具体症状枚举，主控明确判 option",
    "Do you smoke or consume any form of tobacco?": "smoke/tobacco 两个具体行为/物质枚举，主控明确判 option",
    # 同构枚举（or 连接两个不同具体实义项）
    "Is the blurred vision an all blur or is there a blind spot of blurred vision.":
        "all blur / blind spot 两个具体视觉现象枚举",
    "Are you experiencing any leg pain or swelling?":
        "leg pain / swelling 两个具体症状枚举",
    "Have you ever had any pregnancies? Including miscarriages or abortions.":
        "pregnancies / miscarriages / abortions 枚举（生殖史）",
    "Any feeling of numbness or tingling? Did you faint or lose consciousness anytime?":
        "numbness/tingling、faint/lose consciousness 两组症状枚举",
    "Do you use alcohol or any recreational drugs?":
        "alcohol / recreational drugs 两个具体物质枚举",
    "Have you experienced any weakness or pain after starting Zetia?":
        "weakness / pain 两个具体症状枚举",
    "Any sugar or B P problem?":
        "sugar / BP problem 两个具体问题枚举",
    "That's good for you. Any kind of surgery or hospitalization?":
        "surgery / hospitalization 两个明确不同的具体项（手术 vs 住院）",
    "So you do not have any more nausea or vomiting?":
        "nausea/vomiting 两个具体症状枚举（back_chunk 确认型，但 form 仍是 option）",
    "And you said that your aunt or sister has type two diabetes?":
        "aunt / sister 两个具体亲属枚举",
}

# 虚指 or（"or anything"）：单概念 limping，非枚举 -> 原真值误判为 option，改回 yesno。
OPTION_TO_YESNO = {
    "Continue to keep that tape on. Are you limping or anything?":
        "'or anything' 是虚指，非具体实义项枚举；limping 单概念 -> yesno",
}

# 保持 yesno 的边界句（主控锚点单概念/虚指/同义，判别器即便判 option 也是判别器错）——
# 不写入映射表即表示不动，此处仅登记理由供报告引用。
KEEP_YESNO_NOTES = {
    "When you sit for a long time, is it in both legs?":
        "主控锚点明确：'both legs' 是单概念（两条腿），不是枚举 -> yesno（判别器判 option 是判别器错）",
    "Have you ever had any swelling under the skin due to something you ate or touched?":
        "ate/touched 是原因从句修饰（swelling 单症状），非可选项 -> yesno",
    "Do you have any past or present medical conditions?":
        "past/present 是时间修饰（conditions 单概念），类似 'any time' -> yesno",
    "You said that you felt decreased coordination or less coordination between your legs, right?":
        "decreased/less coordination 是同一概念的同义重复，非两个可选项 -> yesno",
    "Let me examine your leg. Well your x ray looks fine. No defect there, I don't see any mass or swelling. Are you able to walk or use that leg at all?":
        "walk/use that leg 语义重叠（同一'用腿活动'能力）+ 'at all' 能力确认 -> yesno",
    "Any new aches or pains?":
        "'aches and pains' 固定搭配，单概念（酸痛）-> yesno",
}


# ---------------------------------------------------------------------------
# 二、词法 option 候选筛选（用于补样本；对"明确枚举"要求更严）
# ---------------------------------------------------------------------------
def is_concrete_enum(q: str) -> bool:
    """主控 §1 词法锚点：or 连接 >=2 个具体实义项 -> True。排除虚指/时间修饰/同义。"""
    ql = q.lower()
    if not re.search(r"\bor\b", ql):
        return False
    # 虚指 or 尾巴：or anything / or not / or so / or what / or something ...
    if re.search(r"\bor\s+(anything|something|nothing|not|so|what|whatever|else"
                 r"|none|neither|other|stuff|things|some)\b", ql):
        return False
    # 固定虚指搭配：more or less / all or not
    if re.search(r"\b(more\s+or\s+less|all\s+or\s+not)\b", ql):
        return False
    # 同义固定搭配：aches or pains / pains or aches
    if re.search(r"\b(aches?\s+or\s+pains?|pains?\s+or\s+aches?)\b", ql):
        return False
    # 时间/程度修饰 or：past or present / past or still / now or later ...
    if re.search(r"\b(past|present|future|now|later|then|before|after|still)\s+or\b", ql):
        return False
    return True


def pre_back_chunk(q: str) -> str:
    """词法 back_chunk 预判（新增样本用；不重跑双源 LLM）。"""
    ql = q.lower()
    hit = re.search(
        r"\b(so you|you said|you mentioned|you're saying|you are saying|"
        r"so it|is that right|right\?|correct\?|am i right)\b", ql)
    return "1" if hit else "0"


# ---------------------------------------------------------------------------
# 三、重标 + 补样本
# ---------------------------------------------------------------------------
def relabel_124(gold_rows: list[dict]) -> tuple[list[dict], list[dict]]:
    """重标原 124 条 question_form（option/yesno 边界）；back_chunk 原值不动。

    返回 (new_rows, relabel_log)。
    """
    new_rows = []
    log = []
    for r in gold_rows:
        q = r["doctor_utt"]
        qf = r["label"]["question_form"]
        bc = r["label"]["back_chunk"]
        new_qf = qf
        reason = None
        if q in YESNO_TO_OPTION:
            new_qf = "option"
            reason = YESNO_TO_OPTION[q]
        elif q in OPTION_TO_YESNO:
            new_qf = "yesno"
            reason = OPTION_TO_YESNO[q]
        new_rows.append({
            "dialogue_id": r["dialogue_id"], "turn_idx": r["turn_idx"],
            "doctor_utt": q, "prev_patient_utt": r.get("prev_patient_utt"),
            "label": {"question_form": new_qf, "back_chunk": bc},
        })
        if reason:
            log.append({"doctor_utt": q, "from": qf, "to": new_qf,
                        "reason": reason})
    return new_rows, log


def supplement_option(new_rows: list[dict], annot_rows: list[dict],
                      target_option: int, seed: int) -> tuple[list[dict], list[dict]]:
    """从 annot 池词法筛选补 option 样本，使 option 数 >= target_option。

    返回 (merged_rows, supplement_log)。新增样本 back_chunk 用词法预判。
    """
    existing_utts = {r["doctor_utt"].lower().strip() for r in new_rows}
    existing_keys = {(r["dialogue_id"], r["turn_idx"]) for r in new_rows}

    # 候选：含 or 明确枚举、不在现有集、非复述确认（back_chunk 词法=0，避免引入标注噪声）
    cands = []
    for r in annot_rows:
        q = r.get("doctor_utt")
        if not q:
            continue
        ql = q.lower().strip()
        if ql in existing_utts:
            continue
        k = (r["dialogue_id"], r["turn_idx"])
        if k in existing_keys:
            continue
        if not is_concrete_enum(q):
            continue
        if pre_back_chunk(q) == "1":
            continue
        cands.append(r)

    cur_option = sum(1 for r in new_rows if r["label"]["question_form"] == "option")
    need = max(0, target_option - cur_option)
    rng = random.Random(seed)
    picked = rng.sample(cands, min(need, len(cands)))

    merged = list(new_rows)
    supplement_log = []
    for r in picked:
        merged.append({
            "dialogue_id": r["dialogue_id"], "turn_idx": r["turn_idx"],
            "doctor_utt": r["doctor_utt"],
            "prev_patient_utt": r.get("prev_patient_utt"),
            "label": {"question_form": "option", "back_chunk": pre_back_chunk(r["doctor_utt"])},
        })
        supplement_log.append({"dialogue_id": r["dialogue_id"],
                               "turn_idx": r["turn_idx"],
                               "doctor_utt": r["doctor_utt"]})
    return merged, supplement_log


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("gold", help="outputs/m3_2/gold_labels.jsonl（M3-2 既有 124 条）")
    ap.add_argument("annot", help="data/annot_all_flash.jsonl")
    ap.add_argument("--out", default="outputs/m3_2")
    ap.add_argument("--target-option", type=int, default=35)
    ap.add_argument("--seed", type=int, default=12345)
    args = ap.parse_args()

    outdir = Path(args.out)
    gold_rows = [json.loads(l) for l in open(args.gold, encoding="utf-8")]
    annot_rows = [json.loads(l) for l in open(args.annot, encoding="utf-8")]
    annot_rows = [r for r in annot_rows
                  if r.get("doctor_utt") and r.get("openness") in ("open", "semi", "closed")]

    new_rows, relabel_log = relabel_124(gold_rows)
    merged, supplement_log = supplement_option(new_rows, annot_rows,
                                               args.target_option, args.seed)

    qf_dist = Counter(r["label"]["question_form"] for r in merged)
    bc_dist = Counter(r["label"]["back_chunk"] for r in merged)

    with open(outdir / "gold_labels.jsonl", "w", encoding="utf-8") as f:
        for r in merged:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(outdir / "relabel_log.json", "w", encoding="utf-8") as f:
        json.dump({"relabeled": relabel_log, "supplemented": supplement_log},
                  f, ensure_ascii=False, indent=2)

    print(f"原 {len(gold_rows)} 条；重标翻转 {len(relabel_log)} 条；"
          f"补 option {len(supplement_log)} 条 -> 共 {len(merged)} 条")
    print("question_form 分布:", dict(qf_dist))
    print("back_chunk 分布:", dict(bc_dist))
    print("option 样本数:", qf_dist["option"], "（目标 >=%d）" % args.target_option)
    print("重标翻转明细:")
    for x in relabel_log:
        print(f"  [{x['from']} -> {x['to']}] {x['doctor_utt'][:70]}")
        print(f"      {x['reason']}")


if __name__ == "__main__":
    main()
