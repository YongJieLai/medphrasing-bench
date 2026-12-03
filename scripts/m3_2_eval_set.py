"""M3-2 两新判别器（question_form / back_chunk）评测集构建 + 双源标注 + 仲裁。

派单 D-20261203-02 §2.1/§2.2 + §5 判据 1/2/3 + §7 交付清单第 2 项。

同源声明（判据 3，开工前写死）：
  - 判别器：qwen-plus（reviewer 角色，见 src/discriminator.py）
  - 真值标注源 1：deepseek-chat（独立标注两维）
  - 真值标注源 2：qwen-flash（M0 标注器，独立标注两维）
  - 三者两两不同源。question_form / back_chunk 的真值由两源标注 + 执行侧仲裁产生，
    判别器(qwen-plus)与其完全不同源。

强制分层（无现成标签，用词法预判做抽样代理，真值以仲裁为准）：
  - question_form：yesno / wh / option / imperative 四值各 ≥20 条
  - back_chunk：1 强制纳入（语料稀有，约 77 条）
  抽 ≥100 条，固定 seed 可复现。

用法：
  python scripts/m3_2_eval_set.py data/annot_all_flash.jsonl \
      --out outputs/m3_2 --sample-seed 12345
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

# ---------------------------------------------------------------------------
# 词法预判（抽样代理，非真值）
# ---------------------------------------------------------------------------
def pre_question_form(q: str) -> str:
    ql = q.lower()
    if re.search(r"\bor\b", ql) and re.search(r"\?", ql) and \
            re.search(r"\b(do|does|did|is|are|have|has|can|could|would|should|any)\b", ql):
        return "option"
    if re.match(r"^(tell|describe|explain|say|give|elaborate|talk)\b", ql):
        return "imperative"
    if re.search(r"\b(what|how|when|where|why|who|which)\b", ql):
        return "wh"
    return "yesno"


def pre_back_chunk(q: str) -> bool:
    ql = q.lower()
    return bool(re.search(
        r"\b(so you|you said|you mentioned|you're saying|you are saying|"
        r"so it|is that right|right\?|correct\?|am i right)\b", ql))


# ---------------------------------------------------------------------------
# 标注 prompt（两维，定义与判别器一致）
# ---------------------------------------------------------------------------
LABEL_PROMPT = """You are labeling a DOCTOR'S UTTERANCE from a doctor-patient dialogue on TWO dimensions, for a research study on question phrasing.

PREVIOUS PATIENT UTTERANCE (context; needed to judge back_chunk; empty if none):
"{prev}"

DOCTOR'S UTTERANCE:
"{doctor}"

Label on two dimensions. Output STRICT JSON only (no extra text).

- question_form: the grammatical form of the doctor's utterance.
  * "yesno": a yes/no question (answerable with yes or no, no options listed), e.g. "Does it hurt?".
  * "wh": a wh-question (what/how/when/where/why/who/which), e.g. "How does it feel?".
  * "option": lists specific choices for the patient to pick from, e.g. "Is it sharp, dull, or burning?" / "A or B?".
  * "imperative": a command/directive asking the patient to do something, e.g. "Tell me about the fever.", "Describe the pain.".
  Note: "option" and "yesno" are BOTH yes/no-answerable, but list-options give the patient vocabulary — keep them separate.
- back_chunk: does the doctor RESTATE what the patient already said and ask for confirmation (e.g. "So you're saying it started last week, right?")? "1" = yes, "0" = no.

Output STRICT JSON:
{{"question_form":"..","back_chunk":"0"}}"""

VALID_QF = {"yesno", "wh", "option", "imperative"}


def parse_label(raw: str) -> dict | None:
    m = re.search(r"\{.*\}", raw, re.DOTALL)
    if not m:
        return None
    try:
        d = json.loads(m.group(0))
    except json.JSONDecodeError:
        return None
    qf = str(d.get("question_form", "")).strip()
    bc = str(d.get("back_chunk", "")).strip()
    if qf not in VALID_QF or bc not in ("0", "1"):
        return None
    return {"question_form": qf, "back_chunk": bc}


def label_with(client, model, rows, tag) -> list[dict]:
    """用给定 client 标注一批句子。返回 [{dialogue_id, turn_idx, label}]。"""
    out = []
    t0 = time.time()
    n_ok = 0
    for i, r in enumerate(rows):
        prompt = LABEL_PROMPT.format(prev=r.get("prev_patient_utt") or "",
                                     doctor=r["doctor_utt"])
        lab = None
        for attempt in range(3):
            try:
                resp = client.chat.completions.create(
                    model=model, messages=[{"role": "user", "content": prompt}],
                    temperature=0.0 if attempt == 0 else 0.3, max_tokens=128)
                lab = parse_label(resp.choices[0].message.content or "")
                if lab:
                    break
            except Exception as e:  # noqa: BLE001
                print(f"  [warn] {tag}: {e}")
            time.sleep(0.5)
        if lab:
            n_ok += 1
        out.append({"dialogue_id": r["dialogue_id"], "turn_idx": r["turn_idx"],
                    "doctor_utt": r["doctor_utt"],
                    "prev_patient_utt": r.get("prev_patient_utt"),
                    "label": lab})
        if (i + 1) % 25 == 0:
            print(f"  [{tag}] {i+1}/{len(rows)} ok={n_ok} {time.time()-t0:.0f}s")
    print(f"  [{tag}] 完成 {n_ok}/{len(rows)}")
    return out


# ---------------------------------------------------------------------------
# 仲裁：两源一致 → 一致值；分歧 → 词法兜底（question_form）+ deepseek 兜底（back_chunk）
# ---------------------------------------------------------------------------
def adjudicate(ev_rows, ds_labels, fl_labels):
    """返回 gold_labels.jsonl 内容 + disagreements。"""
    ds = {(r["dialogue_id"], r["turn_idx"]): r["label"] for r in ds_labels}
    fl = {(r["dialogue_id"], r["turn_idx"]): r["label"] for r in fl_labels}
    gold = []
    disagreements = []
    for r in ev_rows:
        k = (r["dialogue_id"], r["turn_idx"])
        a = ds.get(k)
        b = fl.get(k)
        qf = bc = None
        # question_form 仲裁
        if a and b and a["question_form"] == b["question_form"]:
            qf = a["question_form"]
        else:
            # 分歧：词法规则兜底（option/imperative/wh 有明确词法特征）
            qf = pre_question_form(r["doctor_utt"])
            disagreements.append({
                "dialogue_id": k[0], "turn_idx": k[1], "dim": "question_form",
                "ds": (a or {}).get("question_form"), "flash": (b or {}).get("question_form"),
                "adjudicated": qf, "doctor_utt": r["doctor_utt"],
                "prev": r.get("prev_patient_utt"),
                "note": "分歧，词法规则兜底",
            })
        # back_chunk 仲裁（语义强，deepseek 更可靠）
        if a and b and a["back_chunk"] == b["back_chunk"]:
            bc = a["back_chunk"]
        else:
            bc = (a or {}).get("back_chunk", "0") if a else "0"
            disagreements.append({
                "dialogue_id": k[0], "turn_idx": k[1], "dim": "back_chunk",
                "ds": (a or {}).get("back_chunk"), "flash": (b or {}).get("back_chunk"),
                "adjudicated": bc, "doctor_utt": r["doctor_utt"],
                "prev": r.get("prev_patient_utt"),
                "note": "分歧，采纳 deepseek（back_chunk 依赖语义复述判断）",
            })
        gold.append({
            "dialogue_id": k[0], "turn_idx": k[1],
            "doctor_utt": r["doctor_utt"],
            "prev_patient_utt": r.get("prev_patient_utt"),
            "label": {"question_form": qf, "back_chunk": bc},
        })
    return gold, disagreements


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("annot", help="data/annot_all_flash.jsonl")
    ap.add_argument("--out", default="outputs/m3_2")
    ap.add_argument("--sample-seed", type=int, default=12345)
    ap.add_argument("--n-per-class", type=int, default=25)
    args = ap.parse_args()

    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)

    rows = [json.loads(l) for l in open(args.annot, encoding="utf-8")]
    # 只保留有 doctor_utt 且 openness 合法的（排除 n/a 脏值）
    rows = [r for r in rows if r.get("doctor_utt") and r.get("openness") in ("open", "semi", "closed")]

    # 词法预判分层池
    pools = {"yesno": [], "wh": [], "option": [], "imperative": []}
    bc_pool = []
    for r in rows:
        pools[pre_question_form(r["doctor_utt"])].append(r)
        if pre_back_chunk(r["doctor_utt"]) and r.get("prev_patient_utt"):
            bc_pool.append(r)

    import random
    rng = random.Random(args.sample_seed)

    def sample(pool, n):
        return rng.sample(pool, min(n, len(pool)))

    picked = []
    for cls in ("yesno", "wh", "option", "imperative"):
        picked += sample(pools[cls], args.n_per_class)
    # 强制纳入 back_chunk 候选（语料稀有）
    picked += sample(bc_pool, 25)

    # 去重
    seen = set()
    merged = []
    for r in picked:
        k = (r["dialogue_id"], r["turn_idx"])
        if k not in seen:
            seen.add(k)
            merged.append(r)

    print(f"评测集 {len(merged)} 条（强制分层 + back_chunk 候选）")
    print("词法预判分布:", Counter(pre_question_form(r["doctor_utt"]) for r in merged))

    ev_records = [{
        "dialogue_id": r["dialogue_id"], "turn_idx": r["turn_idx"],
        "doctor_utt": r["doctor_utt"], "prev_patient_utt": r.get("prev_patient_utt"),
    } for r in merged]

    # 双源标注
    print("标注源 1：deepseek-chat ...")
    ds_client = OpenAI(api_key=os.getenv("DEEPSEEK_API_KEY"),
                       base_url="https://api.deepseek.com/v1")
    ds_labels = label_with(ds_client, "deepseek-chat", ev_records, "deepseek-chat")

    print("标注源 2：qwen-flash ...")
    fl_client = OpenAI(api_key=os.getenv("QWEN_API_KEY"),
                       base_url="https://dashscope.aliyuncs.com/compatible-mode/v1")
    fl_labels = label_with(fl_client, "qwen-flash", ev_records, "qwen-flash")

    # 仲裁
    gold, disagreements = adjudicate(ev_records, ds_labels, fl_labels)

    # 两源原始一致率
    inter = {"question_form": 0, "back_chunk": 0}
    inter_n = {"question_form": 0, "back_chunk": 0}
    for r in ev_records:
        k = (r["dialogue_id"], r["turn_idx"])
        a = {(x["dialogue_id"], x["turn_idx"]): x["label"] for x in ds_labels}.get(k)
        b = {(x["dialogue_id"], x["turn_idx"]): x["label"] for x in fl_labels}.get(k)
        if a and b:
            inter_n["question_form"] += 1
            inter["question_form"] += (a["question_form"] == b["question_form"])
            inter_n["back_chunk"] += 1
            inter["back_chunk"] += (a["back_chunk"] == b["back_chunk"])

    # 落盘
    with open(outdir / "eval_set.jsonl", "w", encoding="utf-8") as f:
        for r in ev_records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(outdir / "label_deepseek.jsonl", "w", encoding="utf-8") as f:
        for r in ds_labels:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(outdir / "label_qwenflash.jsonl", "w", encoding="utf-8") as f:
        for r in fl_labels:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(outdir / "gold_labels.jsonl", "w", encoding="utf-8") as f:
        for r in gold:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(outdir / "disagreements.json", "w", encoding="utf-8") as f:
        json.dump(disagreements, f, ensure_ascii=False, indent=2)
    with open(outdir / "inter_model_agreement.json", "w", encoding="utf-8") as f:
        json.dump({k: {"agree": inter[k], "total": inter_n[k],
                       "rate": inter[k] / inter_n[k] if inter_n[k] else None}
                   for k in inter}, f, ensure_ascii=False, indent=2)

    print("两源原始一致率:")
    for k in inter:
        print(f"  {k}: {inter[k]}/{inter_n[k]} = "
              f"{inter[k]/inter_n[k]:.1%}" if inter_n[k] else f"  {k}: n/a")
    print("仲裁后真值分布:")
    qf_dist = Counter(g["label"]["question_form"] for g in gold)
    bc_dist = Counter(g["label"]["back_chunk"] for g in gold)
    print("  question_form:", dict(qf_dist))
    print("  back_chunk:", dict(bc_dist))
    print(f"分歧项 {len(disagreements)} 条")
    print(f"评测集 {len(gold)} 条 -> {outdir}/gold_labels.jsonl")


if __name__ == "__main__":
    main()
