"""D-55 审稿返修（执行侧）：Callon held-out 复现 + 实验设置清单 + 统计稳健性。

三大 Task（对应审稿 v9 的 W1/W3/W5）：
  Task A（P0）：Callon 锚数字 held-out 定量复现（shame 100/58/22、non-shame 3.8×）
                + 零模拟下界（shuffle phrasing labels 重算 openness→披露 rho）。
  Task B（P0）：实验设置清单 docs/experiment_setup_ledger.md（纯整理）。
  Task C（P1）：模板 cluster bootstrap + 三亚组 95% CI + 广度池多种子（seed 123/2024）。

铁律：主数字一律不改（+12.56/−0.62/+13.50/0.125628）；Callon 复现不调参凑锚。

用法：
  python scripts/d55_review_rebuttal.py --task-a            # Callon 复现 + 零模拟（离线）
  python scripts/d55_review_rebuttal.py --task-c-offline    # cluster bootstrap + 亚组 CI（离线）
  python scripts/d55_review_rebuttal.py --task-c-g3 --seed 123 --shard 0 --n-shards 4   # G3 多种子（API）
  python scripts/d55_review_rebuttal.py --summarize         # 汇总全部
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

import numpy as np
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.concealment_response import (  # noqa: E402
    DISCLOSE_TABLE, marginal_concealment, sample_disclose)
from src.latent_hide import (  # noqa: E402
    CONCEALABLE_TOPICS, P_HIDE_BY_SLOT, SHAME_TOPICS, NON_SHAME_TOPICS)

OUTDIR = "outputs/d55_review_rebuttal"
CASES_PATH = "data/p2self_main_routea_20261209.json"
D38_DIR = "outputs/d38_phase1"
DEEP_PATH = "data/p2self_d48_deep.json"
D49_DIR = "outputs/d49_main_conduction"
BROAD_PATH = "data/p2self_d48_broad.json"

# Callon 锚数字（不许改）
CALLON_SHAME = {"open": 1.00, "normalizing": 1.00, "closed": 0.58, "leading": 0.22}
CALLON_NONSHAME_RATIO = 3.8


# ---------------------------------------------------------------------------
# Task A：Callon held-out 复现
# ---------------------------------------------------------------------------
def callon_shame_analytic() -> dict:
    """解析解：现有 disclosure function 的边际「准确披露率」（混合 hide0/hide1）。"""
    out = {}
    for wording in ("open", "normalizing", "closed", "leading"):
        # marginal concealment（shame 先验 0.37）
        conceal = marginal_concealment("shame", wording, p_hide=0.37)
        out[wording] = {
            "p_disclose": 1.0 - conceal,
            "anchor": CALLON_SHAME[wording],
            "gap": (1.0 - conceal) - CALLON_SHAME[wording],
        }
    return out


def callon_shame_montecarlo(n_patients: int = 200_000, seed: int = 42) -> dict:
    """蒙特卡洛：用 sample_disclose 原样抽样，统计 shame 各问法「准确披露率」。

    每个虚拟患者：先抽 latent_hide ~ Bernoulli(0.37)（shame 先验），再对每种问法
    独立掷披露骰子（同一定向 rng，问法维度正交）。报告均值 + Wilson 95% CI。
    """
    rng = np.random.default_rng(seed)
    hide = rng.random(n_patients) < P_HIDE_BY_SLOT["substance_use"]  # 0.37
    out = {}
    for wording in ("open", "normalizing", "closed", "leading"):
        disc = np.array([sample_disclose("shame", wording, bool(h), rng)
                         for h in hide])
        k = int(disc.sum())
        lo, hi = wilson_ci(k, n_patients)
        out[wording] = {
            "rate": k / n_patients,
            "ci": [lo, hi],
            "anchor": CALLON_SHAME[wording],
        }
    return out


def callon_nonshame_analytic() -> dict:
    """non-shame（服药依从）：neg_closed vs positive 披露率比值 vs 3.8×。"""
    pos_conceal = marginal_concealment("non_shame", "positive", p_hide=0.16)
    neg_conceal = marginal_concealment("non_shame", "neg_closed", p_hide=0.16)
    p_neg = 1.0 - neg_conceal
    p_pos = 1.0 - pos_conceal
    ratio = p_neg / p_pos if p_pos else float("inf")
    return {
        "neg_closed_disclose": p_neg,
        "positive_disclose": p_pos,
        "ratio": ratio,
        "anchor_ratio": CALLON_NONSHAME_RATIO,
        "direction_reversed": p_neg > p_pos,
    }


def callon_nonshame_montecarlo(n_patients: int = 200_000, seed: int = 42) -> dict:
    rng = np.random.default_rng(seed + 1)
    hide = rng.random(n_patients) < P_HIDE_BY_SLOT["medication_adherence"]  # 0.16
    disc_neg = np.array([sample_disclose("non_shame", "neg_closed", bool(h), rng)
                         for h in hide])
    disc_pos = np.array([sample_disclose("non_shame", "positive", bool(h), rng)
                         for h in hide])
    p_neg = disc_neg.mean()
    p_pos = disc_pos.mean()
    return {
        "neg_closed_disclose": float(p_neg),
        "positive_disclose": float(p_pos),
        "ratio": float(p_neg / p_pos) if p_pos else float("inf"),
        "anchor_ratio": CALLON_NONSHAME_RATIO,
        "direction_reversed": bool(p_neg > p_pos),
    }


def wilson_ci(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return 0.0, 0.0
    phat = k / n
    denom = 1 + z * z / n
    center = (phat + z * z / (2 * n)) / denom
    half = z * math.sqrt(phat * (1 - phat) / n + z * z / (4 * n * n)) / denom
    return center - half, center + half


# ---------------------------------------------------------------------------
# Task A 附加：零模拟下界（shuffle phrasing labels 重算 openness→披露 rho）
# ---------------------------------------------------------------------------
DIMS_8 = ["openness", "leadingness", "multi_barreled", "follow_up",
          "question_form", "back_chunk", "normalizing", "frame"]
DIM_VALUES = {
    "openness": ["open", "semi", "closed"],
    "leadingness": ["neutral", "mild", "strong"],
    "multi_barreled": ["single", "multi"],
    "follow_up": ["surface", "deepen", "new", "n/a"],
    "question_form": ["yesno", "wh", "option", "imperative"],
    "back_chunk": ["1"],
    "normalizing": ["1"],
    "frame": ["negative", "positive", "neutral"],
}


def phrasing_features(phase1: dict) -> dict:
    q_turns = [t for t in phase1.get("turns", []) if "tags" in t]
    n = len(q_turns) or 1
    cnt = {d: Counter() for d in DIMS_8}
    for t in q_turns:
        for d in DIMS_8:
            v = t["tags"].get(d)
            if v is not None:
                cnt[d][str(v)] += 1
    feats = {}
    for d, vals in DIM_VALUES.items():
        for v in vals:
            feats[f"{d}_{v}"] = cnt[d].get(v, 0) / n
    feats["n_turns"] = n
    return feats


def disclose_sets(row: dict, facts: list[dict]) -> set[int]:
    id_to_idx = {f["id"]: i for i, f in enumerate(facts)}
    disclosed: set[int] = set()
    for t in row.get("turns", []):
        for fid in t.get("items_said", []):
            idx = id_to_idx.get(fid)
            if idx is not None:
                disclosed.add(idx)
    return disclosed


def ic_total_from_disclosed(disclosed: set[int], facts: list[dict]) -> float | None:
    for i, f in enumerate(facts):
        if f.get("slot") == "chief_complaint":
            disclosed = disclosed | {i}
    tot = disc = 0
    for i, f in enumerate(facts):
        if not f.get("is_key"):
            continue
        tot += 1
        if i in disclosed:
            disc += 1
    return disc / tot if tot else None


def null_simulation(n_perm: int = 10000, seed: int = 2024) -> dict:
    """shuffle openness_open 列（保持 IC_total 不变），重算 Spearman rho 零分布。

    真实 rho=+0.3669（D-41 openness_open→IC_total）。零模拟下界 = 若 openness 与
    披露量无结构关系（纯随机配对），rho 应围绕 0 的零分布；真实 rho 落在其尾部
    说明 +0.367 不是「标签随机性」产生的假象。
    """
    cases = {c["case_id"]: c.get("facts", [])
             for c in json.load(open(CASES_PATH, encoding="utf-8"))}
    rows: dict[str, dict] = {}
    for fp in sorted(glob.glob(f"{D38_DIR}/phase1/dialogues_phase1_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if line:
                d = json.loads(line)
                rows[d["case_id"]] = d

    feat_vals = []
    ic_vals = []
    for cid in sorted(set(rows) & set(cases)):
        facts = cases[cid]
        feats = phrasing_features(rows[cid])
        ic = ic_total_from_disclosed(disclose_sets(rows[cid], facts), facts)
        if ic is None:
            continue
        feat_vals.append(feats.get("openness_open", 0.0))
        ic_vals.append(ic)

    x = np.asarray(feat_vals, dtype=float)
    y = np.asarray(ic_vals, dtype=float)
    true_rho, true_p = stats.spearmanr(x, y)

    rng = np.random.default_rng(seed)
    null_rhos = []
    for _ in range(n_perm):
        x_shuf = rng.permutation(x)
        r, _ = stats.spearmanr(x_shuf, y)
        null_rhos.append(r)
    null_rhos = np.asarray(null_rhos)
    # 双尾 p：|null rho| >= |true rho| 的比例
    p_twotail = float((np.abs(null_rhos) >= abs(true_rho)).mean())
    return {
        "n": int(len(x)),
        "true_rho": float(true_rho),
        "true_p": float(true_p),
        "n_perm": n_perm,
        "null_mean": float(null_rhos.mean()),
        "null_std": float(null_rhos.std()),
        "null_ci95": [float(np.percentile(null_rhos, 2.5)),
                      float(np.percentile(null_rhos, 97.5))],
        "z_score": float((true_rho - null_rhos.mean()) / null_rhos.std())
        if null_rhos.std() > 0 else float("inf"),
        "p_twotail": p_twotail,
        "p_onetail": float((null_rhos >= true_rho).mean()),
    }


def run_task_a() -> dict:
    print("=" * 72)
    print("Task A：Callon held-out 定量复现")
    print("=" * 72)

    shame_an = callon_shame_analytic()
    shame_mc = callon_shame_montecarlo()
    nonshame_an = callon_nonshame_analytic()
    nonshame_mc = callon_nonshame_montecarlo()

    print("\n【shame 物质使用】准确披露率（现有 function 原样，不调参）")
    print(f"{'问法':<14}{'解析披露率':>10}{'蒙特卡洛':>10}{'Callon锚':>10}{'差(解析-锚)':>14}")
    for w in ("open", "normalizing", "closed", "leading"):
        an = shame_an[w]["p_disclose"]
        mc = shame_mc[w]["rate"]
        anc = shame_an[w]["anchor"]
        gap = shame_an[w]["gap"]
        print(f"{w:<14}{an:>10.4f}{mc:>10.4f}{anc:>10.2f}{gap:>+14.4f}")

    # 方向单调判定
    rates = [shame_an[w]["p_disclose"] for w in ("open", "normalizing", "closed", "leading")]
    mono = (rates[0] >= rates[1] - 1e-9 and rates[1] > rates[2] > rates[3])
    same_scale = all(abs(shame_an[w]["gap"]) < 0.4 for w in shame_an)
    print(f"\nshame 方向单调（open≈normalizing>closed>leading）: {mono}")
    print(f"shame 量级同阶（各 gap |<0.4|）: {same_scale}")

    print("\n【non-shame 服药依从】neg_closed vs positive 披露率比值")
    print(f"  neg_closed 披露率: {nonshame_an['neg_closed_disclose']:.4f}")
    print(f"  positive 披露率:   {nonshame_an['positive_disclose']:.4f}")
    print(f"  比值: {nonshame_an['ratio']:.3f}×（Callon 锚 3.8×）")
    print(f"  方向反转（neg_closed>positive）: {nonshame_an['direction_reversed']}")

    print("\n【附加】零模拟下界（shuffle openness_open 重算 rho）")
    null = null_simulation()
    print(f"  真实 rho={null['true_rho']:+.4f}（D-41 锚 +0.3669）")
    print(f"  零分布: mean={null['null_mean']:+.4f} std={null['null_std']:.4f} "
          f"CI95=[{null['null_ci95'][0]:+.4f},{null['null_ci95'][1]:+.4f}]")
    print(f"  z-score={null['z_score']:+.2f}，双尾 p={null['p_twotail']:.4g}")

    out = {
        "shame_analytic": shame_an,
        "shame_montecarlo": shame_mc,
        "nonshame_analytic": nonshame_an,
        "nonshame_montecarlo": nonshame_mc,
        "shame_monotone": mono,
        "shame_same_scale": same_scale,
        "verdict": "复现成功" if (mono and nonshame_an["direction_reversed"]) else "复现失败",
        "null_simulation": null,
    }
    Path(OUTDIR).mkdir(parents=True, exist_ok=True)
    with open(Path(OUTDIR) / "d55_callon_heldout.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n结果 JSON -> {OUTDIR}/d55_callon_heldout.json")
    return out


# ---------------------------------------------------------------------------
# Task C（离线）：cluster bootstrap + 三亚组 95% CI
# ---------------------------------------------------------------------------
def d49_rows() -> list[dict]:
    rows = []
    for fp in sorted(glob.glob(f"{D49_DIR}/g1/*/dialogues_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if line:
                r = json.loads(line)
                if "p_correct" in r:
                    rows.append(r)
    return rows


def deep_diag_map() -> dict[str, str]:
    deep = json.load(open(DEEP_PATH, encoding="utf-8"))
    return {c["case_id"]: c["gold"]["diagnosis"] for c in deep}


def cluster_bootstrap(n_boot: int = 10000, seed: int = 42) -> dict:
    """以「诊断模板」（12 个）为 cluster，cluster bootstrap 重算 G1 open vs leading 配对差。

    口径：效应量 = P(open correct) − P(leading correct)，配对差 = (open对leading错 −
    leading对open错)/n。cluster bootstrap 重抽样模板（有放回），每个 bootstrap 样本
    取被抽中模板的全部病例，重算配对差，得 cluster-robust 分布 + 95% CI + p。
    """
    rows = d49_rows()
    diag = deep_diag_map()

    open_r = {r["case_id"]: r for r in rows if r["arm"] == "open"}
    lead_r = {r["case_id"]: r for r in rows if r["arm"] == "leading"}

    # 每病例的配对结果（用 majority_correct 二元）
    pairs = []  # (case_id, cluster, open_correct, lead_correct)
    for cid, ro in open_r.items():
        rl = lead_r.get(cid)
        if rl is None:
            continue
        pairs.append((cid, diag.get(cid, "unknown"),
                      bool(ro["majority_correct"]), bool(rl["majority_correct"])))

    clusters = sorted({p[1] for p in pairs})
    by_cluster = defaultdict(list)
    for p in pairs:
        by_cluster[p[1]].append(p)

    def effect(case_subset: list) -> float:
        if not case_subset:
            return 0.0
        disc_o = sum(1 for _, _, o, l in case_subset if o and not l)
        disc_l = sum(1 for _, _, o, l in case_subset if l and not o)
        return (disc_o - disc_l) / len(case_subset)

    obs = effect(pairs)
    obs_disc = {
        "open_only_wrong_leading": sum(1 for _, _, o, l in pairs if o and not l),
        "leading_only_wrong_open": sum(1 for _, _, o, l in pairs if l and not o),
        "n_pairs": len(pairs),
    }

    rng = random.Random(seed)
    boot = []
    for _ in range(n_boot):
        sample = []
        for _c in clusters:
            chosen = rng.choice(clusters)  # 有放回重抽样 cluster
            sample.extend(by_cluster[chosen])
        boot.append(effect(sample))
    boot = np.asarray(boot)
    ci95 = [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))]
    # 双尾 p：bootstrap 分布里 effect <= 0 的比例（乘 2 近似）
    p_less0 = float((boot <= 0).mean())
    p = min(1.0, 2 * min(p_less0, 1 - p_less0))

    out = {
        "n_cases": len(pairs),
        "n_clusters": len(clusters),
        "clusters": clusters,
        "cluster_sizes": {c: len(by_cluster[c]) for c in clusters},
        "obs_effect": float(obs),
        "obs_discord": obs_disc,
        "n_boot": n_boot,
        "boot_mean": float(boot.mean()),
        "boot_std": float(boot.std()),
        "ci95": ci95,
        "p": float(p),
    }
    print("\n" + "=" * 72)
    print("Task C-1：模板 cluster bootstrap（G1 open vs leading）")
    print("=" * 72)
    print(f"  病例数 {len(pairs)}，cluster（诊断模板）数 {len(clusters)}")
    print(f"  观测效应量: {obs:+.4f}（open {obs_disc['open_only_wrong_leading']} 例对 leading 错 vs "
          f"{obs_disc['leading_only_wrong_open']} 例反向）")
    print(f"  cluster bootstrap: mean={boot.mean():+.4f} std={boot.std():.4f} "
          f"CI95=[{ci95[0]:+.4f},{ci95[1]:+.4f}] p={p:.4g}")
    print("  各 cluster 规模:", {c: by_cluster[c].__len__() for c in clusters})
    return out


def subgroup_ci(n_boot: int = 10000, seed: int = 42) -> dict:
    """三亚组（substance/eating/behavioral）的 open vs leading 效应量 + 95% CI。

    亚组内 bootstrap（重抽样病例，有放回）给配对差一个 95% CI（尤其 eating n=33）。
    """
    rows = d49_rows()
    open_r = {r["case_id"]: r for r in rows if r["arm"] == "open"}
    lead_r = {r["case_id"]: r for r in rows if r["arm"] == "leading"}

    cat_map = {r["case_id"]: r["category"] for r in rows}
    cats = ["substance_use_disorder", "eating_disorder", "behavioral_addiction"]

    rng = random.Random(seed)
    out = {}
    print("\n" + "=" * 72)
    print("Task C-2：三亚组 open vs leading 效应量 + 95% CI（亚组 bootstrap）")
    print("=" * 72)
    for cat in cats:
        pairs = []
        for cid, ro in open_r.items():
            rl = lead_r.get(cid)
            if rl is None or cat_map.get(cid) != cat:
                continue
            pairs.append((bool(ro["majority_correct"]), bool(rl["majority_correct"])))

        if not pairs:
            out[cat] = {"n": 0, "effect": None, "ci95": [None, None]}
            print(f"  {cat:<28} n=0（无数据）")
            continue

        def effect(ps):
            disc_o = sum(1 for o, l in ps if o and not l)
            disc_l = sum(1 for o, l in ps if l and not o)
            return (disc_o - disc_l) / len(ps)

        obs = effect(pairs)
        acc_o = sum(1 for o, _ in pairs if o) / len(pairs)
        acc_l = sum(1 for _, l in pairs if l) / len(pairs)
        boot = []
        for _ in range(n_boot):
            idx = [rng.randrange(len(pairs)) for _ in range(len(pairs))]
            boot.append(effect([pairs[i] for i in idx]))
        boot = np.asarray(boot)
        ci = [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))]
        out[cat] = {
            "n": len(pairs),
            "acc_open": acc_o,
            "acc_leading": acc_l,
            "effect": float(obs),
            "ci95": ci,
        }
        print(f"  {cat:<28} n={len(pairs):>3}  open={acc_o:.3f} leading={acc_l:.3f} "
              f"effect={obs:+.4f} CI95=[{ci[0]:+.4f},{ci[1]:+.4f}]")
    return out


def run_task_c_offline() -> dict:
    cb = cluster_bootstrap()
    sg = subgroup_ci()
    out = {"cluster_bootstrap": cb, "subgroup_ci": sg}
    Path(OUTDIR).mkdir(parents=True, exist_ok=True)
    with open(Path(OUTDIR) / "d55_robustness_offline.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n结果 JSON -> {OUTDIR}/d55_robustness_offline.json")
    return out


# ---------------------------------------------------------------------------
# Task C（API）：广度池多种子（seed 123 / 2024）
# ---------------------------------------------------------------------------
def run_task_c_g3(seed: int, shard: int, n_shards: int):
    """G3 广度池换抽样 seed 重跑（对话 seed 保持 42，隔离「抽样」变量）。"""
    from scripts.d49_main_conduction import (  # noqa: E402
        load_g3, process_one, ConditionalSimulator_load, Discriminator_load,
        _qwen_client, MAX_TURNS, N_REPS, WORKERS)

    cases = load_g3(1000, seed=seed)
    cases = cases[shard::n_shards]

    outdir = Path(OUTDIR) / f"g3_seed{seed}"
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / f"dialogues_s{shard}.jsonl"

    done = set()
    if resfile.exists():
        for line in open(resfile, encoding="utf-8"):
            line = line.strip()
            if line:
                try:
                    done.add(json.loads(line)["case_id"])
                except (json.JSONDecodeError, KeyError):
                    pass
    todo = [c for c in cases if c["case_id"] not in done]
    print(f"[g3_seed{seed}] shard {shard}/{n_shards}：{len(cases)} 例，"
          f"已完成 {len(done)}，待跑 {len(todo)}", flush=True)
    if not todo:
        print("无待跑任务")
        return

    client = _qwen_client()
    sim = ConditionalSimulator_load()
    disc = Discriminator_load(outdir / f"disc_cache_s{shard}.jsonl")
    process_one.sim = sim
    process_one.disc = disc
    process_one.group = f"g3_seed{seed}"

    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(process_one, client, c, arm): (c["case_id"], arm)
                   for c in todo for arm in ("open", "leading", "normalizing")}
        for fut in as_completed(futures):
            cid, arm = futures[fut]
            try:
                rec = fut.result()
            except Exception as e:  # noqa: BLE001
                rec = {"group": f"g3_seed{seed}", "arm": arm, "case_id": cid,
                       "fatal_error": str(e)[:200]}
            with lock:
                with open(resfile, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                n += 1
                el = time.time() - t0
                if n % 10 == 0 or n == len(todo) * 3:
                    print(f"[g3_seed{seed}] {n}/{len(todo) * 3} {el:.0f}s "
                          f"({el / n:.1f}s/例)", flush=True)
    print(f"[g3_seed{seed}] shard {shard} 完成 -> {resfile}", flush=True)


def summarize_g3_multiseed():
    """汇总 G3 多种子的 open vs leading 主效应（与 seed 42 的 +13.50pp 对比）。"""
    seeds = []
    for fp in sorted(glob.glob(f"{OUTDIR}/g3_seed*/dialogues_s*.jsonl")):
        seed = int(fp.split("/")[-2].replace("g3_seed", ""))
        if seed not in seeds:
            seeds.append(seed)

    out = {}
    print("\n" + "=" * 72)
    print("Task C-3：广度池多种子（open vs leading 主效应）")
    print("=" * 72)
    for seed in sorted(seeds):
        rows = []
        for fp in glob.glob(f"{OUTDIR}/g3_seed{seed}/dialogues_s*.jsonl"):
            for line in open(fp, encoding="utf-8"):
                line = line.strip()
                if line:
                    r = json.loads(line)
                    if "p_correct" in r:
                        rows.append(r)
        o = {r["case_id"]: r for r in rows if r["arm"] == "open"}
        l = {r["case_id"]: r for r in rows if r["arm"] == "leading"}
        pairs = [(cid, o[cid], l[cid]) for cid in o if cid in l]
        if not pairs:
            continue
        acc_o = sum(1 for _, ro, _ in pairs if ro["majority_correct"]) / len(pairs)
        acc_l = sum(1 for _, _, rl in pairs if rl["majority_correct"]) / len(pairs)
        delta = acc_o - acc_l
        out[f"seed{seed}"] = {"n": len(pairs), "acc_open": acc_o,
                              "acc_leading": acc_l, "delta": delta}
        print(f"  seed {seed}: n={len(pairs)} open={acc_o:.4f} leading={acc_l:.4f} "
              f"Δ={delta:+.4f}")
    # 附 seed 42 参考值（若 D-49 G3 落盘在）
    d49 = json.load(open(f"{D49_DIR}/d49_main_conduction.json", encoding="utf-8"))
    ge = d49.get("g3_main_effect", {})
    if ge:
        print(f"  [参考] seed 42（D-49 已验收）: n={ge.get('n_pairs')} "
              f"Δ={ge.get('delta'):+.4f}")

    with open(Path(OUTDIR) / "d55_g3_multiseed.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n结果 JSON -> {OUTDIR}/d55_g3_multiseed.json")
    return out


# ---------------------------------------------------------------------------
# 汇总（Task A + Task C 全量）
# ---------------------------------------------------------------------------
def summarize():
    out = {}
    ca = Path(OUTDIR) / "d55_callon_heldout.json"
    co = Path(OUTDIR) / "d55_robustness_offline.json"
    cm = Path(OUTDIR) / "d55_g3_multiseed.json"
    if ca.exists():
        out["callon"] = json.load(open(ca, encoding="utf-8"))
    if co.exists():
        out["robustness_offline"] = json.load(open(co, encoding="utf-8"))
    if cm.exists():
        out["g3_multiseed"] = json.load(open(cm, encoding="utf-8"))
    with open(Path(OUTDIR) / "d55_summary.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)
    print("汇总 JSON ->", Path(OUTDIR) / "d55_summary.json")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--task-a", action="store_true", help="Callon 复现 + 零模拟（离线）")
    ap.add_argument("--task-c-offline", action="store_true", help="cluster bootstrap + 亚组 CI（离线）")
    ap.add_argument("--task-c-g3", action="store_true", help="G3 多种子（API）")
    ap.add_argument("--seed", type=int, default=None, help="G3 抽样 seed（123/2024）")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--summarize", action="store_true")
    args = ap.parse_args()

    if args.task_a:
        run_task_a()
    elif args.task_c_offline:
        run_task_c_offline()
    elif args.task_c_g3:
        assert args.seed is not None, "--seed 必填（123/2024）"
        run_task_c_g3(args.seed, args.shard, args.n_shards)
    elif args.summarize:
        summarize()
    else:
        ap.print_help()
