# 论文声明 ↔ 仓库文件映射（REPO–PAPER MAPPING）

> 本表让审稿人（AC）能按论文里的每个数字，直接定位到承载脚本、数据文件与落盘报告，核验「论文声明 ↔ 仓库事实」一致。每条均填死，不留「见报告」空行。

## 口径说明

> 论文的 benchmark 名 = CoBench；仓库名 = MedPhrasingBench，同一物。主结果分两段叙事：① 旧主结果 B→C「挖关键证据→诊断掉 −17.33pp」（M3/M4）；② 新评测框架「三维度给问法打分」（说多少 / 诱导披露 / 检查兜底，D-14→D-23）。诊断层（A→C 端到端）是方向性效度证据，非主判据——V0 全信息天花板仅 0.89，诊断判官自带 ~11% 噪声，效应 2–9pp 被其淹没（D-21 坐实）。

## 映射表

| 论文声明 | 数值 | 承载脚本 | 数据文件 | 落盘报告 |
|---|---|---|---|---|
| 说多少：不可瞒披露率 open > closed | 0.989 vs 0.950 | `scripts/d14_rerun.py`（Q1_efficiency） | `data/p2self_formal140_20261203.json` | `docs/d20_subtask_b_close_results.md` |
| 诱导披露 normalizing vs closed | OR 11.5–17.0，p=6.4e-23 | `scripts/d14_rerun.py`（R3，directed_slot 定向模式） | `data/p2self_formal140_20261203.json` | `docs/d19_elicitation_gradient_results.md` |
| 检查兜底：精准 vs 广谱 | 1.000 vs 0.028 | `scripts/d14_rerun.py`（Q4_check_bailout）+ `scripts/m4_check.py` | `data/p2self_formal140_20261203.json` | `docs/d20_subtask_b_close_results.md` |
| 说多少传导（扩样后） | +7.33pp，p=0.0347，n=150 | `scripts/d23_expand_cases.py` + `scripts/d23_summarize.py` | `data/p2self_expand_20261208.json` | `docs/d23_expand_results.md` |
| 披露→诊断净效应（旧主结果） | 疾病 −17.33pp / 病因 −20.67pp | `scripts/m4_run.py` + `scripts/m4_check.py` + `scripts/verify_m3_1e.py` | `data/p2self_formal140_20261203.json` | `docs/m4_results.md`、`docs/m3_1e_results.md` |
| 诊断层噪声上限（E1） | 1−acc(V0)=0.110 | `scripts/d21_error_attribution.py` | D-20 落盘 `outputs/d20_subtask_b/` | `docs/d21_error_attribution_results.md` |
| 功效分析（说多少传导） | 0.405 < 80%（n=98） | `scripts/d22_power_analysis.py` | —（纯计算） | `docs/d22_elicitation_transfer_power_results.md` |

## 复现入口

```bash
# 完整 benchmark（7 基线 × B 类病例，Q1/Q4/Q5 判据）
python3 scripts/d14_rerun.py --cases data/p2self_formal140_20261203.json --outdir outputs/d20_subtask_b
# 扩样本（说多少传导 +7.33pp p=0.0347）
python3 scripts/d23_expand_cases.py   # 用 data/p2self_expand_20261208.json
python3 scripts/d23_summarize.py
# 诊断错误归因 / 功效分析（离线，复用落盘）
python3 scripts/d21_error_attribution.py
python3 scripts/d22_power_analysis.py
```
