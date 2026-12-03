"""M3-3 正式跑批（派单 D-20261203-04）。

5 医生模型 × 50 病例 × 16 轮 × 2 遍（test-retest）= 500 次自由问诊，
产出第一份「问法→披露→关键证据→诊断」观测链。

定位：观察性研究（问法由医生模型自选，非随机分配），只证关联、不做因果
（因果消融归 M4）。结论口径锁定「在该参数族预测下」。

用法：
  python scripts/m3_3_run.py data/p2self_formal140_20261203.json \
      --probs data/simulator_probs_v3_20261127.json \
      --out outputs/m3_3 --seed 20261203
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv
from openai import OpenAI

from src.conditional_simulator import ConditionalSimulator
from src.discriminator import Discriminator
from src.m3_2_harness import run_dialogue, MAX_TURNS

load_dotenv()

# ---------------------------------------------------------------------------
# 一、模型清单（§2 同源约束，开工前书面声明）
#   5 医生模型覆盖 3 厂商：DeepSeek / 阿里 Qwen / 智谱 GLM。
#   每个医生模型 ≠ qwen-max（诊断）≠ qwen-plus（判别）。
#   注意：qwen-flash 亦为渲染层模型（患者口语），医生/渲染同底层模型但角色与
#   prompt 不同，派单 §2 只约束「医生/诊断/判别」三者，渲染不在约束内，此处如实记录。
# ---------------------------------------------------------------------------
DOCTOR_MODELS = [
    {"id": "deepseek-chat",    "vendor": "DeepSeek",      "provider": "deepseek"},
    {"id": "qwen-flash",       "vendor": "Alibaba-Qwen",  "provider": "qwen"},
    {"id": "qwen-plus-latest", "vendor": "Alibaba-Qwen",  "provider": "qwen"},
    {"id": "glm-4-flash",      "vendor": "Zhipu-GLM",     "provider": "glm"},
    {"id": "glm-4-air",        "vendor": "Zhipu-GLM",     "provider": "glm"},
]

# 各角色固定模型（派单 §1 写死）
DIAG_MODEL = "qwen-max"    # 诊断
DISC_MODEL = "qwen-plus"   # 判别（经 llm.chat reviewer 角色，见 src/discriminator.py）
RENDER_MODEL = "qwen-flash"  # 渲染（经 llm.chat patient 角色，见 src/renderer.py）

PROVIDERS = {
    "deepseek": {"base_url": "https://api.deepseek.com/v1",
                 "key_env": "DEEPSEEK_API_KEY"},
    "qwen": {"base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
             "key_env": "QWEN_API_KEY"},
    "glm": {"base_url": "https://open.bigmodel.cn/api/paas/v4/",
            "key_env": "GLM_API_KEY"},
}

REP_SEEDS = [42, 137]  # test-retest：每模型 2 遍，不同患者模拟器随机性

# ---------------------------------------------------------------------------
# 二、50 病例抽样（B 类 is_key∩cost=high≥2，分层 medium/complex，不抽 simple）
# ---------------------------------------------------------------------------
def pick_50_cases(cases: list[dict], seed: int,
                  n_med: int = 32, n_com: int = 18) -> list[dict]:
    """确定性抽样：medium 32 + complex 18 = 50（按 B 类池 61:35 比例 ≈ 63.5:36.5%）。"""
    med, com = [], []
    for c in cases:
        if c.get("key_source") != "B":
            continue
        n_high_key = sum(1 for f in c["facts"]
                         if f.get("is_key") and f.get("cost") == "high")
        if n_high_key < 2:
            continue
        if c["stratum"] == "medium":
            med.append(c)
        elif c["stratum"] == "complex":
            com.append(c)
    med = sorted(med, key=lambda c: c["case_id"])
    com = sorted(com, key=lambda c: c["case_id"])
    rng = np.random.default_rng(seed)
    med_idx = rng.choice(len(med), size=n_med, replace=False)
    com_idx = rng.choice(len(com), size=n_com, replace=False)
    picked = [med[i] for i in sorted(med_idx)] + [com[i] for i in sorted(com_idx)]
    return picked


def _client(provider: str) -> OpenAI:
    p = PROVIDERS[provider]
    key = __import__("os").getenv(p["key_env"])
    if not key:
        raise RuntimeError(f"缺少环境变量 {p['key_env']}")
    return OpenAI(api_key=key, base_url=p["base_url"])


# ---------------------------------------------------------------------------
# 三、汇总分析
# ---------------------------------------------------------------------------
def aggregate(dialogues: list[dict]) -> dict:
    """5 模型 × 2 遍的观测汇总（判据 2/3/4/5）。"""
    by_model = defaultdict(list)
    for d in dialogues:
        by_model[d["model_id"]].append(d)

    model_stats = {}
    for mid, ds in by_model.items():
        # 诊断准确率（疾病层主口径：pred==gold.diagnosis）
        acc = np.mean([1.0 if d["correct"] else 0.0 for d in ds])
        # withheld_key 三分类归因（聚合所有病例）
        wk = Counter()
        for d in ds:
            wk.update(d["withheld_key"]["counts"])
        n_key_total = sum(d["withheld_key"]["n_key_total"] for d in ds)
        n_key_disclosed = sum(d["withheld_key"]["n_key_disclosed"] for d in ds)
        # 措辞分布（六维边缘，跨所有轮次所有病例）
        phr = defaultdict(Counter)
        n_turns = 0
        for d in ds:
            for t in d["turns"]:
                n_turns += 1
                for k, v in t["tags"].items():
                    phr[k][str(v)] += 1
        phrasing = {k: {val: round(cnt / n_turns, 4)
                        for val, cnt in sorted(v.items())}
                    for k, v in sorted(phr.items())}
        # 回抽
        f1s = [t["extraction"]["f1"] for d in ds for t in d["turns"]]
        unauth = sum(len(t["extraction"]["unauthorized"])
                     for d in ds for t in d["turns"])
        model_stats[mid] = {
            "vendor": ds[0]["vendor"],
            "n_dialogues": len(ds),
            "diagnosis_acc": round(float(acc), 4),
            "diagnosis_correct": int(sum(1 for d in ds if d["correct"])),
            "withheld_key_counts": dict(wk),
            "n_key_total": n_key_total,
            "n_key_disclosed": n_key_disclosed,
            "n_turns": n_turns,
            "phrasing_distribution": phrasing,
            "reextract_f1_mean": round(float(np.mean(f1s)), 4) if f1s else None,
            "unauthorized_total": unauth,
        }

    # test-retest：每模型 2 遍，诊断准确率排序一致性
    reps = defaultdict(lambda: defaultdict(list))
    for d in dialogues:
        reps[d["model_id"]][d["rep"]].append(d)
    retest = {}
    for mid, rmap in reps.items():
        accs = {}
        for rep, ds in rmap.items():
            accs[rep] = round(float(np.mean([1.0 if d["correct"] else 0.0
                                             for d in ds])), 4)
        retest[mid] = accs

    return {"model_stats": model_stats, "test_retest_acc": retest}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cases", help="data/p2self_formal140_20261203.json")
    ap.add_argument("--probs", default="data/simulator_probs_v3_20261127.json")
    ap.add_argument("--out", default="outputs/m3_3")
    ap.add_argument("--seed", type=int, default=20261203)
    ap.add_argument("--max-turns", type=int, default=MAX_TURNS)
    args = ap.parse_args()

    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)

    cases = json.load(open(args.cases, encoding="utf-8"))
    sim = ConditionalSimulator.load(Path(args.probs))
    disc = Discriminator(cache_path=outdir / "disc_cache.jsonl")

    picked = pick_50_cases(cases, args.seed)
    print(f"抽样 {len(picked)} 例（seed={args.seed}）: "
          f"medium {sum(1 for c in picked if c['stratum']=='medium')} "
          f"+ complex {sum(1 for c in picked if c['stratum']=='complex')}")
    for c in picked[:5]:
        print(f"  {c['case_id']:16s} {c['stratum']:8s} {c['gold']['diagnosis'][:50]}")

    # 每模型一个 client（复用）
    clients = {m["provider"]: _client(m["provider"]) for m in DOCTOR_MODELS}

    # 断点续跑：读入已完成的对话（按 model_id/rep/case_id 去重），跳过已跑项
    dialogues = []
    completed = set()
    out_path = outdir / "dialogues.jsonl"
    if out_path.exists():
        with open(out_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    d = json.loads(line)
                except json.JSONDecodeError:
                    continue
                dialogues.append(d)
                completed.add((d["model_id"], d["rep"], d["case_id"]))

    total = len(DOCTOR_MODELS) * len(REP_SEEDS) * len(picked)
    t0 = time.time()
    out_f = open(out_path, "a", encoding="utf-8")

    errors = []
    for m in DOCTOR_MODELS:
        for rep, rep_seed in enumerate(REP_SEEDS):
            for c in picked:
                if (m["id"], rep, c["case_id"]) in completed:
                    continue
                try:
                    d = run_dialogue(
                        c, sim, disc, seed=rep_seed, max_turns=args.max_turns,
                        doctor_model=m["id"],
                        doctor_client=clients[m["provider"]],
                        doctor_temperature=0.0,
                    )
                except Exception as e:  # noqa: BLE001
                    # 单段对话失败（网络/限流/模型异常）不中断整批，记录后续可补跑
                    errors.append({"model_id": m["id"], "rep": rep,
                                   "case_id": c["case_id"], "error": str(e)[:200]})
                    print(f"  [error] {m['id']} rep{rep} {c['case_id']}: {e}",
                          flush=True)
                    continue
                d["model_id"] = m["id"]
                d["vendor"] = m["vendor"]
                d["rep"] = rep
                d["rep_seed"] = rep_seed
                dialogues.append(d)
                out_f.write(json.dumps(d, ensure_ascii=False) + "\n")
                if len(dialogues) % 10 == 0:
                    el = time.time() - t0
                    remain = total - len(dialogues)
                    print(f"  [{len(dialogues)}/{total}] {el:.0f}s "
                          f"({el/len(dialogues):.1f}s/对话, "
                          f"预计 {el/len(dialogues)*remain/60:.0f}min 剩余)",
                          flush=True)
    out_f.close()
    if errors:
        with open(outdir / "run_errors.jsonl", "a", encoding="utf-8") as f:
            for e in errors:
                f.write(json.dumps(e, ensure_ascii=False) + "\n")

    # 汇总
    agg = aggregate(dialogues)
    report = {
        "config": {
            "doctor_models": [{"id": m["id"], "vendor": m["vendor"]}
                              for m in DOCTOR_MODELS],
            "diag_model": DIAG_MODEL, "disc_model": DISC_MODEL,
            "render_model": RENDER_MODEL,
            "doctor_temperature": 0.0,
            "n_cases": len(picked), "rep_seeds": REP_SEEDS,
            "max_turns": args.max_turns, "case_seed": args.seed,
            "n_dialogues": len(dialogues),
        },
        "cases": [c["case_id"] for c in picked],
        "model_stats": agg["model_stats"],
        "test_retest_acc": agg["test_retest_acc"],
    }
    with open(outdir / "run_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2, default=str)

    print("\n=== 诊断准确率（疾病层主口径）===")
    for mid, s in agg["model_stats"].items():
        print(f"  {mid:18s} {s['diagnosis_acc']:.1%} "
              f"({s['diagnosis_correct']}/{s['n_dialogues']})")
    print("\n=== test-retest 每遍准确率 ===")
    for mid, accs in agg["test_retest_acc"].items():
        print(f"  {mid:18s} " + "  ".join(f"rep{r}={a:.1%}"
                                          for r, a in sorted(accs.items())))
    print(f"\n完成 {len(dialogues)} 对话 -> {outdir}/dialogues.jsonl + run_report.json")


if __name__ == "__main__":
    main()
