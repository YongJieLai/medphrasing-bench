#!/usr/bin/env python3
"""第三判官：只在 judge1/judge2 分歧条目上仲裁。"""
import json, os, sys, time
import concurrent.futures as cf
import urllib.request, urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DISAGREEMENTS = Path(os.environ.get("DISAGREEMENTS_JSON", ROOT / "rejudge_full_ds.json"))
RESULTS = Path(os.environ.get("RESULTS_JSONL", ROOT / "outputs/20261202_m3_1d/results.jsonl"))
OUTPUT = Path(os.environ.get("ARBITRATION_OUTPUT_JSON", ROOT / "arbitration_glm.json"))

BASE = "https://open.bigmodel.cn/api/paas/v4"
KEY = os.environ.get("GLM_API_KEY", "")
MODEL = "glm-4-flash"

ETIO = ("You compare a model's diagnosis with the gold-standard diagnosis. "
        "They are the SAME only if BOTH the disease AND its cause/etiology match. "
        "If the gold names a cause or mechanism (e.g. 'due to medication non-adherence', "
        "'due to gonorrhea', 'alcoholic', 'treatment interruption') and the model's answer "
        "omits or contradicts that cause, they are DIFFERENT. "
        "Reply with exactly YES or NO.")
DIS = ("You compare two diagnoses and decide whether they refer to the SAME disease, "
       "IGNORING etiology, cause, severity and modifiers. "
       "Reply with exactly YES or NO.")


def call(sysp, prompt, retries=4):
    body = json.dumps({"model": MODEL, "temperature": 0.0, "max_tokens": 8,
                       "messages": [{"role": "system", "content": sysp},
                                    {"role": "user", "content": prompt}]}).encode()
    for a in range(retries):
        req = urllib.request.Request(BASE + "/chat/completions", data=body,
                                     headers={"Content-Type": "application/json",
                                              "Authorization": "Bearer " + KEY})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                d = json.loads(r.read())
                return (d["choices"][0]["message"].get("content") or "").strip().upper()
        except Exception as e:
            if a == retries - 1:
                return "__ERR__" + str(e)[:60]
            time.sleep(1.5 * (a + 1))


def main():
    with open(DISAGREEMENTS, encoding="utf-8") as f:
        dis = json.load(f)["disagreements"]
    with open(RESULTS, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f]
    idx = {}
    for r in rows:
        idx.setdefault(r["case_id"], {})[(r["model"], None)] = r
    bykey = {}
    for r in rows:
        for v, d in r["variants"].items():
            bykey[(r["case_id"], v, r["model"])] = d

    def work(it):
        d = bykey.get((it["case_id"], it["variant"], it["model"]))
        pred, gold = d.get("majority", ""), d.get("gold", "")
        sysp = ETIO if it["gran"] == "etiology" else DIS
        out = call(sysp, f"Diagnosis A (model output): {pred}\nDiagnosis B (gold standard): {gold}\nAre A and B the same condition?")
        return dict(**it, lab3=None if out.startswith("__ERR__") else out.startswith("YES"),
                    pred=pred, gold=gold, raw=out)

    t0 = time.time()
    res = []
    with cf.ThreadPoolExecutor(8) as ex:
        for i, r in enumerate(ex.map(work, dis), 1):
            res.append(r)
            if i % 40 == 0:
                print(f"  {i}/{len(dis)} {time.time()-t0:.0f}s", flush=True)

    ok = [r for r in res if r["lab3"] is not None]
    print(f"\n仲裁 {len(ok)}/{len(dis)} 条，失败 {len(res)-len(ok)}，{time.time()-t0:.0f}s")
    for g in ("disease", "etiology"):
        sub = [r for r in ok if r["gran"] == g]
        if not sub:
            continue
        j1 = sum(1 for r in sub if r["lab1"] == r["lab3"])
        j2 = sum(1 for r in sub if r["lab2"] == r["lab3"])
        maj = sum(1 for r in sub if (r["lab1"] + r["lab2"] + r["lab3"]) >= 2)
        print(f"{g:9s} n={len(sub):3d}  judge1 与 glm 同 {j1} ({j1/len(sub):.0%})  "
              f"judge2 与 glm 同 {j2} ({j2/len(sub):.0%})  多数票=YES {maj}")
    with open(OUTPUT, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
