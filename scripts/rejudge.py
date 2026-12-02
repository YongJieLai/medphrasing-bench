#!/usr/bin/env python3
"""第二判官复判 4i 的 disease/etiology 标签，估算 inter-judge agreement。

不重跑诊断：直接读 results.jsonl 里的 majority 与 gold。
judge1 = qwen-plus (temperature 0)，judge2 = deepseek-chat (temperature 0)，同一套 prompt。
"""
import argparse, json, os, random, sys, time
import concurrent.futures as cf
import urllib.request, urllib.error

KEYS = {
    "deepseek": ("https://api.deepseek.com/v1", os.environ.get("DEEPSEEK_API_KEY", "")),
    "glm": ("https://open.bigmodel.cn/api/paas/v4", os.environ.get("GLM_API_KEY", "")),
    "qwen": ("https://dashscope.aliyuncs.com/compatible-mode/v1",
             os.environ.get("QWEN_API_KEY_1", "")),
}

JUDGE_ETIOLOGY_SYS = (
    "You compare a model's diagnosis with the gold-standard diagnosis. "
    "They are the SAME only if BOTH the disease AND its cause/etiology match. "
    "If the gold names a cause or mechanism (e.g. 'due to medication non-adherence', "
    "'due to gonorrhea', 'alcoholic', 'treatment interruption') and the model's answer "
    "omits or contradicts that cause, they are DIFFERENT. "
    "Reply with exactly YES or NO."
)
JUDGE_DISEASE_SYS = (
    "You compare two diagnoses and decide whether they refer to the SAME disease, "
    "IGNORING etiology, cause, severity and modifiers. "
    "Reply with exactly YES or NO."
)


def call(provider, model, sysp, prompt, retries=3):
    base, key = KEYS[provider]
    body = json.dumps({"model": model, "temperature": 0.0, "max_tokens": 10,
                       "messages": [{"role": "system", "content": sysp},
                                    {"role": "user", "content": prompt}]}).encode()
    for a in range(retries):
        req = urllib.request.Request(base.rstrip("/") + "/chat/completions", data=body,
                                     headers={"Content-Type": "application/json",
                                              "Authorization": "Bearer " + key})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                d = json.loads(r.read())
                return (d["choices"][0]["message"].get("content") or "").strip().upper()
        except Exception as e:
            if a == retries - 1:
                return "__ERR__:" + str(e)[:80]
            time.sleep(1.5 * (a + 1))


def judge_one(item, provider, model):
    cid, variant, mdl, pred, gold, gran, label1 = item
    sysp = JUDGE_ETIOLOGY_SYS if gran == "etiology" else JUDGE_DISEASE_SYS
    prompt = (f"Diagnosis A (model output): {pred}\n"
              f"Diagnosis B (gold standard): {gold}\n"
              f"Are A and B the same condition?")
    out = call(provider, model, sysp, prompt)
    if out.startswith("__ERR__"):
        return dict(case_id=cid, variant=variant, model=mdl, gran=gran, lab1=label1,
                    lab2=None, out=out)
    return dict(case_id=cid, variant=variant, model=mdl, gran=gran, lab1=label1,
                lab2=out.startswith("YES"), out=out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=0, help="0=全量")
    ap.add_argument("--gran", default="both", choices=["disease", "etiology", "both"])
    ap.add_argument("--provider", default="deepseek")
    ap.add_argument("--model", default="deepseek-chat")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--pin", default="", help="逗号分隔 case_id，强制纳入")
    a = ap.parse_args()

    rows = [json.loads(l) for l in open(a.results, encoding="utf-8")]
    grans = ["disease", "etiology"] if a.gran == "both" else [a.gran]
    items = []
    for r in rows:
        for v, d in r["variants"].items():
            for g in grans:
                if g not in d.get("correct", {}):
                    continue
                items.append((r["case_id"], v, r["model"], d.get("majority", ""),
                              d.get("gold", ""), g, d["correct"][g]))

    pins = [x.strip() for x in a.pin.split(",") if x.strip()]
    if a.n:
        pinned = [i for i in items if i[0] in pins]
        rest = [i for i in items if i[0] not in pins]
        random.Random(a.seed).shuffle(rest)
        items = pinned + rest[: max(0, a.n - len(pinned))]

    print(f"待复判 {len(items)} 条（judge2={a.provider}/{a.model}）", flush=True)
    t0 = time.time()
    res = []
    with cf.ThreadPoolExecutor(a.workers) as ex:
        futs = [ex.submit(judge_one, it, a.provider, a.model) for it in items]
        for i, f in enumerate(cf.as_completed(futs), 1):
            res.append(f.result())
            if i % 100 == 0:
                print(f"  {i}/{len(items)}  {time.time()-t0:.0f}s", flush=True)

    err = [r for r in res if r["lab2"] is None]
    ok = [r for r in res if r["lab2"] is not None]
    stat = {}
    for g in grans:
        sub = [r for r in ok if r["gran"] == g]
        if not sub:
            continue
        agree = sum(1 for r in sub if r["lab1"] == r["lab2"])
        # Cohen's kappa
        n = len(sub)
        p1 = sum(1 for r in sub if r["lab1"]) / n
        p2 = sum(1 for r in sub if r["lab2"]) / n
        pe = p1 * p2 + (1 - p1) * (1 - p2)
        po = agree / n
        kappa = (po - pe) / (1 - pe) if pe < 1 else float("nan")
        tp = sum(1 for r in sub if r["lab1"] and r["lab2"])
        fn = sum(1 for r in sub if r["lab1"] and not r["lab2"])
        fp = sum(1 for r in sub if not r["lab1"] and r["lab2"])
        tn = sum(1 for r in sub if not r["lab1"] and not r["lab2"])
        stat[g] = dict(n=n, agree=agree, rate=po, kappa=kappa,
                       judge1_yes=p1, judge2_yes=p2,
                       both_yes=tp, j1yes_j2no=fn, j1no_j2yes=fp, both_no=tn)
    out = dict(provider=a.provider, model=a.model, n_items=len(items),
               n_err=len(err), elapsed=round(time.time() - t0, 1),
               stats=stat, labels=res,
               disagreements=[r for r in ok if r["lab1"] != r["lab2"]],
               errors=err)
    json.dump(out, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for g, s in stat.items():
        print(f"{g:9s} n={s['n']:5d} agree={s['rate']:.3f} kappa={s['kappa']:.3f} "
              f"j1_yes={s['judge1_yes']:.3f} j2_yes={s['judge2_yes']:.3f} "
              f"| both_yes={s['both_yes']} j1Y/j2N={s['j1yes_j2no']} j1N/j2Y={s['j1no_j2yes']}")
    print(f"errors={len(err)}  {out['elapsed']}s")


if __name__ == "__main__":
    main()
