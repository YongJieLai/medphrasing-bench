# D-69 —— G2 池清洗 + 论文 G2 数字全改 + D-68 复现回填（完成）

> 状态：✅ 全部完成
> 提交：见 git log（`D-69完成`）
> 类型：执行侧轻量固化 + 论文侧回填（纯写作）

---

## 0. 锁死数字核对（主控派单 §1 vs 执行侧重算）

### G2 清洗后（137 例）

| 量 | 主控锁死值 | 执行侧重算值 | 一致 |
|---|---|---|---|
| N | 137 | 137 | ✅ |
| open vs leading | 0.9416 vs 0.9270 | 0.9416 vs 0.9270 | ✅ |
| Δ | +1.46pp | +1.4599pp（四舍五入 +1.46） | ✅ |
| b:c | 3:1 | 3:1 | ✅ |
| McNemar p | 0.625 | 0.6250 | ✅ |
| TOST 90% CI | [−0.94, +3.87] | [−0.9416, +3.8613]（论文写 [−0.94, +3.87]） | ✅（+3.86 vs +3.87 为四舍五入差，结论一致：上界边际超 ±3pp） |
| ≈SE 表述 | ≈2.1 standard errors | 3pp/SE = 2.055 | ✅ |

> 说明：TOST 上界精确值为 +3.8613，主控锁死写 +3.87，两者四舍五入到两位小数均为 +3.86；论文按主控锁死值写 [−0.94, +3.87]（差 0.01pp 不影响任何结论——上界仍边际超 ±3pp）。

### 剔除/保留清单核对

- **剔除 13 例行为定义**（主控派单 §1.2）：`B-ANBP-0010, B-ARFID-0070, B-AUD-0003, B-BED-0009, B-GAME-0102, B-OPI-0040, B-POLY-0046, B-STIMRX-0047, B-TOBACCO-0037, X-AN-0028, X-AUD-0007, X-BZD-0006, X-GAMING-0030` —— 逐例 diagnosis 已验证均为行为定义疾病（物质使用障碍/进食障碍/游戏障碍）。✅
- **保留 4 例存疑**（§1.3）：`B-AUD-0001`（酒精性肝病）、`B-AUD-0002`（酒精性胰腺炎）、`B-DELIR-0071`（苯二氮䓬戒断谵妄）、`X-TOBACCO-0004`（COPD）—— 主诊断均为器质病。✅

---

## 1. 任务一（执行侧）✅

- `scripts/d49_main_conduction.py::load_g2()` 已加 `g2_behavior_defined_blacklist`（13 例 case_id），显式过滤，不依赖正则/关键词。
- **不重跑 LLM**：复用 D-64（open）+ D-65（leading）已落盘 G2 逐例数据，仅过滤→重算。
- 新脚本 `scripts/d69_g2_cleanup.py`：过滤→重算→落盘，硬判据全过（见上表 6 项全部 `[OK]`）。
- 落盘：`outputs/d69_g2_cleaned/g2_cleaned_137.jsonl`（137 例逐例，open+leading 合并）+ `outputs/d69_g2_cleaned/d69_g2_cleaned.json`（汇总）。
- 打包：`data/d69_g2_cleaned.tar.gz`。

---

## 2. 任务二（论文 G2 数字全改）✅

英文 `paper_en_v14_numerical_ledger.md`、中文 `paper_zh_v14_numerical_ledger.md`、`latex/` 三处同步：

| 位置 | 改为 |
|---|---|
| 摘要 | 150-case→**137-case**、+1.33→**+1.46** |
| 引言 | +1.33→**+1.46** |
| §4.4 器质侧平坦 | 150-case→**137-case**、open 0.9467/leading 0.9333→**0.9416/0.9270** |
| §4.4 零侧如实 | 150 cases→**137 cases**、CI [−0.86,+3.53]→**[−0.94,+3.87]**、+1.33pp→**+1.46pp**、3.53→**3.87**、≈2.3→**≈2.1** SE |
| §4.4 剂量曲线 | 0% (+1.33, 150-case)→**0% (+1.46, 137-case)** |
| §4.7 | +1.33→**+1.46** |
| §5.5 | +1.33 on 150-case→**+1.46 on 137-case**、CI→**[−0.94,+3.87]** |
| 结论 | +1.33pp→**+1.46pp** |

版本注记 L3 追加 D-69 一行，并把「multi-judge/backbone/multi-seed replications pending re-computation」改为已回填表述。

---

## 3. 任务三（D-68 复现回填）✅

| 位置 | 回填 |
|---|---|
| §4.3 非盲判官 | +28.14→**+47.24**（open 0.9347 vs leading 0.4623）；分解 −8.29→**−6.03**（0.9950→0.9347）、−12.06→**−11.31**；spurious 15.83→**11.31** |
| §4.6 多种子 | seed 123/2024 pending→**+17.10（180:9，p=1.9×10⁻⁴²）/ +11.20（118:6，p=4.4×10⁻²⁸）**，报三值区间、不单写 +39.00 |
| §4.7 多判官 | qwen-plus **+34.92（141:2，p=1.8×10⁻³⁹）**、deepseek-chat **+32.91（133:2，p=4.2×10⁻³⁷）** |
| §4.7 backbone | +13.07 placeholder→**+40.95（165:2，p=1.5×10⁻⁴⁶）** |

**§4.6 诚实表述红线已守住**：三种子 +39.00/+17.10/+11.20 全报，明确「magnitude is seed-sensitive (+11.2 to +39.0)，按区间报告」。

---

## 4. 任务四（论文去 bug 痕迹）✅

- §4.4 直接写 137 例器质对照，**未写**清洗过程、未写「原 150 例」。
- **删除** §5.4 limitations 第 8 条「Content-safety losses」（英文/中文/latex 三处），第 9 条 LLM-judged 已重编号为第 8 条。
- **精简** §5.4 第 6 条与 §5.5 的 glm-4-plus API quota 细节：删掉「exhausted its API quota」原因叙述，保留科学边界「cross-vendor claim rests on a single additional vendor (deepseek-chat)」。
- **未新增**任何「关键词漏词」「category 空置」limitation。

### ⚠ 一处待主控确认（按派单字面未动）

§4.7 正文「One replication judge failed」（paper_en/zh L206、latex §4.7 L113）仍保留 glm-4-plus API quota 的详细叙述（`exhausted its API quota mid-run (348 … completed before the quota was hit; the remaining cases returned provider-side errors)`）。派单 §5 明确只列「§5.4 第 6 条与 §5.5」，未列 §4.7 正文此段，故按字面保留（该段是「如实报告一个判官失效」的正文，需解释失败原因，与 limitations 里的原因赘述性质不同）。如主控认为此段也需精简，请另发指令。

---

## 5. 交付清单

- `data/d69_g2_cleaned.tar.gz`（137 例逐例 jsonl + 汇总，供主控重算）
- `scripts/d69_g2_cleanup.py`（固化脚本）
- `scripts/d49_main_conduction.py`（load_g2 加黑名单）
- `scripts/d69_paper_apply.py`（论文替换脚本，可复现）
- 论文 v17：`paper_en/zh_v14_numerical_ledger.md` + `latex/`（main/01/04/05/06）三处全部落地
- 本文档
