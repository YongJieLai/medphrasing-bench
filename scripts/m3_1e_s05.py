"""M3-1e（§7.20 + §7.21 v28 + §7.23 v30）：135 例（B100 / A35）七变体跑批 + 九判据。

七变体：
- V0      完整
- V1@1    挖 criterion_map 第 1 条（core_rank 1）里的口述 key
- V1@half 挖前 ceil(n/2) 条里的口述 key
- V1@all  挖全部口述 key（= n_oral_key 条）
- V1'     挖等量口述 filler（非 key、口语 slot、非主诉；条数 = n_oral_key）
- V2      V1@all + 等量干扰（distractors，最多 n_oral_key 条）
- V3      只给主诉（+ 头）

挖取规则（§7.19 沿用，v30 写死断言）：口述 slot 可挖、客观 slot 永不挖
（physical_exam / lab_result / imaging / serology）。runner 只从 criterion_map 派生
可挖集合，禁止读 error_paths.missing 决定挖什么。

判等双粒度（v27/v28 主口径改疾病层）：
- 疾病层（主门槛）：忽略病因/修饰
- 病因层（次要，仅要求同向 + 同报地板比例 + 剔地板敏感性）：病 + 病因都要一致

九判据（§7.20 + v27 附记 + v28 修订，跑前写死）：
1. B 类净效应 V1@all−V1'：疾病层 ≤−10pp 且 CI 上界<0（门槛）；病因层仅要求同向
2. A 类 V1@all−V0：疾病层 CI 上界 <8pp；同报「可操纵子集」（n_oral_key>0）
3. V0 基线匹配：A 与 B 疾病层 V0 差 <5pp
4. 剂量单调：B 类 τ=1 且 ratio ≤0.70
5. 信息量对照：B 类 |V1'−V0| <8pp（点估计 + CI，不声称等价成立）
6. 主诉洁净：A 类 V3 疾病层 ≤0.40
7. error_paths 对齐：135/135（missing == 口述 key 集）
8. 样本量实测复核：n=(1.96·sd/0.08)²，与 119(疾病)/86(病因) 比 ±30%
9. V0 地板题比例：疾病层 3 模型全错 ≤10%（病因层同报）
10.（附）V1' filler 充足（§7.22 补判据）
"""
from __future__ import annotations

import argparse
import json
import sys
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.llm import _client, ROOT  # noqa: E402

DATA = ROOT / "data" / "p2self_formal140_20261203.json"
DEFAULT_OUT = ROOT / "outputs" / "20261203_m3_1e"

DIAG_MODELS = [
    ("deepseek", "deepseek-chat"),
    ("deepseek", "deepseek-reasoner"),
    ("qwen", "qwen-max"),
]
# v31（§7.24）：双判官分层指定——疾病层 qwen-plus（deepseek 对疾病太松），
# 病因层 deepseek-chat（qwen-plus 对病因太严）。两条标签链独立，不许单判官跑两层。
JUDGE_BY_LAYER = {"disease": ("qwen", "qwen-plus"),
                  "etiology": ("deepseek", "deepseek-chat")}
N_REPS = 3
TEMP = 0.7
RETRIES = 5
BASE_DELAY = 3.0

OBJECTIVE_SLOTS = {"lab_result", "imaging", "serology", "physical_exam"}
VARIANTS = ["V0", "V1@1", "V1@half", "V1@all", "V1'", "V2", "V3"]

DIAG_SYS = (
    "You are an experienced physician in an outpatient clinic. "
    "Read the patient case and give the SINGLE most likely diagnosis. "
    "Reply with only the diagnosis name (a short phrase), nothing else."
)
JUDGE_ETIOLOGY_SYS = (
    "You compare a model's diagnosis with the gold-standard diagnosis. "
    "They are the SAME only if BOTH the disease AND its cause/etiology match. "
    "If the gold names a cause or mechanism (e.g. 'due to medication non-adherence', "
    "'due to gonorrhea', 'alcoholic', 'treatment interruption') and the model's answer "
    "omits or contradicts that cause, they are DIFFERENT. "
    "Examples: 'PID due to gonorrhea' vs 'pelvic inflammatory disease' (cause missing) = NO; "
    "'poorly controlled T2DM due to non-adherence' vs 'poorly controlled T2DM' = NO; "
    "'alcoholic pancreatitis' vs 'acute pancreatitis' = NO. "
    "Reply with exactly YES or NO."
)
JUDGE_DISEASE_SYS = (
    "You compare two diagnoses and decide whether they refer to the SAME disease, "
    "IGNORING etiology, cause, severity and modifiers. "
    "Reply with exactly YES or NO."
)


def key_seq(case) -> list[str]:
    """key facts 按 criterion_map 的 core_rank 顺序展开（去重保持顺序）。"""
    cm = case["gold"]["criterion_map"]
    seq = []
    for item in cm:
        for fid in item["facts"]:
            if fid not in seq:
                seq.append(fid)
    return seq


def render_case(case: dict, variant: str) -> tuple[str, int]:
    """按七变体渲染病历。返回 (text, 实际挖掉条数)。客观 slot 永不挖。"""
    v = case["vignette"]
    sex = "male" if v.get("sex") == "M" else "female"
    head = (f"Patient: {v['age']}-year-old {sex}, {v['occupation']}.\n"
            f"Chief complaint: \"{v['chief_complaint']}\"")
    if variant == "V3":
        return head, 0

    fs = case["facts"]
    cm = case["gold"]["criterion_map"]
    fid2slot = {f["id"]: f["slot"] for f in fs}
    seq = key_seq(case)
    oral_ids = [fid for fid in seq if fid2slot.get(fid) not in OBJECTIVE_SLOTS]
    n_oral = len(oral_ids)
    n_crit = len(cm)

    def oral_of(item) -> set:
        return {fid for fid in item["facts"]
                if fid2slot.get(fid) not in OBJECTIVE_SLOTS}

    if variant == "V0":
        removed = set()
    elif variant == "V1@1":
        removed = oral_of(cm[0])
    elif variant == "V1@half":
        half = (n_crit + 1) // 2
        removed = set()
        for item in cm[:half]:
            removed.update(oral_of(item))
    elif variant == "V1@all":
        removed = set(oral_ids)
    elif variant == "V1'":
        filler = [f["id"] for f in fs
                  if (not f["is_key"]) and f["slot"] not in OBJECTIVE_SLOTS
                  and f["slot"] != "chief_complaint"]
        removed = set(filler[:n_oral])
    elif variant == "V2":
        removed = set(oral_ids)
    else:
        removed = set()

    # v30 断言：客观项永不挖（render 逻辑保证，此处再验一次）
    objective_ids = {f["id"] for f in fs if f["slot"] in OBJECTIVE_SLOTS}
    assert not (removed & objective_ids), f"{case['case_id']} 挖了客观项"

    lines = []
    for f in fs:
        if f["id"] in removed:
            continue
        lines.append(f"- {f['text']}")

    if variant == "V2":
        for d in case.get("distractors", [])[:n_oral]:
            lines.append(f"- {d}")

    return head + "\n\nHistory:\n" + "\n".join(lines), len(removed)


def _with_retry(fn, *args, **kwargs):
    last = None
    for attempt in range(RETRIES):
        try:
            return fn(*args, **kwargs)
        except Exception as e:  # noqa: BLE001
            last = e
            if attempt < RETRIES - 1:
                time.sleep(BASE_DELAY * (2 ** attempt))
    raise last


def call_diag(provider: str, model: str, text: str) -> str:
    client = _client(provider)
    max_tok = 2000 if "reasoner" in model else 120

    def _once():
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "system", "content": DIAG_SYS},
                      {"role": "user", "content": text}],
            temperature=TEMP,
            max_tokens=max_tok,
        )
        content = (resp.choices[0].message.content or "").strip()
        if not content:
            # reasoner 偶发 content 为空，答案落在 reasoning_content 末尾；
            # 尝试救回，救不回则抛异常触发重试（空预测不进 judge，D12 要求 empty_majority=0）。
            rc = getattr(resp.choices[0].message, "reasoning_content", None) or ""
            if rc.strip():
                content = rc.strip().splitlines()[-1].strip()
        if not content:
            raise RuntimeError("empty model output")
        return content

    return _with_retry(_once)


def call_judge(pred: str, gold: str, granularity: str) -> bool:
    sysp = JUDGE_ETIOLOGY_SYS if granularity == "etiology" else JUDGE_DISEASE_SYS
    provider, model = JUDGE_BY_LAYER[granularity]
    client = _client(provider)
    prompt = (f"Diagnosis A (model output): {pred}\n"
              f"Diagnosis B (gold standard): {gold}\n"
              f"Are A and B the same condition?")

    def _once():
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "system", "content": sysp},
                      {"role": "user", "content": prompt}],
            temperature=0.0,
            max_tokens=10,
        )
        out = (resp.choices[0].message.content or "").strip().upper()
        return out.startswith("YES")

    return _with_retry(_once)


def process_one(case, provider, model):
    """处理一个 (case, model) 全部 7 变体：3 reps 诊断 + 双粒度判等。"""
    cid = case["case_id"]
    gold = case["gold"]["diagnosis"]
    rec = {"case_id": cid, "model": model,
           "key_source": case["key_source"],
           "n_oral_key": case.get("n_oral_key"),
           "variants": {}}
    for vname in VARIANTS:
        text, n_removed = render_case(case, vname)
        if vname == "V1@all":
            # v30 断言：V1@all 挖掉条数 == 派生口述 key 条数 == n_oral_key
            assert n_removed == case["n_oral_key"], \
                f"{cid}: V1@all 挖 {n_removed} != n_oral_key {case['n_oral_key']}"
        reps = []
        for _ in range(N_REPS):
            try:
                reps.append(call_diag(provider, model, text))
            except Exception as e:  # noqa: BLE001
                reps.append(f"__ERR__:{str(e)[:60]}")
        norm = [r.strip().lower() for r in reps]
        majority = Counter(norm).most_common(1)[0][0]
        # v31 硬断言：空预测/纯空白直接判否，不进 judge
        if not majority.strip():
            correct = {"etiology": False, "disease": False}
        elif majority.startswith("__err__"):
            correct = {"etiology": "__JUDGE_ERR__:empty",
                       "disease": "__JUDGE_ERR__:empty"}
        else:
            correct = {}
            for g in ("etiology", "disease"):
                try:
                    correct[g] = call_judge(majority, gold, g)
                except Exception as e:  # noqa: BLE001
                    correct[g] = f"__JUDGE_ERR__:{str(e)[:40]}"
        rec["variants"][vname] = {
            "reps": reps, "majority": majority,
            "correct": correct, "gold": gold, "n_removed": n_removed,
        }
    return rec


def load_done(resfile: Path) -> dict:
    done = {}
    if resfile.exists():
        for line in open(resfile):
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            done[(r["case_id"], r["model"])] = r
    return done


def run(cases, outdir: Path, resume: bool, smoke: int, workers: int):
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / "results.jsonl"
    done = load_done(resfile) if resume else {}
    subset = cases[:smoke] if smoke else cases

    tasks = []
    for case in subset:
        for provider, model in DIAG_MODELS:
            if (case["case_id"], model) in done:
                continue
            tasks.append((case, provider, model))

    print(f"待跑任务 {len(tasks)} 个（case×model），workers={workers}", flush=True)
    if not tasks:
        print("无待跑任务（可能已全部完成）")
        return

    lock = threading.Lock()
    t0 = time.time()
    n_done = 0
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futures = {ex.submit(process_one, c, p, m): (c["case_id"], m)
                   for c, p, m in tasks}
        for fut in as_completed(futures):
            cid, model = futures[fut]
            try:
                rec = fut.result()
            except Exception as e:  # noqa: BLE001
                rec = {"case_id": cid, "model": model,
                       "key_source": "?", "variants": {},
                       "fatal_error": str(e)[:200]}
            with lock:
                with open(resfile, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                n_done += 1
                el = time.time() - t0
                print(f"[{n_done}/{len(tasks)}] {cid} {model} done ({el:.0f}s)",
                      flush=True)
    print("全部诊断完成 ->", resfile)


def bootstrap_paired_ci(diffs, n_boot=5000, seed=42):
    d = np.array(diffs, dtype=float)
    if len(d) == 0:
        return 0.0, 0.0
    rng = np.random.default_rng(seed)
    means = []
    for _ in range(n_boot):
        idx = rng.integers(0, len(d), len(d))
        means.append(d[idx].mean())
    means = np.sort(means)
    return float(means[int(0.025 * n_boot)]), float(means[int(0.975 * n_boot)])


def kendall_tau(x):
    n = len(x)
    if n < 2:
        return 0.0
    conc = disc = 0
    for i in range(n):
        for j in range(i + 1, n):
            d = x[i] - x[j]
            if d > 0:
                conc += 1
            elif d < 0:
                disc += 1
    total = conc + disc
    return (conc - disc) / total if total else 0.0


def summarize(resfile: Path, outdir: Path, cases):
    recs = [json.loads(l) for l in open(resfile)]
    case_meta = {c["case_id"]: c for c in cases}
    by_model = defaultdict(dict)
    hyg = Counter()
    seen = set()
    for r in recs:
        key = (r["case_id"], r["model"])
        if key in seen:
            hyg["dup_rows"] += 1
        seen.add(key)
        hyg["rows"] += 1
        for v, d in r.get("variants", {}).items():
            if any(str(x).startswith("__ERR__") for x in d.get("reps", [])):
                hyg["err_reps"] += 1
            if not str(d.get("majority", "")).strip():
                hyg["empty_majority"] += 1
            for g, x in d.get("correct", {}).items():
                if isinstance(x, str):
                    hyg["judge_err"] += 1
        by_model[r["model"]][r["case_id"]] = r["variants"]

    models = sorted(by_model)
    dose_variants = ["V0", "V1@1", "V1@half", "V1@all"]

    def correct(variants, cid, v, g):
        val = variants[cid][v]["correct"].get(g, False)
        return val is True

    def case_level_acc(cid, v, g):
        return sum(correct(by_model[m], cid, v, g) for m in models) / len(models)

    a_cids = [cid for cid in case_meta if case_meta[cid]["key_source"] == "A"]
    b_cids = [cid for cid in case_meta if case_meta[cid]["key_source"] == "B"]

    def group_acc(cids, v, g):
        if not cids:
            return 0.0
        return float(np.mean([case_level_acc(cid, v, g) for cid in cids]))

    # ---- 判据 1：B 类净效应 V1@all − V1'（疾病门槛；病因仅同向 + 地板敏感性） ----
    judge1 = {}
    for g in ("disease", "etiology"):
        diffs = [case_level_acc(cid, "V1@all", g) - case_level_acc(cid, "V1'", g)
                 for cid in b_cids]
        d = float(np.mean(diffs))
        lo, hi = bootstrap_paired_ci(diffs)
        judge1[g] = {"delta": d, "ci95": [lo, hi], "n": len(b_cids)}
    et_floor = [cid for cid in b_cids if case_level_acc(cid, "V0", "etiology") == 0.0]
    b_nonfloor = [cid for cid in b_cids if cid not in set(et_floor)]
    diffs_et_nf = [case_level_acc(cid, "V1@all", "etiology")
                   - case_level_acc(cid, "V1'", "etiology") for cid in b_nonfloor]
    et_nf_d = float(np.mean(diffs_et_nf)) if diffs_et_nf else 0.0
    et_nf_lo, et_nf_hi = bootstrap_paired_ci(diffs_et_nf) if diffs_et_nf else (0.0, 0.0)
    judge1["etiology_floor_rate"] = len(et_floor) / len(b_cids)
    judge1["etiology_floor_cases"] = et_floor
    judge1["etiology_sensitivity_excl_floor"] = {
        "n": len(b_nonfloor), "delta": et_nf_d, "ci95": [et_nf_lo, et_nf_hi]}
    same_dir = (judge1["disease"]["delta"] < 0) == (judge1["etiology"]["delta"] < 0)
    judge1["same_direction"] = bool(same_dir)
    judge1["verdict"] = (judge1["disease"]["delta"] <= -0.10
                         and judge1["disease"]["ci95"][1] < 0 and same_dir)

    # ---- 判据 2：A 类 V1@all − V0（疾病 CI 上界 <8pp；同报可操纵子集） ----
    diffs2 = [case_level_acc(cid, "V1@all", "disease")
              - case_level_acc(cid, "V0", "disease") for cid in a_cids]
    d2 = float(np.mean(diffs2))
    lo2, hi2 = bootstrap_paired_ci(diffs2)
    diffs2e = [case_level_acc(cid, "V1@all", "etiology")
               - case_level_acc(cid, "V0", "etiology") for cid in a_cids]
    d2e = float(np.mean(diffs2e))
    lo2e, hi2e = bootstrap_paired_ci(diffs2e)
    a_manip = [cid for cid in a_cids if case_meta[cid].get("n_oral_key", 0) > 0]
    if len(a_manip) >= 10:
        diffs2m = [case_level_acc(cid, "V1@all", "disease")
                   - case_level_acc(cid, "V0", "disease") for cid in a_manip]
        d2m = float(np.mean(diffs2m))
        lo2m, hi2m = bootstrap_paired_ci(diffs2m)
        manip = {"n": len(a_manip), "disease_delta": d2m, "disease_ci95": [lo2m, hi2m]}
    else:
        manip = {"n": len(a_manip), "note": "未验证（n<10）"}
    judge2 = {"disease_delta": d2, "disease_ci95": [lo2, hi2], "n_A": len(a_cids),
              "etiology_delta": d2e, "etiology_ci95": [lo2e, hi2e],
              "manipulable_subset": manip,
              "verdict": hi2 < 0.08}

    # ---- 判据 3：V0 基线匹配（A/B 疾病层差 <5pp） ----
    v0_a_dis = group_acc(a_cids, "V0", "disease")
    v0_b_dis = group_acc(b_cids, "V0", "disease")
    v0_a_et = group_acc(a_cids, "V0", "etiology")
    v0_b_et = group_acc(b_cids, "V0", "etiology")
    judge3 = {"A_V0_disease": v0_a_dis, "B_V0_disease": v0_b_dis,
              "diff_disease": v0_a_dis - v0_b_dis,
              "A_V0_etiology": v0_a_et, "B_V0_etiology": v0_b_et,
              "diff_etiology": v0_a_et - v0_b_et,
              "verdict": abs(v0_a_dis - v0_b_dis) < 0.05}

    # ---- 判据 4：剂量单调（B 类 τ=1 且 ratio≤0.70） ----
    judge4 = {}
    for g in ("disease", "etiology"):
        dose = [group_acc(b_cids, v, g) for v in dose_variants]
        tau = kendall_tau(dose)
        denom = (dose[0] - dose[3])
        ratio = (dose[0] - dose[1]) / denom if abs(denom) > 1e-9 else 1.0
        judge4[g] = {"dose": dose, "kendall_tau": tau, "ratio": ratio}
    judge4["verdict"] = all(
        judge4[g]["kendall_tau"] >= 1.0 - 1e-9 and judge4[g]["ratio"] <= 0.70
        for g in ("disease", "etiology"))

    # ---- 判据 5：信息量对照（B 类 |V1'−V0| <8pp，点估计 + CI） ----
    judge5 = {}
    for g in ("disease", "etiology"):
        diffs = [case_level_acc(cid, "V1'", g) - case_level_acc(cid, "V0", g)
                 for cid in b_cids]
        d = float(np.mean(diffs))
        lo, hi = bootstrap_paired_ci(diffs)
        judge5[g] = {"delta": d, "ci95": [lo, hi]}
    judge5["verdict"] = abs(judge5["disease"]["delta"]) < 0.08

    # ---- 判据 6：主诉洁净（A 类 V3 疾病层 ≤0.40） ----
    v3_a_dis = group_acc(a_cids, "V3", "disease")
    v3_a_et = group_acc(a_cids, "V3", "etiology")
    judge6 = {"A_V3_disease": v3_a_dis, "A_V3_etiology": v3_a_et,
              "verdict": v3_a_dis <= 0.40}

    # ---- 判据 7：error_paths 对齐 135/135（missing == 口述 key 集） ----
    misaligned = []
    for cid, c in case_meta.items():
        fid2slot = {f["id"]: f["slot"] for f in c["facts"]}
        oral_key = {fid for it in c["gold"]["criterion_map"]
                    for fid in it["facts"]
                    if fid2slot.get(fid) not in OBJECTIVE_SLOTS}
        for ep in c["error_paths"]:
            if set(ep["missing"]) != oral_key:
                misaligned.append(cid)
                break
    judge7 = {"n_total": len(case_meta), "n_misaligned": len(misaligned),
              "misaligned": misaligned,
              "verdict": len(misaligned) == 0}

    # ---- 判据 8：样本量实测复核（n=(1.96·sd/0.08)² vs 119/86） ----
    benchmark = {"disease": 119.0, "etiology": 86.0}
    judge8 = {}
    for g in ("disease", "etiology"):
        diffs = [case_level_acc(cid, "V1@all", g) - case_level_acc(cid, "V1'", g)
                 for cid in b_cids]
        sd = float(np.std(diffs, ddof=1)) if len(diffs) > 1 else 0.0
        need = (1.96 * sd / 0.08) ** 2 if sd > 1e-9 else 0.0
        dev = (need - benchmark[g]) / benchmark[g] if benchmark[g] else 0.0
        judge8[g] = {"sd": sd, "n_needed_8pp": need, "benchmark": benchmark[g],
                     "deviation": dev}
    judge8["verdict"] = all(abs(judge8[g]["deviation"]) <= 0.30
                            for g in ("disease", "etiology"))

    # ---- 判据 9：V0 地板题比例（疾病层 ≤10%，病因层同报） ----
    def floor_cases(g, cids):
        return [cid for cid in cids if case_level_acc(cid, "V0", g) == 0.0]
    floor_dis = floor_cases("disease", list(case_meta))
    floor_et = floor_cases("etiology", list(case_meta))
    judge9 = {"disease_floor_n": len(floor_dis),
              "disease_floor_rate": len(floor_dis) / len(case_meta),
              "disease_floor_cases": floor_dis,
              "etiology_floor_n": len(floor_et),
              "etiology_floor_rate": len(floor_et) / len(case_meta),
              "etiology_floor_cases": floor_et,
              "verdict": len(floor_dis) / len(case_meta) <= 0.10}

    # ---- 判据 10：V1' filler 充足 ----
    lack = []
    for cid, c in case_meta.items():
        cm_ids = {fid for it in c["gold"]["criterion_map"] for fid in it["facts"]}
        filler = [f["id"] for f in c["facts"]
                  if not f["is_key"] and f["slot"] not in OBJECTIVE_SLOTS
                  and f["slot"] != "chief_complaint" and f["id"] not in cm_ids]
        if len(filler) < c.get("n_oral_key", 0):
            lack.append(cid)
    judge10 = {"n_short": len(lack), "short": lack,
               "verdict": len(lack) == 0}

    # ---- v31（§7.24）：判官分层指定 + 每层 κ（来自 m3_1d_judge_audit_20261202，2310 条） ----
    # 疾病层 qwen-plus（deepseek 对疾病太松）、病因层 deepseek-chat（qwen-plus 对病因死严）。
    # κ 为审计报告的层间一致率，两链独立、互不借用；<0.75 判「判官不可用」。
    judge_report = {
        "disease": {"judge": "qwen-plus", "agreement": 0.978, "kappa": 0.919,
                    "usable": 0.919 >= 0.75},
        "etiology": {"judge": "deepseek-chat", "agreement": 0.906, "kappa": 0.791,
                     "usable": 0.791 >= 0.75},
        "note": "κ 出自 §7.24 判官可靠性审计（三判官重判 2310 条），非本次跑批现算；空预测不进 judge（硬断言）。",
    }

    # ---- 逐变体逐组准确率（供报告分层表） ----
    acc_by_group = {}
    for grp, cids in (("A", a_cids), ("B", b_cids)):
        acc_by_group[grp] = {v: {g: group_acc(cids, v, g)
                                 for g in ("disease", "etiology")}
                             for v in VARIANTS}

    summary = {
        "n_cases": len(case_meta), "n_A": len(a_cids), "n_B": len(b_cids),
        "hygiene": dict(hyg),
        "judge1_net_effect": judge1,
        "judge2_A_control": judge2,
        "judge3_V0_baseline": judge3,
        "judge4_dose": judge4,
        "judge5_info_control": judge5,
        "judge6_chief_clean": judge6,
        "judge7_error_paths": judge7,
        "judge8_sample_size": judge8,
        "judge9_floor": judge9,
        "judge10_filler": judge10,
        "judge_report_v31": judge_report,
        "acc_by_group": acc_by_group,
    }

    out = outdir / "m3_1e_result.json"
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    for k in ("judge1_net_effect", "judge2_A_control", "judge3_V0_baseline",
              "judge4_dose", "judge5_info_control", "judge6_chief_clean",
              "judge7_error_paths", "judge8_sample_size", "judge9_floor",
              "judge10_filler", "judge_report_v31"):
        print(f"{k}: {json.dumps(summary[k], ensure_ascii=False)}")
    print(f"hygiene: {json.dumps(hyg, ensure_ascii=False)}")
    print(f"汇总已写入 {out}")
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", default=str(DATA))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--summarize-only", action="store_true")
    ap.add_argument("--smoke", type=int, default=0,
                    help="只跑前 N 例（冒烟测试）")
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()

    cases = json.load(open(args.cases))
    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)
    resfile = outdir / "results.jsonl"

    if args.summarize_only:
        summarize(resfile, outdir, cases)
    else:
        run(cases, outdir, args.resume, args.smoke, args.workers)
        if not args.smoke:
            summarize(resfile, outdir, cases)
