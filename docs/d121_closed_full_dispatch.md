# D-121 —— closed 臂全池补跑（主表三臂梯度补齐）

> 类型：执行侧（跑实验）
> 依赖：D-63R 的 force_wording=closed 实现（`scripts/d63r_m4_sensitivity.py`）、D-69 G2 清洗（137 例）、D-73 M1 重跑
> 目的：主表 Table 3 Panel (a) 想呈现「open > closed > leading」三臂梯度，但当前 closed 臂只有 G1 总量一个值（0.9271）。本单补跑 closed 臂全池，让 closed 列的三家族分解、G2、G3、M1 全部有数。

---

## 一、为什么跑

主表 Panel (a) 的 Closed 列目前只有 G1 Total 一行有值（`0.9271`，来自 D-63R force_wording=closed 的汇总 json），其余格子是红色问号占位符：

| 缺口 | 现状 |
|---|---|
| G1 三家族（substance/behavioral/eating）的 closed acc | D-63R closed 只落盘汇总 json、无逐例，无法按 family 分解 |
| G2（137 例器质）的 closed acc | closed 臂从未跑过 G2 |
| G3（1000 例广度）的 closed acc | closed 臂从未跑过 G3 |
| M1（160 例病史依赖）的 closed acc | closed 臂从未跑过 M1 |

本单跑完，Closed 列全部有数，主表三臂梯度完整。

## 二、实验设置

**方法**：复用 D-63R 的 `force_wording="closed"` 正确实现（`run_routea_phase1(..., force_wording="closed")`），绕过判别器 wording 映射，让 `sample_disclose` 真正吃到 `DISCLOSE_TABLE["shame"]["closed"]` 行（消除 normalizing 污染）。**不改** `concealment_response.py` 的 `DISCLOSE_TABLE`、不改任何已落盘基线、不改论文已写结论。

**四个池**（病例定义零改动）：

| 池 | 病例文件/加载 | N | 分组标签 |
|---|---|---|---|
| G1 | `data/p2self_d48_deep.json`（`load_g1`） | 398 | `category`：substance_use_disorder(297) / behavioral_addiction(68) / eating_disorder(33) |
| G2 | `scripts/d49_main_conduction.py::load_g2()`（含 13 例 behavior-defined 黑名单，137 例） | 137 | 无 family 分解（单池） |
| G3 | `data/p2self_d48_broad.json` 抽样 1000（`load_g3`，seed 固定） | 1000 | 无 family 分解（单池） |
| M1 | `data/p2self_d63_m1.json` | 160 | `category`：atypical_acs / thyrotoxicosis / sle / ms（各 40） |

**臂**：每个池只跑 `closed` 一臂（`force_wording="closed"`）。open/leading 复用已验收基线（open 用 D-64、leading 用 D-65、M1 用 D-73），无需重跑。

**口径**（与 D-63R/D-73 一致）：
- 诊断准确率：`majority_correct` 二值（majority-vote 三重复）
- 披露率：**per-case 平均**（`mean(n_sens_disclosed / n_sens_total)`），不是汇总口径（`sum/sum`）
- Δ / b:c / McNemar 精确 p：与 open/leading 基线逐例配对
- 硬判据：closed 臂敏感事实 `sens_wording` 100% 落在 `closed`（normalizing 残留 0）

## 三、交付物

1. **逐例落盘**：`outputs/d121_closed_full/{g1,g2,g3,m1}/closed/dialogues_s*.jsonl`，每行含 `case_id`、`category`、`majority_correct`、`n_sens_total`、`n_sens_disclosed`、`arm`。
2. **汇总 json**：`outputs/d121_closed_full/d121_closed_full.json`，含：
   - 每池的 closed acc + closed disc（per-case 平均）+ n
   - G1 三家族、M1 四类的 closed acc 分组
   - open-vs-closed、closed-vs-leading 的 Δ/b:c/p（open/leading 用已验收基线）
3. **打包**：`data/d121_closed_full.tar.gz`。

## 四、脚本

建议新建 `scripts/d121_closed_full.py`：复制 `d63r_m4_sensitivity.py` 的 `force_wording="closed"` 传导逻辑，加 `--pool {g1,g2,g3,m1}` 参数（G2 走 `load_g2()`，G3 走 `load_g3()`，M1 走 `d73_m1_rerun.py` 的 `CASE_PATH`），`--config closed_baseline`（p0=0.95, p1=0.05，边际 0.617）。落盘逐例 + 汇总。

## 五、成本

| 池 | 规模 | 估计 |
|---|---|---|
| G1 | 398 例 × 1 臂 | ~15 分钟（8 分片 × 12 并发） |
| G2 | 137 例 × 1 臂 | ~5 分钟 |
| G3 | 1000 例 × 1 臂 | ~40 分钟 |
| M1 | 160 例 × 1 臂 | ~6 分钟 |
| **合计** | **1695 例** | **~1 小时** |

## 六、红线（自检）

- 数字逐例从落盘 jsonl 重算，零编造零改动
- 病例、`DISCLOSE_TABLE`、判据标注零改动（仅新增 closed 臂传导）
- 口径统一 majority 二值 + per-case 平均披露率（与 D-63R/D-65/D-73 一致）
- 主表现有 open/leading 数字（+35.93/+1.46/+39.00/+28.75 等）**不回改**，closed 只做补充
