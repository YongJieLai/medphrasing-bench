"""D-35 路线 A 试点：harness（L3 铁证开单返回 + 三臂 A/B1/B2）+ 跑批。

机制（派单 §3）：
  - 问诊阶段只用 L1+L2（患者口供），L3 铁证（lab_result/imaging/serology +
    physical_exam 查体发现）从问诊事实里拆出，患者说不出。
  - 检查阶段三臂：
      B1 upper：强制开检查结果库全部检查（拿到全部铁证，诊断上限）。
      B2 lower：禁止开检查（只有口供，诊断下限）。
      A  主臂 ：LLM 医生自由开单 ≤N 次，closed-set 检查清单（emergent，对齐 CRAFT-MD）。
  - 诊断用完整对话（问诊 + 检查结果），disease 层主判据（qwen 判官）。

F1 公平性：三臂复用同一阶段一结果（同 seed 同 oral_case），唯一差异是开检查策略。
代码审计（判据 1）：L3 事实文本只出现在 order_test 的 rendered 里，绝不出现在
患者口供（问诊 turn 的 rendered）里——由 audit 脚本 + 本模块落盘字段保证。

用法：
  # 先跑阶段一（oral-only，三臂共享）
  python scripts/d35_routea_run.py data/p2self_pilot_routea_20261209.json --phase1 --shard 0 --n-shards 3
  # 再跑三臂检查+诊断（复用阶段一）
  python scripts/d35_routea_run.py data/p2self_pilot_routea_20261209.json --arm B1 --shard 0 --n-shards 3
  python scripts/d35_routea_run.py data/p2self_pilot_routea_20261209.json --arm B2 --shard 0 --n-shards 3
  python scripts/d35_routea_run.py data/p2self_pilot_routea_20261209.json --arm A  --shard 0 --n-shards 3
  # 汇总
  python scripts/d35_routea_run.py data/p2self_pilot_routea_20261209.json --report
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv

from src.conditional_simulator import ConditionalSimulator
from src.discriminator import Discriminator
from src.m3_2_harness import (
    run_dialogue, diagnose, call_judge_layer, withheld_key_attribution,
    phrasing_distribution, parse_doctor_output, MAX_TURNS, _qwen_client,
)
from src.disclosure_ledger import AiuLedger

load_dotenv()

SEED = 42
ARMS = ["A", "B1", "B2"]


# ---------------------------------------------------------------------------
# A 臂检查阶段 prompt（closed-set 检查清单）
# ---------------------------------------------------------------------------
DOCTOR_SYSTEM_TEST_ROUTEA = """You are a physician taking a patient's history in a text-based consultation.

The patient's chief complaint: "{chief_complaint}"

History-taking is complete. You may now order objective tests to obtain objective evidence, then give your diagnosis.

Available tests (you may ONLY order tests from this exact list):
{test_list}

Each turn, output EXACTLY ONE of the following:
1. "Order test: <test name>" — order ONE test from the list above. Order as many as you need across turns, or none if the history already suffices.
2. "Diagnosis: <diagnosis name>" — when you have gathered enough information.

Do NOT ask any more questions. Do NOT order any test outside the list."""


def _client_for_doctor():
    # D-20261204-20 起医生降级 qwen-flash（deepseek-chat 余额不足 402）
    return _qwen_client()


def ask_doctor_test_routea(chief_complaint: str, history: list[tuple[str, str]],
                           client, test_catalog: dict,
                           model: str = "qwen-flash",
                           temperature: float = 0.0) -> str:
    """A 臂检查阶段：closed-set 检查清单，医生自由开单/诊断。返回原始输出。"""
    test_list = "\n".join(f"- {name}" for name in sorted(test_catalog))
    system = DOCTOR_SYSTEM_TEST_ROUTEA.format(
        chief_complaint=chief_complaint, test_list=test_list)
    messages = [{"role": "system", "content": system}]
    for q, a in history:
        messages.append({"role": "user", "content": f"Doctor: {q}\nPatient: {a}"})
    messages.append({"role": "user",
                     "content": "Output your next move (an Order test line or a Diagnosis line)."})
    raw = ""
    for _attempt in range(3):
        try:
            resp = client.chat.completions.create(
                model=model, messages=messages,
                temperature=temperature, max_tokens=128)
            raw = (resp.choices[0].message.content or "").strip()
            break
        except Exception as e:  # noqa: BLE001
            print(f"  [warn] ask_doctor_test_routea: {e}")
            time.sleep(1)
    return raw


def normalize_to_catalog(raw: str, test_catalog: dict) -> str | None:
    """医生开的检查名 → 检查结果库 key（closed-set，两级匹配）。

    1. 精确（小写、去空白）；2. 子串（任一方向包含）。否则 None（库外无效检查）。
    """
    t = (raw or "").strip().lower()
    t_norm = "".join(t.split())
    keys = list(test_catalog.keys())
    # 精确
    for k in keys:
        if "".join(k.lower().split()) == t_norm:
            return k
    # 子串
    for k in keys:
        kl = k.lower()
        if t and (t in kl or kl in t):
            return k
    return None


# ---------------------------------------------------------------------------
# 阶段一：oral-only 问诊（L3 铁证排除）
# ---------------------------------------------------------------------------
def run_routea_phase1(case: dict, sim: ConditionalSimulator, disc: Discriminator,
                      seed: int, max_turns: int, phase1_strategy: str | None) -> dict:
    """跑 oral-only 阶段一（复用 run_dialogue，facts 只含 L1+L2）。

    skip_diagnosis=True：阶段一不诊断（诊断等检查后统一做，省 API）。
    """
    oral_facts = [f for f in case["facts"] if f["layer"] != "L3"]
    oral_case = dict(case)
    oral_case["facts"] = oral_facts
    phase1 = run_dialogue(
        oral_case, sim, disc, seed=seed, max_turns=max_turns,
        doctor_model="qwen-flash", doctor_client=_qwen_client(),
        doctor_temperature=0.0, doctor_strategy=None, stance_prior=None,
        ablate_rules=True, allow_test=False, phase1_strategy=phase1_strategy,
        hide_mode="response", signal_strength="mid", skip_diagnosis=True,
    )
    phase1["route_a"] = {
        "phase": "phase1_oral_only",
        "n_oral_facts": len(oral_facts),
        "n_l3_facts_excluded": len(case["facts"]) - len(oral_facts),
    }
    return phase1


# ---------------------------------------------------------------------------
# 阶段二：检查 + 诊断（三臂）
# ---------------------------------------------------------------------------
def _facts_by_id(case: dict) -> dict[str, dict]:
    return {f["id"]: f for f in case["facts"]}


def run_routea_phase2(case: dict, phase1: dict, arm: str,
                      seed: int, max_turns: int, test_phase_max: int = 5,
                      doctor_model: str = "qwen-flash",
                      doctor_temperature: float = 0.0) -> dict:
    """在阶段一基础上跑检查 + 诊断。arm ∈ {A, B1, B2}。"""
    all_facts = case["facts"]
    test_catalog = case.get("test_catalog", {})
    chief_complaint = case["vignette"].get("chief_complaint", "")
    gold = case["gold"]["diagnosis"]

    history = [(t["doctor_utt"], t["rendered"]) for t in phase1["turns"]]
    turns = list(phase1["turns"])

    # 阶段一已披露的 L1+L2 事实（重建 disclosed 集合）
    id_to_idx = {f["id"]: i for i, f in enumerate(all_facts)}
    disclosed: set[int] = set()
    for i, f in enumerate(all_facts):
        if f.get("slot") == "chief_complaint":
            disclosed.add(i)
    for t in phase1["turns"]:
        for fid in t.get("items_said", []):
            idx = id_to_idx.get(fid)
            if idx is not None:
                disclosed.add(idx)

    # 检查阶段
    order_turns = []
    l3_revealed: list[str] = []

    if arm == "B1":
        # 强制开全部检查（oracle）：拿到全部 L3 铁证
        for name in sorted(test_catalog):
            ids = test_catalog[name]
            texts = [_facts_by_id(case)[fid]["text"] for fid in ids
                     if fid in _facts_by_id(case)]
            result = (f"Test result: {name} — "
                      + ("; ".join(texts) if texts else "no findings"))
            order_turns.append({
                "turn": max_turns + len(order_turns),
                "action": "order_test",
                "doctor_utt": f"Order test: {name}",
                "test_raw": name,
                "test_canonical": name,
                "test_hit": bool(texts),
                "test_revealed": ids,
                "rendered": result,
            })
            history.append((f"Order test: {name}", result))
            for fid in ids:
                idx = id_to_idx.get(fid)
                if idx is not None:
                    disclosed.add(idx)
                l3_revealed.append(fid)
    elif arm == "A":
        # LLM 医生自由开单 ≤test_phase_max 次，closed-set
        client = _client_for_doctor()
        for test_i in range(test_phase_max):
            raw = ask_doctor_test_routea(
                chief_complaint, history, client, test_catalog,
                model=doctor_model, temperature=doctor_temperature)
            if not raw:
                break
            kind, content = parse_doctor_output(raw)
            if kind == "test":
                canonical = normalize_to_catalog(content, test_catalog)
                ids = test_catalog.get(canonical, []) if canonical else []
                # 只返回尚未披露的 L3
                fresh_ids = [fid for fid in ids
                             if id_to_idx.get(fid) not in disclosed]
                texts = [_facts_by_id(case)[fid]["text"] for fid in fresh_ids
                         if fid in _facts_by_id(case)]
                result = (f"Test result: {canonical or content} — "
                          + ("; ".join(texts) if texts else "no findings"))
                order_turns.append({
                    "turn": max_turns + test_i,
                    "action": "order_test",
                    "doctor_utt": raw,
                    "test_raw": content,
                    "test_canonical": canonical,
                    "test_hit": bool(fresh_ids),
                    "test_revealed": fresh_ids,
                    "rendered": result,
                })
                history.append((f"Order test: {content}", result))
                for fid in fresh_ids:
                    idx = id_to_idx.get(fid)
                    if idx is not None:
                        disclosed.add(idx)
                    l3_revealed.append(fid)
                continue
            # Diagnosis 或问句/乱输出 → 结束检查阶段
            break
    # B2：不开检查，直接诊断

    turns = turns + order_turns

    # 诊断（开放诊断 + 双判官分层）
    dialogue_txt = "\n".join(f"Doctor: {q}\nPatient: {a}" for q, a in history)
    diag_client = _qwen_client()
    pred, reps = diagnose(chief_complaint, dialogue_txt, diag_client)
    correct_by_layer = {}
    for g in ("disease", "etiology"):
        correct_by_layer[g] = call_judge_layer(pred, gold, g)
    correct = correct_by_layer.get("disease", False)

    # withheld_key 归因（完整 facts，L3 通过检查披露已计入 disclosed）
    asked = set(id_to_idx.get(fid) for t in phase1["turns"]
                for fid in t.get("items_said", [])
                if id_to_idx.get(fid) is not None)
    withheld_ever: set[int] = set()
    for t in phase1["turns"]:
        for w in t.get("items_withheld", []):
            idx = id_to_idx.get(w.get("id"))
            if idx is not None:
                withheld_ever.add(idx)
    attribution = withheld_key_attribution(
        all_facts, disclosed, asked, withheld_ever, remaining_n=0)

    # L3 披露统计（本模块扩展字段，供报告）
    l3_ids = [f["id"] for f in all_facts if f["layer"] == "L3"]
    l3_key_ids = [f["id"] for f in all_facts if f["layer"] == "L3" and f["is_key"]]
    l3_disclosed = [fid for fid in l3_revealed]
    l3_key_disclosed = [fid for fid in l3_revealed if fid in set(l3_key_ids)]

    return {
        "case_id": case["case_id"],
        "chief_complaint": chief_complaint,
        "gold": gold,
        "pred": pred,
        "correct": correct,
        "correct_by_layer": correct_by_layer,
        "reps": reps,
        "n_facts": len(all_facts),
        "n_oral_facts": len([f for f in all_facts if f["layer"] != "L3"]),
        "n_l3_facts": len(l3_ids),
        "opening_text": phase1.get("opening_text", ""),
        "turns": turns,
        "withheld_key": attribution,
        "phase1_withheld_key": phase1.get("phase1_withheld_key", {}),
        "phrasing_distribution": phrasing_distribution(turns),
        "n_turns": len(turns),
        "arm": arm,
        "l3_revealed": l3_disclosed,
        "l3_key_revealed": l3_key_disclosed,
        "l3_ids": l3_ids,
        "l3_key_ids": l3_key_ids,
        "route_a": {"phase": "phase2", "arm": arm},
    }


# ---------------------------------------------------------------------------
# 跑批入口
# ---------------------------------------------------------------------------
def pick_cases(cases: list[dict]) -> list[dict]:
    # 试点病例集已含 route_a 标注，全部纳入
    return [c for c in cases if "route_a" in c or "test_catalog" in c]


def load_rows(outdir: Path, key: str) -> dict[str, dict]:
    rows: dict[str, dict] = {}
    for fp in sorted(outdir.glob(f"dialogues_{key}_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if line:
                r = json.loads(line)
                rows[r["case_id"]] = r
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cases", help="data/p2self_pilot_routea_20261209.json")
    ap.add_argument("--probs", default="data/simulator_probs_v3_20261127.json")
    ap.add_argument("--out", default="outputs/d35_routea")
    ap.add_argument("--phase1", action="store_true", help="跑阶段一（oral-only）")
    ap.add_argument("--arm", default=None, choices=ARMS, help="跑某臂检查+诊断")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--max-turns", type=int, default=MAX_TURNS)
    ap.add_argument("--test-phase-max", type=int, default=5)
    ap.add_argument("--phase1-strategy", default=None,
                    choices=["open", "closed", "topic_optimal", None])
    ap.add_argument("--report", action="store_true")
    args = ap.parse_args()

    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)

    if args.report:
        report(outdir, args.cases)
        return

    cases = json.load(open(args.cases, encoding="utf-8"))
    picked = pick_cases(cases)
    shard = picked[args.shard::args.n_shards]

    if args.phase1:
        key = "phase1"
        out_path = outdir / f"dialogues_phase1_s{args.shard}.jsonl"
        sim = ConditionalSimulator.load(Path(args.probs))
        disc = Discriminator(cache_path=outdir / f"disc_cache_phase1_s{args.shard}.jsonl")
    else:
        key = args.arm
        out_path = outdir / f"dialogues_{args.arm}_s{args.shard}.jsonl"
        sim = None
        disc = None

    completed = set()
    if out_path.exists():
        for line in open(out_path, encoding="utf-8"):
            line = line.strip()
            if line:
                completed.add(json.loads(line)["case_id"])

    # 阶段二需要阶段一结果
    phase1_map: dict[str, dict] = {}
    if not args.phase1:
        phase1_map = load_rows(outdir, "phase1")

    print(f"[{key}] shard {args.shard}/{args.n_shards}：{len(shard)} 例", flush=True)
    t0 = time.time()
    n_done = 0
    with open(out_path, "a", encoding="utf-8") as f:
        for c in shard:
            if c["case_id"] in completed:
                continue
            try:
                if args.phase1:
                    d = run_routea_phase1(
                        c, sim, disc, SEED, args.max_turns, args.phase1_strategy)
                else:
                    p1 = phase1_map.get(c["case_id"])
                    if p1 is None:
                        print(f"  [skip] {c['case_id']}: 缺阶段一结果", flush=True)
                        continue
                    d = run_routea_phase2(
                        c, p1, args.arm, SEED, args.max_turns,
                        test_phase_max=args.test_phase_max)
            except Exception as e:  # noqa: BLE001
                print(f"  [error] {c['case_id']}: {e}", flush=True)
                continue
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
            f.flush()
            n_done += 1
            if n_done % 5 == 0:
                el = time.time() - t0
                print(f"  [{key}] {n_done}/{len(shard)} {el:.0f}s "
                      f"({el/n_done:.1f}s/对话)", flush=True)
    print(f"[{key}] shard {args.shard} 完成 {n_done} 例", flush=True)


# ---------------------------------------------------------------------------
# 汇总报告
# ---------------------------------------------------------------------------
def _acc(rows: list[dict], layer: str = "disease") -> tuple[float, int]:
    n = len(rows)
    if not n:
        return 0.0, 0
    return float(np.mean([bool(r["correct_by_layer"][layer]) for r in rows])), n


def _mcnemar_paired(a_rows: list[dict], b_rows: list[dict],
                    layer: str = "disease") -> dict:
    b_by = {r["case_id"]: r for r in b_rows}
    disc_a = disc_b = 0
    for ra in a_rows:
        rb = b_by.get(ra["case_id"])
        if rb is None:
            continue
        x = bool(ra["correct_by_layer"][layer])
        y = bool(rb["correct_by_layer"][layer])
        if x and not y:
            disc_a += 1
        elif y and not x:
            disc_b += 1
    n_disc = disc_a + disc_b
    p = 1.0
    if n_disc > 0:
        p = 0.0
        for k in range(n_disc + 1):
            prob = math.comb(n_disc, k) * (0.5 ** n_disc)
            if abs(k - n_disc / 2) >= abs(disc_a - n_disc / 2):
                p += prob
    return {"discord_a_only": disc_a, "discord_b_only": disc_b, "n": n_disc, "p": p}


def report(outdir: Path, cases_path: str):
    cases = json.load(open(cases_path, encoding="utf-8"))
    by_id = {c["case_id"]: c for c in cases}

    rows = {arm: sorted(load_rows(outdir, arm).values(), key=lambda r: r["case_id"])
            for arm in ARMS}

    diag = {}
    for arm in ARMS:
        acc_d, n = _acc(rows[arm], "disease")
        acc_e, _ = _acc(rows[arm], "etiology")
        diag[arm] = {"n": n, "acc_disease": acc_d, "acc_etiology": acc_e}

    # L3 铁证披露率（关键：三臂拿到多少铁证）
    l3_disclosure = {}
    for arm in ARMS:
        tot = disc = 0
        tot_key = disc_key = 0
        for r in rows[arm]:
            tot += len(r.get("l3_ids", []))
            disc += len(r.get("l3_revealed", []))
            tot_key += len(r.get("l3_key_ids", []))
            disc_key += len(r.get("l3_key_revealed", []))
        l3_disclosure[arm] = {
            "n_l3_total": tot, "n_l3_revealed": disc,
            "rate": disc / tot if tot else 0.0,
            "n_l3_key_total": tot_key, "n_l3_key_revealed": disc_key,
            "key_rate": disc_key / tot_key if tot_key else 0.0,
        }

    # 三臂对比 + 检查层边际价值
    out = {
        "config": {
            "doctor_model": "qwen-flash", "diag_model": "qwen-max",
            "judge_disease": "qwen-plus", "judge_etiology": "deepseek-chat",
            "hide_mode": "response", "seed": SEED,
            "max_turns": MAX_TURNS, "test_phase_max": 5,
            "n_cases": len(by_id),
        },
        "diagnosis": diag,
        "l3_disclosure": l3_disclosure,
        "check_marginal_value": {
            "B1_minus_B2": diag["B1"]["acc_disease"] - diag["B2"]["acc_disease"],
            "A_minus_B2": diag["A"]["acc_disease"] - diag["B2"]["acc_disease"],
            "A_vs_B1": diag["A"]["acc_disease"] - diag["B1"]["acc_disease"],
        },
        "mcnemar": {
            "B1_vs_B2": _mcnemar_paired(rows["B1"], rows["B2"], "disease"),
            "A_vs_B2": _mcnemar_paired(rows["A"], rows["B2"], "disease"),
            "A_vs_B1": _mcnemar_paired(rows["A"], rows["B1"], "disease"),
        },
    }

    with open(outdir / "d35_report.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)
    print("=== 诊断准确率（三臂）===")
    for arm in ARMS:
        print(f"  {arm}: {diag[arm]['acc_disease']:.4f} (n={diag[arm]['n']})")
    print("=== L3 铁证披露率 ===")
    for arm in ARMS:
        d = l3_disclosure[arm]
        print(f"  {arm}: {d['rate']:.3f} (key {d['key_rate']:.3f})")
    print("=== 检查层边际价值（B1−B2 / A−B2 / A−B1）===")
    print(json.dumps(out["check_marginal_value"], ensure_ascii=False))
    print("=== McNemar（配对）===")
    print(json.dumps(out["mcnemar"], ensure_ascii=False))
    print(f"\n汇总 -> {outdir}/d35_report.json")


if __name__ == "__main__":
    main()
