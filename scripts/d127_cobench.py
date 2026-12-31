"""D-127 任务 C：CoBench 统一为逐例配对多数投票（qwen-max 单模型）。

统一口径（派单 §五）：
  - 使用原 CoBench 100 class-B + 35 class-A（data/p2self_formal140_20261203.json）。
  - 四类输入：full history(V0)、remove key oral facts(V1@all)、
    remove equal-volume filler(V1')、chief complaint only(V3)。
  - qwen-max 主判官，三次诊断文本 majority，qwen-plus 判等（疾病层）。
  - 逐例配对 full vs 每个 deletion 变体，分别报告 A/B 两类 accuracy、Δ、b:c、N。

渲染复用 m3_1e_s05.render_case（objective-slot assertion 已内置）。

硬判据（派单 §五）：
  - class-B 配对差以 1/100 为最小单位，class-A 以 1/35 为最小单位。

用法：
  python scripts/d127_cobench.py --shard 0 --n-shards 8
  python scripts/d127_cobench.py --analyze
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv

from src.m3_2_harness import _qwen_client
from scripts.d47_anchor_synthesis import call_diag, call_judge_disease
from scripts.m3_1e_s05 import render_case  # 四变体渲染（含客观槽保护断言）

load_dotenv()

SEED = 42
N_REPS = 3
WORKERS = 8
OUTDIR = "outputs/d127_cobench"
DATA = "data/p2self_formal140_20261203.json"

# 四类输入（映射到 m3_1e 变体）
VARIANTS = ["V0", "V1@all", "V1'", "V3"]
VARIANT_LABEL = {
    "V0": "full_history",
    "V1@all": "remove_key_oral",
    "V1'": "remove_equal_volume_filler",
    "V3": "chief_complaint_only",
}


def load_cases() -> list[dict]:
    return json.load(open(DATA, encoding="utf-8"))


def process_one(client, case: dict) -> dict:
    cid = case["case_id"]
    gold = case["gold"]["diagnosis"]
    rec = {
        "case_id": cid,
        "key_source": case["key_source"],
        "n_oral_key": case.get("n_oral_key"),
        "variants": {},
    }
    for vname in VARIANTS:
        text, n_removed = render_case(case, vname)
        if vname == "V1@all":
            assert n_removed == case["n_oral_key"], \
                f"{cid}: V1@all 挖 {n_removed} != n_oral_key {case['n_oral_key']}"
        reps = [call_diag(client, text) for _ in range(N_REPS)]
        norm = [r.strip().lower() for r in reps
                if r.strip() and not r.startswith("__ERR__")]
        majority = Counter(norm).most_common(1)[0][0] if norm else ""
        majority_correct = call_judge_disease(client, majority, gold)
        rec["variants"][vname] = {
            "reps": reps,
            "majority": majority,
            "majority_correct": majority_correct,
            "n_removed": n_removed,
            "gold": gold,
        }
    return rec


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


def run(shard: int, n_shards: int, smoke: int):
    cases = load_cases()
    cases = cases[shard::n_shards]
    if smoke:
        cases = cases[:smoke]

    outdir = Path(OUTDIR)
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / f"per_case_s{shard}.jsonl"
    done = load_done(resfile)
    todo = [c for c in cases if c["case_id"] not in done]

    print(f"[d127-C] shard {shard}/{n_shards}: 分片 {len(cases)} 例, "
          f"已完成 {len(done)}, 待跑 {len(todo)}", flush=True)
    if not todo:
        print("无待跑任务")
        return

    client = _qwen_client()
    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(process_one, client, c): c["case_id"] for c in todo}
        for fut in as_completed(futures):
            cid = futures[fut]
            try:
                rec = fut.result()
            except Exception as e:  # noqa: BLE001
                rec = {"case_id": cid, "fatal_error": str(e)[:200]}
            with lock:
                with open(resfile, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                n += 1
                el = time.time() - t0
                if n % 5 == 0 or n == len(todo):
                    print(f"[d127-C] {n}/{len(todo)} {el:.0f}s ({el/n:.1f}s/例)",
                          flush=True)
    print(f"[d127-C] shard {shard} 完成 {n} 例 -> {resfile}", flush=True)


# ---------------------------------------------------------------------------
# 汇总
# ---------------------------------------------------------------------------
def load_rows() -> dict[str, dict]:
    rows = {}
    for fp in sorted(Path(OUTDIR).glob("per_case_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            if "variants" in r:
                rows[r["case_id"]] = r
    return rows


def mcnemar(a: dict[str, bool], b: dict[str, bool]) -> dict:
    b_cnt = c_cnt = 0
    for cid, x in a.items():
        y = b.get(cid)
        if y is None:
            continue
        if x and not y:
            b_cnt += 1
        elif y and not x:
            c_cnt += 1
    n = b_cnt + c_cnt
    p = 1.0
    if n > 0:
        p = 0.0
        for k in range(n + 1):
            prob = math.comb(n, k) * (0.5 ** n)
            if abs(k - n / 2) >= abs(b_cnt - n / 2):
                p += prob
    return {"b": b_cnt, "c": c_cnt, "n": n, "p": p}


def analyze():
    rows = load_rows()
    out = {"config": {"n_reps": N_REPS, "diag_model": "qwen-max",
                      "judge_layer": "qwen-plus (disease)", "seed": SEED}}
    out["n_cases"] = len(rows)

    a_cids = [cid for cid, r in rows.items() if r["key_source"] == "A"]
    b_cids = [cid for cid, r in rows.items() if r["key_source"] == "B"]
    out["n_A"] = len(a_cids)
    out["n_B"] = len(b_cids)

    def acc(cids, variant):
        n = len(cids)
        if not n:
            return 0.0, 0
        k = sum(1 for cid in cids
                if rows[cid]["variants"][variant]["majority_correct"])
        return k / n, k

    print("=" * 72)
    print("D-127 任务 C：CoBench 逐例配对 majority（qwen-max 单模型）")
    print("=" * 72)
    print(f"总例数 {len(rows)}（A {len(a_cids)} / B {len(b_cids)}）")

    # 逐变体逐组 accuracy
    acc_table = {}
    for grp, cids in [("A", a_cids), ("B", b_cids)]:
        acc_table[grp] = {}
        for v in VARIANTS:
            a, k = acc(cids, v)
            acc_table[grp][v] = {"acc": round(a, 6), "k": k, "n": len(cids)}
            print(f"  {grp} {VARIANT_LABEL[v]:<28} acc={a:.4f} ({k}/{len(cids)})")
    out["acc_by_group_variant"] = acc_table

    # 逐例配对：full vs 每个 deletion 变体
    pair_deltas = {}
    for v in ["V1@all", "V1'", "V3"]:
        for grp, cids in [("A", a_cids), ("B", b_cids)]:
            full = {cid: rows[cid]["variants"]["V0"]["majority_correct"]
                    for cid in cids}
            var = {cid: rows[cid]["variants"][v]["majority_correct"]
                   for cid in cids}
            delta = acc(cids, "V0")[0] - acc(cids, v)[0]
            mv = mcnemar(full, var)
            pair_deltas[f"{grp}_{v}"] = {
                "delta": round(delta, 6),
                "mcnemar": mv,
                "n": len(cids),
                "full_k": acc(cids, "V0")[1],
                "variant_k": acc(cids, v)[1],
            }
            print(f"  {grp} Δ(full − {VARIANT_LABEL[v]:<22}) = {delta:+.4f} "
                  f"(b:c {mv['b']}:{mv['c']}, p={mv['p']:.3e})")

            # 硬判据：配对差以 1/N 为最小单位
            denom = 35 if grp == "A" else 100
            delta_x_denom = delta * denom
            integer_ok = abs(delta_x_denom - round(delta_x_denom)) < 1e-6
            pair_deltas[f"{grp}_{v}"]["delta_x_N"] = delta_x_denom
            pair_deltas[f"{grp}_{v}"]["hard_integer_step"] = bool(integer_ok)
            print(f"    Δ×{denom} = {delta_x_denom:.4f} -> 整数步长: {integer_ok}")
    out["paired_deltas"] = pair_deltas

    out_path = Path(OUTDIR) / "cobench_summary.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n汇总 JSON -> {out_path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--smoke", type=int, default=0)
    ap.add_argument("--analyze", action="store_true")
    args = ap.parse_args()

    if args.analyze:
        analyze()
    else:
        run(args.shard, args.n_shards, args.smoke)
