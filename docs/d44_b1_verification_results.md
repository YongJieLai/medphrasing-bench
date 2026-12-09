# D-44 B1-验证结果：etiology 层能否扛主线主证据 —— 降级

> 执行侧交付。Step 0 纯离线级联拆解（用 D-42 落盘 `correct_by_layer`），
> 回答「etiology 层的问法效应是病因归因本身，还是疾病级联传导」。

---

## 0. 一句话结论

**etiology 降级为辅助证据（B1 不通过）。** 最硬一个数字：核心型（79 例）里
etiology 层「open 优于 leading」的 **14 例中 12 例是 disease 判错导致的级联传导**，
病因归因本身的差异仅 **2:2**（配对 McNemar p=1.0）。etiology 层的问法效应是
「疾病层问法效应」的级联假象，不是病因归因的真实传导；而 disease 层问法效应
D-43 已证 ~91% 是措辞 artifact。**主线主证据不能切到 etiology 层。**

---

## 1. Step 0 判据裁定（写死二选一）

| 判据项 | 结果 | 裁定 |
|---|---|---|
| 条件病因准确率四臂**单调梯度** | ❌ 不成立（核心型 open .597 > normalizing .581 > leading .509 > closed .491，leading>closed 反序；全样本 open−leading = **−0.017** 直接反转） | 不通过 |
| 核心型组**方向信号**（open > leading） | ⚠️ 点估计 +8.7pp，但配对 discord **2:2**（p=1.0）——是选择偏差，非真实信号 | 不通过 |
| 核心型条件病因基线 | 低披露臂 closed .491 / leading .509，**< 0.55 接近猜** | 不通过 |

→ **B1 降级：etiology 作辅助证据；主线主证据仍留 disease 层，诚实标注「传导弱」（D-43）。**

---

## 2. Step 0 五步结果

### 2.1 sanity check（✅ 通过）

D-42 落盘重算 etiology 四臂准确率，与 D-42 报告完全对齐：

| 臂 | disease | etiology（重算） | etiology（D-42 报告） |
|---|---|---|---|
| normalizing | 0.8182 | 0.5615 | 0.5615 |
| open | 0.8564 | 0.5638 | 0.5638 |
| closed | 0.7819 | 0.5213 | 0.5213 |
| leading | 0.7394 | 0.5053 | 0.5053 |

### 2.2 蕴含关系（✅ 成立）

`etiology=True ⟹ disease=True`：etiology=True 共 404 例，其中 disease=False 仅 4 例，
**P(disease=True | et=True) = 0.9901**。病因判对以疾病判对为前提（判官 prompt 要求
「病+病因都一致」的自然结果）。**etiology 低基线部分是「疾病没判对」的级联失败。**

### 2.3 条件病因准确率 P(et | disease)（全样本）

| 臂 | n_disease | P(et\|disease) |
|---|---|---|
| normalizing | 153 | 0.6797 |
| open | 161 | 0.6522 |
| closed | 147 | 0.6667 |
| leading | 139 | 0.6691 |

**open − leading = −0.0169（反转）**。剥掉疾病级联后，全样本条件病因准确率**无梯度、
甚至方向反转**（open 反而最低）——controller 硬伤 1 在条件口径下重现。

### 2.4 分层：敏感史角色 × 条件病因准确率

三分法口径（criterion_map，精确复现 controller 的 **79 例**核心型）：
- **核心型（core，79 例）**：gold.criterion_map 中 core_rank==1 的 criterion 含可瞒敏感史 slot；
- **次要型（secondary，63 例）**：有 is_key 可瞒敏感史 fact，但 core_rank==1 不含敏感史；
- **无敏感史型（none，46 例）**：无 is_key 可瞒敏感史 fact。

| 组 | normalizing | open | closed | leading | open−leading |
|---|---|---|---|---|---|
| 核心型 (79) | 0.5806 | 0.5968 | 0.4906 | 0.5094 | **+0.0873** |
| 次要型 (63) | 0.5882 | 0.5357 | 0.6200 | 0.5957 | −0.0600 |
| 无敏感史型 (46) | 0.9500 | 0.8837 | 0.9318 | 0.9744 | −0.0906 |

- 核心型点估计有方向（open .597 > leading .509），但**不单调**（leading .509 > closed .491 反序）；
- 次要型、无敏感史型 open−leading **为负**（反转）；
- 核心型低披露臂（closed/leading）条件病因准确率 **< 0.55**，接近猜。

### 2.5 核心组配对 McNemar（open vs leading）

| 口径 | discord | n | p |
|---|---|---|---|
| disease（非条件） | 14:5 | 19 | 0.064 |
| etiology（非条件） | 14:4 | 18 | **0.031**（看似显著） |
| etiology（条件 disease=True 子集，n=48） | **2:2** | 4 | **1.0**（无信号） |

### 2.6 discord 分解（关键证据）

核心组「open 病因对 & leading 病因错」的 14 例：

| 归因 | 例数 |
|---|---|
| leading 的 **disease 也判错**（级联传导：disease 错 ⟹ etiology 必错） | **12** |
| disease 都判对、仅病因不同（归因本身的差异） | **2** |

**etiology 层的显著问法差异（p=0.031）中 12/14 是 disease 级联传导**；病因归因本身
对问法不敏感（discord 2:2）。

---

## 3. 诚实边界（如实，不迎合）

1. **这是对 B1 不利的结果，不藏**：etiology 层的问法效应是 disease 级联假象，病因归因
   本身对问法不敏感。controller 的三个硬伤**全部坐实**：①四臂梯度不单调（条件口径下
   更糟：open−leading 反转）；②核心型基线 0.49 接近猜（closed .491 / leading .509）；
   ③「强传导」是低基线除法虚数（非条件 p=0.031 的 14:4 里 12 例是 disease 级联）。
2. **病因判对以疾病判对为前提**（et⟹dis，P=0.9901）是判官 prompt 的蕴含设计，不是
   数据 bug——但这意味着 etiology 层**无法独立于 disease 层**承载问法效应，任何
   etiology 层的显著差异首先要怀疑 disease 级联。
3. **Step 1（多 reps + 换判官 + 落盘原始文本）未做**：派单 gate「Step 0 通过才进 Step 1」，
   本单 Step 0 不通过，故不执行（不浪费 API）。若 controller 仍要诊断「病因归因为何
   对问法不敏感」（如判官把 partial 病因一律判错），可另行派「病因原始文本审计」单。
4. **三分法口径**：criterion_map core_rank==1 含敏感史 slot（精确复现 79 例核心型）。
   D-43 脚本中无此三分法代码，此为执行侧补定义，已在此写明，供 controller 复核。
5. **只读 D-42 落盘，未碰任何红线**：不碰病例数据、DISCLOSE_TABLE、IC 口径、is_key；
   etiology 正式口径仍是 deepseek（本单 Step 0 纯离线，未调任何判官）。

---

## 4. 结论落点（供主控裁定）

按派单 §五验收口径：**主线主证据归属 = disease 主 + etiology 辅助**。

- **etiology 降级为辅助证据**：病因归因对问法不敏感（条件口径 discord 2:2），etiology 层
  的问法效应是 disease 级联传导（12/14），不能扛主线主证据。
- **disease 层主证据须诚实标注「传导弱」**：D-43 已证 disease 层问法效应 ~91% 是措辞
  artifact、经披露传导仅 ~9%。
- **主线最终叙事（建议）**：问法→披露（过程层强，DISCLOSE_TABLE + D-42 披露梯度）；
  隐瞒→缺证据→诊断（CoBench −17.33pp，证据清单口径干净）；**端到端 disease/etiology
  层均弱**（D-43 disease 层、D-44 etiology 层联合证伪「端到端经披露传导」）。

---

## 附：落盘与复现

- 脚本：`scripts/d44_b1_verification.py`（Step 0 纯离线）。
- 结果：`outputs/d44_b1_verification/d44_step0_results.json`。
- 打包：`data/d44_b1_verification.tar.gz`。
- 复现：解包后 `python scripts/d44_b1_verification.py` 重算五步全部数字（零 API）。
