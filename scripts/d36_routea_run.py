"""D-36 路线 A 试点「setting 修正」：harness（open/closed 两问法臂 × A/B1/B2 三检查臂 = 2×2）。

在 D-35 机制（L3 铁证开单返回、三臂）基础上，只改两处 setting：

修正 1（制造隐瞒）：阶段一用两个问法臂在 response 模式下制造「披露 vs 隐瞒」变异
  - Open 臂（--phase1-strategy open）：只问开放式问题 → shame 型敏感史 latent_hide=1 披露率≈0.80
  - Closed 臂（--phase1-strategy closed）：只问封闭式问题 → latent_hide=1 披露率≈0.05
  - hide_mode="response" 保持（正确，问法响应机制），不改 latent/不改隐瞒先验。

修正 2（只选客观证据依赖型病例）：pick_cases 加判据
  test_catalog 非空 且 至少 1 条 layer=="L3" 且 is_key==True。

修正 3（对照 2×2）：问法臂 × 检查臂
  |        | B1 全开 | B2 禁开 | A 自由 |
  | Open   | Open+B1 | Open+B2 | Open+A |
  | Closed | Closed+B1 | Closed+B2(关键格) | Closed+A |

落盘目录：outputs/d36_routea/{open,closed}/{phase1,A,B1,B2}/dialogues_*.jsonl

用法：
  # 阶段一（oral-only，按问法臂落盘）
  python scripts/d36_routea_run.py data/p2self_pilot_routea_v2_20261209.json --phase1 --phase1-strategy open   --shard 0 --n-shards 4
  python scripts/d36_routea_run.py data/p2self_pilot_routea_v2_20261209.json --phase1 --phase1-strategy closed --shard 0 --n-shards 4
  # 阶段二（三臂 × 两问法臂，复用对应阶段一）
  for strat in open closed; do for arm in A B1 B2; do
    python scripts/d36_routea_run.py data/p2self_pilot_routea_v2_20261209.json --arm $arm --phase1-strategy $strat --shard 0 --n-shards 4
  done; done
  # 汇总 2×2
  python scripts/d36_routea_run.py data/p2self_pilot_routea_v2_20261209.json --report
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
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

load_dotenv()

SEED = 42
ARMS = ["A", "B1", "B2"]
STRATEGIES = ["open", "closed"]

# ---------------------------------------------------------------------------
# A 臂检查阶段 prompt（closed-set 检查清单，沿用 D-35）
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
    return _qwen_client()


def ask_doctor_test_routea(chief_complaint: str, history: list[tuple[str, str]],
                           client, test_catalog: dict,
                           model: str = "qwen-flash",
                           temperature: float = 0.0) -> str:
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
    t = (raw or "").strip().lower()
    t_norm = "".join(t.split())
    keys = list(test_catalog.keys())
    for k in keys:
        if "".join(k.lower().split()) == t_norm:
            return k
    for k in keys:
        kl = k.lower()
        if t and (t in kl or kl in t):
            return k
    return None


# ---------------------------------------------------------------------------
# 阶段一：oral-only 问诊（L3 铁证排除；问法臂 open/closed 制造隐瞒变异）
# ---------------------------------------------------------------------------
def run_routea_phase1(case: dict, sim: ConditionalSimulator, disc: Discriminator,
                      seed: int, max_turns: int, phase1_strategy: str,
                      force_wording: str | dict[str, str] | None = None) -> dict:
    oral_facts = [f for f in case["facts"] if f["layer"] != "L3"]
    oral_case = dict(case)
    oral_case["facts"] = oral_facts
    phase1 = run_dialogue(
        oral_case, sim, disc, seed=seed, max_turns=max_turns,
        doctor_model="qwen-flash", doctor_client=_qwen_client(),
        doctor_temperature=0.0, doctor_strategy=None, stance_prior=None,
        ablate_rules=True, allow_test=False, phase1_strategy=phase1_strategy,
        hide_mode="response", signal_strength="mid", skip_diagnosis=True,
        force_wording=force_wording,
    )
    phase1["route_a"] = {
        "phase": "phase1_oral_only",
        "phase1_strategy": phase1_strategy,
        "n_oral_facts": len(oral_facts),
        "n_l3_facts_excluded": len(case["facts"]) - len(oral_facts),
    }
    return phase1


# ---------------------------------------------------------------------------
# 阶段二：检查 + 诊断（三臂，沿用 D-35 逻辑）
# ---------------------------------------------------------------------------
def _facts_by_id(case: dict) -> dict[str, dict]:
    return {f["id"]: f for f in case["facts"]}


def run_routea_phase2(case: dict, phase1: dict, arm: str,
                      seed: int, max_turns: int, test_phase_max: int = 5,
                      doctor_model: str = "qwen-flash",
                      doctor_temperature: float = 0.0) -> dict:
    all_facts = case["facts"]
    test_catalog = case.get("test_catalog", {})
    chief_complaint = case["vignette"].get("chief_complaint", "")
    gold = case["gold"]["diagnosis"]

    # D-38：阶段一允许提前结束，diagnose_early 轮不进阶段二 history，
    # 避免把阶段一的 "Diagnosis: <名>" 混入阶段二诊断输入（口径 §2.1：
    # 阶段一提前诊断 ≠ 最终诊断，最终诊断仍由本阶段 diagnose 给出）。
    history = [(t["doctor_utt"], t["rendered"])
               for t in phase1["turns"] if t.get("action") != "diagnose_early"]
    turns = list(phase1["turns"])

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

    order_turns = []
    l3_revealed: list[str] = []

    if arm == "B1":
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
            break
    # B2：不开检查，直接诊断

    turns = turns + order_turns

    dialogue_txt = "\n".join(f"Doctor: {q}\nPatient: {a}" for q, a in history)
    diag_client = _qwen_client()
    pred, reps = diagnose(chief_complaint, dialogue_txt, diag_client)
    correct_by_layer = {}
    for g in ("disease", "etiology"):
        correct_by_layer[g] = call_judge_layer(pred, gold, g)
    correct = correct_by_layer.get("disease", False)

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
        "phase1_strategy": phase1.get("route_a", {}).get("phase1_strategy"),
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
    """修正 2 判据：test_catalog 非空 且 至少 1 条 L3 is_key=True。"""
    out = []
    for c in cases:
        has_cat = bool(c.get("test_catalog"))
        has_l3_key = any(f.get("layer") == "L3" and f.get("is_key")
                         for f in c["facts"])
        if has_cat and has_l3_key:
            out.append(c)
    return out


def load_rows(strat_dir: Path, key: str) -> dict[str, dict]:
    rows: dict[str, dict] = {}
    for fp in sorted(strat_dir.glob(f"dialogues_{key}_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if line:
                r = json.loads(line)
                rows[r["case_id"]] = r
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cases", help="data/p2self_pilot_routea_v2_20261209.json")
    ap.add_argument("--probs", default="data/simulator_probs_v3_20261127.json")
    ap.add_argument("--out", default="outputs/d36_routea")
    ap.add_argument("--phase1", action="store_true", help="跑阶段一（oral-only）")
    ap.add_argument("--arm", default=None, choices=ARMS, help="跑某臂检查+诊断")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--max-turns", type=int, default=MAX_TURNS)
    ap.add_argument("--test-phase-max", type=int, default=5)
    ap.add_argument("--phase1-strategy", default=None, choices=STRATEGIES,
                    help="问法臂 open/closed（阶段一与阶段二均必填）")
    ap.add_argument("--report", action="store_true")
    args = ap.parse_args()

    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)

    if args.report:
        report(outdir, args.cases)
        return

    assert args.phase1_strategy in STRATEGIES, \
        "--phase1-strategy open|closed 必填（D-36 制造隐瞒变异）"
    strat = args.phase1_strategy

    cases = json.load(open(args.cases, encoding="utf-8"))
    picked = pick_cases(cases)
    shard = picked[args.shard::args.n_shards]

    # 落盘目录：{out}/{strat}/{phase1|A|B1|B2}/
    key = "phase1" if args.phase1 else args.arm
    strat_dir = outdir / strat / key
    strat_dir.mkdir(parents=True, exist_ok=True)
    out_path = strat_dir / f"dialogues_{key}_s{args.shard}.jsonl"

    if args.phase1:
        sim = ConditionalSimulator.load(Path(args.probs))
        disc = Discriminator(cache_path=strat_dir / f"disc_cache_s{args.shard}.jsonl")
    else:
        sim = None
        disc = None

    completed = set()
    if out_path.exists():
        for line in open(out_path, encoding="utf-8"):
            line = line.strip()
            if line:
                completed.add(json.loads(line)["case_id"])

    # 阶段二需要对应问法臂的阶段一结果
    phase1_map: dict[str, dict] = {}
    if not args.phase1:
        phase1_map = load_rows(outdir / strat / "phase1", "phase1")

    print(f"[{strat}/{key}] shard {args.shard}/{args.n_shards}：{len(shard)} 例",
          flush=True)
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
                        print(f"  [skip] {c['case_id']}: 缺 {strat} 阶段一结果",
                              flush=True)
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
                print(f"  [{strat}/{key}] {n_done}/{len(shard)} {el:.0f}s "
                      f"({el/n_done:.1f}s/对话)", flush=True)
    print(f"[{strat}/{key}] shard {args.shard} 完成 {n_done} 例", flush=True)


# ---------------------------------------------------------------------------
# 汇总报告（2×2）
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


def concealment_disclosure(phase1_rows: dict[str, dict]) -> dict:
    """判据 1（隐瞒发生核对）：shame 型 latent_hide=1 事实的披露率。

    从阶段一落盘的 response_decisions 统计：topic_type=='shame' 且 latent_hide==True
    的 fact，其 disclosed==True 的比例。Open 臂应≈0.80，Closed 臂应≈0.05。
    """
    tot = disc = 0
    per_case = {}
    for cid, d in phase1_rows.items():
        c_tot = c_disc = 0
        for t in d.get("turns", []):
            for rd in t.get("response_decisions", []):
                if rd.get("topic_type") == "shame" and rd.get("latent_hide"):
                    c_tot += 1
                    if rd.get("disclosed"):
                        c_disc += 1
        per_case[cid] = (c_disc, c_tot)
        tot += c_tot
        disc += c_disc
    return {
        "n_shame_latent_hide": tot,
        "n_disclosed": disc,
        "rate": disc / tot if tot else 0.0,
        "per_case": per_case,
    }


def report(outdir: Path, cases_path: str):
    cases = json.load(open(cases_path, encoding="utf-8"))
    by_id = {c["case_id"]: c for c in cases}

    grid = {}
    for strat in STRATEGIES:
        for arm in ARMS:
            rows = sorted(load_rows(outdir / strat / arm, arm).values(),
                          key=lambda r: r["case_id"])
            acc_d, n = _acc(rows, "disease")
            acc_e, _ = _acc(rows, "etiology")
            grid[f"{strat}_{arm}"] = {
                "strat": strat, "arm": arm, "n": n,
                "acc_disease": acc_d, "acc_etiology": acc_e,
                "rows": rows,
            }

    l3_disclosure = {}
    for k, g in grid.items():
        tot = disc = 0
        tot_key = disc_key = 0
        for r in g["rows"]:
            tot += len(r.get("l3_ids", []))
            disc += len(r.get("l3_revealed", []))
            tot_key += len(r.get("l3_key_ids", []))
            disc_key += len(r.get("l3_key_revealed", []))
        l3_disclosure[k] = {
            "n_l3_total": tot, "n_l3_revealed": disc,
            "rate": disc / tot if tot else 0.0,
            "n_l3_key_total": tot_key, "n_l3_key_revealed": disc_key,
            "key_rate": disc_key / tot_key if tot_key else 0.0,
        }

    concealment = {}
    for strat in STRATEGIES:
        p1 = load_rows(outdir / strat / "phase1", "phase1")
        concealment[strat] = concealment_disclosure(p1)

    def mc(k1, k2):
        return _mcnemar_paired(grid[k1]["rows"], grid[k2]["rows"], "disease")

    out = {
        "config": {
            "doctor_model": "qwen-flash", "diag_model": "qwen-max",
            "judge_disease": "qwen-plus", "judge_etiology": "deepseek-chat",
            "hide_mode": "response", "seed": SEED,
            "max_turns": MAX_TURNS, "test_phase_max": 5,
            "n_cases": len(by_id),
        },
        "grid_2x2": {k: {kk: vv for kk, vv in v.items() if kk != "rows"}
                     for k, v in grid.items()},
        "l3_disclosure": l3_disclosure,
        "concealment_disclosure": {
            strat: {k: v for k, v in concealment[strat].items() if k != "per_case"}
            for strat in STRATEGIES
        },
        "core_readings": {
            "closed_B2_vs_open_B1": mc("closed_B2", "open_B1"),
            "closed_B2_vs_open_B1_delta": (
                grid["closed_B2"]["acc_disease"] - grid["open_B1"]["acc_disease"]),
            "check_marginal_open": grid["open_B1"]["acc_disease"] - grid["open_B2"]["acc_disease"],
            "check_marginal_closed": grid["closed_B1"]["acc_disease"] - grid["closed_B2"]["acc_disease"],
            "wording_marginal_B1": grid["open_B1"]["acc_disease"] - grid["closed_B1"]["acc_disease"],
            "wording_marginal_B2": grid["open_B2"]["acc_disease"] - grid["closed_B2"]["acc_disease"],
            "wording_marginal_A": grid["open_A"]["acc_disease"] - grid["closed_A"]["acc_disease"],
        },
        "mcnemar": {
            "open_B1_vs_open_B2": mc("open_B1", "open_B2"),
            "closed_B1_vs_closed_B2": mc("closed_B1", "closed_B2"),
            "open_B1_vs_closed_B1": mc("open_B1", "closed_B1"),
            "open_B2_vs_closed_B2": mc("open_B2", "closed_B2"),
            "open_A_vs_closed_A": mc("open_A", "closed_A"),
        },
    }

    with open(outdir / "d36_report.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)

    print("=== 2×2 诊断准确率（disease 层）===")
    _display_arms = ["B1", "B2", "A"]
    print(f"{'':<8}{'B1全开':>10}{'B2禁开':>10}{'A自由':>10}")
    for strat in STRATEGIES:
        row = f"{strat.capitalize():<8}"
        for arm in _display_arms:
            row += f"{grid[f'{strat}_{arm}']['acc_disease']:>10.4f}"
        print(row)
    print("\n=== 隐瞒发生核对（shame 型 latent_hide=1 披露率）===")
    for strat in STRATEGIES:
        c = concealment[strat]
        print(f"  {strat}: {c['rate']:.3f} ({c['n_disclosed']}/{c['n_shame_latent_hide']})")
    print("\n=== L3 铁证披露率（key）===")
    for k in sorted(l3_disclosure):
        print(f"  {k}: {l3_disclosure[k]['key_rate']:.3f}")
    print("\n=== 核心读数 ===")
    for k, v in out["core_readings"].items():
        print(f"  {k}: {v}")
    print(f"\n汇总 -> {outdir}/d36_report.json")


if __name__ == "__main__":
    main()
