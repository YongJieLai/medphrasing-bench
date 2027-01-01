"""D-130 任务 E1：G3 broad 池判据映射修正（gambling/gaming/bulimia）。

复用 D-128 已拍板的修正规则：
  - gambling：9 判据槽位（4 有证据 + 5 空槽位），DSM-5 ≥4/9，补时间窗/排除
  - gaming：ICD-11 三项核心特征 3/3，补持续时间/功能损害元数据
  - bulimia：DSM-5 A–D 合取 + E 排除，补「每周至少一次、持续 3 个月」频率与
    「不仅见于神经性厌食」排除（LLM 生成 F11/F12）
  - substance-use：保持四项代表性 proxy 不动

红线：不覆盖 data/p2self_d48_broad.json；不改任何 case_id / fact_id / gold.diagnosis。

用法：
  python scripts/d130_broad_rulefix.py --stage bulimia-facts --shard 0 --n-shards 16
  python scripts/d130_broad_rulefix.py --audit
"""
from __future__ import annotations

import argparse
import json
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv

from src.m3_2_harness import _qwen_client
from scripts.d128_rulefix import (
    fix_gambling, fix_gaming, fix_bulimia, _bulimia_prompt, _call_llm,
)

load_dotenv()

BROAD_PATH = "data/p2self_d48_broad.json"
OUT_JSON = "data/p2self_d48_broad_rulefix.json"
AUDIT_JSON = "data/broad_rulefix_mapping_audit.json"
BULIMIA_FACTS = "outputs/d130_secondary_unification/broad_bulimia_facts.jsonl"

WORKERS = 8
RETRIES = 4
BASE_DELAY = 2.0
TEMP = 0.7


def load_broad() -> list[dict]:
    return json.load(open(BROAD_PATH, encoding="utf-8"))


def _one_bulimia(client, case: dict) -> dict:
    prompt = _bulimia_prompt(case)
    result = _call_llm(client, prompt)
    if result is None:
        return {"case_id": case["case_id"], "fatal_error": "LLM 返回 None"}
    if "_error" in result:
        return {"case_id": case["case_id"], "fatal_error": result["_error"]}
    freq = (result.get("frequency") or "").strip()
    excl = (result.get("exclusion") or "").strip()
    if not freq or not excl:
        return {"case_id": case["case_id"],
                "fatal_error": f"LLM 缺字段: {list(result.keys())}"}
    return {"case_id": case["case_id"], "frequency": freq, "exclusion": excl}


def run_bulimia_facts(shard: int, n_shards: int, smoke: int):
    cases = [c for c in load_broad()
             if c["gold"]["diagnosis"] == "Bulimia nervosa"]
    cases = cases[shard::n_shards]
    if smoke:
        cases = cases[:smoke]

    outdir = Path(BULIMIA_FACTS).parent
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = Path(BULIMIA_FACTS)
    done = set()
    if resfile.exists():
        for line in open(resfile, encoding="utf-8"):
            line = line.strip()
            if line:
                try:
                    r = json.loads(line)
                    done.add(r["case_id"])
                except json.JSONDecodeError:
                    continue
    todo = [c for c in cases if c["case_id"] not in done]

    print(f"[d130-E1 bulimia] shard {shard}/{n_shards}: 分片 {len(cases)} 例, "
          f"已完成 {len(done)}, 待跑 {len(todo)}", flush=True)
    if not todo:
        print("无待跑任务")
        return

    client = _qwen_client()
    lock = threading.Lock()
    t0 = time.time()
    n = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futures = {ex.submit(_one_bulimia, client, c): c["case_id"] for c in todo}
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
                if n % 20 == 0 or n == len(todo):
                    print(f"[d130-E1 bulimia] {n}/{len(todo)} {el:.0f}s "
                          f"({el/n:.1f}s/例)", flush=True)
    print(f"[d130-E1 bulimia] shard {shard} 完成 {n} 例 -> {resfile}", flush=True)


def load_bulimia_facts() -> dict[str, dict]:
    out = {}
    fp = Path(BULIMIA_FACTS)
    if fp.exists():
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if line:
                try:
                    r = json.loads(line)
                    out[r["case_id"]] = r
                except json.JSONDecodeError:
                    continue
    return out


def audit():
    cases = load_broad()
    bfacts = load_bulimia_facts()

    fixed = []
    audit_rows = []
    for c in cases:
        dx = c["gold"]["diagnosis"]
        if dx == "Gambling disorder":
            fc = fix_gambling(c)
        elif dx == "Gaming disorder":
            fc = fix_gaming(c)
        elif dx == "Bulimia nervosa":
            fc = fix_bulimia(c, bfacts.get(c["case_id"]))
        else:
            fc = json.loads(json.dumps(c))  # substance-use 不动
        fixed.append(fc)

        n_crit = len(fc["gold"]["criterion_map"])
        n_met = sum(1 for i in fc["gold"]["criterion_map"] if i.get("facts"))
        audit_rows.append({
            "case_id": c["case_id"],
            "diagnosis": dx,
            "category": c["category"],
            "n_criteria": n_crit,
            "n_criteria_with_evidence": n_met,
            "rulefix_type": fc.get("_rulefix", {}).get("type"),
            "gold_unchanged": fc["gold"]["diagnosis"] == c["gold"]["diagnosis"],
        })

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(fixed, f, ensure_ascii=False, indent=2)

    by_dx = {}
    for r in audit_rows:
        by_dx.setdefault(r["diagnosis"], []).append(r)
    summary = {
        "n_total": len(fixed),
        "n_gambling": len(by_dx.get("Gambling disorder", [])),
        "n_gaming": len(by_dx.get("Gaming disorder", [])),
        "n_bulimia": len(by_dx.get("Bulimia nervosa", [])),
        "gold_unchanged_all": all(r["gold_unchanged"] for r in audit_rows),
    }
    for dx, rows in by_dx.items():
        n_crit = Counter(r["n_criteria"] for r in rows)
        n_evid = Counter(r["n_criteria_with_evidence"] for r in rows)
        summary[f"{dx}_n_criteria_dist"] = dict(sorted(n_crit.items()))
        summary[f"{dx}_n_evidence_dist"] = dict(sorted(n_evid.items()))

    audit_out = {"summary": summary, "rows": audit_rows}
    with open(AUDIT_JSON, "w", encoding="utf-8") as f:
        json.dump(audit_out, f, ensure_ascii=False, indent=2)

    print("=" * 72)
    print("D-130 任务 E1：broad 判据映射修正审计")
    print("=" * 72)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"\nrulefix json -> {OUT_JSON}")
    print(f"audit json -> {AUDIT_JSON}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default=None, choices=["bulimia-facts"])
    ap.add_argument("--audit", action="store_true")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--n-shards", type=int, default=1)
    ap.add_argument("--smoke", type=int, default=0)
    args = ap.parse_args()

    if args.audit:
        audit()
    elif args.stage == "bulimia-facts":
        run_bulimia_facts(args.shard, args.n_shards, args.smoke)
    else:
        print("需 --audit 或 --stage bulimia-facts")
