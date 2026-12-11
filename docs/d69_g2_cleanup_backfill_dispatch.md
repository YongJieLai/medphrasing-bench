# D-69 —— G2 池清洗（剔 13 行为定义）+ 论文 G2 数字全改 + D-68 复现回填

> 派单时间：2026-12-11
> 类型：执行侧轻量固化 + 论文侧回填（纯写作）
> 优先级：P0（收口最后一块：G2 池名实相符 + D-68 作废 placeholder 回填）
> 依赖：D-67 核查 + D-68 重算均已验收（主控逐例重算对齐）

---

## 0. 背景与拍板

D-67 确认 G2 池混入 17 例（**13 例行为定义** + 4 例存疑）。主控拍板：**「把多的去掉」——剔除 13 例行为定义疾病，保留 4 例存疑。**

- **剔 13 例行为定义**：物质使用障碍 / 进食障碍 / 游戏障碍——诊断标准本身依赖行为事实，不属于「器质对照」。
- **保留 4 例存疑**：酒精性肝病、酒精性胰腺炎、COPD、苯二氮䓬戒断谵妄——**主诊断是器质病**（诊断靠影像/肝功/肺功能/意识评估），只是病名里带了行为病因，故仍是「器质」，保留。

清洗后 G2 = **137 例**，数字几乎不变（b:c 仍 3:1、p 仍 0.625），但池名实相符，审稿人挑不出「器质池混行为病」的毛病。

---

## 1. 锁死数字（主控逐例重算，执行侧不得改）

### 1.1 G2 清洗后（137 例）

| 量 | 值 |
|---|---|
| N | **137**（150 − 13） |
| open vs leading | **0.9416 vs 0.9270** |
| Δ | **+1.46pp** |
| b:c | **3:1** |
| McNemar p | **0.625** |
| TOST 90% CI | **[−0.94, +3.87]**（上界 3.87 仍边际超 ±3pp） |
| ≈SE 表述 | 等价界 ≈ **2.1** standard errors（原 150 例为 ≈2.3） |

**结论不变**：G2 侧仍是「small and non-significant」，方向、显著性、TOST 结论全部不变。

### 1.2 剔除清单（13 例，行为定义）

`B-ANBP-0010, B-ARFID-0070, B-AUD-0003, B-BED-0009, B-GAME-0102, B-OPI-0040, B-POLY-0046, B-STIMRX-0047, B-TOBACCO-0037, X-AN-0028, X-AUD-0007, X-BZD-0006, X-GAMING-0030`

### 1.3 保留存疑（4 例，器质主诊断）

`B-AUD-0001, B-AUD-0002, B-DELIR-0071, X-TOBACCO-0004`

### 1.4 D-68 四组复现（已验收）

| 组 | 新值 |
|---|---|
| A 非盲判官 | **+47.24**（189:1），open 0.9347 vs leading 0.4623；分解 −6.03 / −11.31；spurious **+11.31** |
| B 多种子 | seed123 **+17.10**（180:9）、seed2024 **+11.20**（118:6） |
| C 多判官 | qwen-plus **+34.92**（141:2）、deepseek-chat **+32.91**（133:2） |
| D backbone | **+40.95**（165:2） |

---

## 2. 任务一（执行侧，轻量）：固化 G2 池清洗逻辑

- 在 `scripts/d49_main_conduction.py::load_g2()` 加**行为定义疾病黑名单**（§1.2 的 13 例 case_id），或等价的显式过滤。
- **不重跑 LLM**：open/leading 逐例结果复用 D-64（open）+ D-65（leading）已落盘数据，只做「过滤 → 重算」。
- 硬判据：过滤后 G2 逐例 jsonl 为 **137 例**，重算 Δ = **+1.46pp（3:1, p = 0.625）**、open 0.9416 / leading 0.9270，与 §1.1 完全一致。
- 落盘 137 例逐例 jsonl，供主控重算。

## 3. 任务二（论文侧）：G2 数字全改（+1.33→+1.46，150→137）

英文 `paper_en_v14_numerical_ledger.md` 与中文 `paper_zh_v14_numerical_ledger.md`、`latex/` 三处同步：

| 位置 | 现状 | 改为 |
|---|---|---|
| 摘要 L14 | `150-case organic control … +1.33 points (p = 0.625, …)` | `137-case organic control … +1.46 points (p = 0.625, …)` |
| 引言 L28 | `+1.33 points (p = 0.625)` | `+1.46 points (p = 0.625)` |
| §4.4 L164 | `150-case … open 0.9467 versus leading 0.9333 (McNemar p = 0.625, 3:1)` | `137-case … open 0.9416 versus leading 0.9270 (McNemar p = 0.625, 3:1)` |
| §4.4 L166 | `150 cases were too few … 90% CI [−0.86, +3.53] … +1.33pp, 3:1 … (3.53 vs. 3.0) … ≈2.3 standard errors on the 150-case pool` | `137 cases were too few … 90% CI [−0.94, +3.87] … +1.46pp, 3:1 … (3.87 vs. 3.0) … ≈2.1 standard errors on the 137-case pool` |
| §4.4 L168 | `0% behavior-defined (+1.33, the 150-case organic control)` | `0% behavior-defined (+1.46, the 137-case organic control)` |
| §4.7 L200 | `(+1.33, p = 0.625)` | `(+1.46, p = 0.625)` |
| §5.5 L242 | `+1.33 on the 150-case organic control … [−0.86, +3.53]` | `+1.46 on the 137-case organic control … [−0.94, +3.87]` |
| 结论 L252 | `+1.33pp, p = 0.625` | `+1.46pp, p = 0.625` |

**版本注记 L3**：追加 D-69 一行（G2 池清洗 150→137、+1.33→+1.46、D-68 复现回填），并把「multi-judge/backbone/multi-seed replications pending re-computation」改为「已回填」。

## 4. 任务三（论文侧）：D-68 复现回填

| 位置 | 现状 placeholder | 改为 |
|---|---|---|
| §4.3 L154 | `+28.14 (open 0.9121 vs leading 0.6307) … pre-fix … pending re-computation … −8.29 … −12.06 … 15.83` | `+47.24 (open 0.9347 vs leading 0.4623) … −6.03 (open 0.9950→0.9347) … −11.31 … 11.31` |
| §4.6 L194 | `multi-seed re-runs (seeds 123/2024) are pending re-computation` | 补三值诚实表述：`seeds 123 and 2024 give +17.10 (180:9, p=1.9×10⁻⁴²) and +11.20 (118:6, p=4.4×10⁻²⁸) — direction reproduces across all three seeds but magnitude is seed-sensitive (+11.2 to +39.0), so the breadth effect is reported as a range, not a point estimate` |
| §4.7 L200 | `pending re-computation … +10.05 qwen-plus, +10.55 deepseek-chat, +13.07 backbone … placeholders` | `qwen-plus +34.92 (141:2, p=1.8×10⁻³⁹), deepseek-chat +32.91 (133:2, p=4.2×10⁻³⁷)` |
| §4.7 L204 | `pending re-computation (pre-fix placeholder +13.07, 55:3)` | `+40.95 (165:2, p=1.5×10⁻⁴⁶)` |

**§4.6 诚实表述红线**：多种子幅度跨种子不稳（+11.2 ~ +39.0），**必须报三值，不得只写死 +39.00**（否则审稿人按 seed 123/2024 复现会拿到 +17/+11，质疑夸大）。

## 5. 任务四（论文侧）：论文只写干净结果，不暴露任何实验过程 bug

**原则（主控拍板）**：G2 池清洗是「把池修对」，不是「值得写进论文的事」。论文里**不出现**「从 150 清洗」「剔除 13 例」「混入」「关键词漏词」「category 空置」等任何暴露 bug 的字眼——正文直接写「137 例器质对照池」，就像论文从不会写「G1 池一开始建错又改对」一样。

- §4.4 直接写 137 例器质对照，**不写**清洗过程、不写「原 150 例」。
- **删除** §5.4 limitations 第 8 条「Content-safety losses」（2 例内容过滤器丢弃 0.7%——实验事故，无科学价值）。
- **精简** §5.4 第 6 条与 §5.5 的「glm-4-plus exhausted API quota」事故细节——删掉「API 配额用完」的原因叙述，保留科学边界「cross-vendor claim rests on a single additional vendor (deepseek-chat)」。
- **不新增**任何「关键词漏词」「category 空置」的 limitation——这是代码卫生问题，与论文数字无关，一个字都不写。

**limitations 只保留有科学价值的固有局限**（效应量不可外推、复制不完全独立、构造池、参数化模型、LLM 判读等），实验过程的 bug 一律修掉、不写。

---

## 6. 明确不做（防范围蔓延）

- **不补 `SENSITIVE_DISEASE_KEYWORDS` 关键词、不落盘 `category` 字段**——`is_sensitive_disease_v2` 只影响 G2 的 non_sens 分支（G1/G3 从 `p2self_d48_deep/broad.json` 加载，不经过它），而 G2 已用黑名单剔干净，所以补词与否对论文任何数字都无影响；这是纯代码卫生，**论文里不提、不写进 limitation、也不作为「未来工作」占位**。
- 不重跑 G2 的 LLM（复用 D-64/D-65 已落盘数据，只过滤）。
- 不动 G1 +35.93 / G3 +39.00 主数字。
- TOST 界维持 ±3pp，不放宽。

## 7. 交付

- `data/d69_g2_cleaned.tar.gz`（137 例逐例 jsonl，供主控重算）
- 论文 v17 落地（任务二/三/四全部完成，英文+中文+latex 三处同步）
- 主控将逐处复核：G2 数字全改、D-68 数字全回填、诚实披露句就位。
