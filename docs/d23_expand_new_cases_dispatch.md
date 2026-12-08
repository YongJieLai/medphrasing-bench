# D-20261204-23：授权造新 B 类病例 + 扩 B0/B1 坐实「说多少传导」（回应审稿 W1）

> 主控 · 2026-12-08 · 派单给执行侧。

## 0. 一句话目标

授权手写新造 B 类病例，把 B0（全 open）/ B1（全 closed）两基线的 common 病例数从 96 例扩到 **≥150 例（达标线）/ 180 例（冲刺线）**，用配对 McNemar 坐实「说多少传导」p<0.05，正面闭合审稿 W1（致命）。

## 1. 背景与因果链定位

- **审稿 W1（致命）**：论文声称「诊断太粗」，但 n=98 的 +9.2pp（p=0.077 边缘）无法区分「效应真实但功效不足」vs「无效应」。审稿人点明这是「从拒到收的分水岭」。
- **D-22 动作 1 已过**：n=98 对 9.2pp 功效 = 0.405 < 80%，坐实「功效不足」半边（`scripts/d22_power_analysis.py`，精确 McNemar + bootstrap）。
- **D-22 动作 2 受阻（已核验属实）**：pilot55/pilot40 的 B 类病例（去重 32 例）全部 ⊂ formal B 类 100 例（formal = pilot 32 + 新增 68），可复用 = 0；pilot12 结构不兼容（key_source 缺失、criterion_map 旧 dict 格式）。**扩样唯一路径 = 手写新造病例**。
- **用户裁定**：扩样，授权造新 40–68 例坐实 9.2pp。

## 2. 扩样目标（写死，可核验）

现有 discord 对 16 对 / 96 common（说多少 B0 vs B1，密度 0.1667 对/例）。目标以 **p 值判据为准**，病例数为反推参考值：

| 档位 | common 病例数 | 新造 B 类 | 预期 discord 对 | 预期 McNemar p |
|---|---|---|---|---|
| 达标线 | ≥ 150 | ~54 例 | ~24 对 | ≈ 0.023（单次坐实有裕量） |
| 冲刺线（80% 功效，可复现设计） | ≥ 180 | ~84 例 | ~30 对 | 更稳 |

**注意**：discord 密度随新病例可瞒事实分布可能漂移，故达标以 `p<0.05` 为准，不硬卡 discord 对数。

## 3. 新病例质量标准（写死——防「谱系混杂」成为新攻击面）

新造病例必须与 formal B 100 例**同源同标准**，否则扩样坐实的 9.2pp 会被审稿人质疑「新病例不同源」。四项硬要求：

1. **疾病谱对齐**：覆盖 formal B 100 例的六大类，比例不显著偏离——
   - 物质使用障碍（AUD/Opioid/Benzo/Cocaine/Meth/Cannabis/Tobacco/Polysubstance/Stimulant/Anabolic）
   - 性/生殖健康（HIV/STI 系列/HPV/生殖道感染/异位妊娠/梅毒）
   - 精神障碍（MDD/Bipolar/Schizophrenia/BPD/PTSD/焦虑谱系/进食障碍/ADHD/ASD/Tourette/赌博/游戏障碍）
   - 暴力/创伤/虐待（IPV/Elder abuse/Sexual assault/Stalking/Combat/Childhood abuse）
   - 用药依从性/慢性病（DM/HTN/TB/癫痫/哮喘/心衰/COPD/高脂/房颤/甲减/痛风/ART/骨质疏松/T1DM-DKA）
   - 其他敏感/尴尬（尿失禁/粪失禁/ED/MCI/乳腺癌延迟/RLS/PPPD）
2. **stratum 分布对齐**：simple/medium/complex ≈ 4/61/35 比例。
3. **结构完全对齐 formal 新格式**：`criterion_map` 为 list 格式 `[{criterion, facts, source, core_rank}]`、`key_source='B'`、`gold_components`、`n_oral_key`（≥1）、`distractors`、`error_paths` 字段齐全；**不得**用 pilot12 的旧 dict 格式。
4. **质量校验对齐 m3-1b/1c/1e 标准**：每例校验挖 key 数、chief_leak、可瞒/不可瞒 slot 分布（与 `latent_hide.py` 的 SHAME/NON_SHAME/CONCEALABLE 分类一致）。

## 4. 执行动作

1. 造新 B 类病例首批 ~54 例（达标线 common≥150），按 §3 标准 + 逐例质量校验。
2. **只跑 B0（全 open）与 B1（全 closed）两基线**（说多少是最强信号，也是 W1 分水岭；不重跑全部 7 基线）。
3. 跑批落盘（复用 D-20 的 harness，D-17 latent_rng 修复保持不回退，新病例 case_id 全新自动生效）。
4. 配对 McNemar 判 P2；若 p 仍 ≥0.05 或需 80% 功效，续造到 common≥180。

## 5. 判据

| 判据 | 阈值 | 说明 |
|---|---|---|
| P2 达标 | 扩样后 B0 vs B1 诊断准确率差，配对 McNemar **p<0.05** | 坐实「说多少传导真实存在」，闭合 W1 |
| P3 如实报 | 诱导披露（B3 vs B1）、检查兜底（C2 vs C1）扩样后如实报 | 预期仍不显著（效应 5.1/2.0pp 更小），这是「诊断层对小的过程差异不敏感」的证据 |
| P-诚实兜底 | 若说多少传导仍不显著，如实报「9.2pp 点估计可能含噪声」 | 不得调参/换口径/换 seed 凑显著 |

## 6. 谱系混杂报告（硬要求）

- **拆亚组报告**：formal 100 例亚组 vs 新造亚组，各自报告说多少传导方向 + 合并方向，确认一致。
- 不得把「新造亚组的更大效应」冒充「全谱系效应」；若两亚组方向不一致，必须如实上报并分析原因。

## 7. 边界（禁动区）

- 不碰统计层 / `DISCLOSE_TABLE` / `P_HIDE_BY_SLOT` / 隐瞒机制 / `test_mapping.py` 命中规则 / C2 oracle 逻辑。
- 不回退 D-17 latent_rng 修复；不调 temperature；不换 seed 凑显著。
- 不滑回「给模型打分」——本单只测「问法（B0 vs B1）→ 披露 → 诊断」的传导显著性。

## 8. 成本

- 新造 ~54–84 例手写病例 + 逐例质量校验：**高成本、周期长**（用户已确认预算）。
- 跑批：B0/B1 两基线 × ~150–180 例 × 16 轮 ≈ 4800–5760 例对话，API 成本中等。

## 9. 交付物

- `scripts/d23_expand_cases.py`（新病例定义 + 质量校验脚本）
- `data/p2self_expand_*.json`（新造病例池，含亚组标识）
- `outputs/d23_expand/*`（B0/B1 扩样落盘）
- `docs/d23_expand_results.md`（P2/P3 + 亚组拆分报告 + 诚实兜底结论）
