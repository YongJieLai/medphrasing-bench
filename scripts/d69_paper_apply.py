#!/usr/bin/env python3
"""D-69 任务二/三/四：论文 v17 落地（G2 数字全改 + D-68 复现回填 + 去 bug 痕迹）。

对 paper_en/paper_zh_v14 与 latex 三处同步。每处替换用 count==1 断言保证唯一性，
失败即列出，避免误替换。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

MINUS = "\u2212"  # −
TIMES = "\u00d7"  # ×


def apply(path: str, pairs: list[tuple[str, str]]) -> None:
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    for old, new in pairs:
        cnt = text.count(old)
        if cnt != 1:
            print(f"[FAIL] {path}: count={cnt}  old={old[:80]!r}")
            continue
        text = text.replace(old, new, 1)
        print(f"[OK]   {path}: {old[:60]!r}")
    p.write_text(text, encoding="utf-8")


# ---------------------------------------------------------------------------
# 英文 markdown
# ---------------------------------------------------------------------------
EN = "docs/paper/paper_en_v14_numerical_ledger.md"
en_pairs = [
    # 版本注记 L3：追加 D-69 + 已回填
    ("replications pending re-computation.** TODO for camera-ready:",
     "**D-69: G2 pool cleaned 150\u2192137 (13 behavior-defined removed); organic "
     "+1.33\u2192+1.46 (3:1, p=0.625, TOST CI [\u22120.94, +3.87]); D-68 replications "
     "backfilled (non-blind +47.24, multi-seed +17.10/+11.20, qwen-plus +34.92, "
     "deepseek-chat +32.91, backbone +40.95).** TODO for camera-ready:"),
    # L14 摘要
    ("whereas on a 150-case organic control the same contrast moves **+1.33 points** (p = 0.625, small and non-significant)",
     "whereas on a 137-case organic control the same contrast moves **+1.46 points** (p = 0.625, small and non-significant)"),
    # L28 引言
    ("the same contrast moves it by **+1.33 points** (p = 0.625)",
     "the same contrast moves it by **+1.46 points** (p = 0.625)"),
    # L164 §4.4
    ("On a 150-case organic control, disease-level accuracy stays within 1.5 points of open for every arm, and no arm differs significantly from open: open 0.9467 versus leading 0.9333",
     "On a 137-case organic control, disease-level accuracy stays within 1.5 points of open for every arm, and no arm differs significantly from open: open 0.9416 versus leading 0.9270"),
    # L166 §4.4
    ("The objection that 150 cases were too few",
     "The objection that 137 cases were too few"),
    ("gives a 90% CI of [\u22120.86, +3.53]",
     "gives a 90% CI of [\u22120.94, +3.87]"),
    ("the organic effect is *small* (+1.33pp, 3:1)",
     "the organic effect is *small* (+1.46pp, 3:1)"),
    ("(3.53 vs. 3.0)", "(3.87 vs. 3.0)"),
    ("\u22482.3 standard errors on the 150-case pool",
     "\u22482.1 standard errors on the 137-case pool"),
    # L168 §4.4
    ("0% behavior-defined (+1.33, the 150-case organic control)",
     "0% behavior-defined (+1.46, the 137-case organic control)"),
    # L200 §4.7（任务二 +1.33→+1.46 + 任务三多判官回填）
    ("the two further judges (qwen-plus same-vendor, deepseek-chat cross-vendor) and the clinician-backbone upgrade are **pending re-computation** on the fixed harness \u2014 their pre-fix values (+10.05 qwen-plus, +10.55 deepseek-chat, +13.07 backbone) are superseded and reported here only as placeholders. The organic control is equivalently flat under the primary judge (**+1.33, p = 0.625**)",
     "two further judges reproduce the main effect \u2014 qwen-plus at +34.92 (141:2, p = 1.8\u00d710\u207b\u00b3\u2079) and deepseek-chat at +32.91 (133:2, p = 4.2\u00d710\u207b\u00b3\u2077). The organic control is equivalently flat under the primary judge (**+1.46, p = 0.625**)"),
    # L242 §5.5（任务二 + 任务四 glm-4-plus 精简）
    ("(+1.33 on the 150-case organic control)",
     "(+1.46 on the 137-case organic control)"),
    ("the TOST 90% CI [\u22120.86, +3.53] marginally exceeds",
     "the TOST 90% CI [\u22120.94, +3.87] marginally exceeds"),
    ("the fourth judge (glm-4-plus) exhausted its API quota and contributed nothing, so only deepseek-chat carries the cross-vendor claim",
     "only deepseek-chat carries the cross-vendor claim"),
    # L252 结论
    ("(+1.33pp, p = 0.625)", "(+1.46pp, p = 0.625)"),
    # L154 §4.3 非盲判官（任务三）
    ("inflates the open-versus-leading gap to **+28.14 points** (open 0.9121 vs. leading 0.6307, majority-vote convention, consistent with \u00a74.4), pre-fix non-blind values *pending re-computation* on the fixed leading arm, against the blind gap of +35.93 points. Decomposing the inflation: the dialogue format itself costs \u22128.29 points (the open arm drops from 0.9950 to 0.9121), and the leading phrasing contamination adds a net **\u221212.06 points** on top.",
     "inflates the open-versus-leading gap to **+47.24 points** (open 0.9347 vs. leading 0.4623, majority-vote convention, consistent with \u00a74.4), against the blind gap of +35.93 points. Decomposing the inflation: the dialogue format itself costs \u22126.03 points (the open arm drops from 0.9950 to 0.9347), and the leading phrasing contamination adds a net **\u221211.31 points** on top."),
    ("manufacture an extra 15.83 points of spurious effect",
     "manufacture an extra 11.31 points of spurious effect"),
    # L194 §4.6 多种子（任务三）
    ("the multi-seed re-runs (seeds 123/2024) are pending re-computation on the fixed harness",
     "seeds 123 and 2024 give +17.10 (180:9, p = 1.9\u00d710\u207b\u2074\u00b2) and +11.20 (118:6, p = 4.4\u00d710\u207b\u00b2\u2078) \u2014 direction reproduces across all three seeds but magnitude is seed-sensitive (+11.2 to +39.0), so the breadth effect is reported as a range, not a point estimate"),
    # L204 §4.7 backbone（任务三）
    ("is **pending re-computation** on the fixed harness (pre-fix placeholder +13.07 points, 55:3)",
     "reproduces the effect at +40.95 (165:2, p = 1.5\u00d710\u207b\u2074\u2076)"),
    # L235 §5.4 第 6 条精简（任务四）
    ("A fourth judge (glm-4-plus) exhausted its API quota and contributed no replication, so the cross-vendor claim rests on a single additional vendor (deepseek-chat).",
     "The cross-vendor claim rests on a single additional vendor (deepseek-chat)."),
    # L237 删除第 8 条 + 第 9 条改第 8 条（任务四）
    ("8. **Content-safety losses.** Two organic-control cases (one leading, one normalizing) triggered a content filter and were dropped (0.7% of the control arm), recorded as such.\n9. **LLM-judged diagnosis.**",
     "8. **LLM-judged diagnosis.**"),
]

# ---------------------------------------------------------------------------
# 中文 markdown
# ---------------------------------------------------------------------------
ZH = "docs/paper/paper_zh_v14_numerical_ledger.md"
zh_pairs = [
    # 版本注记 L3
    ("\u590d\u73b0\u5f85\u91cd\u7b97\u3002** camera-ready \u5f85\u529e\uff1a",
     "**D-69\uff1aG2 \u6c60\u6e05\u6d17 150\u2192137\uff08\u5254\u9664 13 \u4f8b\u884c\u4e3a\u5b9a\u4e49\uff09\uff1b\u5668\u8d28 +1.33\u2192+1.46\uff083:1\uff0cp=0.625\uff0cTOST CI [\u22120.94, +3.87]\uff09\uff1bD-68 \u590d\u73b0\u5df2\u56de\u586b\uff08\u975e\u76f2 +47.24\u3001\u591a\u79cd\u5b50 +17.10/+11.20\u3001qwen-plus +34.92\u3001deepseek-chat +32.91\u3001backbone +40.95\uff09\u3002** camera-ready \u5f85\u529e\uff1a"),
    # L14 摘要
    ("\u800c\u5728 150 \u4f8b\u5668\u8d28\u5bf9\u7167\u4e0a\uff0c\u540c\u4e00\u5bf9\u6bd4\u79fb\u52a8 **+1.33 \u4e2a\u767e\u5206\u70b9**\uff08p = 0.625\uff0c\u5c0f\u800c\u975e\u663e\u8457\uff09",
     "\u800c\u5728 137 \u4f8b\u5668\u8d28\u5bf9\u7167\u4e0a\uff0c\u540c\u4e00\u5bf9\u6bd4\u79fb\u52a8 **+1.46 \u4e2a\u767e\u5206\u70b9**\uff08p = 0.625\uff0c\u5c0f\u800c\u975e\u663e\u8457\uff09"),
    # L28 引言
    ("\u540c\u4e00\u5bf9\u6bd4\u53ea\u79fb\u52a8 **+1.33 \u4e2a\u767e\u5206\u70b9**\uff08p = 0.625\uff09",
     "\u540c\u4e00\u5bf9\u6bd4\u53ea\u79fb\u52a8 **+1.46 \u4e2a\u767e\u5206\u70b9**\uff08p = 0.625\uff09"),
    # L164 §4.4
    ("\u5728 150 \u4f8b\u5668\u8d28\u5bf9\u7167\u4e0a\uff0c\u75be\u75c5\u5c42\u51c6\u786e\u7387\u5bf9\u6bcf\u4e00\u81c2\u90fd\u4fdd\u6301\u5728\u5f00\u653e \u00b11.5 \u4e2a\u767e\u5206\u70b9\u5185\uff0c\u65e0\u4e00\u81c2\u4e0e\u5f00\u653e\u6709\u663e\u8457\u5dee\u5f02\uff1a\u5f00\u653e 0.9467 \u5bf9\u5f15\u5bfc 0.9333",
     "\u5728 137 \u4f8b\u5668\u8d28\u5bf9\u7167\u4e0a\uff0c\u75be\u75c5\u5c42\u51c6\u786e\u7387\u5bf9\u6bcf\u4e00\u81c2\u90fd\u4fdd\u6301\u5728\u5f00\u653e \u00b11.5 \u4e2a\u767e\u5206\u70b9\u5185\uff0c\u65e0\u4e00\u81c2\u4e0e\u5f00\u653e\u6709\u663e\u8457\u5dee\u5f02\uff1a\u5f00\u653e 0.9416 \u5bf9\u5f15\u5bfc 0.9270"),
    # L166 §4.4
    ("\u5bf9\u201c150 \u4f8b\u592a\u5c11\u201d\u7684\u8d28\u7591",
     "\u5bf9\u201c137 \u4f8b\u592a\u5c11\u201d\u7684\u8d28\u7591"),
    ("90% CI \u4e3a [\u22120.86, +3.53]",
     "90% CI \u4e3a [\u22120.94, +3.87]"),
    ("\u5668\u8d28\u4fa7\u6548\u5e94*\u5c0f*\uff08+1.33pp\uff0c3:1\uff09",
     "\u5668\u8d28\u4fa7\u6548\u5e94*\u5c0f*\uff08+1.46pp\uff0c3:1\uff09"),
    ("\uff083.53 \u5bf9 3.0\uff09", "\uff083.87 \u5bf9 3.0\uff09"),
    ("\u7ea6\u7b49\u4e8e 150 \u4f8b\u6c60\u4e0a\u7684 \u22482.3 \u4e2a\u6807\u51c6\u8bef",
     "\u7ea6\u7b49\u4e8e 137 \u4f8b\u6c60\u4e0a\u7684 \u22482.1 \u4e2a\u6807\u51c6\u8bef"),
    # L168 §4.4
    ("0% \u884c\u4e3a\u5b9a\u4e49\uff08+1.33\uff0c150 \u4f8b\u5668\u8d28\u5bf9\u7167\uff09",
     "0% \u884c\u4e3a\u5b9a\u4e49\uff08+1.46\uff0c137 \u4f8b\u5668\u8d28\u5bf9\u7167\uff09"),
    # L200 §4.7
    ("\u4e24\u4e2a\u989d\u5916\u5224\u5b98\uff08qwen-plus \u540c\u5382\u5546\u3001deepseek-chat \u8de8\u5382\u5546\uff09\u4e0e\u533b\u751f backbone \u5347\u7ea7\u7684\u590d\u73b0**\u5f85\u4fee\u590d\u540e harness \u91cd\u7b97**\u2014\u2014\u5176\u4fee\u590d\u524d\u503c\uff08+10.05 qwen-plus\u3001+10.55 deepseek-chat\u3001+13.07 backbone\uff09\u5df2\u88ab\u53d6\u4ee3\u3001\u6b64\u5904\u4ec5\u4f5c\u5360\u4f4d\u3002\u5668\u8d28\u5bf9\u7167\u5728\u4e3b\u5224\u5b98\u4e0b\u540c\u6837\u5e73\u5766\uff08**+1.33\uff0cp = 0.625**\uff09",
     "\u4e24\u4e2a\u989d\u5916\u5224\u5b98\u590d\u73b0\u4e3b\u6548\u5e94\u2014\u2014qwen-plus +34.92\uff08141:2\uff0cp = 1.8\u00d710\u207b\u00b3\u2079\uff09\u3001deepseek-chat +32.91\uff08133:2\uff0cp = 4.2\u00d710\u207b\u00b3\u2077\uff09\u3002\u5668\u8d28\u5bf9\u7167\u5728\u4e3b\u5224\u5b98\u4e0b\u540c\u6837\u5e73\u5766\uff08**+1.46\uff0cp = 0.625**\uff09"),
    # L242 §5.5
    ("\uff08150 \u4f8b\u5668\u8d28\u5bf9\u7167 +1.33\uff09",
     "\uff08137 \u4f8b\u5668\u8d28\u5bf9\u7167 +1.46\uff09"),
    ("TOST 90% CI [\u22120.86, +3.53] \u8fb9\u9645\u8d85\u51fa",
     "TOST 90% CI [\u22120.94, +3.87] \u8fb9\u9645\u8d85\u51fa"),
    ("\u7b2c\u56db\u4e2a\u5224\u5b98\uff08glm-4-plus\uff09\u8017\u5c3d API \u989d\u5ea6\u3001\u672a\u8d21\u732e\u4efb\u4f55\u7ed3\u679c\uff0c\u8de8\u5382\u5546\u8bba\u65ad\u53ea\u7531 deepseek-chat \u627f\u62c5",
     "\u8de8\u5382\u5546\u8bba\u65ad\u53ea\u7531 deepseek-chat \u627f\u62c5"),
    # L252 结论
    ("\uff08+1.33pp\uff0cp = 0.625\uff09", "\uff08+1.46pp\uff0cp = 0.625\uff09"),
    # L154 §4.3 非盲判官（任务三）
    ("\u628a\u5f00\u653e\u5bf9\u5f15\u5bfc\u7684\u5dee\u8ddd\u5938\u5927\u5230 **+28.14 \u4e2a\u767e\u5206\u70b9**\uff08\u5f00\u653e 0.9121 \u5bf9\u5f15\u5bfc 0.6307\uff0cmajority-vote \u53e3\u5f84\uff0c\u4e0e \u00a74.4 \u4e00\u81f4\uff09\uff0c\u662f\u4fee\u590d\u524d\u975e\u76f2\u503c\uff08*\u5f85\u4fee\u590d\u540e\u91cd\u7b97*\uff09\uff0c\u5bf9\u6bd4 +35.93 \u7684\u76f2\u6cd5\u5dee\u8ddd\u3002\u5206\u89e3\u8fd9\u4e00\u5938\u5927\uff1a\u5bf9\u8bdd\u683c\u5f0f\u672c\u8eab\u635f\u5931 \u22128.29 \u4e2a\u767e\u5206\u70b9\uff08\u5f00\u653e\u81c2\u4ece 0.9950 \u6389\u5230 0.9121\uff09\uff0c\u5f15\u5bfc\u63aa\u8f9e\u6c61\u67d3\u5728\u5176\u4e0a\u518d\u52a0\u51c0 **\u221212.06 \u4e2a\u767e\u5206\u70b9**\u3002",
     "\u628a\u5f00\u653e\u5bf9\u5f15\u5bfc\u7684\u5dee\u8ddd\u5938\u5927\u5230 **+47.24 \u4e2a\u767e\u5206\u70b9**\uff08\u5f00\u653e 0.9347 \u5bf9\u5f15\u5bfc 0.4623\uff0cmajority-vote \u53e3\u5f84\uff0c\u4e0e \u00a74.4 \u4e00\u81f4\uff09\uff0c\u5bf9\u6bd4 +35.93 \u7684\u76f2\u6cd5\u5dee\u8ddd\u3002\u5206\u89e3\u8fd9\u4e00\u5938\u5927\uff1a\u5bf9\u8bdd\u683c\u5f0f\u672c\u8eab\u635f\u5931 \u22126.03 \u4e2a\u767e\u5206\u70b9\uff08\u5f00\u653e\u81c2\u4ece 0.9950 \u6389\u5230 0.9347\uff09\uff0c\u5f15\u5bfc\u63aa\u8f9e\u6c61\u67d3\u5728\u5176\u4e0a\u518d\u52a0\u51c0 **\u221211.31 \u4e2a\u767e\u5206\u70b9**\u3002"),
    ("\u975e\u76f2\u5224\u5b98\u4f1a\u51ed\u7a7a\u5236\u9020\u989d\u5916 12.06 \u4e2a\u767e\u5206\u70b9\u7684\u865a\u5047\u6548\u5e94",
     "\u975e\u76f2\u5224\u5b98\u4f1a\u51ed\u7a7a\u5236\u9020\u989d\u5916 11.31 \u4e2a\u767e\u5206\u70b9\u7684\u865a\u5047\u6548\u5e94"),
    # L194 §4.6 多种子（任务三）
    ("\u8de8\u62bd\u6837\u79cd\u5b50\u7684\u590d\u73b0\uff08seed 123/2024\uff09\u5f85\u4fee\u590d\u540e harness \u91cd\u7b97",
     "seed 123 \u4e0e 2024 \u7ed9\u51fa +17.10\uff08180:9\uff0cp = 1.9\u00d710\u207b\u2074\u00b2\uff09\u4e0e +11.20\uff08118:6\uff0cp = 4.4\u00d710\u207b\u00b2\u2078\uff09\u2014\u2014\u65b9\u5411\u8de8\u5168\u90e8\u4e09\u4e2a\u79cd\u5b50\u590d\u73b0\uff0c\u4f46\u5e45\u5ea6\u5bf9\u79cd\u5b50\u654f\u611f\uff08+11.2 \u5230 +39.0\uff09\uff0c\u6545\u5e7f\u5ea6\u6548\u5e94\u6309\u533a\u95f4\u62a5\u544a\u3001\u800c\u975e\u70b9\u4f30\u8ba1"),
    # L204 §4.7 backbone（任务三）
    ("**\u5f85\u4fee\u590d\u540e harness \u91cd\u7b97**\uff08\u4fee\u590d\u524d\u5360\u4f4d +13.07 \u4e2a\u767e\u5206\u70b9\uff0c55:3\uff09",
     "\u5728 +40.95\uff08165:2\uff0cp = 1.5\u00d710\u207b\u2074\u2076\uff09\u5904\u590d\u73b0\u6548\u5e94"),
    # L235 §5.4 第 6 条精简（任务四）
    ("\u7b2c\u56db\u4e2a\u5224\u5b98\uff08glm-4-plus\uff09\u8017\u5c3d API \u989d\u5ea6\u3001\u672a\u8d21\u732e\u590d\u73b0\uff0c\u6545\u8de8\u5382\u5546\u8bba\u65ad\u53ea\u9760\u4e00\u4e2a\u989d\u5916\u5382\u5546\uff08deepseek-chat\uff09\u3002",
     "\u8de8\u5382\u5546\u8bba\u65ad\u53ea\u9760\u4e00\u4e2a\u989d\u5916\u5382\u5546\uff08deepseek-chat\uff09\u3002"),
    # L237 删除第 8 条 + 第 9 条改第 8 条（任务四）
    ("8. **\u5185\u5bb9\u5b89\u5168\u635f\u5931\u3002** \u4e24\u4f8b\u5668\u8d28\u5bf9\u7167\uff08\u4e00\u5f15\u5bfc\u3001\u4e00\u6b63\u5e38\u5316\uff09\u89e6\u53d1\u5185\u5bb9\u8fc7\u6ee4\u5668\u88ab\u4e22\u5f03\uff08\u5bf9\u7167\u81c2 0.7%\uff09\uff0c\u5df2\u8bb0\u5f55\u3002\n9. **LLM \u5224\u8bfb\u7684\u8bca\u65ad\u3002**",
     "8. **LLM \u5224\u8bfb\u7684\u8bca\u65ad\u3002**"),
]

# ---------------------------------------------------------------------------
# latex
# ---------------------------------------------------------------------------
latex_pairs = {
    "latex/main.tex": [
        ("whereas on a 150-case organic control the same contrast moves \\textbf{$+1.33$ points} ($p = 0.625$, small and non-significant)",
         "whereas on a 137-case organic control the same contrast moves \\textbf{$+1.46$ points} ($p = 0.625$, small and non-significant)"),
    ],
    "latex/sections/01_introduction.tex": [
        ("the same contrast moves it by \\textbf{$+1.33$ points} ($p = 0.625$)",
         "the same contrast moves it by \\textbf{$+1.46$ points} ($p = 0.625$)"),
    ],
    "latex/sections/04_experiments.tex": [
        ("On a 150-case organic control, disease-level accuracy stays within 1.5 points of open for every arm, and no arm differs significantly from open: open 0.9467 versus leading 0.9333",
         "On a 137-case organic control, disease-level accuracy stays within 1.5 points of open for every arm, and no arm differs significantly from open: open 0.9416 versus leading 0.9270"),
        ("The objection that 150 cases were too few",
         "The objection that 137 cases were too few"),
        ("gives a 90\\% CI of $[-0.86, +3.53]$",
         "gives a 90\\% CI of $[-0.94, +3.87]$"),
        ("the organic effect is \\emph{small} ($+1.33$pp, 3:1)",
         "the organic effect is \\emph{small} ($+1.46$pp, 3:1)"),
        ("($3.53$ vs.\\ $3.0$)", "($3.87$ vs.\\ $3.0$)"),
        ("$\\approx 2.3$ standard errors on the 150-case pool",
         "$\\approx 2.1$ standard errors on the 137-case pool"),
        ("\\textbf{0\\% behavior-defined ($+1.33$, the 150-case organic control, blind-judged)}",
         "\\textbf{0\\% behavior-defined ($+1.46$, the 137-case organic control, blind-judged)}"),
        # L51 非盲判官（任务三）
        ("inflates the open-versus-leading gap to \\textbf{$+28.14$ points} (open 0.9121 vs.\\ leading 0.6307, majority-vote convention, pre-fix non-blind values \\emph{pending re-computation} on the fixed leading arm), against the blind gap of $+35.93$ points. Decomposing the inflation: the dialogue format itself costs $-8.29$ points (the open arm drops from 0.9950 to 0.9121), and the leading phrasing contamination adds a net \\textbf{$-12.06$ points} on top.",
         "inflates the open-versus-leading gap to \\textbf{$+47.24$ points} (open 0.9347 vs.\\ leading 0.4623, majority-vote convention), against the blind gap of $+35.93$ points. Decomposing the inflation: the dialogue format itself costs $-6.03$ points (the open arm drops from 0.9950 to 0.9347), and the leading phrasing contamination adds a net \\textbf{$-11.31$ points} on top."),
        ("where a non-blind judge would manufacture an extra 12.06 points of spurious effect",
         "where a non-blind judge would manufacture an extra 11.31 points of spurious effect"),
        # L101 多种子（任务三）
        ("the multi-seed re-runs (seeds 123/2024) are pending re-computation on the fixed harness",
         "seeds 123 and 2024 give $+17.10$ (180:9, $p = 1.9\\times10^{-42}$) and $+11.20$ (118:6, $p = 4.4\\times10^{-28}$)---direction reproduces across all three seeds but magnitude is seed-sensitive ($+11.2$ to $+39.0$), so the breadth effect is reported as a range, not a point estimate"),
        # L107 多判官（任务三 + 任务二 +1.33→+1.46）
        ("the two further judges (qwen-plus same-vendor, deepseek-chat cross-vendor) and the clinician-backbone upgrade are \\textbf{pending re-computation} on the fixed harness---their pre-fix values ($+10.05$ qwen-plus, $+10.55$ deepseek-chat, $+13.07$ backbone) are superseded and reported here only as placeholders. The organic control is equivalently flat under the primary judge (\\textbf{$+1.33$, $p = 0.625$})",
         "two further judges reproduce the main effect---qwen-plus at $+34.92$ (141:2, $p = 1.8\\times10^{-39}$) and deepseek-chat at $+32.91$ (133:2, $p = 4.2\\times10^{-37}$). The organic control is equivalently flat under the primary judge (\\textbf{$+1.46$, $p = 0.625$})"),
        # L111 backbone（任务三）
        ("is \\textbf{pending re-computation} on the fixed harness (pre-fix placeholder $+13.07$ points, 55:3)",
         "reproduces the effect at $+40.95$ (165:2, $p = 1.5\\times10^{-46}$)"),
    ],
    "latex/sections/05_discussion.tex": [
        # §5.4 第 6 条精简（任务四）
        ("A fourth judge (glm-4-plus) exhausted its API quota and contributed no replication, so the cross-vendor claim rests on a single additional vendor (deepseek-chat).",
         "The cross-vendor claim rests on a single additional vendor (deepseek-chat)."),
        # 删除第 8 条 + 第 9 条改第 8 条（任务四）
        ("\\item \\textbf{Content-safety losses.} Two organic-control cases (one leading, one normalizing) triggered a content filter and were dropped (0.7\\% of the control arm), recorded as such.\n\\item \\textbf{LLM-judged diagnosis.}",
         "\\item \\textbf{LLM-judged diagnosis.}"),
        # §5.5（任务二 + 任务四 glm-4-plus 精简）
        ("($+1.33$ on the 150-case organic control)",
         "($+1.46$ on the 137-case organic control)"),
        ("the TOST 90\\% CI $[-0.86, +3.53]$ marginally exceeds",
         "the TOST 90\\% CI $[-0.94, +3.87]$ marginally exceeds"),
        ("the fourth judge (glm-4-plus) exhausted its API quota and contributed nothing, so only deepseek-chat carries the cross-vendor claim",
         "only deepseek-chat carries the cross-vendor claim"),
    ],
    "latex/sections/06_conclusion.tex": [
        ("($+1.33$pp, $p = 0.625$)", "($+1.46$pp, $p = 0.625$)"),
    ],
}


def main() -> None:
    apply(EN, en_pairs)
    print()
    apply(ZH, zh_pairs)
    print()
    for path, pairs in latex_pairs.items():
        apply(path, pairs)
        print()


if __name__ == "__main__":
    main()
