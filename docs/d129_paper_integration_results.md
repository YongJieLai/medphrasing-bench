# D-129 —— D-127/D-128 论文整合与离线重算

> 主控整合结果。零模型调用，直接读取 D-127/D-128 执行归档逐例重算。
> 统一准确率口径：每例三次诊断文本的 majority，再由 qwen-plus 判等形成唯一二值 `majority_correct`。
> 本单修正 D-128 结果文档中“图 4c 为 substance-use 专属”的错误：图 4c 实为 398 例全 G1，必须随规则修正重算。

## 一、主结果与统计推断

| 指标 | 修正后 |
|---|---:|
| G1 open accuracy | 397/398 = 0.9975 |
| G1 leading accuracy | 266/398 = 0.6683 |
| G1 open−leading | **+32.91pp** |
| McNemar | 132:1，p=2.46×10⁻³⁸ |
| 诊断模板 cluster bootstrap 95% CI | **[+26.2,+40.0]pp** |
| G1−G2 效应差 | +31.45pp，SE=0.0279，z=11.27，p=9.23×10⁻³⁰ |

分家族：substance +30.98pp（93:1），behavioral addiction +42.65pp（29:0），bulimia +30.30pp（10:0）。
附录 A 合计 open=397、leading=266、loss=132、net loss=131，均与主表闭合。

## 二、D-127 指标统一

- 50% 混合池：open 0.9650、leading 0.7500，**Δ=+21.50pp（44:1）**，替代旧 +6.17pp。
- CoBench 删除关键口述事实：B 类 **−17.0pp**，A 类 **0.0pp**。
- CoBench 删除等量 filler：B 类 +2.0pp，A 类 −5.7pp。
- 图 4b 与删除顺序表均改用逐例 majority；k=4/5 为 available-case mean（123/33 例）。

## 三、图 4a：观察侧披露分解

修正后敏感事实池共 1,591 条：open 披露 1,591，leading 披露 707，pooled leading rate=0.4444，隐瞒 884 条。

| 隐瞒事实数 k | 0 | 1 | 2 | 3 | 4 | 5 |
|---|---:|---:|---:|---:|---:|---:|
| 病例数 | 57 | 59 | 81 | 142 | 58 | 1 |
| open−leading drop | 0.000 | 0.034 | 0.160 | 0.423 | 0.948 | 1.000 |

## 四、图 4b：150 例直接删除合并重算

合并未修正的 87 例（D-127）与修正后的 63 例 gambling/bulimia（D-128），每个判官×删除顺序均为 150 个唯一病例。

| 判官（most-first） | k=0 | k=1 | k=2 | k=3 | k=4 | k=5 |
|---|---:|---:|---:|---:|---:|---:|
| qwen-max | 0.000 | 0.340 | 0.760 | 0.893 | 1.000 | 1.000 |
| qwen-plus | 0.000 | 0.367 | 0.780 | 0.973 | 1.000 | 1.000 |
| deepseek-chat | 0.040 | 0.607 | 0.880 | 0.940 | 0.976 | 1.000 |

qwen-max least-first：0.000 → 0.567 → 0.960 → 1.000 → 1.000 → 1.000。

分病种 criterion gap：

- substance-use：三个判官×两种顺序均为正，范围 **+0.20～+0.38**。
- gambling（DSM-5 ≥4/9）：三个判官×两种顺序均为 **0**。
- gaming（ICD-11 3/3）：随判官和删除顺序变化。
- bulimia（DSM-5 A–D）：most-first 为正、least-first 为 0，顺序敏感。

因此阈值机制继续保持探索性，不升级为一般性结论。

## 五、图 4c：398 例规则曲线修正

使用 D-73 相同的 core_rank 删除规则和 D-128 修正后的诊断规则，零模型重算：

| k | 0 | 1 | 2 | 3 | 4 | 5 |
|---|---:|---:|---:|---:|---:|---:|
| rule accuracy | 0.000 | 0.000 | **0.746** | **0.915** | 1.000 | 1.000 |

k=1→2 的 +0.746 跳变来自 substance-use proxy；k=3 不再为 1，反映 gambling ≥4/9 与 bulimia A–D 的修正。k=5 仅覆盖 33 例 bulimia。

确定性规则计数器：open 1.0000、leading 0.4296、**Δ=+57.04pp（227:0）**；与 LLM judge 一致率 open 397/398、leading 285/398。

## 六、保留的实验边界

D-128 只重跑修正病例的 open/leading，未重跑 closed、跨角色/跨模型、非盲表示、G3 breadth 及 M4/T3。
论文中这些旧结果均明确标为 **pre-correction sensitivity analysis**，不与修正后的 +32.91 主估计混作同一批实验。
图 3a 删除 closed 柱；主表受 D-128 影响行的 closed 置为 n/a。若投稿前要求所有次要实验也使用修正映射，需另行重跑，不能用本离线单冒充。

## 七、交付物

- `scripts/d129_paper_integration.py`：可复现离线整合脚本。
- `outputs/d129_paper_integration/integration_summary.json`：全部重算结果。
- `data/d129_paper_integration.tar.gz`：本单脚本、汇总与本文档归档。
- `latex_acl_v2/`：主文、附录 A–O 写回。
- `figs/fig_boundary.pdf`、`figs/fig_threshold.pdf`：重画后的论文图件。
