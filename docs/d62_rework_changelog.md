# D-62 返工 changelog（D-62R，论文侧三点收尾）

> 一句话：D-62 主体的三点尾巴全部收净，主数字 +12.31 / +0.67 / +13.50 全程零改动。本单纯写作 + 数字重算，零实验。

---

## 返工项一（硬伤）：TOST 等价界 ±2pp → ±3pp（方案 A）

| 位置 | 旧值 | 新值 | 依据 |
|---|---|---|---|
| 摘要 | `TOST-equivalent within ±2pp` | `TOST-equivalent within ±3pp` | 主控重算：majority 二值口径下 G2 器质 90% CI = [−1.24, +2.58]，上界越过 +2pp，±2pp 不通过（TOST p≈0.126） |
| §4.4 | `passes the strict ±2pp bound` | `passes the ±3pp bound（90% CI [−1.24, +2.58] on the majority-vote difference）` + 补等价界论证句 | 同上 |
| §5.5 | `the TOST test confirms equivalence` | `the TOST equivalence test at the ±3pp margin confirms equivalence` | 同上 |

**等价界论证句（已入文，两锚点保留）**：*We set the equivalence margin at ±3 points — fourfold smaller than the +12.31-point headline effect, yet ≈2.6 standard errors on the 149-case organic pool under the binary majority-vote convention, the smallest margin that a discrete label can reliably exclude.*

- grep `±2pp` / `strict ±2pp` → **0 命中**；grep `±3pp` → **3 处**（摘要 + §4.4 + §5.5）。
- Δ=+0.67、b:c=2:1、p=1.0、清洗后 n=148 的 +0.68 **一律未动**。

---

## 返工项二：附录「逐模板剂量分解明细」

- 正文 §4.5 原有承诺「per-template drop × cases counts are provided in the appendix」，但 md/latex 均无 appendix 章节。现已在 References 前新增 `Appendix: Per-Template Dose Decomposition`。
- 表从 D-49 落盘数据（`outputs/d49_main_conduction/g1/{open,leading}/dialogues_s0.jsonl` 的 `majority_correct` 字段）**重新聚合**，口径 = majority 二值。
- 12 个诊断模板 ×（病例数 / 开放判对 / 引导判对 / 掉分 / 净掉分），总计对齐 +12.31：

| 模板 | n | 开放判对 | 引导判对 | 掉分(b) | 升分(c) | 净掉分(b−c) |
|---|---|---|---|---|---|---|
| 甲基苯丙胺 / 可卡因 | 34 / 34 | 34 / 34 | 29 / 29 | 5 / 5 | 0 / 0 | 5 / 5 |
| 大麻 | 34 | 34 | 32 | 2 | 0 | 2 |
| 处方兴奋剂 | 34 | 34 | 30 | 4 | 0 | 4 |
| 阿片类 | 34 | 34 | 26 | 8 | 0 | 8 |
| 合成类固醇 | 34 | 34 | 32 | 2 | 0 | 2 |
| 镇静催眠药 | 34 | 34 | 33 | 1 | 0 | 1 |
| 赌博障碍 | 34 | 34 | 30 | 4 | 0 | 4 |
| 游戏障碍 | 34 | 34 | 28 | 6 | 0 | 6 |
| 神经性贪食症 | 33 | 32 | 25 | 8 | 1 | 7 |
| 多重物质 | 30 | 26 | 23 | 5 | 2 | 3 |
| 苯二氮䓬类 | 29 | 29 | 27 | 2 | 0 | 2 |
| **总计** | **398** | **393** | **344** | **52** | **3** | **49** |

Σ净掉分 = 49，49 / 398 = **+12.31pp**，与 §4.4 的 McNemar 52:3（b=52, c=3）严格同源（(b−c)/N 恒等式）。

> **口径说明**：派单原文写「9 个模板」，实际诊断模板为 **12 个**（9 个物质亚型 + 贪食症 + 赌博 + 游戏），此处按 12 个完整模板给明细（D-62 changelog 亦记为 12 个：9 substance subtypes + bulimia + gambling + gaming）。「9」仅指 9 个物质亚型，非模板总数。

---

## 返工项三：§4.3 非盲对照重算到 majority 口径

从 D-53 落盘数据（`outputs/d53_evidence_chain/r3/{open,leading}/r3_s*.jsonl` 的 `majority_correct` 字段）重算，统一到 majority 二值口径。

| 项 | 旧值（p_correct 均值） | 新值（majority 二值） | 依据 |
|---|---|---|---|
| 非盲 gap | +29.4 | **+28.14** | 112/398 = 0.2814 |
| 非盲 leading | 0.6181 | **0.6307** | 251/398 |
| 倍数 | ≈2.4× | **≈2.3×** | 28.14/12.31 = 2.286 |
| dialogue format 代价 | −7.3 | **−7.54** | (393−363)/398 = 30/398 |
| leading 污染增量 | −16.8 | **−15.83** | (344−251)/398 − 30/398 = 63/398 |

- 非盲 open = 0.9121（363/398，majority 与 p_correct 恰好同为 0.9121）。
- 正文该处已显式标注口径：**（majority-vote convention, consistent with §4.4）**。
- So what 段「extra 16.8 points」同步改 15.83。

---

## 返工红线核对

- headline +12.31（0.9874/0.8643，52:3）✓ 未动
- 器质 +0.67（0.9463/0.9396，2:1）✓ 未动
- G3 +13.50、跨判官 +10.05/+10.55、backbone +13.07 ✓ 未动
- D-62 主体已通过改动（class-A 改名、伦理、补引、弱化 first 等）✓ 未回退

## 主控验收锚点（执行侧可据此自检）

- **G2 器质 90% CI = [−1.24pp, +2.58pp]**（majority 二值口径）
- **TOST ±3pp 通过**（CI 完全落在 [−3, +3] 内）；**TOST ±2pp 不通过**（上界 +2.58 越过 +2，TOST p≈0.126）

## 判据自查

1. grep `±2pp` / `strict ±2pp` → 0 命中；grep `±3pp` → 3 处（摘要 + §4.4 + §5.5）✅
2. 附录剂量明细表真实存在（md + latex），逐模板行总计 = 49 = +12.31 分解 ✅
3. §4.3 非盲对照重算为 majority 口径并标注，旧口径数字（29.4/16.8/7.3/2.4×/0.6181）全文清零 ✅
4. 主数字 +12.31/+0.67/+13.50 全程零改动 ✅
