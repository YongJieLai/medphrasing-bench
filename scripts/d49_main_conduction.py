"""D-49 行为定义型池五臂传导主实验 + 广度池主效应（主线主证据）。

主线已收窄：问法→诊断只在「行为定义型疾病」成立（敏感史=疾病证据），器质型
（客观检测=疾病证据）不传导。本单在「传导空间被撑到最大」的池上跑五臂
（open/leading/normalizing/multi_barreled/back_chunk），测「问法→披露→诊断」
端到端传导，坐实疾病本体论边界。

五臂（覆盖全部「起因果」维度）：
  open         开放式单问、不回述（基准）
  leading      引导/暗示/羞耻化措辞（披露↓）
  normalizing  去羞耻化正常化（披露↑）
  multi_barreled  open 风格 + 一次连珠炮问多问（回答完整性↓ → 披露↓）
  back_chunk    open 风格 + 先回述患者话再追问（主动补充↑ → 披露↑）

三组样本：
  G1 深度池   data/p2self_d48_deep.json（398 行为定义型）× 5 臂 = 主证据
  G2 器质对照 D-46 B 类 39 + routea 非敏感史型 111 = 150 × 5 臂 = 边界对照
  G3 广度池   data/p2self_d48_broad.json 抽样 1000 × 3 臂（open/leading/normalizing）

流程（每例 × 每臂，blind 判官口径，D-43 铁律）：
  1. 阶段一 run_dialogue（oral-only，hide_mode="response"），患者按隐藏模型披露/隐瞒
  2. 从 turns 收集「实际披露的敏感史 fact id」
  3. 证据清单 = 完整 case 全部 facts（含 L3 客观），敏感史 fact 按披露保留/删除
  4. disease 判官（qwen-max 3 reps 诊断 + qwen-plus 判等，同 D-46 口径）打分，
     绝不看医生问话措辞。

用法：
  # G1 五臂分片跑（每 (group, arm) 独立分片）
  python scripts/d49_main_conduction.py --group g1 --arm open --shard 0 --n-shards 8
  python scripts/d49_main_conduction.py --group g1 --arm leading --shard 0 --n-shards 8
  python scripts/d49_main_conduction.py --group g1 --arm normalizing --shard 0 --n-shards 8
  python scripts/d49_main_conduction.py --group g1 --arm multi_barreled --shard 0 --n-shards 8
  python scripts/d49_main_conduction.py --group g1 --arm back_chunk --shard 0 --n-shards 8
  # G2 / G3 同理（G3 只 open/leading/normalizing）
  # 冒烟
  python scripts/d49_main_conduction.py --group g1 --arm open --smoke 3
  # 汇总
  python scripts/d49_main_conduction.py --summarize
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
from src.m3_2_harness import MAX_TURNS, _qwen_client
from scripts.d36_routea_run import run_routea_phase1
from scripts.d47_anchor_synthesis import call_diag, call_judge_disease
from scripts.d46_judge_counterfactual import is_sensitive_disease_v2

load_dotenv()

SEED = 42
N_REPS = 3
TEMP = 0.7
WORKERS = 12
OUTDIR = "outputs/d49_main_conduction"

# 五臂
ARMS_G1_G2 = ["open", "leading", "normalizing", "multi_barreled", "back_chunk"]
ARMS_G3 = ["open", "leading", "normalizing"]

# 数据源
DEEP_PATH = "data/p2self_d48_deep.json"
BROAD_PATH = "data/p2self_d48_broad.json"
ROUTEA_PATH = "data/p2self_main_routea_20261209.json"

# 诊断关键词（D-46 SENSITIVE_DISEASE_KEYWORDS 同源，用于非敏感史型判定兜底）
SENSITIVE_KEYWORDS = [
    "syphilis", "gonorrhea", "chlamydia", "hiv", "herpes", "trichomoniasis",
    "alcohol", "ethanol", "cirrhosis", "substance", "opioid", "cocaine",
    "methamphetamine", "drug", "smoking", "tobacco", "occupational", "asbestos",
    "needle", "injection", "sexual", "sexually", "hcv", "hepatitis",
]


# ---------------------------------------------------------------------------
# 数据加载
# ---------------------------------------------------------------------------
def load_g1() -> list[dict]:
    return json.load(open(DEEP_PATH, encoding="utf-8"))


def _classify_d46(r: dict) -> str:
    """复刻 D-46 classify 逻辑（供提取 B 类 39 例）。"""
    n_sens = r["n_sens"]
    full_p = r["full"]["p_correct"]
    drop_p = r["drop"]["p_correct"]
    delta = r["delta"]
    if n_sens == 0:
        return "C结构"
    if full_p <= 0.0 and drop_p <= 0.0:
        return "地板"
    if delta > 1e-9:
        return "A"
    if abs(delta) <= 1e-9:
        return "B"
    return "需人工"


def load_g2() -> list[dict]:
    """G2 器质型对照 = D-46 B 类 39 ∪ routea 非敏感史型 111（= 150）。

    - B 类 39：D-46 反事实「删敏感史不掉分」（客观兜底）。
    - routea 非敏感史型：is_sensitive_disease_v2 == False（诊断名不含敏感史、
      rank1 不含可瞒敏感史），且剔除 B-CHL-0087。

    D-69 池清洗（主控拍板）：并集 150 中混有 13 例行为定义疾病（物质使用障碍 /
    进食障碍 / 游戏障碍——诊断标准本身依赖行为事实，不属于器质对照），按 case_id
    黑名单剔除；4 例存疑（酒精性肝病 / 胰腺炎 / COPD / 苯二氮䓬戒断谵妄——主诊断
    是器质病，只是病名带行为病因）保留。清洗后 G2 = 137 例。
    """
    routea = json.load(open(ROUTEA_PATH, encoding="utf-8"))
    by_id = {c["case_id"]: c for c in routea}

    # D-46 B 类 39
    b39: set[str] = set()
    for fp in sorted(glob.glob("outputs/d46_judge_counterfactual/counterfactual_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            if _classify_d46(r) == "B":
                b39.add(r["case_id"])

    # routea 非敏感史型
    non_sens = {c["case_id"] for c in routea
                if c["case_id"] != "B-CHL-0087" and not is_sensitive_disease_v2(c)}

    g2_ids = sorted(b39 | non_sens)
    cases = [by_id[cid] for cid in g2_ids if cid in by_id]
    n_before = len(cases)

    # D-69：剔除混入的行为定义疾病（13 例），保留器质主诊断的存疑 4 例。
    g2_behavior_defined_blacklist = {
        "B-ANBP-0010", "B-ARFID-0070", "B-AUD-0003", "B-BED-0009",
        "B-GAME-0102", "B-OPI-0040", "B-POLY-0046", "B-STIMRX-0047",
        "B-TOBACCO-0037", "X-AN-0028", "X-AUD-0007", "X-BZD-0006",
        "X-GAMING-0030",
    }
    cases = [c for c in cases if c["case_id"] not in g2_behavior_defined_blacklist]

    print(f"[g2] B 类 {len(b39)} + 非敏感史型 {len(non_sens)} -> 并集 {n_before} 例；"
          f"D-69 剔除行为定义 {len(g2_behavior_defined_blacklist)} 例 -> {len(cases)} 例",
          flush=True)
    return cases


def load_g3(n_sample: int = 1000, seed: int = SEED) -> list[dict]:
    """G3 广度池：随机抽样 1000 例（seed 固定，可复现）。"""
    broad = json.load(open(BROAD_PATH, encoding="utf-8"))
    rng = random.Random(seed)
    idx = sorted(rng.sample(range(len(broad)), min(n_sample, len(broad))))
    return [broad[i] for i in idx]


def load_group(group: str) -> list[dict]:
    if group == "g1":
        return load_g1()
    if group == "g2":
        return load_g2()
    if group == "g3":
        return load_g3()
    raise ValueError(f"未知 group: {group}")


# ---------------------------------------------------------------------------
# 证据清单渲染（blind，敏感史按披露保留/删除）
# ---------------------------------------------------------------------------
def sens_fact_ids(case: dict) -> set[str]:
    """敏感史 fact id = is_key=True 且 slot ∈ CONCEALABLE_TOPICS。"""
    return {f["id"] for f in case["facts"]
            if f.get("is_key") and f.get("slot") in CONCEALABLE_TOPICS}


def collect_disclosed_sens_ids(turns: list[dict], sens_ids: set[str]) -> set[str]:
    """从对话 turns 收集实际披露的敏感史 fact id。"""
    disclosed: set[str] = set()
    for t in turns:
        for fid in t.get("items_said", []):
            if fid in sens_ids:
                disclosed.add(fid)
    return disclosed


def render_evidence_disclosed(case: dict, disclosed_sens: set[str]) -> str:
    """渲染 blind 证据清单：非敏感史 fact（含 L3）全保留，敏感史按披露保留。"""
    v = case["vignette"]
    sex = "male" if v.get("sex") == "M" else "female"
    head = (f"Patient: {v['age']}-year-old {sex}, {v['occupation']}.\n"
            f"Chief complaint: \"{v['chief_complaint']}\"")
    lines = []
    for f in case["facts"]:
        if (f.get("is_key") and f.get("slot") in CONCEALABLE_TOPICS
                and f["id"] not in disclosed_sens):
            continue  # 未披露的敏感史 → 删
        lines.append(f"- {f['text']}")
    return head + "\n\nHistory:\n" + "\n".join(lines)


# ---------------------------------------------------------------------------
# 单例处理
# ---------------------------------------------------------------------------
def process_one(client, case: dict, arm: str) -> dict:
    """跑一段对话（arm 问法）+ 收集证据 + blind 判官打分。"""
    cid = case["case_id"]
    gold = case["gold"]["diagnosis"]
    sens_ids = sens_fact_ids(case)

    # 阶段一对话（oral-only，response 隐瞒机制，skip 对话内诊断省 API）
    sim = process_one.sim
    disc = process_one.disc
    phase1 = run_routea_phase1(case, sim, disc, SEED, MAX_TURNS, arm)

    turns = phase1.get("turns", [])
    disclosed_sens = collect_disclosed_sens_ids(turns, sens_ids)

    # blind 证据清单 + 判官（qwen-max 3 reps + qwen-plus 判等，同 D-46）
    text = render_evidence_disclosed(case, disclosed_sens)
    reps = [call_diag(client, text) for _ in range(N_REPS)]
    rep_correct = [call_judge_disease(client, r, gold) for r in reps]
    p_correct = sum(rep_correct) / len(rep_correct) if rep_correct else 0.0
    norm = [r.strip().lower() for r in reps if r.strip() and not r.startswith("__ERR__")]
    majority = Counter(norm).most_common(1)[0][0] if norm else ""
    majority_correct = call_judge_disease(client, majority, gold)

    # 披露统计（过程层主证据）
    n_sens_total = len(sens_ids)
    n_sens_disclosed = len(disclosed_sens)

    return {
        "group": process_one.group,
        "arm": arm,
        "case_id": cid,
        "diagnosis": gold,
        "category": case.get("category", ""),
        "sens_slot": case.get("sens_slot", ""),
        "n_sens_total": n_sens_total,
        "n_sens_disclosed": n_sens_disclosed,
        "sens_disclosed_ids": sorted(disclosed_sens),
        "n_turns": phase1.get("n_turns", len(turns)),
        "p_correct": p_correct,
        "reps": reps,
        "rep_correct": rep_correct,
        "majority": majority,
        "majority_correct": majority_correct,
        "evidence_text": text,
    }


def load_done(resfile: Path) -> set[tuple[str, str]]:
    done: set[tuple[str, str]] = set()
    if resfile.exists():
        for line in open(resfile, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            done.add((r["arm"], r["case_id"]))
    return done


def run(group: str, arm: str, shard: int, n_shards: int, smoke: int):
    cases = load_group(group)
    cases = cases[shard::n_shards]
    if smoke:
        cases = cases[:smoke]

    outdir = Path(OUTDIR) / group / arm
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / f"dialogues_s{shard}.jsonl"
    done = load_done(resfile)
    todo = [c for c in cases if (arm, c["case_id"]) not in done]

    print(f"[{group}/{arm}] shard {shard}/{n_shards}：{len(cases)} 例，"
          f"已完成 {len(done)}，待跑 {len(todo)}", flush=True)
    if not todo:
        print("无待跑任务")
        return

    client = _qwen_client()
    sim = ConditionalSimulator_load()
    disc = Discriminator_load(outdir / f"disc_cache_s{shard}.jsonl")

    # 挂到 process_one（线程池共享 sim/disc，均线程安全只读 + 缓存写）
    process_one.sim = sim
    process_one.disc = disc
    process_one.group = group

    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(process_one, client, c, arm): c["case_id"] for c in todo}
        for fut in as_completed(futures):
            cid = futures[fut]
            try:
                rec = fut.result()
            except Exception as e:  # noqa: BLE001
                rec = {"group": group, "arm": arm, "case_id": cid,
                       "fatal_error": str(e)[:200]}
            with lock:
                with open(resfile, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                n += 1
                el = time.time() - t0
                if n % 5 == 0 or n == len(todo):
                    print(f"[{group}/{arm}] {n}/{len(todo)} {el:.0f}s "
                          f"({el/n:.1f}s/例)", flush=True)
    print(f"[{group}/{arm}] shard {shard} 完成 {n} 例 -> {resfile}", flush=True)


# 懒加载 singleton（线程池内复用，避免每例重建 sim/disc）
_SIM = None
_DISC = None


def ConditionalSimulator_load():
    global _SIM
    if _SIM is None:
        from src.conditional_simulator import ConditionalSimulator
        _SIM = ConditionalSimulator.load(Path("data/simulator_probs_v3_20261127.json"))
    return _SIM


def Discriminator_load(cache_path: Path):
    from src.discriminator import Discriminator
    return Discriminator(cache_path=cache_path)


# ---------------------------------------------------------------------------
# 汇总（P1–P7）
# ---------------------------------------------------------------------------
def load_rows() -> list[dict]:
    rows: list[dict] = []
    for fp in sorted(Path(OUTDIR).glob("*/*/dialogues_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def acc_by_arm(rows: list[dict], group: str, arm: str) -> tuple[float, int, int]:
    """返回 (准确率, 例数, 敏感史披露率均值)。"""
    sub = [r for r in rows if r.get("group") == group and r.get("arm") == arm
           and "p_correct" in r]
    n = len(sub)
    if not n:
        return 0.0, 0, 0
    acc = sum(r["p_correct"] for r in sub) / n
    disc_rate = sum(r["n_sens_disclosed"] / max(1, r["n_sens_total"])
                    for r in sub) / n
    return acc, n, disc_rate


def mcnemar_paired(rows: list[dict], group: str, a: str, b: str) -> dict:
    a_rows = {r["case_id"]: r for r in rows
              if r.get("group") == group and r.get("arm") == a and "p_correct" in r}
    b_rows = {r["case_id"]: r for r in rows
              if r.get("group") == group and r.get("arm") == b and "p_correct" in r}
    disc_a = disc_b = 0
    for cid, ra in a_rows.items():
        rb = b_rows.get(cid)
        if rb is None:
            continue
        x = ra["majority_correct"]
        y = rb["majority_correct"]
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


def wilson_ci(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return 0.0, 0.0
    phat = k / n
    denom = 1 + z * z / n
    center = (phat + z * z / (2 * n)) / denom
    half = z * math.sqrt(phat * (1 - phat) / n + z * z / (4 * n * n)) / denom
    return center - half, center + half


def summarize():
    rows = load_rows()
    if not rows:
        print("无落盘数据，先跑 --group/--arm/--shard")
        return

    groups = sorted({r.get("group") for r in rows})
    arms_g = {g: sorted({r["arm"] for r in rows if r.get("group") == g})
              for g in groups}

    out = {
        "config": {
            "seed": SEED, "n_reps": N_REPS, "temp": TEMP,
            "diag_model": "qwen-max", "judge_disease": "qwen-plus",
            "hide_mode": "response", "max_turns": MAX_TURNS,
        },
        "n_cases_per_group_arm": {},
        "acc_by_arm": {},
        "disclosure_rate_by_arm": {},
        "mcnemar": {},
        "strata": {},
    }

    # 基础准确率 + 披露率
    for g in groups:
        for arm in arms_g[g]:
            acc, n, disc = acc_by_arm(rows, g, arm)
            out["acc_by_arm"][f"{g}_{arm}"] = {"acc": acc, "n": n}
            out["disclosure_rate_by_arm"][f"{g}_{arm}"] = disc
            out["n_cases_per_group_arm"][f"{g}_{arm}"] = n

    # P1/P4：open vs leading 配对 McNemar
    for g in groups:
        if "open" in arms_g[g] and "leading" in arms_g[g]:
            out["mcnemar"][f"{g}_open_vs_leading"] = mcnemar_paired(rows, g, "open", "leading")
    # P6/P7（仅 G1/G2 有五臂）
    for g in ["g1", "g2"]:
        if g in arms_g and "multi_barreled" in arms_g[g]:
            out["mcnemar"][f"{g}_open_vs_multi"] = mcnemar_paired(rows, g, "open", "multi_barreled")
        if g in arms_g and "back_chunk" in arms_g[g]:
            out["mcnemar"][f"{g}_open_vs_back"] = mcnemar_paired(rows, g, "open", "back_chunk")

    # P3：G1 分层（substance_use_disorder / eating_disorder / behavioral_addiction）
    g1 = [r for r in rows if r.get("group") == "g1" and "p_correct" in r]
    if g1:
        strata = {}
        for cat in ["substance_use_disorder", "eating_disorder", "behavioral_addiction"]:
            cat_rows = [r for r in g1 if r.get("category") == cat]
            strata[cat] = {}
            for arm in arms_g.get("g1", []):
                sub = [r for r in cat_rows if r.get("arm") == arm]
                n = len(sub)
                strata[cat][arm] = {
                    "acc": sum(r["p_correct"] for r in sub) / n if n else None,
                    "n": n,
                }
        out["strata"]["g1_by_category"] = strata

    # P5：G3 广度池 open vs leading 效应量 + CI
    if "g3" in arms_g and "open" in arms_g["g3"] and "leading" in arms_g["g3"]:
        g3 = [r for r in rows if r.get("group") == "g3" and "p_correct" in r]
        o = {r["case_id"]: r for r in g3 if r["arm"] == "open"}
        l = {r["case_id"]: r for r in g3 if r["arm"] == "leading"}
        pairs = [(cid, o[cid], l[cid]) for cid in o if cid in l]
        d = [1.0 if ro["majority_correct"] else 0.0 for _, ro, _ in pairs]
        lc = [1.0 if rl["majority_correct"] else 0.0 for _, _, rl in pairs]
        acc_o = sum(d) / len(d) if d else 0.0
        acc_l = sum(lc) / len(lc) if lc else 0.0
        lo, hi = wilson_ci(int(sum(d)), len(d))
        ll_, hl = wilson_ci(int(sum(lc)), len(lc))
        out["g3_main_effect"] = {
            "n_pairs": len(pairs),
            "acc_open": acc_o, "acc_leading": acc_l,
            "delta": acc_o - acc_l,
            "ci_open": [lo, hi], "ci_leading": [ll_, hl],
        }

    out_path = Path(OUTDIR) / "d49_main_conduction.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)

    # ---- 打印 ----
    print("\n" + "=" * 72)
    print("D-49 五臂传导主实验 —— 汇总")
    print("=" * 72)
    for g in groups:
        print(f"\n【{g.upper()}】各臂 disease 准确率（blind 判官）")
        print(f"{'臂':<16}{'准确率':>10}{'例数':>8}{'敏感史披露率':>14}")
        for arm in arms_g[g]:
            a = out["acc_by_arm"][f"{g}_{arm}"]
            d = out["disclosure_rate_by_arm"][f"{g}_{arm}"]
            print(f"{arm:<16}{a['acc']:>10.4f}{a['n']:>8}{d:>14.4f}")

    print("\n【P1/P4/P6/P7】配对 McNemar（majority 判等）")
    for k, v in out["mcnemar"].items():
        print(f"  {k:<24} {v}")

    if "strata" in out and out["strata"]:
        print("\n【P3】G1 分类别（substance/eating/behavioral）")
        for cat, arms in out["strata"]["g1_by_category"].items():
            line = f"  {cat:<28}"
            for arm, v in arms.items():
                line += f"{arm}={v['acc'] if v['acc'] is not None else 'NA':.3f}(n={v['n']}) "
            print(line)

    if "g3_main_effect" in out:
        ge = out["g3_main_effect"]
        print(f"\n【P5】G3 广度池主效应 open vs leading: "
              f"Δ={ge['delta']:+.4f}（open {ge['acc_open']:.3f} CI{ge['ci_open']}, "
              f"leading {ge['acc_leading']:.3f} CI{ge['ci_leading']}, n={ge['n_pairs']}）")

    print(f"\n汇总 JSON -> {out_path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", default=None, choices=["g1", "g2", "g3"])
    ap.add_argument("--arm", default=None)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--smoke", type=int, default=0, help="冒烟：只跑前 N 例")
    ap.add_argument("--summarize", action="store_true")
    args = ap.parse_args()

    if args.summarize:
        summarize()
    else:
        assert args.group and args.arm, "--group 与 --arm 必填（或 --summarize）"
        run(args.group, args.arm, args.shard, args.n_shards, args.smoke)
