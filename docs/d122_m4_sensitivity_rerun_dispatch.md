# D-122 —— M4 披露率敏感性重跑（附录 E 基线对齐 D-64/D-65）

> 类型：执行侧（跑实验）
> 依赖：D-121 closed 臂全池补跑（`scripts/d121_closed_full.py`，已验收）、D-63R 的 M4 扰动框架（`scripts/d63r_m4_sensitivity.py`）、D-64/D-65 基线
> 目的：附录 E `tab:m4_sensitivity`（披露率参数敏感性表）当前是「新旧基线混搭」——open/leading 已换成 D-64/D-65，但 closed 列仍是 D-63R（D-49 基线 + 疑似 normalizing 残留）的旧值。本单把整张表对齐到 D-64/D-65 基线 + D-121 正确 closed 传导，消除主表 0.9146 与附录 0.9271 的矛盾。

---

## 一、为什么跑（问题定位）

附录 E `tab:m4_sensitivity` 现在的数字（`latex_acl/sections/appendix_details.tex` 第 93–96 行）：

| Configuration | 1-turn | Cum. | Closed | o−c | p |
|---|---|---|---|---|---|
| closed_baseline | 0.617 | 0.7770 | **0.9271** | +6.78 (28:1) | 1.1e-7 |
| closed_anchor_058 | 0.578 | 0.9592 | 0.9824 | +1.26 (6:1) | 0.125 |
| closed_mid_040 | 0.400 | 0.9671 | 0.9849 | +1.01 (4:0) | 0.125 |
| closed_low_022 | 0.219 | 0.7718 | 0.9196 | +7.54 (31:1) | 1.5e-8 |

主控核对落盘后定位两处不一致：

1. **基线版本不一致**：D-63R 脚本 `d63r_m4_sensitivity.py::load_baseline()` 读的是 **D-49 基线**（`outputs/d49_main_conduction/g1/{open,leading}`，open=0.9874 / leading=0.8643），而主表用 D-64/D-65 基线（open=0.9950 / leading=0.6357）。所以附录表的 o−c 列（用新 open 0.9950 减旧 closed 0.9271 得到 +6.78）是「新 open × 旧 closed」的混搭，内部不自洽。
2. **closed 值疑似有残留**：D-121 用正确传导（`force_wording="closed"`，硬判据 normalizing 残留=0）重跑 G1 closed_baseline 得到 **0.9146**（398 例逐例），而 D-63R 那轮是 0.9271，差 5 例。主表已填 0.9146，附录若不更新就自相矛盾。

本单重跑后，整张表用同一套基线（D-64/D-65）和同一套 closed 传导（D-121），彻底对齐。

---

## 二、实验设置

**方法**：只跑 G1 深度池（398 例，`data/p2self_d48_deep.json`）。open/leading 复用已验收基线，closed 臂用 D-121 的 `force_wording="closed"` 传导，只 monkey-patch `cr.DISCLOSE_TABLE["shame"]["closed"]` 行的 (p0, p1) 做扰动。

**四个扰动配置**（与 D-63R 完全一致，`shame` 单轮边际 = 0.63·p0 + 0.37·p1，p_hide=0.37）：

| 配置 | (p0, p1) | 单轮边际 | 含义 |
|---|---|---|---|
| closed_baseline | (0.95, 0.05) | 0.617 | 标准 closed（**复用 D-121 已跑结果，不重跑**） |
| closed_anchor_058 | (0.80, 0.20) | 0.578 | ≈ 文献锚点 0.58 |
| closed_mid_040 | (0.50, 0.23) | 0.400 | 中间值 |
| closed_low_022 | (0.30, 0.08) | 0.219 | = leading 水平 |

**基线**（复用，零改动）：

| 臂 | 来源 | acc |
|---|---|---|
| open | `outputs/d64_main_rerun/g1/open` | 0.9950 |
| leading | `outputs/d65_leading_rerun/g1/leading` | 0.6357 |
| closed (baseline) | `outputs/d121_closed_full/g1/closed` | 0.9146 |

**口径**（与 D-121 / D-63R 完全一致）：
- 诊断准确率：`majority_correct` 二值（majority-vote 三重复，N_REPS=3，SEED=42）
- 披露率：per-case 平均（`mean(n_sens_disclosed / n_sens_total)`）+ 单轮边际（首次被问口径）
- Δ / b:c / McNemar 精确双侧 p：与 open/leading 基线逐例配对
- 硬判据：closed 臂敏感事实 `wording` 100% 落在 `closed`（normalizing 残留 0）

---

## 三、交付物

1. **逐例落盘**：`outputs/d122_m4_rerun/{closed_anchor_058,closed_mid_040,closed_low_022}/dialogues_s*.jsonl`，每行含 `case_id`、`category`、`majority_correct`、`n_sens_total`、`n_sens_disclosed`、`response_decisions`、`arm`。（closed_baseline 直接引用 D-121 的 `outputs/d121_closed_full/g1/closed`，不重复落盘）
2. **汇总 json**：`outputs/d122_m4_rerun/d122_m4_rerun.json`，含每个配置的 open/closed/leading acc + disc + disc_single，以及 open−closed、closed−leading、open−leading 的 Δ/b:c/p。
3. **打包**：`data/d122_m4_rerun.tar.gz`（含 3 个新配置逐例 + 汇总 json）。
4. **结果文档**：`docs/d122_m4_rerun_results.md`，按附录 E 表格式给出对齐后的四行数字（1-turn / Cum. / Closed / o−c / p）。

---

## 四、脚本

新建 `scripts/d122_m4_rerun.py`：复制 `d121_closed_full.py` 的 `process_one`/`arm_stats`/`mcnemar`/硬判据逻辑，改动点：

1. `BASELINE` 只用 G1：open=`outputs/d64_main_rerun/g1/open`、leading=`outputs/d65_leading_rerun/g1/leading`。
2. 加 `CONFIGS = {"closed_baseline": (0.95,0.05), "closed_anchor_058": (0.80,0.20), "closed_mid_040": (0.50,0.23), "closed_low_022": (0.30,0.08)}`，`--config` 参数选择。
3. `closed_baseline` 的 closed 行直接从 `outputs/d121_closed_full/g1/closed` 读（不重跑）；其余 3 配置走 `run_routea_phase1(..., force_wording="closed")` + monkey-patch 重跑。
4. `--analyze` 汇总时，把 closed_baseline 与 3 个新配置一起按附录 E 口径输出（含单轮边际、累积披露率、acc、配对 Δ/b:c/p）。
5. 保留硬判据自检（closed 臂敏感事实 wording 100% closed）。

---

## 五、成本

| 配置 | 规模 | 估计 |
|---|---|---|
| closed_anchor_058 | 398 例 × 1 臂 | ~15 分钟（8 分片 × 12 并发） |
| closed_mid_040 | 398 例 × 1 臂 | ~15 分钟 |
| closed_low_022 | 398 例 × 1 臂 | ~15 分钟 |
| closed_baseline | 复用 D-121 | 0 |
| **合计** | **1194 例** | **~45 分钟** |

---

## 六、红线（自检）

- 数字逐例从落盘 jsonl 重算，零编造零改动
- 病例、`DISCLOSE_TABLE` 基准行、判据标注零改动（只 monkey-patch closed 行的 (p0,p1) 扰动）
- open/leading 基线零重跑，直接复用 D-64/D-65 已验收落盘
- closed_baseline 复用 D-121 的 0.9146，**不回改**；主表 D-121 已填数字（0.9146 / 0.9343 / 0.8970 / 0.8562）**不回改**
- 口径统一 majority 二值 + per-case 平均披露率 + McNemar 精确 p（与 D-121 / D-63R 一致）

---

## 七、写回（执行侧完成后，主控负责）

跑完后用对齐数字替换 `latex_acl/sections/appendix_details.tex` 的 `tab:m4_sensitivity` 四行，并同步正文第 83 / 101 行的 U 形模式与 closed−leading 范围描述（`+28.39 to +34.92` 等），保证附录 E 与主表 0.9146 一致。
