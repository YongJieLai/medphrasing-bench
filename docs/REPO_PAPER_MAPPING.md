# 论文声明 ↔ 仓库文件映射（REPO–PAPER MAPPING）

> 本表让审稿人（AC）能按论文里的每个数字，直接定位到承载脚本、数据文件与落盘报告，核验「论文声明 ↔ 仓库事实」一致。每条均填死，不留「见报告」空行。

## 口径说明

> 论文的 benchmark 名 = CoBench；仓库名 = MedPhrasingBench，同一物。当前主结果 = **论文 v14 三池边界**（G1 深度池 +35.93 / G2 器质对照 +1.46 / G3 广度池 +39.00，majority 二值口径、盲判），由 D-64→D-69 主线实验与 D-68 四组复现承载。
>
> **背景（已降级，非当前主结果）**：早期阶段二前提 B→C「挖关键证据→诊断掉 −17.33pp」是 *counterfactual removal*（直接删关键证据），与主效应 +35.93pp（*between-arm difference*，open vs leading 问法差异）是**不同量纲、不可直接比**。此处仅作历史背景保留，不参与主结果对比。

## 映射表

| 论文声明 | 数值 | 承载脚本 | 数据文件 | 落盘报告 |
|---|---|---|---|---|
| G1 深度池主效应 | +35.93pp（144:1，p=6.5×10⁻⁴²） | `scripts/d64_main_rerun.py` + `scripts/d65_leading_rerun.py` | `data/p2self_d48_deep.json`（398 例） | `docs/d65_leading_rerun_results.md` |
| G2 器质对照 | +1.46pp（3:1，p=0.625，137 例） | `scripts/d67_g2_audit.py` + `scripts/d69_g2_cleanup.py`（黑名单过滤） | `data/d69_g2_cleaned.tar.gz`（137 例）+ `data/d67_g2_audit.tar.gz`（150 例标注版） | `docs/d69_g2_cleanup_backfill_results.md` |
| G3 广度池 | +39.00pp（398:8，p=2.1×10⁻¹⁰⁶） | `scripts/d64_main_rerun.py`（breadth 分支） | `data/p2self_d48_broad.json`（5049 池） | `docs/d64_main_rerun_results.md` |
| M1 病史依赖对照 | +22.50（36:0） | `scripts/d63_m1_history_dependent.py` | `data/d63_decisive_experiments.tar.gz` | `docs/d63_decisive_experiments_results.md` |
| M3 规则化 DSM 复现 | +19.35（77:0） | `scripts/d63_m3_rule_counter.py` | 同上 | 同上 |
| M4 披露率敏感性 | p1 0.05→0 单调降 | `scripts/d64_m4_sensitivity.py` | `data/d64_main_rerun.tar.gz` | `docs/d64_main_rerun_results.md` |
| D-68 复现四组 | 非盲 +47.24（189:1）/ 多种子 +17.10、+11.20 / 多判官 +34.92、+32.91 / backbone +40.95（165:2） | `scripts/d68_replication_rerun.py` | `data/d68_replication_rerun.tar.gz` | `docs/d68_replication_rerun_results.md` |

## 复现入口

```bash
# 主实验：398 例深度池，三臂 open/closed/leading（盲判，response_rng 已修复）
bash scripts/run_d64_main_rerun.sh
bash scripts/run_d65_leading_rerun.sh      # leading 臂 force_wording 重跑（修复 normalizing 污染）
# 复现四组：非盲判官 / 多种子 / 多判官 / backbone
bash scripts/run_d68_replication_rerun.sh
# G2 器质池清洗（150→137，剔 13 例行为定义）
# 见 docs/d69_g2_cleanup_backfill_dispatch.md
```
