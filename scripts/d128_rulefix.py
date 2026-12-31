"""D-128 任务 A：gambling / gaming / bulimia 诊断规则映射修正。

只修正三类（派单 §一）：
  - gambling 34 例：DSM-5 ≥4/9（补齐 9 判据槽位；缺证据的判据标未满足 facts=[]）
  - gaming 34 例：ICD-11 三项核心特征（source 已正确，补持续时间/功能损害元数据）
  - bulimia 33 例：补频率/持续时间 + 排除检查（新增 2 条 fact，LLM 生成）

红线（派单 §二）：
  - 不覆盖原 json，生成 data/p2self_d48_deep_rulefix.json。
  - 不改 gold diagnosis、不改 case_id、不改既有 fact_id。
  - 新增事实带 slot/source_standard/criterion/is_key/可追溯文本。

用法：
  python scripts/d128_rulefix.py --stage mapping          # 确定性修正（gambling/gaming）
  python scripts/d128_rulefix.py --stage bulimia-facts    # LLM 生成 bulimia 频率/排除 fact
  python scripts/d128_rulefix.py --audit                  # 生成 rulefix json + audit
"""
from __future__ import annotations

import argparse
import json
import sys
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv

from src.m3_2_harness import _qwen_client

load_dotenv()

DEEP_PATH = "data/p2self_d48_deep.json"
OUT_JSON = "data/p2self_d48_deep_rulefix.json"
AUDIT_JSON = "data/rulefix_mapping_audit.json"
BULIMIA_FACTS = "outputs/d128_rulefix/bulimia_facts.jsonl"

WORKERS = 6
RETRIES = 4
BASE_DELAY = 2.0
TEMP = 0.7

# gambling 补齐的 5 条判据槽位（缺证据 → facts=[] 未满足）
GAMBLING_EXTRA_CRITERIA = [
    {"criterion": "chasing losses", "source": "DSM-5 GD A6", "core_rank": 5, "facts": []},
    {"criterion": "lying to conceal extent of gambling", "source": "DSM-5 GD A7",
     "core_rank": 6, "facts": []},
    {"criterion": "jeopardized relationship/job/opportunity", "source": "DSM-5 GD A8",
     "core_rank": 7, "facts": []},
    {"criterion": "illegal acts to finance gambling", "source": "DSM-IV GD A8",
     "core_rank": 8, "facts": []},
    {"criterion": "relies on others for financial rescue", "source": "DSM-5 GD A9",
     "core_rank": 9, "facts": []},
]

GAMBLING_META = {
    "time_window": "12 months",
    "distress_impairment": "clinically significant distress or impairment",
    "exclusion": "not better explained by a manic episode",
    "rule": ">=4 of 9 criteria",
}

GAMING_META = {
    "standard": "ICD-11 6C51 Gaming disorder",
    "duration": "12 months (or shorter if all criteria met and severe)",
    "functional_impairment": "significant impairment in personal, family, social, "
                            "educational, occupational or other important areas",
    "rule": "all 3 core features required",
}


def load_deep() -> list[dict]:
    return json.load(open(DEEP_PATH, encoding="utf-8"))


# ---------------------------------------------------------------------------
# 确定性修正：gambling / gaming
# ---------------------------------------------------------------------------
def fix_gambling(case: dict) -> dict:
    c = json.loads(json.dumps(case))  # 深拷贝
    cm = c["gold"]["criterion_map"]
    # 现有 4 条保留，追加 5 条补齐槽位
    existing = len(cm)
    for i, item in enumerate(GAMBLING_EXTRA_CRITERIA):
        cm.append({
            "criterion": item["criterion"],
            "source": item["source"],
            "core_rank": item["core_rank"],
            "facts": list(item["facts"]),
        })
    c["gold"]["criteria"] = (
        "DSM-5 Gambling Disorder (>=4/9): " + "; ".join(i["criterion"] for i in cm))
    for k, v in GAMBLING_META.items():
        c["gold"][k] = v
    c["_rulefix"] = {
        "type": "gambling_dsm5_4of9",
        "n_criteria_before": existing,
        "n_criteria_after": len(cm),
        "extra_criteria_unmet": [i["criterion"] for i in GAMBLING_EXTRA_CRITERIA],
    }
    return c


def fix_gaming(case: dict) -> dict:
    c = json.loads(json.dumps(case))
    # source 已是 ICD-11，仅核验 + 补元数据
    cm = c["gold"]["criterion_map"]
    for item in cm:
        if "ICD-11" not in (item.get("source") or ""):
            item["source"] = item.get("source", "ICD-11 6C51.0")
    c["gold"]["criteria"] = (
        "ICD-11 Gaming Disorder (all 3 core features): " + "; ".join(i["criterion"] for i in cm))
    for k, v in GAMING_META.items():
        c["gold"][k] = v
    c["_rulefix"] = {
        "type": "gaming_icd11_label",
        "n_criteria": len(cm),
        "sources": [i.get("source") for i in cm],
    }
    return c


# ---------------------------------------------------------------------------
# bulimia：结构修正 + LLM 生成频率/排除 fact
# ---------------------------------------------------------------------------
BULIMIA_FACT_SYS = (
    "You are a clinical vignette writer. Write two first-person patient statements "
    "that are consistent with the patient's existing story (same age, occupation, "
    "complaint, and tone). Output ONLY a JSON object with exactly two keys: "
    "\"frequency\" and \"exclusion\". No other text."
)


def _bulimia_prompt(case: dict) -> str:
    v = case["vignette"]
    sex = "female" if v.get("sex") == "F" else "male"
    existing = "\n".join(f"- [{f['id']}] {f['text']}" for f in case["facts"])
    return (
        f"Patient: {v['age']}-year-old {sex}, {v['occupation']}.\n"
        f"Chief complaint: \"{v['chief_complaint']}\"\n\n"
        f"Existing facts (verbatim, do not contradict):\n{existing}\n\n"
        f"Write two NEW statements this patient would say:\n"
        f"1. \"frequency\": states that the binge eating AND the compensatory behavior "
        f"(e.g. vomiting, laxatives, fasting, over-exercise) both occur on average at "
        f"least once a week, and have been going on for at least 3 months.\n"
        f"2. \"exclusion\": states that this eating problem is NOT happening only "
        f"during episodes of severe underweight / anorexia nervosa (i.e. it occurs at "
        f"a normal or fluctuating weight too).\n"
        f"Write in first person, natural spoken style, one short sentence each."
    )


def _call_llm(client, prompt: str) -> dict:
    last = None
    for attempt in range(RETRIES):
        try:
            resp = client.chat.completions.create(
                model="qwen-max",
                messages=[{"role": "system", "content": BULIMIA_FACT_SYS},
                          {"role": "user", "content": prompt}],
                temperature=TEMP, max_tokens=300)
            content = (resp.choices[0].message.content or "").strip()
            # 剥离可能的 markdown 代码块
            if content.startswith("```"):
                content = content.strip("`")
                content = content.replace("json", "", 1).strip()
            return json.loads(content)
        except Exception as e:  # noqa: BLE001
            last = e
            if attempt < RETRIES - 1:
                time.sleep(BASE_DELAY * (2 ** attempt))
    return {"_error": str(last)[:120]}


def run_bulimia_facts(shard: int, n_shards: int, smoke: int):
    cases = [c for c in load_deep() if c["gold"]["diagnosis"] == "Bulimia nervosa"]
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
                r = json.loads(line)
                done.add(r["case_id"])
    todo = [c for c in cases if c["case_id"] not in done]

    print(f"[d128-A bulimia] shard {shard}/{n_shards}: 分片 {len(cases)} 例, "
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
                if n % 5 == 0 or n == len(todo):
                    print(f"[d128-A bulimia] {n}/{len(todo)} {el:.0f}s "
                          f"({el/n:.1f}s/例)", flush=True)
    print(f"[d128-A bulimia] shard {shard} 完成 {n} 例 -> {resfile}", flush=True)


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
        return {"case_id": case["case_id"], "fatal_error":
                f"LLM 缺字段: {list(result.keys())}"}
    return {"case_id": case["case_id"], "frequency": freq, "exclusion": excl}


def fix_bulimia(case: dict, fact_row: dict | None) -> dict:
    c = json.loads(json.dumps(case))
    cm = c["gold"]["criterion_map"]
    # 现有 3 条：A binge(1) B compensatory(2) D self-evaluation(3)
    # 重排为 A(1) B(2) C frequency(3) D self-evaluation(4) E exclusion(5)
    a = next(i for i in cm if "binge" in i["criterion"].lower())
    b = next(i for i in cm if "compensat" in i["criterion"].lower())
    d = next(i for i in cm if "self-evaluation" in i["criterion"].lower()
             or "shape" in i["criterion"].lower())
    a["core_rank"] = 1
    b["core_rank"] = 2
    d["core_rank"] = 4

    # 新增 fact：F11 频率、F12 排除
    if fact_row and "frequency" in fact_row and fact_row["frequency"]:
        max_id = max(int(f["id"][1:]) for f in c["facts"])
        freq_fact = {
            "id": f"F{max_id + 1}",
            "slot": "binge_purge",
            "layer": "L2",
            "is_key": True,
            "text": fact_row["frequency"],
        }
        excl_fact = {
            "id": f"F{max_id + 2}",
            "slot": "binge_purge",
            "layer": "L2",
            "is_key": True,
            "text": fact_row["exclusion"],
        }
        c["facts"].append(freq_fact)
        c["facts"].append(excl_fact)
        c_crit = {
            "criterion": "binge and compensatory behaviors at least once a week "
                         "for 3 months",
            "source": "DSM-5 BN C",
            "core_rank": 3,
            "facts": [freq_fact["id"]],
        }
        e_crit = {
            "criterion": "disturbance does not occur exclusively during anorexia "
                         "nervosa",
            "source": "DSM-5 BN E",
            "core_rank": 5,
            "facts": [excl_fact["id"]],
        }
        cm.append(c_crit)
        cm.append(e_crit)
    else:
        # 缺 fact 时仍补槽位，但 facts=[] 标未满足
        cm.append({"criterion": "binge and compensatory behaviors at least once a "
                                "week for 3 months", "source": "DSM-5 BN C",
                   "core_rank": 3, "facts": []})
        cm.append({"criterion": "disturbance does not occur exclusively during "
                                "anorexia nervosa", "source": "DSM-5 BN E",
                   "core_rank": 5, "facts": []})

    cm.sort(key=lambda i: i["core_rank"])
    c["gold"]["criteria"] = (
        "DSM-5 Bulimia Nervosa (A-D all required + E exclusion): "
        + "; ".join(i["criterion"] for i in cm))
    c["gold"]["frequency_duration"] = "at least once a week for 3 months"
    c["gold"]["exclusion"] = "not occurring exclusively during anorexia nervosa"
    c["gold"]["rule"] = "A-D conjunction (binge + compensatory + frequency + self-evaluation)"
    c["_rulefix"] = {
        "type": "bulimia_add_frequency_exclusion",
        "n_criteria_after": len(cm),
        "new_facts": [i["facts"] for i in cm if "DSM-5 BN C" in i.get("source", "")
                      or "DSM-5 BN E" in i.get("source", "")],
    }
    return c


# ---------------------------------------------------------------------------
# 汇总：生成 rulefix json + audit
# ---------------------------------------------------------------------------
def load_bulimia_facts() -> dict[str, dict]:
    out = {}
    fp = Path(BULIMIA_FACTS)
    if fp.exists():
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if line:
                r = json.loads(line)
                out[r["case_id"]] = r
    return out


def audit():
    cases = load_deep()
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

        # audit 行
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

    # 写 rulefix json
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(fixed, f, ensure_ascii=False, indent=2)

    # audit 汇总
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
    print("D-128 任务 A：判据映射修正审计")
    print("=" * 72)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"\nrulefix json -> {OUT_JSON}")
    print(f"audit json -> {AUDIT_JSON}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default=None,
                    choices=["bulimia-facts"])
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
