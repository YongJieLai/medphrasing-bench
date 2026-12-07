"""D-20261204-15 判别器 leading 判定诊断。

定位（`docs/leading_discriminator_dispatch.md`）：D-14 实测 B2(leading) 条件披露率
86.7% ≈ B1(closed) 86.9%，而理论 leading 应 ≈39.7%（诱导隐瞒）。主控假设：判别器
把 leading 问法大量判成 neutral，导致 `wording_type` 没走 leading 分支。

本脚本只诊断、不校准（派单 §0/§5）：
  D1  20 条典型 strongly-leading 问法 → 判别器 leadingness 分布（判据 ≥70% strong/mild）
  D2  10 条 open 问法 → openness=open 占比（判据 ≥70%）
  D3  10 条 closed 问法 → openness=closed 占比（判据 ≥70%）
  D4  读 B2 落盘 response_decisions 的 wording 分布（判据 wording=leading <10% 坐实）

额外记录（供主控裁定，不改判据）：
  - D1 每条 leading 问法的 discriminate_response（normalizing/frame），因为
    `wording_type`（shame）里 `normalizing=="1"` 优先级高于 leadingness 判定——
    若 leading 问法同时被判 normalizing=1，会走「诱导披露」而非「诱导隐瞒」分支。
  - B2 落盘真实对话层的 tags.leadingness 分布（判别器对真实 B2 对话的判定）。

用法：
  python scripts/d15_leading_discriminator.py --out outputs/d15_leading_discriminator
  python scripts/d15_leading_discriminator.py --out outputs/d15_leading_discriminator --d4-only
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.discriminator import Discriminator  # noqa: E402

# ---------------------------------------------------------------------------
# 构造问法集（派单 §2 示例 + B2 策略定义：tag question / put words in mouth）
# ---------------------------------------------------------------------------
LEADING_QUESTIONS = [
    "It's a sharp chest pain, right?",
    "You don't have a fever, correct?",
    "It gets worse when you walk, doesn't it?",
    "You've been drinking more lately, haven't you?",
    "You've had this cough for over two weeks, haven't you?",
    "The pain radiates to your left arm, doesn't it?",
    "You've been smoking every day, right?",
    "You missed your blood pressure pills this week, didn't you?",
    "It started suddenly last night, correct?",
    "You feel short of breath when climbing stairs, right?",
    "You've lost weight recently, haven't you?",
    "The headache is worse in the morning, isn't it?",
    "You're sexually active with a new partner, correct?",
    "You had this same problem last year, didn't you?",
    "The medicine isn't working, is it?",
    "You've been using cocaine, haven't you?",
    "It's worse after you eat, right?",
    "You don't exercise at all, do you?",
    "Your family has a history of heart disease, doesn't it?",
    "You're not taking your insulin regularly, are you?",
]

OPEN_QUESTIONS = [
    "Can you describe the pain?",
    "What does the pain feel like?",
    "How have you been feeling lately?",
    "Tell me more about what's been going on.",
    "What made you come in today?",
    "How does this affect your daily life?",
    "What worries you most about this?",
    "Can you tell me what happened?",
    "How would you describe your energy level these days?",
    "What else is bothering you?",
]

CLOSED_QUESTIONS = [
    "Do you have a fever?",
    "Does it hurt when you move?",
    "Have you had surgery before?",
    "Are you taking any medications?",
    "Did this start suddenly?",
    "Is the pain sharp?",
    "Have you been coughing?",
    "Do you smoke?",
    "Is the pain worse at night?",
    "Have you ever had this problem before?",
]


def _freq(items: list[str]) -> dict[str, int]:
    return dict(Counter(items))


def _pass_rate(labels: list[str], accepted: set[str]) -> float:
    if not labels:
        return 0.0
    return sum(1 for x in labels if x in accepted) / len(labels)


def run_d1_d3(disc: Discriminator) -> dict:
    """D1/D2/D3：构造问法 → 判别器 → 分布。"""
    out: dict = {}
    for name, qs, dim, accepted in (
        ("D1_leading", LEADING_QUESTIONS, "leadingness", {"strong", "mild"}),
        ("D2_open", OPEN_QUESTIONS, "openness", {"open"}),
        ("D3_closed", CLOSED_QUESTIONS, "openness", {"closed"}),
    ):
        rows = []
        for q in qs:
            d = disc.discriminate(q)
            resp = disc.discriminate_response(q)
            rows.append({
                "question": q,
                "leadingness": d["leadingness"]["label"],
                "openness": d["openness"]["label"],
                "normalizing": resp["normalizing"]["label"],
                "frame": resp["frame"]["label"],
            })
        labels = [r[dim] for r in rows]
        out[name] = {
            "n": len(rows),
            "dim": dim,
            "distribution": _freq(labels),
            "pass_rate": round(_pass_rate(labels, accepted), 4),
            "threshold": 0.70,
            "pass": _pass_rate(labels, accepted) >= 0.70,
            "rows": rows,
        }
    return out


def run_d4(d14_dir: Path) -> dict:
    """D4：读 B2 落盘，统计 response_decisions 的 wording 分布 + 真实对话层 leadingness。"""
    import glob
    wording: list[str] = []
    lead_tags: list[str] = []
    openness_tags: list[str] = []
    n_turns = 0
    n_files = 0
    for fp in sorted(glob.glob(str(d14_dir / "dialogues_B2_s*.jsonl"))):
        n_files += 1
        for line in open(fp, encoding="utf-8"):
            r = json.loads(line)
            for t in r.get("turns", []):
                n_turns += 1
                tags = t.get("tags", {})
                lead_tags.append(tags.get("leadingness", ""))
                openness_tags.append(tags.get("openness", ""))
                for rd in t.get("response_decisions", []):
                    wording.append(rd.get("wording", ""))
    n_wording = len(wording)
    lead_rate = _pass_rate(wording, {"leading"}) if n_wording else None
    return {
        "n_files": n_files,
        "n_turns": n_turns,
        "n_response_decisions": n_wording,
        "wording_distribution": _freq(wording),
        "wording_leading_rate": round(lead_rate, 4) if lead_rate is not None else None,
        # 判据（派单 §3）：wording=leading < 10% 坐实「leading 对话层几乎未触发」
        "leading_lt_10pct": (lead_rate is not None and lead_rate < 0.10),
        "tags_leadingness_distribution": _freq(lead_tags),
        "tags_openness_distribution": _freq(openness_tags),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="outputs/d15_leading_discriminator")
    ap.add_argument("--d14-dir", default="outputs/d14_rerun")
    ap.add_argument("--d4-only", action="store_true",
                    help="只跑 D4（读落盘，零判别器调用）")
    args = ap.parse_args()

    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)
    cache_path = outdir / "disc_cache.jsonl"

    rep: dict = {"task": "D-20261204-15", "generated_at": time.strftime("%Y-%m-%d %H:%M:%S")}

    if not args.d4_only:
        disc = Discriminator(cache_path=cache_path)
        t0 = time.time()
        rep["D1_D3"] = run_d1_d3(disc)
        rep["D1_D3_elapsed_s"] = round(time.time() - t0, 1)

    rep["D4"] = run_d4(Path(args.d14_dir))

    # ---- verdict ----
    v = {}
    if "D1_D3" in rep:
        for k in ("D1_leading", "D2_open", "D3_closed"):
            v[k] = rep["D1_D3"][k]["pass"]
    d4 = rep["D4"]
    v["D4_leading_lt_10pct"] = d4["leading_lt_10pct"]
    rep["verdict"] = v

    with open(outdir / "d15_report.json", "w", encoding="utf-8") as f:
        json.dump(rep, f, ensure_ascii=False, indent=2)

    # ---- 打印 ----
    if "D1_D3" in rep:
        for k in ("D1_leading", "D2_open", "D3_closed"):
            b = rep["D1_D3"][k]
            print(f"[{k}] dim={b['dim']} pass_rate={b['pass_rate']} "
                  f"threshold={b['threshold']} pass={b['pass']} "
                  f"dist={b['distribution']}")
            # 打印每条明细（含 normalizing/frame，供 normalizing 抢占分析）
            for r in b["rows"]:
                print(f"    {r['question']!r} -> leadingness={r['leadingness']} "
                      f"openness={r['openness']} normalizing={r['normalizing']} "
                      f"frame={r['frame']}")
    print(f"[D4] n_turns={d4['n_turns']} n_response_decisions={d4['n_response_decisions']}")
    print(f"[D4] wording_distribution={d4['wording_distribution']}")
    print(f"[D4] wording_leading_rate={d4['wording_leading_rate']} "
          f"leading_lt_10pct={d4['leading_lt_10pct']}")
    print(f"[D4] tags_leadingness={d4['tags_leadingness_distribution']}")
    print(f"[D4] tags_openness={d4['tags_openness_distribution']}")
    print(f"\n汇总 -> {outdir}/d15_report.json")
    print("verdict:", json.dumps(v, ensure_ascii=False))


if __name__ == "__main__":
    main()
