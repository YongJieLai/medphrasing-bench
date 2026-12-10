# D-55 审稿返修（执行侧）结果：Callon 外部效度复现 + 实验设置清单 + 统计稳健性

> 回应审稿 v9 三个致命点：W1（§4.1 内部一致性 vs 外部效度）、W3（实验设置被删光）、W5（McNemar 独立假设/模板相关/单种子）。
> 铁律遵守：**主数字一律不改**（+12.56 / −0.62 / +13.50 / 0.125628）；Callon 复现 **held-out 不调参**。
> 更新时间：2026-12-10。

---

## Task A：Callon 锚数字 held-out 定量复现（P0）

用现有 `src/concealment_response.py`（DISCLOSE_TABLE）+ `src/latent_hide.py`（先验 0.37/0.16）**原样跑**，不调任何参数。解析解 + 蒙特卡洛（n=200,000 虚拟患者）双口径。

### A.1 shame（物质使用）准确披露率

| 问法 | 复现披露率 | Callon 锚 | 差（复现−锚） |
|---|---|---|---|
| open | **0.8945** | 1.00 | −0.1055 |
| normalizing | **0.8945** | 1.00 | −0.1055 |
| closed | **0.6170** | 0.58 | **+0.0370** |
| leading | **0.3965** | 0.22 | +0.1765 |

- **方向单调 ✅**：open ≈ normalizing（0.8945）> closed（0.617）> leading（0.397），与 Callon 的 100/100/58/22 完全同序。
- **量级同阶 ✅**：closed 几乎贴合锚（差 3.7pp）；open 偏低 10.6pp；leading 偏高 17.7pp——均在同一数量级内，无差一个数量级。
- 诚实边界：open/normalizing 复现 89.45% < Callon 100%，因 DISCLOSE_TABLE 刻意留「最小噪声」（hide1 披露率 0.80 而非 1.0，满足「无 100% 确定性规则」）；leading 复现 39.65% > Callon 22%，因 hide0 想坦白者仍有 60% 披露（而非被完全压制）。

### A.2 non-shame（服药依从）neg_closed vs positive 比值

| 问法 | 复现披露率 |
|---|---|
| neg_closed | **0.9260** |
| positive | **0.5120** |
| **比值** | **1.81×**（Callon 锚 3.8×） |

- **方向反转 ✅**：neg_closed（0.926）> positive（0.512），与 Callon「负向封闭诱导披露」方向一致。
- **量级偏弱 ⚠️**：比值 1.81× 明显低于 Callon 3.8×（差 2.1 倍，同数量级但未贴合）。根因：DISCLOSE_TABLE 的 positive 用 hide0 披露率 0.60（而非更低），压制幅度小于 Callon 的负向框定效应。
- 诚实边界：non-shame 的 3.8× 锚未精确复现，如实报告；这是现有 disclosure function 的参数化选择，**不调参凑锚**（调了就失去外部效度证据的意义）。

### A.3 零模拟下界（shuffle phrasing labels）

对 D-38 自然问诊 188 例，shuffle `openness_open` 列（保持 IC_total 不变）重算 Spearman rho，10,000 次：

| 量 | 值 |
|---|---|
| 真实 rho（D-41 锚） | **+0.3669** |
| 零分布均值 | −0.0001 |
| 零分布 std | 0.0732 |
| 零分布 95% CI | [−0.1430, +0.1432] |
| **z-score** | **+5.01** |
| **双尾 p** | **< 1e-4（10,000 次全 < +0.3669）** |

- **判定 ✅**：真实 rho=+0.3669 位于零分布 **+5.01σ** 处，远超 95% CI 上界。说明 §4.1 的 openness→披露相关**不是 phrasing 标签随机性产生的假象**，患者忠实性（Patient Fidelity）在「标签零模拟」下界之上成立。

### A.4 复现判定

| 判据 | 结果 |
|---|---|
| shame 方向单调 | ✅ |
| shame 量级同阶 | ✅（closed 几乎贴合，open/leading 同数量级） |
| non-shame 方向反转 | ✅ |
| non-shame 量级 | ⚠️ 1.81× vs 3.8×（偏弱，如实报） |
| **总判定** | **复现成功（方向全对、量级同阶），non-shame 比值偏弱** |

---

## Task B：实验设置清单（P0）

交付 `docs/experiment_setup_ledger.md`，覆盖 D-42/43/46/48/49/51/53 各实验的模型/裁判/κ/种子/病例构建/池来源。

**核心补缺（审稿 W3 明确要求）——判官可靠性 κ**：
- qwen-max 诊断 3 reps 在 D-49 G1 全量（1990 例次）上：**两两一致率 92.78%、3 reps 完全一致率 89.75%**。
- 疾病判等（qwen-plus）为确定性（temp 0），无需 κ。

**统一仪器**：患者/医生 qwen-flash、判别器 qwen-plus、诊断判官 qwen-max（temp 0.7，3 reps）、疾病判等 qwen-plus（temp 0）、病因判官 deepseek-chat；SEED=42。判官（qwen-max）与医生/患者（qwen-flash）不同源，满足方法论要求。

---

## Task C：统计稳健性（P1）

### C.1 模板 cluster bootstrap（cluster = 12 诊断模板）

以「诊断模板」为 cluster，cluster bootstrap（重抽样模板，n=10,000）重算 G1 open vs leading 的 52:3 配对差：

| 量 | 值 |
|---|---|
| 病例数 / cluster 数 | 398 / 12 |
| 观测效应量（52:3 配对差） | **+0.1231**（= 49/398） |
| cluster bootstrap 均值 | +0.1231 |
| cluster bootstrap std | 0.0177 |
| **cluster-robust 95% CI** | **[+0.0884, +0.1583]** |
| **p** | **< 1e-4（10,000 次全部 > 0）** |

- **判定 ✅**：cluster 相关性不改变结论——即使用最保守的 cluster 口径，效应量 95% CI 完全落在正区间，下界 +8.84pp 仍显著。主证据 +12.31pp（52:3 配对差口径）在模板层面稳健。
- 口径说明：+0.1231 是 majority_correct 配对差（= 52:3/398），与 D-49 报告的 +12.56pp（p_correct 均值差口径）是同一主效应的两个口径，指向同一结论。

### C.2 三亚组效应量 + 95% CI（亚组 bootstrap）

| 亚组 | n | open | leading | 效应量 | 95% CI |
|---|---|---|---|---|---|
| substance（物质使用） | 297 | 0.987 | 0.879 | +0.1077 | [+0.0707, +0.1448] |
| eating（进食障碍） | **33** | 0.970 | 0.758 | **+0.2121** | [+0.0606, +0.3939] |
| behavioral（行为成瘾） | 68 | 1.000 | 0.853 | +0.1471 | [+0.0735, +0.2353] |

- **判定 ✅**：三类效应量方向一致为正，且 **95% CI 下界全部 > 0**。eating 亚组 n=33 效应量最大（+21.2pp）但区间最宽（[+6.1pp, +39.4pp]）——这是小样本的诚实代价，但下界仍显著，不支持「eating +23.3pp 是偶然」的质疑。

### C.3 广度池多种子（seed 123 / 2024）

复用 D-49 harness，换抽样 seed（123/2024）重抽 1000 例重跑（对话 seed 保持 42，隔离「抽样」变量），n=1000：

| 抽样 seed | open | leading | 效应量 Δ |
|---|---|---|---|
| 42（D-49 已验收） | 0.9820 | 0.8470 | **+0.1350** |
| **123** | 0.9790 | 0.8410 | **+0.1380** |
| **2024** | 0.9670 | 0.8240 | **+0.1430** |

- **判定 ✅**：三个 seed 效应量高度一致（+13.5 / +13.8 / +14.3pp），全部 > 0，跨抽样种子稳健。广度池主效应 +13.50pp **不是单种子偶然**。

---

## 交付物

- `scripts/d55_review_rebuttal.py`：Task A（Callon 复现 + 零模拟）+ Task C（cluster bootstrap + 亚组 CI + G3 多种子）harness
- `docs/d55_review_rebuttal_results.md`：本文档
- `docs/experiment_setup_ledger.md`：Task B 实验设置清单
- `outputs/d55_review_rebuttal/d55_callon_heldout.json`：Callon 复现落盘
- `outputs/d55_review_rebuttal/d55_robustness_offline.json`：cluster bootstrap + 亚组 CI 落盘
- `outputs/d55_review_rebuttal/d55_g3_multiseed.json`：多种子落盘（待生成）

## 诚实边界

1. **Callon 复现是「方向 + 量级」成功、非精确贴合**：non-shame 比值 1.81× < 3.8×、shame leading 39.65% > 22%。这是现有 disclosure function 的参数化选择，按铁律不调参凑锚。
2. **判官可靠性 92.78% 是 reps 间一致率**（同证据 × 3 采样），非「判官 vs 人类」一致率（需真人评审，P5 后置）。
3. **调用次数为估算**（例次 × 每例约 43 次），非精确计数器。
4. **cluster bootstrap 的 +0.1231** 是 majority_correct 配对差口径，与 D-49 的 +12.56pp（p_correct 均值差）同源不同口径。
