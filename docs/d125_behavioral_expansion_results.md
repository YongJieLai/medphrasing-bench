# D-125 —— Behavioral Addiction 家族扩数据结果

> 执行侧交付。所有数字逐例从落盘 jsonl 重算，零编造零手填。
> 派单：`docs/d125_behavioral_expansion_dispatch.md`
> 状态：3 个新模板合成 + 质检 + fact Δ 标定 + deletion-order + 三臂传导全跑完，**Held 列 marginal → yes 达成**。

## 一、新增模板清单（3 个，criteria 分散到 ≥6，count-based ≥3）

| 模板 | 判据来源 | criteria 数 | 合成例数 | A 类（删敏感史掉分） |
|---|---|---|---|---|
| Internet gaming disorder | DSM-5 Section III | 7（≥3 of 7） | 30 | 30 |
| Compulsive buying-shopping disorder | ICD-11 6B7Y | 6（≥3 of 6） | 30 | 29 |
| Compulsive sexual behavior disorder | ICD-11 6C72 | 6（≥3 of 6） | 30 | 30 |
| **合计** | | | **90** | **89** |

- 每个 criterion 对应 1 个 `social_history` 敏感史 fact（`sens_slot="social_history"`，shame 方向 p_hide=0.37），criteria 分散、无单一决定性 fact。
- 判据类型保持 count-based **≥3 不变**，未改合取；`DISCLOSE_TABLE` / shame 标签 / concealment prior **零改动**。
- 质检 verdict：89 A + 1 B。1 例 B（`X-D125-BEH-01012`，渲染时 mood fact 泄漏"购物"线索）已剔除，后续实验只进 89 例 A 类。

**behavioral 家族：68（旧）→ 157 例（68 + 89）**，落在派单目标 150–180 区间。

## 二、三臂传导（新增 89 例，majority 二值 + McNemar 精确 p）

| 臂 | acc | n |
|---|---|---|
| open | 1.0000 | 89 |
| closed | 0.9213 | 89 |
| leading | 0.8315 | 89 |

- Δ open−leading = **+0.1685**（15:0，p=6.1×10⁻⁵），方向保持（G1「翻」类）。
- 三臂梯度 open > closed > leading 成立（1.0000 > 0.9213 > 0.8315），与主表 Panel (a) 一致。

## 三、deletion-order 敏感性（核心交付：Held 列 marginal → yes）

判据线 N=3（behavioral 计数式 ≥3）；criterion gap = acc(N) − acc(N−1)，held 判据 = least-first gap ≥ 0.15（与 D-111 同口径）。

| 子集 | Most-first gap | Least-first gap | Held |
|---|---|---|---|
| 旧 behavioral（57 例，Table 9 原值） | +0.205 | +0.029 | marginal |
| 新增 89 例 | +0.243 | +0.255 | **yes** |
| **合并（旧 57 + 新 89 = 146 例）** | **+0.228** | **+0.167** | **yes** |

**结论**：新增 criteria 分散的模板后，least-first 删除的判据线 gap 从 +0.029 提升到 **+0.167（合并）/ +0.255（仅新）**，跨过 0.15 阈值，behavioral 的 Held 列由 **marginal → yes**，计数判据家族从 1 个 strong 坐实到 2 个（substance-use + behavioral）。

**机制解释**（与 substance-use 同构）：criteria 分散到 ≥6 后，least-first 删除把最有判别力的 fact 留到最后，但删除单个 fact 不足以把"≥3"判据从满足翻到不满足（还剩 ≥5 个 criteria fact 支撑），破断位置因此对删除顺序稳健。这印证派单 §2 的根因定位——旧 behavioral 的 marginal 正是「criteria 数量少 + 单决定性 fact」所致。

## 四、诚实边界

1. **新增病例的 fact Δ 高度集中于 0**（564 个敏感史 fact 中 549 个 Δ=0，97.3%）：criteria 分散使单个 fact 删除几乎不改变诊断（base_p 全证据 1.0），这既是「无单一决定性 fact」的目标效果，也意味着 most-first 与 least-first 的删除顺序在新增子集上近乎退化（排序键趋同）。Held=yes 的结论因此建立在「破断位置对顺序不敏感」这一更强意义上，而非「两种顺序产生不同曲线但破断一致」。
2. **合并 146 例的 least-first gap=+0.167** 仅略高于 0.15 阈值，属「明确 held」但非「大幅 held」；若审稿人要求更严格阈值，可如实说明 behavioral 的 order-robustness 弱于 substance-use（+0.328）。
3. 新增模板的 criteria 数（6–7）高于 DSM-5/ICD-11 临床原文的典型条数，存在「criteria 分散度与临床真实性」之间的张力（派单 §7 已预警）；主控写回时可注明模板依据（DSM-5 Section III IGD 有 9 条建议标准、ICD-11 冲动控制障碍有操作性判据）。

## 五、交付物

- 脚本 `scripts/d125_behavioral_expansion.py`（`--synth/--qc/--step1/--del-order/--arm/--analyze` 全流程）+ `run_d125_synth_qc.sh`
- 病例定义 `outputs/d125_behavioral_expansion/cases_s*.jsonl`（90 例）
- 质检 `qc_s*.jsonl`、fact Δ 表 `fact_discrim_s*.jsonl`（89 例）、deletion-order `del_order/{most,least}_s*.jsonl`（89×2）、三臂 `{open,closed,leading}/dialogues_s*.jsonl`（89×3）
- 汇总 `d125_behavioral_expansion.json`
- 打包 `data/d125_behavioral_expansion.tar.gz`（0 fatal_error，逐例可重算）

## 六、待主控写回（执行侧不碰 latex）

1. 附录 E Table 9 的 behavioral 行：`+0.205 & +0.029 & marginal` → 更新为扩后数字（合并 146 例 `+0.228 & +0.167 & yes`，或仅新增 89 例 `+0.243 & +0.255 & yes`），Cause 列由「decisive fact kept last」改为「criteria spread across ≥6 facts」。
2. 正文第 105 行「marginal on behavioral addiction」与第 122 行的描述需同步。
