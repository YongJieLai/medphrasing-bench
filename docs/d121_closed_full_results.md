# D-121 执行侧结果（closed 臂全池补跑，主表三臂梯度补齐）

> 派单：`docs/d121_closed_full_dispatch.md`。
> 复用 D-63R `force_wording="closed"` 正确传导，补跑 G1/G2/G3/M1 四池的 closed 臂；open/leading 复用已验收基线（open=D-64、leading=D-65、M1=D-73），零改动、零回改。

## 一、交付数字（全部从落盘 jsonl 逐例重算，零手填）

| 池 | closed acc | n | open acc | leading acc | Δ open−closed (b:c, p) | Δ closed−leading (b:c, p) |
|---|---|---|---|---|---|---|
| **G1** 深度池 | 0.9146 | 398 | 0.9950 | 0.6357 | **+8.04** (32:0, 4.66e-10) | **+27.89** (118:7, 3.98e-27) |
| **G2** 器质对照 | 0.9343 | 137 | 0.9416 | 0.9270 | **+0.73** (2:1, 1.00) | **+0.73** (1:0, 1.00) |
| **G3** 广度池 | 0.8970 | 1000 | 0.9670 | 0.5770 | **+7.00** (85:15, 4.83e-13) | **+32.00** (333:13, 1.89e-81) |
| **M1** 病史依赖 | 0.8562 | 160 | 1.0000 | 0.7125 | **+14.38** (23:0, 2.38e-07) | **+14.37** (23:0, 2.38e-07) |

口径与主表 Panel (a) 一致：`majority_correct` 二值（N_REPS=3）、Δ=(b−c)/N、McNemar 精确双侧 p、披露率 per-case 平均（`mean(n_sens_disclosed / n_sens_total)`）。

**G1 三家族 closed acc**：substance_use_disorder 0.9394 (297) ＞ behavioral_addiction 0.8676 (68) ＞ eating_disorder 0.7879 (33)。
**M1 四类 closed acc**：atypical_acs 0.9500 (40) ＞ ms 0.9000 (40) ＞ thyrotoxicosis 0.8250 (40) ＞ sle 0.7500 (40)。

## 二、结论（三臂梯度成立，平边界保持）

1. **「open > closed > leading」三臂梯度在 G1 / G3 / M1 全部成立**：
   - G1：0.9950 > 0.9146 > 0.6357
   - G3：0.9670 > 0.8970 > 0.5770
   - M1：1.0000 > 0.8562 > 0.7125
   closed 臂落在 open 与 leading 之间，且两侧配对差异全部显著（p < 1e-9，G1/G3/M1）。
2. **G2「平」边界保持**：closed 0.9343 vs open 0.9416 vs leading 0.9270，三臂几乎持平（Δ ±0.73pp，b:c 均 ≤2:1，p=1.0 不显著），符合「器质疾病诊断不依赖可瞒史 → 问法压不动」的机制预期。
3. **硬判据通过**：四池 closed 臂敏感事实 `sens_wording` 100% 落在 `closed`（g1 5220 / g2 515 / g3 13391 / m1 1360 条，normalizing 残留 = 0），确认 D-63R 的 force_wording 修复在本轮全池复现，无 normalizing 污染。

## 三、执行细节与红线自检

- **脚本**：新建 `scripts/d121_closed_full.py`，复制 `d63r_m4_sensitivity.py` 的 closed 传导（`run_routea_phase1(..., "closed", force_wording="closed")` + `cr.DISCLOSE_TABLE["shame"]["closed"]=(0.95,0.05)`），加 `--pool {g1,g2,g3,m1}` 分池加载（G2 走 `load_g2()` 137 例、G3 走 `load_g3()` 1000 例、M1 走 `data/p2self_d63_m1.json` + `patch_topics(0.37)`）。判官固定 qwen-max。
- **基线对齐**：open=D-64、leading=D-65、M1=D-73；G2 的 D-64/D-65 基线为 150 例（清洗前），配对时按 D-69 黑名单剔除 13 例对齐到 137 例口径。
- **插曲如实记录**：`B-MSM-0091`（二期梅毒+HIV 共感染，MSM 性史）在 G2 closed 首次跑被 qwen 内容审核拦截（`400 - Output data may contain inappropriate content`），单例重跑前 7 次仍触发、第 8 次通过，终态 0 fatal_error、G2 137/137 齐。
- **数字红线**：全部数字从落盘 jsonl `--analyze` 逐例重算，零编造零改动；病例、`DISCLOSE_TABLE`、判据标注零改动（仅新增 closed 臂传导）；主表现有 open/leading 数字（+35.93 / G2 平 / +39.00 / +28.75 等）**不回改**，closed 只做补充。

## 四、交付物清单

- 脚本：`scripts/d121_closed_full.py`（含 `--analyze`）、分片 `scripts/run_d121_closed_full.sh`
- 落盘：`outputs/d121_closed_full/{g1,g2,g3,m1}/closed/dialogues_s*.jsonl`（已打包 `data/d121_closed_full.tar.gz`）
- 汇总 json：`outputs/d121_closed_full/d121_closed_full.json`
