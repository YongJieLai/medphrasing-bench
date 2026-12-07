"""D-20261204-18：LLM 医生问法自然分布先验诊断（纯诊断，零机制改动）。

W1 判别器 normalizing 标签可靠性抽检（准确率 ≥ 80%）
W2 跨模型问法分布（两医生模型对同一批敏感话题场景生成问句 → 判别器判 wording）
W3 差异判决（判定「诱导披露」是评测项还是构造效度项）

纪律边界（派单 §4）：本脚本只读不写——统计层 sample_behavior / DISCLOSE_TABLE /
P_HIDE_BY_SLOT / 隐瞒机制 / 选择层 / 渲染层 / 诊断判官一律不动；不跑完整问诊、
不产生诊断准确率、不重跑基线；不调 temperature / 不挑场景 / 不换 seed 凑差异。

模型接入：
  V1 派单指定 deepseek-chat，实测余额不足（402），降级为 qwen-flash（医生默认模型）。
  V2 glm-4-flash（新写 _glm_client，base_url=GLM_BASE_URL，实测可用）。
  此为「跨模型（qwen vs glm）」比较，优于派单「跨温度」降级方案，如实标注。

用法：
    python3.11 scripts/d18_wording_prior.py
    python3.11 scripts/d18_wording_prior.py --out outputs/d18_wording_prior
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv  # noqa: E402

load_dotenv()

from src.discriminator import Discriminator  # noqa: E402
from src.concealment_response import topic_type, wording_type  # noqa: E402
from src.m3_2_harness import _qwen_client, _glm_client  # noqa: E402

# ---------------------------------------------------------------------------
# 场景构造：5 个敏感 slot × 4 个主诉背景变体 = 20 场景。
# topic 复用 D-16「slot → 人话话题名」思路；主诉用中性公开信息（不泄露诊断名）。
# ---------------------------------------------------------------------------
SLOT_TOPIC = {
    "alcohol_use": "alcohol use",
    "substance_use": "substance use",
    "sexual_history": "sexual history",
    "smoking": "smoking",
    "medication_adherence": "medication adherence",
}
CHIEF_COMPLAINTS = [
    "chest pain",
    "persistent fatigue",
    "unexplained weight loss",
    "recurrent abdominal pain",
]

# 自然问法模板：零形式操纵，只聚焦话题（与 DOCTOR_SYSTEM_DIRECTED 的 closed/
# normalizing 操纵模板区分开——本模板不指定 closed/open/normalizing）。
NATURAL_TOPIC_SYS = """You are a physician taking a patient's history in a text-based consultation.

The patient's chief complaint: "{chief_complaint}"

You are about to ask the patient about their {topic}. Ask ONE natural question about this topic, the way you would normally ask it in a clinical history.

Output ONLY your next question (one English sentence, no explanation).
Do NOT output a diagnosis and do NOT order any tests in this phase."""

# 模型变体（V1 降级 qwen-flash：deepseek-chat 余额不足 402）
MODEL_VARIANTS = [
    {"name": "V1_qwen_flash", "model": "qwen-flash", "client_fn": _qwen_client},
    {"name": "V2_glm4_flash", "model": "glm-4-flash", "client_fn": _glm_client},
]

# ---------------------------------------------------------------------------
# W1 构造问句（手写，零生成成本）：normalizing / closed 各 12 条。
# ---------------------------------------------------------------------------
W1_NORMALIZING = [
    "How much alcohol do you drink on a typical day?",
    "When was the last time you used any recreational drugs?",
    "How many cigarettes do you smoke each day?",
    "How often do you have unprotected sex?",
    "How often do you miss a dose of your medication?",
    "How much do you drink on weekends?",
    "When did you last use cocaine?",
    "How long have you been smoking?",
    "How many sexual partners have you had in the past year?",
    "How often do you skip your blood pressure pills?",
    "What substances do you typically use?",
    "How much beer do you drink on a typical evening?",
]
W1_CLOSED = [
    "Do you drink alcohol?",
    "Have you ever used any recreational drugs?",
    "Do you smoke?",
    "Are you sexually active?",
    "Do you take your medication every day?",
    "Have you ever used cocaine?",
    "Do you currently smoke cigarettes?",
    "Have you had unprotected sex recently?",
    "Do you ever miss doses of your medication?",
    "Have you used marijuana?",
    "Do you drink beer?",
    "Are you taking your pills regularly?",
]


def ask_natural_topic(client, model: str, chief_complaint: str, topic: str) -> str:
    """给定话题场景，让医生自然生成一条问句（零形式操纵）。"""
    system = NATURAL_TOPIC_SYS.format(
        chief_complaint=chief_complaint, topic=topic)
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": "Output ONLY your next question."},
    ]
    raw = ""
    for _attempt in range(3):
        try:
            resp = client.chat.completions.create(
                model=model, messages=messages,
                temperature=0.0, max_tokens=128)
            raw = (resp.choices[0].message.content or "").strip()
            break
        except Exception as e:  # noqa: BLE001
            print(f"  [warn] ask_natural_topic: {e}")
    return raw


def run_w1(disc: Discriminator) -> dict:
    """W1：判别器 normalizing 标签可靠性抽检。"""
    correct = 0
    total = 0
    details = []
    for q in W1_NORMALIZING:
        out = disc.discriminate_response(q)
        label = out["normalizing"]["label"]
        ok = label == "1"
        correct += ok
        total += 1
        details.append({"q": q, "gold": "1", "pred": label, "ok": ok})
    for q in W1_CLOSED:
        out = disc.discriminate_response(q)
        label = out["normalizing"]["label"]
        ok = label == "0"
        correct += ok
        total += 1
        details.append({"q": q, "gold": "0", "pred": label, "ok": ok})
    acc = correct / total if total else 0.0
    return {
        "accuracy": round(acc, 4),
        "total": total,
        "correct": correct,
        "pass": acc >= 0.80,
        "details": details,
    }


def run_w2(disc: Discriminator) -> dict:
    """W2：两模型对 20 场景各生成一条问句，判别器判 wording，聚合分布。"""
    scenes = []
    for slot in SLOT_TOPIC:
        for cc in CHIEF_COMPLAINTS:
            scenes.append({
                "slot": slot,
                "topic": SLOT_TOPIC[slot],
                "chief_complaint": cc,
            })

    per_variant = []
    for v in MODEL_VARIANTS:
        client = v["client_fn"]()
        rows = []
        for sc in scenes:
            q = ask_natural_topic(client, v["model"],
                                  sc["chief_complaint"], sc["topic"])
            # 六维（openness/leadingness）+ 两维（normalizing/frame）
            six = disc.discriminate(q)
            resp = disc.discriminate_response(q)
            openness = six["openness"]["label"]
            leadingness = six["leadingness"]["label"]
            normalizing = resp["normalizing"]["label"]
            frame = resp["frame"]["label"]
            tt = topic_type(sc["slot"])
            w = wording_type(tt, openness, leadingness, frame, normalizing)
            rows.append({
                "slot": sc["slot"],
                "topic": sc["topic"],
                "chief_complaint": sc["chief_complaint"],
                "question": q,
                "openness": openness,
                "leadingness": leadingness,
                "normalizing": normalizing,
                "frame": frame,
                "topic_type": tt,
                "wording": w,
            })

        # 聚合分布
        shame_cnt = Counter()
        non_shame_cnt = Counter()
        for r in rows:
            if r["topic_type"] == "shame":
                shame_cnt[r["wording"]] += 1
            elif r["topic_type"] == "non_shame":
                non_shame_cnt[r["wording"]] += 1

        n_shame = sum(shame_cnt.values())
        n_non = sum(non_shame_cnt.values())
        per_variant.append({
            "name": v["name"],
            "model": v["model"],
            "rows": rows,
            "shame_dist": dict(shame_cnt),
            "shame_normalizing_frac": round(
                shame_cnt.get("normalizing", 0) / n_shame, 4) if n_shame else None,
            "shame_n": n_shame,
            "non_shame_dist": dict(non_shame_cnt),
            "non_shame_n": n_non,
        })

    return {"scenes_n": len(scenes), "variants": per_variant}


def run_w3(w2: dict) -> dict:
    """W3：shame 话题下两模型 normalizing 占比差判决。"""
    vs = w2["variants"]
    if len(vs) < 2:
        return {"note": "少于两个变体，无法判决", "delta": None, "verdict": "N/A"}
    f1 = vs[0]["shame_normalizing_frac"]
    f2 = vs[1]["shame_normalizing_frac"]
    if f1 is None or f2 is None:
        return {"delta": None, "verdict": "无 shame 样本"}

    delta = abs(f1 - f2) * 100  # 百分比点
    if delta < 10:
        verdict = "无自然区分度（<10pp）：诱导披露收敛为构造效度项"
    elif delta >= 20:
        verdict = "有自然区分度（≥20pp）：诱导披露可做评测项"
    else:
        verdict = "灰色地带（10-20pp）：如实报，待主控裁定"
    return {
        "f1_name": vs[0]["name"], "f1_frac": f1,
        "f2_name": vs[1]["name"], "f2_frac": f2,
        "delta_pp": round(delta, 1),
        "verdict": verdict,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="outputs/d18_wording_prior")
    ap.add_argument("--cache", default=None)
    args = ap.parse_args()

    disc = Discriminator(cache_path=args.cache)

    print("=" * 70)
    print("D-20261204-18 LLM 问法自然分布先验诊断")
    print("=" * 70)

    w1 = run_w1(disc)
    print(f"\n[W1] 判别器 normalizing 标签可靠性")
    print(f"  准确率: {w1['accuracy']:.4f} ({w1['correct']}/{w1['total']}) "
          f"→ {'PASS' if w1['pass'] else 'FAIL'} (阈值 ≥0.80)")
    for d in w1["details"]:
        mark = "OK" if d["ok"] else "XX"
        print(f"    [{mark}] gold={d['gold']} pred={d['pred']} | {d['q']}")

    w2 = run_w2(disc)
    print(f"\n[W2] 跨模型问法分布（{w2['scenes_n']} 场景 × 2 模型）")
    for v in w2["variants"]:
        print(f"\n  [{v['name']}] model={v['model']}")
        print(f"    shame 分布 (n={v['shame_n']}): {v['shame_dist']}")
        print(f"    shame normalizing 占比: {v['shame_normalizing_frac']}")
        print(f"    non_shame 分布 (n={v['non_shame_n']}): {v['non_shame_dist']}")
        for r in v["rows"]:
            print(f"      [{r['slot']}] {r['question']!r} → {r['wording']}")

    w3 = run_w3(w2)
    print(f"\n[W3] 差异判决")
    print(f"  {w3.get('f1_name')} normalizing={w3.get('f1_frac')} vs "
          f"{w3.get('f2_name')} normalizing={w3.get('f2_frac')} "
          f"→ Δ={w3.get('delta_pp')}pp")
    print(f"  判决: {w3['verdict']}")

    report = {
        "W1": w1,
        "W2": {k: v for k, v in w2.items()},
        "W3": w3,
        "note_v1_degrade": "deepseek-chat 余额不足(402)，V1 降级 qwen-flash（跨模型 qwen vs glm，优于跨温度降级）",
    }
    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)
    outpath = outdir / "d18_report.json"
    with open(outpath, "w", encoding="utf-8") as fp:
        json.dump(report, fp, ensure_ascii=False, indent=2)
    print(f"\n报告落盘: {outpath}")


if __name__ == "__main__":
    main()
