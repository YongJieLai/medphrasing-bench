# D-122 —— M4 披露率敏感性重跑结果（附录 E 基线对齐 D-64/D-65 + D-121 closed）

> 执行侧交付。所有数字逐例从落盘 jsonl 重算，零编造零手填。
> 派单：`docs/d122_m4_sensitivity_rerun_dispatch.md`
> 状态：3 个扰动配置全量跑完（398×3=1194 例），closed_baseline 复用 D-121 零重跑，open/leading 复用 D-64/D-65 零重跑。

## 一、对齐后附录 E 四行（`tab:m4_sensitivity`）

口径：majority 二值（3 重复 majority-vote，SEED=42）、per-case 累积披露率、单轮边际披露率、McNemar 精确双侧 p。

| Configuration | 1-turn | Cum. | Closed | o−c (b:c) | p | closed−leading (b:c) |
|---|---|---|---|---|---|---|
| closed\_baseline | 0.6302 | 0.7747 | **0.9146** | +8.04 (32:0) | 4.66×10⁻¹⁰ | +27.89 (118:7) |
| closed\_anchor\_058 | 0.5845 | 0.9606 | 0.9824 | +1.26 (6:1) | 0.125 | +34.67 (140:2) |
| closed\_mid\_040 | 0.4066 | 0.9625 | 0.9749 | +2.01 (9:1) | 0.0215 | +33.92 (141:6) |
| closed\_low\_022 | 0.2157 | 0.7781 | 0.9196 | +7.54 (31:1) | 1.54×10⁻⁸ | +28.39 (126:13) |

**基线（复用，零重跑）**：open acc=0.9950（`outputs/d64_main_rerun/g1/open`）、leading acc=0.6357（`outputs/d65_leading_rerun/g1/leading`），Δ open−leading=+35.93（144:1，p=6.55×10⁻⁴²）。

## 二、核心结论

1. **closed_baseline 对齐到 0.9146**：与主表 D-121（`outputs/d121_closed_full/g1/closed`）完全一致，彻底消除「主表 0.9146 vs 附录 0.9271」的矛盾。这是本单的主要目的。
2. **U 形模式保持**：o−c 两端显著（baseline +8.04 p=4.7e-10；low_022 +7.54 p=1.5e-8），中间 anchor_058 不显著（+1.26 p=0.125）。
   - ⚠️ **变化点**：`closed_mid_040` 从旧表 +1.01 (4:0) p=0.125（不显著）变为 **+2.01 (9:1) p=0.0215（显著）**。这是基线对齐（D-49→D-64）与 D-121 传导修复（normalizing 残留消除）后的真实结果，主控写回正文第 83 行「U 形」描述时需据此微调（原句「non-significant at the 0.578 anchor but significant at both extremes」需改为「non-significant at the 0.578 anchor, significant at both extremes and the 0.400 mid-point」）。
3. **三臂梯度 open > closed > leading 全保持**：closed−leading 四档全部极显著（p < 1×10⁻²³），范围 **+27.89 到 +34.67** 点（旧文 +28.39 到 +34.92）。三臂顺序稳定。
4. **硬判据全通过**：四档 closed 臂敏感事实 `wording` 100% 落在 `closed`，normalizing 残留 = 0（各 5220 / 3669 / 4294 / 6485 条）。

## 三、披露率自检（单轮边际 vs 理论值）

| 配置 | 理论单轮边际 (0.63·p0+0.37·p1) | 实测 1-turn | 偏差 |
|---|---|---|---|
| closed_baseline | 0.617 | 0.6302 | +0.013 |
| closed_anchor_058 | 0.578 | 0.5845 | +0.007 |
| closed_mid_040 | 0.400 | 0.4066 | +0.007 |
| closed_low_022 | 0.219 | 0.2157 | −0.003 |

实测单轮边际与理论值高度一致（偏差 < 0.013），确认 monkey-patch 扰动按预期生效；累积披露率（Cum.）随多轮询问显著高于单轮，且中间两档（anchor/mid）累积披露率最高（0.96）驱动 closed 准确率最高（0.98），两端累积披露率低（0.77）对应准确率低（0.91），形成 U 形。

## 四、实现与交付物

- 脚本 `scripts/d122_m4_rerun.py`：复制 D-63R/D-121 传导，`BASELINE` 只用 G1（D-64/D-65），`CONFIGS` 四档，closed_baseline 复用 D-121、其余三档 monkey-patch `cr.DISCLOSE_TABLE["shame"]["closed"]` 后 `force_wording="closed"` 重跑；含 `--analyze` 附录 E 口径汇总 + 硬判据自检。
- 分片 `scripts/run_d122_m4_rerun.sh`：3 配置 × 8 分片 = 24 任务，并发 8。
- 逐例落盘 `outputs/d122_m4_rerun/{closed_anchor_058,closed_mid_040,closed_low_022}/dialogues_s*.jsonl`（每档 398 例，0 fatal_error）。
- 汇总 `outputs/d122_m4_rerun/d122_m4_rerun.json`。
- 打包 `data/d122_m4_rerun.tar.gz`（3 档逐例 + 汇总 json，1194 例）。

## 五、红线自检

- ✅ 数字逐例从落盘 jsonl 重算，零编造零改动
- ✅ 病例、`DISCLOSE_TABLE` 基准行、判据标注零改动（只 monkey-patch closed 行的 (p0,p1)）
- ✅ open/leading 基线零重跑，直接复用 D-64/D-65 已验收落盘
- ✅ closed_baseline 复用 D-121 的 0.9146，未回改；主表 D-121 已填数字未回改
- ✅ 口径统一 majority 二值 + per-case 平均披露率 + McNemar 精确 p（与 D-121 / D-63R 一致）

## 六、待主控写回（执行侧不碰 latex）

1. `latex_acl/sections/appendix_details.tex` `tab:m4_sensitivity` 四行替换为上表对齐数字。
2. 正文第 83 行 U 形描述微调（mid_040 现显著，见上文变化点）。
3. 正文第 101 行 closed−leading 范围由 `+28.39 to +34.92` 更新为 `+27.89 to +34.67`。
