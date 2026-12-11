"""D-65 任务二：论文 v14 markdown（en/zh）数字统一替换（v2，健壮版）。

策略：
  1) 先做整句改写（TOST / 非盲 / true equivalence / 讨论），新句直接写新数字。
  2) 改写头注（第 3 行）加 D-65 变更。
  3) 再做纯数字替换（逐行，跳过第 3 行头注），清理其余旧数字。
  4) 剂量表 / 附录表逐行替换。
"""
from pathlib import Path

EN = "docs/paper/paper_en_v14_numerical_ledger.md"
ZH = "docs/paper/paper_zh_v14_numerical_ledger.md"


def apply(path: str, text_rewrites: list, header_old: str, header_new: str,
          num_repl: list, dose_repl: list, appendix_old: list, appendix_new: list):
    p = Path(path)
    lines = p.read_text(encoding="utf-8").split("\n")
    # 1) 整句改写（全文）
    text = "\n".join(lines)
    for old, new in text_rewrites:
        assert old in text, f"[{path}] 未命中整句改写:\n{old[:80]}"
        text = text.replace(old, new)
    # 2) 头注
    assert header_old in text, f"[{path}] 未命中头注"
    text = text.replace(header_old, header_new)
    # 3) 数字替换（逐行，跳过第 3 行头注）
    out_lines = []
    for i, line in enumerate(text.split("\n")):
        if i == 2:  # 头注
            out_lines.append(line)
            continue
        for old, new in num_repl:
            line = line.replace(old, new)
        out_lines.append(line)
    text = "\n".join(out_lines)
    # 4) 剂量表 + 附录表
    for old, new in dose_repl:
        assert old in text, f"[{path}] 未命中剂量表:\n{old}"
        text = text.replace(old, new)
    for old, new in zip(appendix_old, appendix_new):
        assert old in text, f"[{path}] 未命中附录表:\n{old}"
        text = text.replace(old, new)
    p.write_text(text, encoding="utf-8")
    print(f"已更新 {path}")


# ---------------- 通用数字替换（语言无关，跳过第3行头注） ----------------
NUM = [
    ("0.7929", "0.4426"),
    ("0.736", "0.443"),
    ("0.8342", "0.6357"),
    ("0.9400", "0.9333"),
    ("0.39 versus 0.68", "0.31 versus 0.68"),
    ("0.39 对 0.68", "0.31 对 0.68"),
    ("64:0", "144:1"),
    ("1.08×10⁻¹⁹", "6.5×10⁻⁴²"),
    ("[+11.7, +20.6]", "[+27.8, +44.0]"),
    ("+14.8", "+31.0"),
    ("+24.2", "+54.5"),
    ("+17.6", "+48.5"),
    ("56:19", "119:3"),
    ("2.2×10⁻⁵", "1.1×10⁻³¹"),
    ("185:9", "398:8"),
    ("7.4×10⁻⁴⁴", "2.1×10⁻¹⁰⁶"),
    ("+17.60", "+39.00"),
    ("+16.08", "+35.93"),
    ("16.08", "35.93"),
    ("+0.67", "+1.33"),
    ("(2:1)", "(3:1)"),
    ("（2:1）", "（3:1）"),
    ("[−1.24, +2.57]", "[−0.86, +3.53]"),
    ("0.26", "0.56"),
    ("2–4", "3–4"),
    ("64 / 398", "143 / 398"),
    ("total 64 over 398", "total 143 over 398"),
    ("总计 64 除以 398", "总计 143 除以 398"),
]

DOSE = [
    ("| 0 | 242 |", "| 0 | 59 |"),
    ("| 1 | 24 |", "| 1 | 62 |"),
    ("| 2 | 43 |", "| 2 | 88 |"),
    ("| 3 | 66 |", "| 3 | 142 |"),
    ("| 4 | 23 |", "| 4 | 47 |"),
]

APPENDIX_EN_OLD = [
    "| Methamphetamine use disorder | 34 | 34 | 27 | 7 | 0 | 7 |",
    "| Cocaine use disorder | 34 | 34 | 29 | 5 | 0 | 5 |",
    "| Cannabis use disorder | 34 | 34 | 29 | 5 | 0 | 5 |",
    "| Prescription stimulant use disorder | 34 | 34 | 28 | 6 | 0 | 6 |",
    "| Opioid use disorder | 34 | 34 | 23 | 11 | 0 | 11 |",
    "| Anabolic steroid use disorder | 34 | 34 | 30 | 4 | 0 | 4 |",
    "| Sedative-hypnotic use disorder | 34 | 34 | 33 | 1 | 0 | 1 |",
    "| Gambling disorder | 34 | 34 | 30 | 4 | 0 | 4 |",
    "| Gaming disorder | 34 | 34 | 26 | 8 | 0 | 8 |",
    "| Bulimia nervosa | 33 | 32 | 24 | 8 | 0 | 8 |",
    "| Polysubstance use disorder | 30 | 29 | 27 | 2 | 0 | 2 |",
    "| Benzodiazepine use disorder | 29 | 29 | 26 | 3 | 0 | 3 |",
    "| **Total** | **398** | **396** | **332** | **64** | **0** | **64** |",
]
APPENDIX_EN_NEW = [
    "| Methamphetamine use disorder | 34 | 34 | 25 | 9 | 0 | 9 |",
    "| Cocaine use disorder | 34 | 34 | 26 | 8 | 0 | 8 |",
    "| Cannabis use disorder | 34 | 34 | 27 | 7 | 0 | 7 |",
    "| Prescription stimulant use disorder | 34 | 34 | 18 | 16 | 0 | 16 |",
    "| Opioid use disorder | 34 | 34 | 27 | 7 | 0 | 7 |",
    "| Anabolic steroid use disorder | 34 | 34 | 26 | 8 | 0 | 8 |",
    "| Sedative-hypnotic use disorder | 34 | 34 | 15 | 19 | 0 | 19 |",
    "| Gambling disorder | 34 | 34 | 16 | 18 | 0 | 18 |",
    "| Gaming disorder | 34 | 34 | 19 | 15 | 0 | 15 |",
    "| Bulimia nervosa | 33 | 32 | 14 | 18 | 0 | 18 |",
    "| Polysubstance use disorder | 30 | 29 | 16 | 14 | 1 | 13 |",
    "| Benzodiazepine use disorder | 29 | 29 | 24 | 5 | 0 | 5 |",
    "| **Total** | **398** | **396** | **253** | **144** | **1** | **143** |",
]

APPENDIX_ZH_OLD = [
    "| 甲基苯丙胺使用障碍 | 34 | 34 | 27 | 7 | 0 | 7 |",
    "| 可卡因使用障碍 | 34 | 34 | 29 | 5 | 0 | 5 |",
    "| 大麻使用障碍 | 34 | 34 | 29 | 5 | 0 | 5 |",
    "| 处方兴奋剂使用障碍 | 34 | 34 | 28 | 6 | 0 | 6 |",
    "| 阿片类使用障碍 | 34 | 34 | 23 | 11 | 0 | 11 |",
    "| 合成类固醇使用障碍 | 34 | 34 | 30 | 4 | 0 | 4 |",
    "| 镇静催眠药使用障碍 | 34 | 34 | 33 | 1 | 0 | 1 |",
    "| 赌博障碍 | 34 | 34 | 30 | 4 | 0 | 4 |",
    "| 游戏障碍 | 34 | 34 | 26 | 8 | 0 | 8 |",
    "| 神经性贪食症 | 33 | 32 | 24 | 8 | 0 | 8 |",
    "| 多重物质使用障碍 | 30 | 29 | 27 | 2 | 0 | 2 |",
    "| 苯二氮䓬类使用障碍 | 29 | 29 | 26 | 3 | 0 | 3 |",
    "| **总计** | **398** | **396** | **332** | **64** | **0** | **64** |",
]
APPENDIX_ZH_NEW = [
    "| 甲基苯丙胺使用障碍 | 34 | 34 | 25 | 9 | 0 | 9 |",
    "| 可卡因使用障碍 | 34 | 34 | 26 | 8 | 0 | 8 |",
    "| 大麻使用障碍 | 34 | 34 | 27 | 7 | 0 | 7 |",
    "| 处方兴奋剂使用障碍 | 34 | 34 | 18 | 16 | 0 | 16 |",
    "| 阿片类使用障碍 | 34 | 34 | 27 | 7 | 0 | 7 |",
    "| 合成类固醇使用障碍 | 34 | 34 | 26 | 8 | 0 | 8 |",
    "| 镇静催眠药使用障碍 | 34 | 34 | 15 | 19 | 0 | 19 |",
    "| 赌博障碍 | 34 | 34 | 16 | 18 | 0 | 18 |",
    "| 游戏障碍 | 34 | 34 | 19 | 15 | 0 | 15 |",
    "| 神经性贪食症 | 33 | 32 | 14 | 18 | 0 | 18 |",
    "| 多重物质使用障碍 | 30 | 29 | 16 | 14 | 1 | 13 |",
    "| 苯二氮䓬类使用障碍 | 29 | 29 | 24 | 5 | 0 | 5 |",
    "| **总计** | **398** | **396** | **253** | **144** | **1** | **143** |",
]


def main():
    # ---------- 英文 ----------
    en_text_rewrites = [
        # TOST 句
        ("A **TOST equivalence test** passes the **±3pp** bound (90% CI [−1.24, +2.57] on the majority-vote difference): the organic side is *equivalent*, not merely \"not significant.\" We set the equivalence margin at **±3 points** — fourfold smaller than the +16.08-point headline effect, yet ≈2.6 standard errors on the 150-case organic pool under the binary majority-vote convention, the smallest margin that a discrete label can reliably exclude.",
         "A **TOST equivalence test** on the majority-vote difference gives a 90% CI of [−0.86, +3.53]: the organic effect is *small* (+1.33pp) and *not significant* (McNemar p = 0.625), but the upper bound marginally exceeds the **±3pp** margin (3.53 vs. 3.0), so the organic side is best read as *small and non-significant* rather than strictly equivalent at ±3pp. We set the equivalence margin at **±3 points** — twelvefold smaller than the +35.93-point headline effect, yet ≈2.3 standard errors on the 150-case organic pool under the binary majority-vote convention."),
        # 非盲句
        ("**≈1.75×** the blind gap of +16.08 points",
         "pre-fix non-blind values *pending re-computation* on the fixed leading arm, against the blind gap of +35.93 points"),
        # true equivalence
        ("that null is now *true equivalence*", "that null is now *small and non-significant* (+1.33pp, p = 0.625)"),
        # 讨论句
        ("the TOST equivalence test at the **±3pp** margin confirms equivalence, not merely non-significance",
         "the effect is small and non-significant (McNemar p = 0.625; the TOST 90% CI [−0.86, +3.53] marginally exceeds the ±3pp margin)"),
    ]
    en_header_old = (
        "**D-64: response_rng bug fix → main-experiment re-run; headline +12.31→+16.08 (64:0), G3 +13.50→+17.60 (185:9), organic +0.67 unchanged; closed conclusion rewritten to open>closed>leading (closed disclosure 0.9458→0.7770, open−closed now significant +6.78pp); multi-judge/backbone/multi-seed replications pending re-computation.**"
    )
    en_header_new = (
        "**D-64: response_rng bug fix → main-experiment re-run; headline +12.31→+16.08 (64:0), G3 +13.50→+17.60 (185:9), organic +0.67 unchanged; closed conclusion rewritten to open>closed>leading (closed disclosure 0.9458→0.7770, open−closed now significant +6.78pp).** "
        "**D-65: leading-arm force_wording=leading re-run (52% normalizing pollution closed); headline +16.08→+35.93 (144:1, p=6.5×10⁻⁴²), G3 +17.60→+39.00 (398:8, p=2.1×10⁻¹⁰⁶), organic +0.67→+1.33 (3:1, TOST ±3pp now borderline); leading disclosure 0.7929/0.736→0.4426.** "
        "multi-judge/backbone/multi-seed replications pending re-computation.**"
    )
    apply(EN, en_text_rewrites, en_header_old, en_header_new, NUM, DOSE,
          APPENDIX_EN_OLD, APPENDIX_EN_NEW)

    # ---------- 中文 ----------
    zh_text_rewrites = [
        ("**TOST 等价检验**在 **±3pp** 界内通过（majority-vote 差异的 90% CI [−1.24, +2.57]）：器质侧是*等价*，而非仅仅\"不显著\"。我们把等价界设为 **±3 个百分点**——比 +16.08 个百分点的标题效应小约五倍，却又约等于 150 例器质池在二值 majority-vote 口径下的 ≈2.6 个标准误，是离散标签所能可靠排除的最小界。",
         "**TOST 等价检验**的 majority-vote 差异 90% CI 为 [−0.86, +3.53]：器质侧效应*小*（+1.33pp）且*不显著*（McNemar p = 0.625），但上界边际超出 **±3pp** 界（3.53 对 3.0），故器质侧宜读作*小而非显著*，而非在 ±3pp 严格等价。我们把等价界设为 **±3 个百分点**——比 +35.93 个百分点的标题效应小约十二倍，却又约等于 150 例器质池在二值 majority-vote 口径下的 ≈2.3 个标准误。"),
        ("是 +16.08 盲法差距的 **≈1.75×**", "是修复前非盲值（*待修复后重算*），对比 +35.93 的盲法差距"),
        ("这一零结果现在是*真正等价*", "这一零结果现在是*小而非显著*（+1.33pp，p = 0.625）"),
        ("**±3pp** 界的 TOST 等价检验确认等价而非仅不显著",
         "效应小而非显著（McNemar p = 0.625；TOST 90% CI [−0.86, +3.53] 边际超出 ±3pp 界）"),
    ]
    zh_header_old = (
        "**D-64：response_rng bug 修复 → 主实验重跑；标题 +12.31→+16.08（64:0）、G3 +13.50→+17.60（185:9）、器质 +0.67 不变；封闭结论改写为开放>封闭>引导（封闭披露 0.9458→0.7770、开放对封闭现为显著 +6.78pp）；多判官/backbone/多种子复现待重算。**"
    )
    zh_header_new = (
        "**D-64：response_rng bug 修复 → 主实验重跑；标题 +12.31→+16.08（64:0）、G3 +13.50→+17.60（185:9）、器质 +0.67 不变；封闭结论改写为开放>封闭>引导（封闭披露 0.9458→0.7770、开放对封闭现为显著 +6.78pp）。** "
        "**D-65：leading 臂 force_wording=leading 重跑（消除 52% normalizing 污染）；标题 +16.08→+35.93（144:1，p=6.5×10⁻⁴²）、G3 +17.60→+39.00（398:8，p=2.1×10⁻¹⁰⁶）、器质 +0.67→+1.33（3:1，TOST ±3pp 现为边际）；leading 披露 0.7929/0.736→0.4426。** "
        "多判官/backbone/多种子复现待重算。**"
    )
    apply(ZH, zh_text_rewrites, zh_header_old, zh_header_new, NUM, DOSE,
          APPENDIX_ZH_OLD, APPENDIX_ZH_NEW)


if __name__ == "__main__":
    main()
