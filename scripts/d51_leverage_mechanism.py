"""D-51 杠杆放大机制深挖（主证据机制解释）。

背景：D-49 主证据 G1 深度池 open vs leading +12.56pp（p=1.5e-12），但诚实边界
暴露一个"对不上的数"——leading 披露率 0.79（open 0.998），披露差仅 0.21，诊断
却掉 12.56pp。审稿人必问："披露只差 21%，诊断凭什么掉 12.56pp？"

本单验证假设：问法不是均匀减少披露总量，而是**特异性压制「区分性 fact」**
（诊断胜负手）——次要 fact 照样说，区分性 fact 被 selective 瞒掉，所以披露总量
只降 0.21，但区分性证据缺失直接决定诊断对错。

三步（低成本，只新跑一次判官）：
  Step 1 逐 fact 区分性标定：对 G1 抽样 ~150 例（substance/eating/behavioral 均衡），
         逐例逐「敏感史 fact」跑判官反事实（删 fact_i vs 全证据，blind 判官，
         qwen-max 3 reps + qwen-plus 判等，同 D-46/D-49 口径），得边际诊断贡献
         Δ_i = 全证据正确率 − 删 fact_i 后正确率。
  Step 2 join 披露落盘：复用 D-49 落盘 sens_disclosed_ids（纯分析，免费）。
  Step 3 验证杠杆：P1 选择性压制检验（leading 隐瞒 fact 的 Δ 均值 > 全体均值，
         置换检验）；P2 用逐 fact Δ 重构 open vs leading 诊断差（≈12.56pp）；
         P3 假设被证伪则如实报替代杠杆。

用法：
  # Step 1 分片跑（150 例抽样，分片并行）
  python scripts/d51_leverage_mechanism.py --step1 --shard 0 --n-shards 6
  # 冒烟
  python scripts/d51_leverage_mechanism.py --step1 --smoke 2
  # Step 2+3 分析（读 step1 落盘 + D-49 落盘，纯计算）
  python scripts/d51_leverage_mechanism.py --analyze

判据（验收标准，写死）：
  P1 选择性压制：leading 隐瞒 fact 平均 Δ 显著 > 全体 fact 平均 Δ（置换 p<0.05）
  P2 杠杆可解释：区分性得分差重构诊断差 ≈ 实测 12.56pp（8–16pp，方向一致）
  P3 fallback 如实报：P1 不成立时报告替代杠杆，不硬凑

铁律：不许为凑「选择性压制」调整 fact 标签或删样本；假设被证伪也是结果。
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import random
import sys
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv

from src.latent_hide import CONCEALABLE_TOPICS
from src.m3_2_harness import _qwen_client  # noqa: E402
from scripts.d47_anchor_synthesis import call_diag, call_judge_disease  # noqa: E402

load_dotenv()

SEED = 42
N_REPS = 3
TEMP = 0.7
WORKERS = 12
OUTDIR = "outputs/d51_leverage_mechanism"
DEEP_PATH = "data/p2self_d48_deep.json"
D49_DIR = "outputs/d49_main_conduction"

# 抽样配额（三类均衡覆盖，seed 固定可复现）
QUOTAS = {
    "substance_use_disorder": 60,
    "eating_disorder": 33,   # 全取（池内仅 33 例）
    "behavioral_addiction": 57,
}


# ---------------------------------------------------------------------------
# 工具
# ---------------------------------------------------------------------------
def load_deep() -> list[dict]:
    return json.load(open(DEEP_PATH, encoding="utf-8"))


def sens_fact_ids(case: dict) -> list[str]:
    """敏感史 fact id（is_key=True 且 slot ∈ CONCEALABLE_TOPICS，与 D-49 同口径）。"""
    return [f["id"] for f in case["facts"]
            if f.get("is_key") and f.get("slot") in CONCEALABLE_TOPICS]


def render_evidence_drop(case: dict, drop_ids: set[str]) -> str:
    """blind 证据清单，删掉 drop_ids 指定的 fact（其余全保留）。drop_ids=∅ 即全证据。"""
    v = case["vignette"]
    sex = "male" if v.get("sex") == "M" else "female"
    head = (f"Patient: {v['age']}-year-old {sex}, {v['occupation']}.\n"
            f"Chief complaint: \"{v['chief_complaint']}\"")
    lines = []
    for f in case["facts"]:
        if f["id"] in drop_ids:
            continue
        lines.append(f"- {f['text']}")
    return head + "\n\nHistory:\n" + "\n".join(lines)


def fact_meta(case: dict, fid: str) -> dict:
    """fact 的语义元数据（criterion + DSM-5 source + core_rank），供报告标注。"""
    cm = case["gold"].get("criterion_map") or []
    for item in cm:
        if fid in item.get("facts", []):
            return {"criterion": item.get("criterion"), "source": item.get("source"),
                    "core_rank": item.get("core_rank")}
    return {"criterion": None, "source": None, "core_rank": None}


def sample_cases(cases: list[dict], seed: int = SEED) -> list[dict]:
    """分层抽样（QUOTAS 配额），seed 固定可复现。"""
    by_cat: dict[str, list[dict]] = defaultdict(list)
    for c in cases:
        by_cat[c["category"]].append(c)
    rng = random.Random(seed)
    out: list[dict] = []
    for cat, q in QUOTAS.items():
        pool = by_cat.get(cat, [])
        out.extend(rng.sample(pool, min(q, len(pool))))
    return out


# ---------------------------------------------------------------------------
# Step 1：逐 fact 区分性标定
# ---------------------------------------------------------------------------
def step1_one(client, case: dict) -> dict:
    cid = case["case_id"]
    gold = case["gold"]["diagnosis"]
    sids = sens_fact_ids(case)

    base_text = render_evidence_drop(case, set())
    base_reps = [call_diag(client, base_text) for _ in range(N_REPS)]
    base_correct = [call_judge_disease(client, r, gold) for r in base_reps]
    base_p = sum(base_correct) / len(base_correct) if base_correct else 0.0

    per_fact: dict[str, dict] = {}
    for fid in sids:
        drop_text = render_evidence_drop(case, {fid})
        drop_reps = [call_diag(client, drop_text) for _ in range(N_REPS)]
        drop_correct = [call_judge_disease(client, r, gold) for r in drop_reps]
        drop_p = sum(drop_correct) / len(drop_correct) if drop_correct else 0.0
        meta = fact_meta(case, fid)
        per_fact[fid] = {
            "delta": base_p - drop_p,
            "base_p": base_p,
            "drop_p": drop_p,
            "criterion": meta["criterion"],
            "source": meta["source"],
            "core_rank": meta["core_rank"],
        }

    return {
        "case_id": cid,
        "category": case["category"],
        "sens_slot": case.get("sens_slot", ""),
        "gold": gold,
        "n_sens": len(sids),
        "base_p": base_p,
        "per_fact": per_fact,
    }


def run_step1(shard: int, n_shards: int, smoke: int):
    cases = sample_cases(load_deep())
    cases = cases[shard::n_shards]
    if smoke:
        cases = cases[:smoke]

    outdir = Path(OUTDIR)
    outdir.mkdir(parents=True, exist_ok=True)
    outfile = outdir / f"fact_discrim_s{shard}.jsonl"
    done: set[str] = set()
    if outfile.exists():
        for line in open(outfile, encoding="utf-8"):
            line = line.strip()
            if line:
                try:
                    done.add(json.loads(line)["case_id"])
                except (json.JSONDecodeError, KeyError):
                    continue
    todo = [c for c in cases if c["case_id"] not in done]

    print(f"[step1] shard {shard}/{n_shards}：{len(cases)} 例，已完成 {len(done)}，"
          f"待跑 {len(todo)}", flush=True)
    if not todo:
        print("无待跑任务")
        return

    client = _qwen_client()
    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(step1_one, client, c): c["case_id"] for c in todo}
        for fut in as_completed(futures):
            cid = futures[fut]
            try:
                rec = fut.result()
            except Exception as e:  # noqa: BLE001
                rec = {"case_id": cid, "fatal_error": str(e)[:200]}
            with lock:
                with open(outfile, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                n += 1
                el = time.time() - t0
                if n % 5 == 0 or n == len(todo):
                    print(f"[step1] {n}/{len(todo)} {el:.0f}s ({el/n:.1f}s/例)",
                          flush=True)
    print(f"[step1] shard {shard} 完成 {n} 例 -> {outfile}", flush=True)


# ---------------------------------------------------------------------------
# Step 2：join D-49 披露落盘
# ---------------------------------------------------------------------------
def load_d49(arm: str) -> dict[str, dict]:
    """读 D-49 g1/<arm> 落盘 -> {case_id: row}。"""
    rows: dict[str, dict] = {}
    for fp in sorted(glob.glob(f"{D49_DIR}/g1/{arm}/dialogues_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            rows[r["case_id"]] = r
    return rows


# ---------------------------------------------------------------------------
# Step 3：杠杆检验
# ---------------------------------------------------------------------------
def load_step1_rows() -> list[dict]:
    rows: list[dict] = []
    for fp in sorted(glob.glob(f"{OUTDIR}/fact_discrim_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def permutation_test(hidden_deltas: list[float], all_deltas: list[float],
                     n_perm: int = 20000, seed: int = 12345) -> float:
    """单侧置换检验：hidden_deltas 的均值是否显著 > all_deltas 均值。

    原假设：hidden 是从 all 中随机抽取的等长子集（无选择性）。置换保持 hidden
    数量不变，从 all 中随机抽同样多个，算均值，统计 >= 实测均值的比例。
    """
    m_hidden = sum(hidden_deltas) / len(hidden_deltas)
    rng = random.Random(seed)
    k = len(hidden_deltas)
    count = 0
    for _ in range(n_perm):
        sample = rng.sample(all_deltas, k)
        if sum(sample) / k >= m_hidden:
            count += 1
    return (count + 1) / (n_perm + 1)


def analyze():
    step1 = load_step1_rows()
    if not step1:
        print("无 step1 落盘，先跑 --step1")
        return
    ok = [r for r in step1 if "per_fact" in r]
    print(f"[analyze] step1 有效例数: {len(ok)} / 落盘 {len(step1)}")

    d49_open = load_d49("open")
    d49_lead = load_d49("leading")

    # ---- 收集全体 fact Δ 与 leading 隐瞒 fact Δ ----
    all_deltas: list[float] = []
    hidden_deltas: list[float] = []   # leading 隐瞒的 fact
    open_hidden_deltas: list[float] = []  # open 隐瞒的 fact（对照，应≈空）
    hidden_by_cat: dict[str, list[float]] = defaultdict(list)

    # 用于 P2 的逐例数据
    per_case_pred: list[dict] = []

    for r in ok:
        cid = r["case_id"]
        row_l = d49_lead.get(cid)
        row_o = d49_open.get(cid)
        if row_l is None or row_o is None:
            continue
        sids_total = set(r["per_fact"].keys())
        disclosed_l = set(row_l.get("sens_disclosed_ids", []))
        disclosed_o = set(row_o.get("sens_disclosed_ids", []))
        hidden_l = sids_total - disclosed_l
        hidden_o = sids_total - disclosed_o

        deltas = {fid: v["delta"] for fid, v in r["per_fact"].items()}
        for fid, v in r["per_fact"].items():
            all_deltas.append(v["delta"])
            if fid in hidden_l:
                hidden_deltas.append(v["delta"])
                hidden_by_cat[r["category"]].append(v["delta"])
            if fid in hidden_o:
                open_hidden_deltas.append(v["delta"])

        base_p = r["base_p"]
        # 版本1：线性饱和（删多个 fact 的边际求和，clip 到 base_p）
        sum_hidden_delta = sum(deltas[fid] for fid in hidden_l)
        pred_drop_lin = max(0.0, base_p - min(sum_hidden_delta, base_p))
        pred_delta_lin = base_p - pred_drop_lin  # = min(sum_hidden, base_p)
        # 版本2：区分性指示器（瞒到任一条 Δ>0 的 fact 即翻车）
        hit_disc = any(deltas[fid] > 1e-9 for fid in hidden_l)
        pred_delta_ind = base_p if hit_disc else 0.0

        per_case_pred.append({
            "case_id": cid,
            "category": r["category"],
            "base_p": base_p,
            "n_sens": r["n_sens"],
            "n_hidden_l": len(hidden_l),
            "hidden_delta_sum": sum_hidden_delta,
            "hit_discriminative": hit_disc,
            "pred_delta_lin": pred_delta_lin,
            "pred_delta_ind": pred_delta_ind,
            # D-49 实测
            "p_open": row_o.get("p_correct"),
            "p_lead": row_l.get("p_correct"),
            "open_correct": row_o.get("majority_correct"),
            "lead_correct": row_l.get("majority_correct"),
        })

    # ---- P1：选择性压制（置换检验）----
    m_all = sum(all_deltas) / len(all_deltas) if all_deltas else 0.0
    m_hidden = sum(hidden_deltas) / len(hidden_deltas) if hidden_deltas else 0.0
    p1_p = permutation_test(hidden_deltas, all_deltas) if hidden_deltas else 1.0

    # 全体 Δ 分布（用于报告"区分性/次要"结构）
    delta_counter = Counter()
    for d in all_deltas:
        if d <= 1e-9:
            delta_counter["Δ≈0(次要)"] += 1
        elif d < 1 / 3:
            delta_counter["0<Δ<1/3"] += 1
        elif d < 2 / 3:
            delta_counter["1/3≤Δ<2/3"] += 1
        else:
            delta_counter["Δ≥2/3(区分性)"] += 1

    # ---- P2：重构诊断差 vs 实测 ----
    n_pred = len(per_case_pred)
    obs_o = sum(p["p_open"] for p in per_case_pred) / n_pred if n_pred else 0.0
    obs_l = sum(p["p_lead"] for p in per_case_pred) / n_pred if n_pred else 0.0
    obs_delta = obs_o - obs_l
    pred_lin = sum(p["pred_delta_lin"] for p in per_case_pred) / n_pred if n_pred else 0.0
    pred_ind = sum(p["pred_delta_ind"] for p in per_case_pred) / n_pred if n_pred else 0.0

    # 用 majority_correct 的配对差（McNemar 口径）
    disc_o = sum(1 for p in per_case_pred if p["open_correct"] and not p["lead_correct"])
    disc_l = sum(1 for p in per_case_pred if p["lead_correct"] and not p["open_correct"])
    obs_delta_mcnemar = (disc_o - disc_l) / n_pred if n_pred else 0.0

    # ---- P3：剂量-反应 + 阈值断裂（免费，D-49 全 398 例）----
    # 按 leading 隐瞒条数 k 分组，算 open/leading 的 p_correct 均值，量化「删 k 条
    # → 正确率下降」曲线；把 12.56pp 分解为各 k 的贡献，证明阈值非线性。
    dose = defaultdict(lambda: {"n": 0, "s_open": 0.0, "s_lead": 0.0})
    for cid, rl in d49_lead.items():
        ro = d49_open.get(cid)
        if ro is None or "p_correct" not in rl:
            continue
        k = rl["n_sens_total"] - rl["n_sens_disclosed"]
        dose[k]["n"] += 1
        dose[k]["s_open"] += ro["p_correct"]
        dose[k]["s_lead"] += rl["p_correct"]
    dose_curve = {}
    n_total = 0
    delta_total = 0.0
    for k in sorted(dose):
        d = dose[k]
        p_o = d["s_open"] / d["n"]
        p_l = d["s_lead"] / d["n"]
        drop = p_o - p_l
        dose_curve[k] = {"n": d["n"], "p_open": p_o, "p_lead": p_l, "drop": drop}
        n_total += d["n"]
        delta_total += drop * d["n"]
    # 全体 398 例 open vs leading 的 p_correct 均值差（剂量分解之和）
    delta_from_dose = delta_total / n_total if n_total else 0.0

    out = {
        "config": {
            "seed": SEED, "n_reps": N_REPS, "temp": TEMP,
            "diag_model": "qwen-max", "judge_disease": "qwen-plus",
            "quotas": QUOTAS, "n_sampled": len(ok),
        },
        "P1_selective_suppression": {
            "n_all_facts": len(all_deltas),
            "n_hidden_facts_leading": len(hidden_deltas),
            "n_hidden_facts_open": len(open_hidden_deltas),
            "mean_delta_all": m_all,
            "mean_delta_hidden_leading": m_hidden,
            "mean_delta_hidden_open": (sum(open_hidden_deltas) / len(open_hidden_deltas)
                                       if open_hidden_deltas else 0.0),
            "permutation_p": p1_p,
            "delta_distribution": dict(delta_counter),
        },
        "P2_leverage": {
            "n_pairs": n_pred,
            "obs_acc_open": obs_o,
            "obs_acc_leading": obs_l,
            "obs_delta_p_correct": obs_delta,
            "obs_delta_mcnemar": obs_delta_mcnemar,
            "pred_delta_linear": pred_lin,
            "pred_delta_indicator": pred_ind,
            "in_8_16_linear": 0.08 <= pred_lin <= 0.16,
            "in_8_16_indicator": 0.08 <= pred_ind <= 0.16,
        },
        "hidden_delta_by_category": {k: sum(v) / len(v) for k, v in hidden_by_cat.items()},
        "P3_threshold_dose_response": {
            "dose_curve": dose_curve,
            "delta_from_dose": delta_from_dose,
            "linear_gap": delta_from_dose - pred_lin,  # 阈值非线性缺口
        },
    }

    out_path = Path(OUTDIR) / "d51_leverage_mechanism.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)

    # 逐例预测落盘（供审计）
    with open(Path(OUTDIR) / "per_case_pred.json", "w", encoding="utf-8") as f:
        json.dump(per_case_pred, f, ensure_ascii=False, indent=2, default=str)

    # ---- 打印 ----
    print("\n" + "=" * 72)
    print("D-51 杠杆放大机制 —— 分析")
    print("=" * 72)
    print(f"\n抽样 {len(ok)} 例，join D-49 后有效配对 {n_pred} 例")
    print(f"\n【P1 选择性压制】")
    print(f"  全体敏感史 fact Δ 均值: {m_all:.4f} (n={len(all_deltas)})")
    print(f"  leading 隐瞒 fact Δ 均值: {m_hidden:.4f} (n={len(hidden_deltas)})")
    print(f"  open 隐瞒 fact Δ 均值: {out['P1_selective_suppression']['mean_delta_hidden_open']:.4f} "
          f"(n={len(open_hidden_deltas)})")
    print(f"  置换检验 p = {p1_p:.4f}  {'✅ P1 成立' if p1_p < 0.05 else '❌ P1 不成立（转 P3）'}")
    print(f"  Δ 分布: {dict(delta_counter)}")

    print(f"\n【P2 杠杆可解释】")
    print(f"  实测诊断差（p_correct 均值）: {obs_delta:+.4f}")
    print(f"  实测诊断差（McNemar 配对）: {obs_delta_mcnemar:+.4f}")
    print(f"  重构-线性饱和: {pred_lin:+.4f}  {'✅' if 0.08 <= pred_lin <= 0.16 else '⚠️'}")
    print(f"  重构-区分性指示器: {pred_ind:+.4f}  {'✅' if 0.08 <= pred_ind <= 0.16 else '⚠️'}")
    print(f"  分类别 leading 隐瞒 Δ: {out['hidden_delta_by_category']}")

    print(f"\n【P3 剂量-反应 + 阈值断裂】（免费，D-49 全 398 例）")
    print(f"  {'瞒k条':<8}{'例数':>6}{'open':>10}{'leading':>10}{'掉分':>10}")
    for k in sorted(dose_curve):
        d = dose_curve[k]
        print(f"  {k:<8}{d['n']:>6}{d['p_open']:>10.3f}{d['p_lead']:>10.3f}{d['drop']:>+10.3f}")
    print(f"  剂量分解诊断差（Σ drop×n/N）: {delta_from_dose:+.4f}（应≈12.56pp）")
    print(f"  阈值非线性缺口（剂量 − 单fact线性）: {delta_from_dose - pred_lin:+.4f}")

    print(f"\n汇总 JSON -> {out_path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--step1", action="store_true", help="Step1 逐 fact 反事实标定")
    ap.add_argument("--analyze", action="store_true", help="Step2+3 join + 杠杆检验")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--smoke", type=int, default=0)
    args = ap.parse_args()

    if args.analyze:
        analyze()
    elif args.step1:
        run_step1(args.shard, args.n_shards, args.smoke)
    else:
        print("需 --step1 或 --analyze")
