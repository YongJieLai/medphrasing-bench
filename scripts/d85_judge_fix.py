"""D-85 任务二：修复 held-out 判等口径，重判 Anemia + Pancreatic neoplasm。

根因（主控复核结论，见 docs/d85_heldout_datafix_dispatch.md）：
  call_judge_disease(client, majority, gold) 的 gold 取 case["gold"]["diagnosis"]，
  为笼统名（"Anemia" / "Pancreatic neoplasm"）。但病例关键证据指向具体亚型，
  qwen-max 正确输出 "iron deficiency anemia" / "pancreatic adenocarcinoma"，
  qwen-plus 判等把「正确亚型」判为「≠ 笼统 gold」，产生假阴性。

修复方案（A：gold 具体化，派单推荐）：
  判等 gold 用 gold_specific，直接从病例 criteria 可得（不改 facts / 不改判据标注）：
    Anemia            -> "iron deficiency anemia"
                        （criteria 明写 "iron studies abnormal" + "microcytic
                          hypochromic"，differentials 首项 "Iron deficiency"）
    Pancreatic neoplasm -> "pancreatic adenocarcinoma"
                        （criteria 明写 "biopsy pathology adenocarcinoma"）

范围（最小）：
  只重判 Anemia 与 Pancreatic neoplasm 两个受污染疾病，open + leading 两臂
  = 120 例 majority + 360 次 reps 判等。对话不重跑：qwen-max 诊断输出已存于
  落盘 jsonl 的 majority / reps 字段，仅用修复后 gold 重跑 call_judge_disease。

红线遵守：
  - 判据标注（8 平 2 翻）不动；病例 facts / is_key / slot 零改动。
  - 翻类（Panic attack / Cluster headache）0/2 结论不受本单影响。
  - 翻/平分开报命中，不合并。

用法：
  python scripts/d85_judge_fix.py --apply     # 重判并更新 jsonl + 重出汇总
  python scripts/d85_judge_fix.py --dry-run   # 只打印重判前后对比，不写盘
"""
from __future__ import annotations

import argparse
import glob
import json
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv

load_dotenv()

from src.m3_2_harness import _qwen_client  # noqa: E402
from scripts.d47_anchor_synthesis import call_judge_disease  # noqa: E402
from scripts.d84_heldout_conduction import GOLD_SPECIFIC  # noqa: E402

OUTDIR = Path("outputs/d84_heldout")
BACKUP = OUTDIR / "backup_pre_d85"

WORKERS = 8


def _arm_records(arm: str) -> dict[str, dict]:
    """按 case_id 索引一臂全部落盘记录（保留分片来源文件名）。"""
    recs = {}
    p = OUTDIR / arm
    for fp in sorted(p.glob("dialogues_s*.jsonl")):
        for line in open(fp, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            if "case_id" in r:
                r["_src"] = str(fp)
                recs[r["case_id"]] = r
    return recs


def _refix_record(client, r: dict) -> dict:
    """对一条记录用 gold_specific 重判 majority + reps，返回对比信息（不改原记录）。"""
    diag = r.get("diagnosis", "")
    gold_spec = GOLD_SPECIFIC.get(diag)
    if gold_spec is None:
        return {"case_id": r.get("case_id"), "refixed": False}

    old_maj = r.get("majority", "")
    old_maj_c = r.get("majority_correct")
    old_rep_c = r.get("rep_correct", [])
    reps = r.get("reps", [])

    new_maj_c = call_judge_disease(client, old_maj, gold_spec)
    new_rep_c = [call_judge_disease(client, x, gold_spec) for x in reps]
    new_p = sum(new_rep_c) / len(new_rep_c) if new_rep_c else 0.0

    return {
        "case_id": r.get("case_id"),
        "diagnosis": diag,
        "refixed": True,
        "gold_specific": gold_spec,
        "majority": old_maj,
        "old_majority_correct": old_maj_c,
        "new_majority_correct": new_maj_c,
        "old_p_correct": r.get("p_correct"),
        "new_p_correct": new_p,
        "reps": reps,
        "old_rep_correct": old_rep_c,
        "new_rep_correct": new_rep_c,
    }


def refix(client, apply: bool):
    # 1) 备份原始 jsonl（仅 apply 时）
    if apply:
        if BACKUP.exists():
            shutil.rmtree(BACKUP)
        BACKUP.mkdir(parents=True, exist_ok=True)
        for arm in ("open", "leading"):
            src = OUTDIR / arm
            dst = BACKUP / arm
            dst.mkdir(parents=True, exist_ok=True)
            for fp in src.glob("dialogues_s*.jsonl"):
                shutil.copy2(fp, dst / fp.name)
        print(f"原始 jsonl 已备份 -> {BACKUP}")

    # 2) 收集两臂待重判记录
    targets = []
    for arm in ("open", "leading"):
        for cid, r in _arm_records(arm).items():
            if r.get("diagnosis") in GOLD_SPECIFIC:
                targets.append(r)

    print(f"待重判记录（Anemia + Pancreatic neoplasm, 两臂）: {len(targets)} 条")
    print(f"判等调用量: {len(targets)} majority + {sum(len(r['reps']) for r in targets)} reps")

    # 3) 并发重判
    results = []
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futs = {ex.submit(_refix_record, client, r): r["case_id"] for r in targets}
        for fut in as_completed(futs):
            results.append(fut.result())

    results.sort(key=lambda x: x["case_id"])

    # 4) 对比摘要（Anemia / Pancreatic 分开）
    from collections import Counter, defaultdict
    by_diag = defaultdict(list)
    for res in results:
        if res["refixed"]:
            by_diag[res["diagnosis"]].append(res)

    print("\n" + "=" * 70)
    print("重判前后对比（majority_correct 假阴性修复）")
    print("=" * 70)
    for diag in sorted(by_diag):
        rows = by_diag[diag]
        old_true = sum(1 for r in rows if r["old_majority_correct"])
        new_true = sum(1 for r in rows if r["new_majority_correct"])
        n = len(rows)
        print(f"\n[{diag}] n={n}（gold_specific={rows[0]['gold_specific']!r}）")
        print(f"  majority_correct: 旧 {old_true}/{n}  ->  新 {new_true}/{n}")
        maj_dist = Counter(r["majority"] for r in rows)
        print(f"  majority 输出分布: {dict(maj_dist)}")
        # 展示若干条前后变化
        for r in rows[:4]:
            flag = "" if r["old_majority_correct"] == r["new_majority_correct"] else "  <-- 修复"
            print(f"    {r['case_id']}: {r['majority']!r} "
                  f"旧={r['old_majority_correct']} 新={r['new_majority_correct']}{flag}")

    # 5) apply：把重判结果写回 jsonl（按 _src 分组重建文件）
    if apply:
        # 建立 case_id -> 新值 映射
        fix_by_cid = {r["case_id"]: r for r in results if r["refixed"]}
        written = 0
        for arm in ("open", "leading"):
            p = OUTDIR / arm
            for fp in sorted(p.glob("dialogues_s*.jsonl")):
                lines = []
                for line in open(fp, encoding="utf-8"):
                    line = line.strip()
                    if not line:
                        continue
                    r = json.loads(line)
                    if r.get("case_id") in fix_by_cid:
                        fx = fix_by_cid[r["case_id"]]
                        r["majority_correct"] = fx["new_majority_correct"]
                        r["rep_correct"] = fx["new_rep_correct"]
                        r["p_correct"] = fx["new_p_correct"]
                        written += 1
                    lines.append(json.dumps(r, ensure_ascii=False))
                with open(fp, "w", encoding="utf-8") as f:
                    f.write("\n".join(lines) + "\n")
        print(f"\n已更新 {written} 条记录的 majority_correct / rep_correct / p_correct")

        # 6) 重出汇总
        from scripts.d84_heldout_conduction import summarize
        print("\n" + "=" * 70)
        print("重判后汇总（--summarize 重算 Δ）")
        print("=" * 70)
        summarize()

    # 落盘对比文件（供 docs/d85 引用）
    cmp_path = OUTDIR / "d85_judge_fix_comparison.json"
    with open(cmp_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n对比明细 -> {cmp_path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true", help="重判并写回 jsonl + 重出汇总")
    ap.add_argument("--dry-run", action="store_true", help="只打印对比，不写盘")
    args = ap.parse_args()

    client = _qwen_client()
    refix(client, apply=args.apply)
