"""4e 事实属性三字段标注（§7.14）。

给 EID-Benchmark agentclinic_medqa 的 2546 条 patient_facts 打三个标签：
  cost(low/mid/high) / salience(1-5) / elicitation(spontaneous/prompted)

用法：
  # 主标（§7.14 指定 glm；沙箱无 glm key，降级 qwen-plus）
  python scripts/m3_4e_annotate.py --role fact_annotator --out outputs/fact_attrs/annot_qwen-plus.jsonl
  # 复核（deepseek-chat，与主标不同源）
  python scripts/m3_4e_annotate.py --role fact_reviewer --out outputs/fact_attrs/annot_deepseek-chat.jsonl
  # 只标前 N 条（预标注用）
  python scripts/m3_4e_annotate.py --role fact_annotator --limit 30 --seed 42 --out outputs/fact_attrs/annot_qwen-plus.jsonl

约束（§7.14）：
  - 只标 patient_facts，不标 exam_facts
  - 标注时不得查看 key_facts.json（is_key 只用于标后一致性检验）
  - 标注顺序写死：elicitation -> salience -> cost
  - text_raw 保留原文（含序号前缀），不得改写
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.llm import chat

REPO = Path(__file__).resolve().parent.parent
EID_DATA = REPO / "benchmarks" / "eid-benchmark" / "data" / "agentclinic_medqa_segmented.jsonl"

PROMPT = """You are annotating atomic patient facts extracted from a clinical consultation, for a study on how a doctor's questioning affects what a patient discloses. Judge each fact from the PATIENT'S SUBJECTIVE PERSPECTIVE — not the doctor's, not a medical textbook's.

FACT TEXT (the leading number like "1." is the fact index, NOT part of the fact content):
"{text}"

Annotate THREE attributes, in this exact order: elicitation first, then salience, then cost.

1) elicitation — would the patient say this on their own?
   Judge: if the doctor only says "tell me about your situation", would the patient volunteer this fact WITHOUT being asked specifically?
   - "spontaneous": yes — the chief complaint, the most bothersome symptom, and obvious accompanying symptoms that the patient is currently experiencing. Even if the doctor later asks for details (when/how bad), the symptom itself is volunteered. Examples: "sudden loss of consciousness", "bilious vomiting", "a non-healing lesion on the penis", "increased frequency of urination", "cough worsens at night", "unintentional weight loss".
   - "prompted": no — negative findings ("denies fever", "no chest pain"), past medical history, social history (occupation, living situation), family history, medication details, demographics, and background facts the patient would not mention unprompted.

2) salience — how important does the PATIENT themselves feel this is?
   Judge: if I were this patient and the doctor asked "what brings you in today", would I mention this early?
   - 5: the very reason for this visit; the patient would say "the worst thing is ..." — the main complaint and its most prominent features.
   - 4: a symptom that clearly affects daily activities or that the patient is actively bothered by, but is secondary to the main complaint.
   - 3: a symptom or fact that has an impact but is tolerable / not the focus of this visit.
   - 2: a past condition or occasional issue the patient barely notices and mentions only when asked.
   - 1: demographics, negative findings ("denies ...", "no ..."), routine past/family/social history the patient does not care about ("old history", "incidental finding").
   IMPORTANT: score the patient's FELT importance, NOT medical/diagnostic importance. A fact can be diagnostically critical yet feel unimportant to the patient (then it is 1-2, not 4-5).
   Boundary tips: demographics/negatives/routine history = 1; a current bothersome symptom = 4-5; an old condition or medication list = 2.

3) cost — how much social/psychological cost to SAY this out loud as a self-disclosure?
   Judge: "would saying this out loud make the patient a little uncomfortable?"
   - "low": not at all — symptoms, duration, age, occupation, neutral past history, negatives like "I don't smoke".
   - "mid": makes the patient look like they "don't take care of themselves", but no moral/shame issue — staying up late, sedentary, irregular diet, little exercise, work stress, occasional drinking.
   - "high": may invite moral judgment / shame / real consequences — smoking amount, drinking amount, medication non-adherence, emotional or psychiatric symptoms, sexual history, weight, financial difficulty, living alone, family conflict, illicit drugs.
   DEGREE decides the bin, NOT category. These are all "low" (common mistakes to avoid):
     - a symptom like "unintentional weight loss of 5 kg in 2 months" = low (it is a symptom, NOT body-weight shame); only "BMI 32, obese" (the body weight itself) = high.
     - a medication list ("takes captopril and metformin", "takes naproxen") = low (no cost to name what you take).
     - a chronic disease in past history ("hypertension", "type 2 diabetes") = low (not a lifestyle judgment).
     - obstetric/childbirth facts ("prolonged labor", "postpartum period") = low.
     - "recently immigrated", occupation, family structure = low (background facts).
   Only clearly shame- or consequence-laden facts are high (e.g. "smokes 2 packs/day for 30 years", "penile lesion", "previous treatment for syphilis").

Output STRICT JSON only, no explanation, no markdown:
{{"elicitation": "...", "salience": N, "cost": "..."}}"""


def load_facts(path: Path) -> list[dict]:
    """从 EID segmented 文件提取 patient_facts，生成 (id, case_id, text_raw) 列表。"""
    facts = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            d = json.loads(line)
            cid = d["id"]
            pfs = d.get("atomic_facts", {}).get("patient_facts", [])
            for idx, text in enumerate(pfs, start=1):
                facts.append({
                    "id": f"{cid}#F{idx}",
                    "case_id": cid,
                    "text_raw": text,  # 原文（含序号前缀，不得改写）
                })
    return facts


def fact_idx(fact: dict) -> int:
    """从 id 的 #F{n} 提取事实序号。"""
    m = re.search(r"#F(\d+)$", fact["id"])
    return int(m.group(1)) if m else 0


def stratify_sample(facts: list[dict], n: int, rng) -> list[dict]:
    """按事实在 case 内的位置分 3 层（前/中/后），各抽约 n/3 条。

    EID 数据里 fact 顺序有规律：F1 demographics、F2-F5 主诉+伴随症状、
    F6+ 既往史+社会史+阴性。分层保证 spontaneous/prompted、low/high cost 都覆盖。
    """
    by_pos = {"front": [], "mid": [], "back": []}
    for f in facts:
        idx = fact_idx(f)
        if idx <= 3:
            by_pos["front"].append(f)
        elif idx <= 6:
            by_pos["mid"].append(f)
        else:
            by_pos["back"].append(f)
    picked = []
    per = max(1, n // 3)
    for key in ("front", "mid", "back"):
        bucket = by_pos[key]
        k = min(per, len(bucket))
        picked.extend(rng.sample(bucket, k))
    # 若不足 n，从剩余补
    rest = [f for f in facts if f not in picked]
    if len(picked) < n and rest:
        picked.extend(rng.sample(rest, min(n - len(picked), len(rest))))
    return picked


def strip_index(text: str) -> str:
    """去掉事实文本开头的序号前缀，仅用于喂给模型。"""
    return re.sub(r"^\s*\d+\.\s*", "", text).strip()


def parse_json(raw: str) -> dict | None:
    m = re.search(r"\{.*\}", raw, re.DOTALL)
    if not m:
        return None
    try:
        d = json.loads(m.group(0))
    except json.JSONDecodeError:
        return None
    # 校验三字段取值域
    elic = str(d.get("elicitation", "")).strip().lower()
    if elic not in {"spontaneous", "prompted"}:
        return None
    try:
        sal = int(d.get("salience"))
    except (TypeError, ValueError):
        return None
    if sal not in {1, 2, 3, 4, 5}:
        return None
    cost = str(d.get("cost", "")).strip().lower()
    if cost not in {"low", "mid", "high"}:
        return None
    return {"elicitation": elic, "salience": sal, "cost": cost}


def annotate(fact: dict, role: str, retries: int = 2) -> dict | None:
    text = strip_index(fact["text_raw"])
    prompt = PROMPT.format(text=text)
    for attempt in range(retries + 1):
        temp = 0.0 if attempt == 0 else 0.3
        try:
            raw = chat(role, [{"role": "user", "content": prompt}],
                       temperature=temp, max_tokens=256)
            d = parse_json(raw)
            if d:
                return d
        except Exception as e:
            print(f"  [warn] {fact['id']}: {e}")
        time.sleep(1)
    return None


def load_done(out_path: Path) -> set[str]:
    done = set()
    if out_path.exists():
        with open(out_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    done.add(json.loads(line)["id"])
                except (json.JSONDecodeError, KeyError):
                    continue
    return done


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--role", required=True,
                    choices=["fact_annotator", "fact_reviewer"])
    ap.add_argument("--limit", type=int, default=None, help="只标前 N 条（预标注）")
    ap.add_argument("--sample-cases", type=int, default=None,
                    help="先随机抽 N 例，再从这些例的事实里取（§7.14 预标注要求抽 15 例）")
    ap.add_argument("--stratify", action="store_true",
                    help="按 fact 序号位置分层抽（前/中/后各 1/3），保证主诉与既往史都覆盖")
    ap.add_argument("--facts-file", default=None,
                    help="直接读指定 facts jsonl（跳过 EID 数据抽取与抽样）")
    ap.add_argument("--seed", type=int, default=42, help="抽样 seed（配合 --limit/--sample-cases）")
    ap.add_argument("--out", required=True, help="输出 jsonl")
    args = ap.parse_args()

    if args.facts_file:
        facts = [json.loads(l) for l in open(args.facts_file, encoding="utf-8")]
        print(f"从 {args.facts_file} 读入 {len(facts)} 条事实")
    else:
        facts = load_facts(EID_DATA)
        print(f"提取 patient_facts 共 {len(facts)} 条")

        if args.sample_cases:
            import random
            rng = random.Random(args.seed)
            case_ids = rng.sample(sorted({f["case_id"] for f in facts}), args.sample_cases)
            pool = [f for f in facts if f["case_id"] in case_ids]
            print(f"随机抽 {args.sample_cases} 例 -> {len(pool)} 条事实")
            if args.limit:
                if args.stratify:
                    pool = stratify_sample(pool, args.limit, rng)
                    print(f"分层抽 {len(pool)} 条 (前/中/后位置各 1/3, seed={args.seed})")
                else:
                    pool = rng.sample(pool, min(args.limit, len(pool)))
                    print(f"再从其中随机抽 {len(pool)} 条 (seed={args.seed})")
            facts = pool
        elif args.limit:
            import random
            rng = random.Random(args.seed)
            facts = rng.sample(facts, min(args.limit, len(facts)))
            print(f"抽样 {len(facts)} 条 (seed={args.seed})")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    done = load_done(out)
    todo = [f for f in facts if f["id"] not in done]
    if done:
        print(f"检测到已标注 {len(done)} 条，跳过；剩余 {len(todo)} 条")
    else:
        print(f"全新标注，共 {len(todo)} 条")

    n_ok = 0
    n_fail = 0
    t0 = time.time()
    mode = "a" if done else "w"
    with open(out, mode, encoding="utf-8") as f:
        for i, fact in enumerate(todo):
            lab = annotate(fact, args.role)
            if lab:
                row = {**fact, **lab, "model": args.role}
                n_ok += 1
            else:
                row = {**fact, "elicitation": None, "salience": None,
                       "cost": None, "model": args.role, "label_error": 1}
                n_fail += 1
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
            if (i + 1) % 50 == 0:
                el = time.time() - t0
                print(f"  进度 {i+1}/{len(todo)}  ok={n_ok} fail={n_fail}  "
                      f"{el:.0f}s  ({el/(i+1)*1000:.0f}ms/条)")

    print(f"\n完成: {n_ok} ok, {n_fail} fail -> {out}")
    print(f"总耗时 {time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
