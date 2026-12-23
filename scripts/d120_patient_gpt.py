"""D-114（执行侧）：patient backbone → qwen-plus（同 vendor qwen 系列）。

回应主表 Panel (b) patient 维度对称性缺口：把 patient 语言生成层
backbone 从 qwen-flash 换成 qwen-plus（同 vendor），重跑主对比 open vs leading，
验证方向 + 边界（G1 翻、G2 平）是否保持。判官固定 qwen-max。
从 D-83 复制，仅改 PATIENT_BACKBONE 与 OUTDIR 两处，其余口径一致。

范围（最小复现集）：
  G1 深度池（398 例）open + leading 两臂
  G2 器质对照（137 例，D-69 清洗后）open + leading 两臂
  其余 arm（closed/normalizing/multi_barreled/back_chunk）不跑。

口径：majority 二值（majority_correct），Δ=(b−c)/N，McNemar p。
复现目标：方向 + 边界（G1 翻、G2 平），不是 +35.93 精确数值。

用法：
  python scripts/d83_patient_backbone.py --group g1 --arm open --shard 0 --n-shards 8
  python scripts/d83_patient_backbone.py --summarize
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import httpx2
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()


def _openai_client() -> OpenAI:
    """OpenAI 客户端（D-120 patient 换 gpt-4o）：走 ClashX 代理访问官方 API。

    系统环境里的 HTTP(S)_PROXY 是 WorkBuddy 内置代理（会 502），故显式
    trust_env=False + proxy=ClashX，只对本患者渲染模型生效；判官/判等走 qwen 直连。
    """
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        raise RuntimeError("缺少 OPENAI_API_KEY")
    base_url = os.getenv("OPENAI_BASE_URL") or "https://api.openai.com/v1"
    proxy = os.getenv("OPENAI_PROXY_URL")  # 例如 http://127.0.0.1:7890
    if proxy:
        http_client = httpx2.Client(
            proxy=proxy, trust_env=False,
            timeout=httpx2.Timeout(120.0, connect=30.0))
        return OpenAI(api_key=key, base_url=base_url, http_client=http_client)
    return OpenAI(api_key=key, base_url=base_url)


# ---------------------------------------------------------------------------
# 核心改动：换 patient 渲染层 backbone（qwen-flash -> gpt-4o，跨 vendor）
# 通过 src.llm 的 roles 配置覆盖 provider/model，并预注入带 ClashX 代理的
# openai client（src.llm._client 命中缓存即直接返回，不会走 config 再创建）。
# ---------------------------------------------------------------------------
import src.llm as _llm  # noqa: E402

PATIENT_BACKBONE = {"provider": "openai", "model": "gpt-4o"}
_llm._CFG["roles"]["patient"] = dict(PATIENT_BACKBONE)
_llm._clients["openai"] = _openai_client()
print(f"[D-120] patient backbone 切换为: {PATIENT_BACKBONE}", flush=True)

from src.m3_2_harness import MAX_TURNS, _qwen_client  # noqa: E402
from scripts.d36_routea_run import run_routea_phase1  # noqa: E402
from scripts.d47_anchor_synthesis import call_diag, call_judge_disease  # noqa: E402
from scripts.d49_main_conduction import (  # noqa: E402
    load_group,
    sens_fact_ids,
    collect_disclosed_sens_ids,
    render_evidence_disclosed,
)

SEED = 42
N_REPS = 3
WORKERS = 8
OUTDIR = "outputs/d120_patient_gpt"

# leading 臂话题感知强制（D-65 口径）
FORCE_WORDING = {"shame": "leading"}

_SIM = None


def sim_load():
    global _SIM
    if _SIM is None:
        from src.conditional_simulator import ConditionalSimulator
        _SIM = ConditionalSimulator.load(Path("data/simulator_probs_v3_20261127.json"))
    return _SIM


def disc_load(cache_path: Path):
    from src.discriminator import Discriminator
    return Discriminator(cache_path=cache_path)


def process_one(client, case: dict, arm: str, sim, disc, group: str) -> dict:
    cid = case["case_id"]
    gold = case["gold"]["diagnosis"]
    sens_ids = sens_fact_ids(case)

    fw = FORCE_WORDING if arm == "leading" else None
    phase1 = run_routea_phase1(case, sim, disc, SEED, MAX_TURNS, arm,
                               force_wording=fw)
    turns = phase1.get("turns", [])
    disclosed_sens = collect_disclosed_sens_ids(turns, sens_ids)

    text = render_evidence_disclosed(case, disclosed_sens)
    reps = [call_diag(client, text) for _ in range(N_REPS)]
    rep_correct = [call_judge_disease(client, r, gold) for r in reps]
    p_correct = sum(rep_correct) / len(rep_correct) if rep_correct else 0.0
    norm = [r.strip().lower() for r in reps if r.strip() and not r.startswith("__ERR__")]
    majority = Counter(norm).most_common(1)[0][0] if norm else ""
    majority_correct = call_judge_disease(client, majority, gold)

    n_sens_total = len(sens_ids)
    n_sens_disclosed = len(disclosed_sens)

    return {
        "group": group,
        "arm": arm,
        "case_id": cid,
        "diagnosis": gold,
        "category": case.get("category", ""),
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


def load_done(resfile: Path) -> set[str]:
    done = set()
    if resfile.exists():
        for line in open(resfile, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if "case_id" in r:
                done.add(r["case_id"])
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
    todo = [c for c in cases if c["case_id"] not in done]

    print(f"[{group}/{arm}] shard {shard}/{n_shards}: {len(cases)} 例, "
          f"已完成 {len(done)}, 待跑 {len(todo)}", flush=True)
    if not todo:
        print("无待跑任务")
        return

    client = _qwen_client()
    sim = sim_load()
    disc = disc_load(outdir / f"disc_cache_s{shard}.jsonl")

    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(process_one, client, c, arm, sim, disc, group): c["case_id"]
                   for c in todo}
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


# ---------------------------------------------------------------------------
# 汇总
# ---------------------------------------------------------------------------
def _load_dir(path: str) -> dict[str, dict]:
    d = {}
    p = Path(path)
    if not p.exists():
        return d
    for fp in sorted(p.glob("dialogues_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            if "case_id" in r:
                d[r["case_id"]] = r
    return d


def arm_stats(rows: dict[str, dict]) -> dict:
    vals = [r for r in rows.values() if "majority_correct" in r]
    n = len(vals)
    if not n:
        return {"n": 0, "acc": None}
    acc = sum(1.0 if r["majority_correct"] else 0.0 for r in vals) / n
    return {"n": n, "acc": acc}


def mcnemar_paired(open_rows: dict, leading_rows: dict) -> dict:
    b_cnt = c_cnt = 0
    for cid, ra in open_rows.items():
        rb = leading_rows.get(cid)
        if rb is None:
            continue
        if "majority_correct" not in ra or "majority_correct" not in rb:
            continue
        x, y = ra["majority_correct"], rb["majority_correct"]
        if x and not y:
            b_cnt += 1
        elif y and not x:
            c_cnt += 1
    n_disc = b_cnt + c_cnt
    p = 1.0
    if n_disc > 0:
        p = 0.0
        for k in range(n_disc + 1):
            prob = math.comb(n_disc, k) * (0.5 ** n_disc)
            if abs(k - n_disc / 2) >= abs(b_cnt - n_disc / 2):
                p += prob
    return {"b": b_cnt, "c": c_cnt, "n": n_disc, "p": p}


def summarize():
    out = {
        "config": {
            "seed": SEED, "n_reps": N_REPS, "max_turns": MAX_TURNS,
            "patient_backbone": PATIENT_BACKBONE,
            "patient_backbone_原": "qwen-flash",
            "hide_mode": "response",
            "arms": ["open", "leading"],
            "open_arm": "phase1_strategy=open，无 force_wording",
            "leading_arm": "phase1_strategy=leading，force_wording={shame:leading}",
        },
        "by_group": {},
    }

    for g in ["g1", "g2"]:
        opn = _load_dir(f"{OUTDIR}/{g}/open")
        lead = _load_dir(f"{OUTDIR}/{g}/leading")
        if not opn and not lead:
            print(f"[{g}] 无数据，跳过")
            continue
        os_ = arm_stats(opn)
        ls = arm_stats(lead)
        mv = mcnemar_paired(opn, lead) if opn and lead else None
        delta = (os_["acc"] - ls["acc"]) if (os_.get("acc") is not None
                                              and ls.get("acc") is not None) else None
        out["by_group"][g] = {
            "open": os_, "leading": ls,
            "open_vs_leading": mv, "delta": delta,
        }

    out_path = Path(OUTDIR) / "d120_patient_gpt.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)

    def _f(v):
        return "   —" if v is None else f"{v:.4f}"

    print("\n" + "=" * 76)
    print(f"D-120 病人 backbone 复现（patient: qwen-flash -> {PATIENT_BACKBONE['model']}）")
    print("=" * 76)
    for g in ["g1", "g2"]:
        e = out["by_group"].get(g)
        if not e:
            continue
        print(f"\n【{g.upper()}】")
        print(f"  open     acc={_f(e['open']['acc'])}  n={e['open']['n']}")
        print(f"  leading  acc={_f(e['leading']['acc'])}  n={e['leading']['n']}")
        mv = e["open_vs_leading"]
        d = e["delta"]
        if mv:
            print(f"  Δ open−leading = {_f(d)}  (b:c {mv['b']}:{mv['c']}, p={mv['p']:.3e})")
    print(f"\n汇总 JSON -> {out_path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", default=None, choices=["g1", "g2"])
    ap.add_argument("--arm", default=None, choices=["open", "leading"])
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--smoke", type=int, default=0)
    ap.add_argument("--summarize", action="store_true")
    args = ap.parse_args()

    if args.summarize:
        summarize()
    else:
        assert args.group and args.arm, "--group 和 --arm 必填（或 --summarize）"
        run(args.group, args.arm, args.shard, args.n_shards, args.smoke)
