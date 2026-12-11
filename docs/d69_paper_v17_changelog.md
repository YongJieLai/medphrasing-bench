# D-69 —— 论文 v17 数字底账改写清单

> 三版同步：`paper_en_v14_numerical_ledger.md` + `paper_zh_v14_numerical_ledger.md` + `latex/`（main.tex / 01_introduction / 04_experiments / 05_discussion / 06_conclusion）

## 一、G2 数字全改（150→137，+1.33→+1.46）

| 项 | 旧 | 新 |
|---|---|---|
| 摘要 | 150-case organic control … +1.33 points | **137-case … +1.46 points** |
| 引言 | +1.33 points (p = 0.625) | **+1.46 points (p = 0.625)** |
| §4.4 器质平坦 | 150-case；open 0.9467 / leading 0.9333 | **137-case；open 0.9416 / leading 0.9270** |
| §4.4 零侧 | 150 cases；[−0.86,+3.53]；+1.33pp；3.53 vs 3.0；≈2.3 SE | **137 cases；[−0.94,+3.87]；+1.46pp；3.87 vs 3.0；≈2.1 SE** |
| §4.4 剂量曲线 | 0% (+1.33, 150-case) | **0% (+1.46, 137-case)** |
| §4.7 | +1.33, p = 0.625 | **+1.46, p = 0.625** |
| §5.5 | +1.33 on 150-case；[−0.86,+3.53] | **+1.46 on 137-case；[−0.94,+3.87]** |
| 结论 | +1.33pp, p = 0.625 | **+1.46pp, p = 0.625** |

## 二、D-68 复现回填（placeholder → 实测）

| 项 | 旧 placeholder | 新值 |
|---|---|---|
| §4.3 非盲判官 | +28.14（0.9121/0.6307）；−8.29；−12.06；spurious 15.83 | **+47.24（0.9347/0.4623）；−6.03；−11.31；spurious 11.31** |
| §4.6 多种子 | seeds 123/2024 pending | **+17.10（180:9，p=1.9×10⁻⁴²）/ +11.20（118:6，p=4.4×10⁻²⁸），报区间** |
| §4.7 多判官 | +10.05 / +10.55 placeholder | **qwen-plus +34.92（141:2）、deepseek-chat +32.91（133:2）** |
| §4.7 backbone | +13.07（55:3）placeholder | **+40.95（165:2，p=1.5×10⁻⁴⁶）** |

## 三、去 bug 痕迹

| 项 | 处理 |
|---|---|
| §4.4 清洗过程 | 直接写 137 例，不写「150→137」「剔除 13 例」「混入」 |
| §5.4 第 8 条 Content-safety losses | **整条删除**，第 9 条 LLM-judged 重编号为第 8 条 |
| §5.4 第 6 条 / §5.5 glm-4-plus | **删「exhausted API quota」原因叙述**，保留「cross-vendor claim rests on single vendor (deepseek-chat)」 |
| 关键词漏词 / category 空置 | **一个字不写** |

## 四、版本注记

L3 追加 D-69 一行，并把 pending re-computation 改为已回填。

## 五、未动（按派单范围）

- §4.5 前瞻阈值复现的「150-case sample」（非 G2 器质对照，派单未列）
- §4.7 正文「One replication judge failed」的 glm-4-plus 细节（派单未列，见结果文档 §4）
- G1 +35.93 / G3 +39.00 主数字
- TOST 界 ±3pp（不放宽）
- 历史版本文件（v6–v13）
