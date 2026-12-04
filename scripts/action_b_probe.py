"""动作 B 探针：MTS-Dialog 天然配对统计（open/closed 同一事实各问一次）。"""
import json
import re
from collections import defaultdict

STOP = set(
    "a an the is are was were be been being do does did have has had i you he she it "
    "we they my your his her our their me him us them what which who whom when where "
    "why how this that these those and or but if then else of in on at to for with "
    "about into over under again further once here there all any both each few more "
    "most other some such no nor not only own same so than too very can will just don "
    "should now also get got like back came come going go take took look need know "
    "think well let see tell say said ask asked right really little much many since "
    "before after because down up off out".split()
)


def tokens(s):
    return set(re.findall(r"[a-z]+", (s or "").lower())) - STOP


lines = open("data/annot_all_flash.jsonl", encoding="utf-8").read().strip().split("\n")
rows = [json.loads(l) for l in lines]
by_conv = defaultdict(list)
for r in rows:
    by_conv[r["dialogue_id"]].append(r)

print(f"总对话数: {len(by_conv)}")
print(f"总 turn 数: {len(rows)}")
print(f"总问句数(is_question=1): {sum(1 for r in rows if r['is_question']==1)}")

# 开放度判定：open/semi 视为「开放式」，closed 视为「封闭式」
def is_openish(o):
    return o in ("open", "semi")

for th in (1, 2, 3):
    n_pairs = 0
    n_conv_with_pair = 0
    sample = []
    for did, turns in by_conv.items():
        qs = [t for t in turns if t["is_question"] == 1]
        found = False
        for i in range(len(qs)):
            for j in range(i + 1, len(qs)):
                a, b = qs[i], qs[j]
                oa, ob = a["openness"], b["openness"]
                if not ((is_openish(oa) and ob == "closed") or (is_openish(ob) and oa == "closed")):
                    continue
                if len(tokens(a["doctor_utt"]) & tokens(b["doctor_utt"])) >= th:
                    n_pairs += 1
                    found = True
                    if len(sample) < 8:
                        sample.append((did, a["turn_idx"], b["turn_idx"], oa, ob,
                                       a["info_units"], b["info_units"],
                                       a["doctor_utt"][:45], b["doctor_utt"][:45]))
        if found:
            n_conv_with_pair += 1
    print(f"\n=== 阈值 >= {th} 个共享词元 ===")
    print(f"  可配对事实数(open/closed): {n_pairs}")
    print(f"  含配对的对话数: {n_conv_with_pair}")
    for d in sample:
        print(f"   did={d[0]} t{d[1]}({d[3]},iu{d[5]}) vs t{d[2]}({d[4]},iu{d[6]})")
        print(f"      Dr1: {d[7]!r}")
        print(f"      Dr2: {d[8]!r}")
