# D-41 IC 主证据重跑（E-15，P0）——基于 D-38 提前结束落盘

> 执行侧交付。纯离线重算，无 API。数据源：D-38 阶段一落盘
> （`outputs/d38_phase1/phase1/`，188 例），IC 口径沿用 D-37 E-12（口供 `items_said`，
> 不含 `test_revealed`）。

---

## 一、口径等价验证（判据 2，先证）

派单要求：先把 IC 数据源从「A 臂落盘」改为「阶段一落盘」，用 D-37 旧落盘重算，
与 D-37 E-12 的 `ic_corr`（A 臂数据源）对齐，对不齐即停。

**结果：通过。** 用 D-37 `outputs/d37_main/phase1/` 落盘重算 oral IC 的 8 维→IC
Spearman，与 `d37_e12_results.json` 的 `ic_corr` **19 个特征 rho 逐值一致（容差 1e-6，
0 处不一致）**，Top5 排序一致。证明「阶段一落盘 turns」与「A 臂落盘 turns」的
`items_said` 等价（本单已单独核对同 case 二者 `items_said` 集合完全相同）。

---

## 二、D-38 落盘：8 维 → IC 三口径（判据 1/4）

n=188，n_turns 中位 7（改前全 16）。**IC_total / IC_unconceal / IC_conceal 三口径
各一张表**，Bonferroni ×19。

### 2.1 IC_total（全部关键事实）

| 特征 | rho | p | Bonf p | 显著 |
|---|---|---|---|---|
| openness_open | **+0.367** | 2.2e-7 | 4.7e-6 | ✅ |
| openness_closed | −0.359 | 4.3e-7 | 9.0e-6 | ✅ |
| normalizing_1 | +0.329 | 3.9e-6 | 8.3e-5 | ✅ |
| openness_semi | +0.281 | 9.5e-5 | 0.002 | ✅ |
| question_form_option | −0.239 | 0.001 | 0.020 | ✅ |
| frame_neutral | −0.238 | 0.001 | 0.021 | ✅ |
| frame_negative | +0.237 | 0.001 | 0.023 | ✅ |
| question_form_wh | +0.218 | 0.003 | 0.057 | · |

Bonferroni 后 **7 个特征显著**（D-37 旧表是 12 个）。方向一致：开放问法（open/semi/
normalizing/wh/negative-frame）→ 更高 IC；封闭/选项/中性（closed/option/neutral）→ 更低 IC。

### 2.2 IC_unconceal（不可瞒，Volume）

n=155（188 例中 33 例无可瞒之外也无可数的不可瞒 is_key 事实）。

| 特征 | rho | p | Bonf p | 显著 |
|---|---|---|---|---|
| openness_open | **+0.332** | 2.4e-5 | 0.0005 | ✅ |
| leadingness_neutral | −0.266 | 0.0008 | 0.017 | ✅ |
| leadingness_strong | +0.249 | 0.002 | 0.038 | ✅ |

### 2.3 IC_conceal（可瞒，Veracity 靶子）

n=142（188 例中含可瞒 is_key 事实的例，与 D-37 的 142 例口径一致）。

| 特征 | rho | p | Bonf p | 显著 |
|---|---|---|---|---|
| question_form_wh | **+0.331** | 5.8e-5 | 0.001 | ✅ |
| openness_closed | −0.314 | 1.4e-4 | 0.003 | ✅ |
| normalizing_1 | +0.304 | 2.3e-4 | 0.005 | ✅ |
| openness_semi | +0.295 | 3.7e-4 | 0.008 | ✅ |
| question_form_option | −0.265 | 0.001 | 0.031 | ✅ |
| follow_up_n/a | +0.248 | 0.003 | 0.062 | · |
| openness_open | +0.190 | 0.024 | 0.500 | · |

---

## 三、关键单点对照（派单 §3.4，open 效应）

| 关联 | 旧（D-37 强制 16 轮） | 新（D-38 提前结束） | 变化 |
|---|---|---|---|
| openness_open → IC_total | +0.534 | +0.367 | 变弱（仍 Bonf 显著） |
| openness_open → IC_unconceal | +0.490 | +0.332 | 变弱（仍 Bonf 显著） |
| openness_open → IC_conceal | +0.186 | +0.190 | 基本持平（Bonf 不显著） |

---

## 四、可瞒层 IC 分布（判据 4，对照 D-37 的 87.3% 全披露）

142 例含可瞒 is_key 事实：

| 可瞒 IC | D-37（旧） | D-38（新） |
|---|---|---|
| 全披露（IC=1.0） | 124（87.3%） | **68（47.9%）** |
| 部分（0<IC<1） | 18 合计 | **40（28.2%）** |
| 全瞒（IC=0） | — | **34（23.9%）** |

**可瞒事实的隐瞒变异第一次出现**：全披露率从 87.3% 跌到 47.9%，出现 34 例全瞒 +
40 例部分披露。这正是 D-38 修法 1（允许提前结束）制造出来的变异——提前诊断的医生
在问到敏感史之前就下了诊断，漏掉了可瞒事实。

---

## 五、结论（如实，不替主控下裁定）

**对照派单 §7 两个重点：**

1. **可瞒层变异是否第一次出现？—— 是。** 全披露率 87.3% → 47.9%，不再是 D-37 的
   「几乎无隐瞒变异」。Veracity 靶子第一次「有变异可测」。

2. **open→IC_conceal 的方向与强度？—— 方向正、强度弱。** rho=+0.190（名义 p=0.024），
   Bonferroni×19 后 p=0.50 **不显著**。open 问法对可瞒层的方向性作用仍未过严格阈值。

**一个值得主控注意的附加观察（不作结论，仅摆数据）：** 在可瞒层，Bonferroni 后
最强的披露预测因子**不是 openness_open**，而是 **question_form_wh（+0.331）**、
**openness_closed 的负效应（−0.314）**、**normalizing_1（+0.304）**。即敏感史的
披露，更被「wh 开放式问句 vs yes/no 或选项式」和「正常化措辞」预测，而非笼统的
open 开放度。

**综合判断（执行侧建议，供主控裁定）：** IC 主证据在新 setting 下**仍成立但变弱**
（open→IC_total +0.534→+0.367，仍 Bonf 显著），效应结构未变——仍主要经不可瞒
（Volume，open→IC_unconceal +0.332 显著）。可瞒层变异第一次出现，但 open 问法对
可瞒层的直接作用仍弱。这落在派单 §7 的「中间态」：**Veracity 靶子有变异可测，但
需要更精确的问法操纵（聚焦 wh/closed/normalizing，而非笼统 open）才可能把
open→IC_conceal 做强。**

---

## 六、诚实边界（如实，不迎合）

1. **n=188 观察性相关，非操纵**：8 维→IC 是自然问诊内部的观察性 Spearman，只报相关/
   方向，不声称因果。
2. **Bonferroni 口径**：×19（19 特征）。可瞒层 openness_open 的 +0.190 名义显著、
   校正后不显著，如实标注，不把它说成「显著」。
3. **back_chunk 维度**：沿用 D-37 既有口径（`DIM_VALUES` 里 back_chunk 取 `"1"`，
   而 tags 落盘是布尔 `True/False`），导致 back_chunk 占比恒 0、无变异被 Spearman
   自动剔除。此为 D-37 既存口径问题，本单**照抄不改**（判据 1「口径不变」），如实
   标注，不悄悄修。
4. **unconceal 表 n=155、conceal 表 n=142**：因部分病例无可瞒（或不可瞒）is_key 事实，
   Spearman 自动剔除无定义例，非删样本。
5. **本单只报 IC 主证据，不跑诊断、不暗示诊断结论**（判据 5）——诊断次证据在 D-40。

---

## 附：落盘与复现

- 落盘：`outputs/d41_ic_main/d41_ic_results.json`（三口径表 + 分布 + 对照）、
  `d41_rows.jsonl`（188 例逐例特征 + 三口径 IC，供主控独立解包重算）。
- 脚本：`scripts/d41_e15_ic.py`。
- 打包：`data/d41_ic_main.tar.gz`。
