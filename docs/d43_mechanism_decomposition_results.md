# D-43 机制分解结果：诊断差经「披露」还是「问法直接效应」

> 执行侧交付。反事实 A（doctor-blinded 诊断）：剥离医生问话措辞、只保留患者回答，
> 重跑 4 臂诊断，量化 D-42「问法→诊断」单调中经披露传导 vs 问法直接效应的占比。

---

## 0. 一句话结论

**直接效应为主，经披露传导仅 ~9%。** 剥离医生问话措辞后，disease 层「问法→诊断」单调
**崩溃**：极差（open − leading）从 **+11.7pp 塌缩到 +1.1pp**，经披露传导占比 **9.1%**
（同源重跑口径 8.7%，两口径一致，远低于 50%）。open vs leading 的 McNemar 从显著
（p=6.6e-05）变为**完全不显著（p=0.81）**。

D-42 的诊断单调**绝大部分是「问法措辞直接效应」**（尤其 leading 诱导措辞对诊断判官的
干扰），而非「患者披露内容差异」。**隐瞒建模在端到端层不是主因**，主线应诚实收敛为
「问法质量（含措辞）→诊断」。

---

## 1. 方法（反事实 A，doctor-blinded）

只改诊断判官输入构造一处，其余完全不动：

| 项 | 处理 |
|---|---|
| 输入 original | `Doctor: {问话}\nPatient: {回答}`（含问法措辞） |
| 输入 blind | `Patient: {回答}`（剥离医生问话措辞） |
| 其余 | 同一 `diagnose()`（qwen-max，3-reps 多数投票）、同一判官分层（disease=qwen-plus / etiology=deepseek-chat）、同一 gold、同一铁证开单结果（从 D-42 A 臂落盘 turns 复用，不重跑开单） |

同源对照：同时重跑 original（含措辞），使 original 与 blind 在同一采样环境对比，排除
采样噪声；D-42 已落盘 pred/correct_by_layer 作为外部锚点（已验收，极差 +11.7pp）。

---

## 2. 主结果：disease 层诊断准确率（三层对照）

| 臂 | D-42 锚点 | original 重跑 | blind（剥离措辞） | n |
|---|---|---|---|---|
| open | 0.8564 | 0.8564 | 0.8564 | 188 |
| normalizing | 0.8182 | 0.8289 | 0.8396 | 187 |
| closed | 0.7819 | 0.7713 | 0.8298 | 188 |
| leading | 0.7394 | 0.7340 | 0.8457 | 188 |

**极差（open − leading）**：

| 口径 | 极差 |
|---|---|
| D-42 锚点（验收值） | **+0.1170（11.7pp）** |
| original 同源重跑 | +0.1223（12.2pp） |
| **blind（剥离措辞）** | **+0.0106（1.1pp）** |

**经披露传导占比（判据 2）**：

| 分母 | 占比 |
|---|---|
| D-42 原极差 11.7pp | **9.1%** |
| original 同源重跑 12.2pp | **8.7%** |

两口径一致，**远低于 50% 阈值 → 直接效应为主**。

**McNemar（open vs leading，disease，配对）**：

| 模式 | discord | n | p |
|---|---|---|---|
| original | 28:5 | 33 | **6.6e-05** ✅ |
| blind | 10:8 | 18 | **0.815** ❌（拉平） |

剥离措辞后 open vs leading 的优势**从显著消失**。

---

## 3. 机制：leading/closed 措辞在「拖累」判官，而非披露内容在「驱动」判官

case 级翻转（original → blind，disease）：

| 臂 | original 正确 | blind 正确 | 变差 | 变好 |
|---|---|---|---|---|
| open | 0.8564 | 0.8564 | 4 | 4 |
| normalizing | 0.8289 | 0.8396 | 6 | 8 |
| closed | 0.7713 | 0.8298 | 4 | **15** |
| leading | 0.7340 | 0.8457 | 2 | **23** |

剥离措辞后，**leading 臂 23 例、closed 臂 15 例「变好」**（诊断从错变对），而 open 臂
几乎不变（4:4）。即：leading/closed 的低质量问法措辞**本身**在干扰诊断判官，剥离后判官
「恢复」到接近 open 的水平；open 臂措辞中性、本就无干扰，剥离与否无差。

**例证（A-EFFUS-0113，gold=malignant pleural effusion）**：

- original（leading 诱导问句反复复述「gradual onset of shortness of breath, unexplained
  weight loss」把话塞进患者嘴里）→ 判官给 **lung cancer**（错）；
- blind（只保留患者「lost ten pounds」「shortness of breath crept up」）→ 判官给
  **malignant pleural effusion**（对）。

诱导措辞的**形式**（啰嗦复述 + 塞答案）干扰判官，与披露内容无关。

---

## 4. etiology 层同报（判据 3）

| 臂 | D-42 锚点 | original 重跑 | blind | n |
|---|---|---|---|---|
| open | 0.5638 | 0.5904 | 0.6117 | 188 |
| normalizing | 0.5615 | 0.5722 | 0.5615 | 187 |
| closed | 0.5213 | 0.5213 | 0.5745 | 188 |
| leading | 0.5053 | 0.4947 | 0.5691 | 188 |

- 极差（open − leading）：D-42 锚点 +5.85pp → original 重跑 +9.57pp → **blind +4.26pp**。
- 经披露传导占比：vs original = **44.5%**；vs D-42 锚点 = 72.8%。

etiology 层经披露成分**高于 disease 层**（病因信息更多来自患者口供），但两个口径差距大
（5.85pp vs 9.57pp 的锚点/重跑漂移说明 **etiology 判官采样噪声大**）。按派单判据，主结论
锚定 **disease 层**（9.1%），etiology 层如实并列，不作主判据。

---

## 5. 诚实边界（如实，不迎合）

1. **这是对「隐瞒建模主线」不利的结果，不藏**：D-42 的诊断单调 ~91% 是「问法措辞直接
   效应」，经披露传导仅 ~9%。审稿人最可能的第一枪（"你的结果只是证明 leading 问法差，
   与隐瞒建模无关"）**被正面拆开，且这一枪打中了**——端到端层确以问法质量为主。
2. **管线正确性已验证**：original 同源重跑 vs D-42 锚点，disease 层 740/751（98.4%）一致，
   仅 11 例翻转（diagnose temperature=0.7 采样噪声，边缘病例）。重跑管线无误，blind 的
   塌缩不是重跑 bug。
3. **采样噪声**：disease 层噪声小（锚点 11.7pp vs 重跑 12.2pp）；etiology 层噪声大
   （5.85pp vs 9.57pp），etiology 占比数字请以区间读（44.5%~72.8%），不作精确结论。
4. **反事实 B（披露互换）未做**：派单规定 B 在「A 结果模糊时」追加。本单 A 结果清晰
   （disease 层占比 9.1%，远低于 50%；McNemar 显著→不显著），无模糊，故注明「B 未做，
   A 已足以回答」，由主控裁定。
5. **只改输入构造一处**：阶段一落盘、披露事实、DISCLOSE_TABLE、gold、判官分层、铁证
   开单结果均未改动（禁止项 1~4 全部遵守）。
6. **样本对齐**：751 例（normalizing 187 / open·closed·leading 各 188），与 D-42 一致；
   B-CHL-0087、B-ED-0098 已如实剔除（继承 D-42）。

---

## 6. 结论落点（供主控裁定）

按派单 §6 验收口径（disease 层，经披露传导占比 9.1% < 50%）：

> **主线诚实收敛为「问法质量（含措辞）→诊断」，隐瞒建模降为「过程层机制、端到端
> 非主因」。**

具体叙事建议：
- **保留并强化**：问法→披露（过程层）强（D-42 §1 披露梯度 + DISCLOSE_TABLE 文献锚定）；
  隐瞒→缺证据→诊断（CoBench −17.33pp）作为**过程层/机制层**贡献。
- **降级并改写**：D-42「问法→诊断端到端单调」不得再写作「经披露传导」的证据；其主成分
  是问法措辞直接效应（本单坐实）。端到端 claim 改为「问法质量（含措辞）→诊断」。
- **新增卖点**：leading/closed 措辞对诊断判官的直接干扰（剥离措辞后 23/15 例「变好」、
  判官恢复）本身是「问法质量需主动优化」的强证据，与 P3（自然问诊 null 定量化）形成呼应。

---

## 附：落盘与复现

- 中间结果：`outputs/d43_mechanism/dialogues_s{0..7}.jsonl`（751 条，每条含 d42 锚点 /
  original 重跑 / blind 三套 pred + correct_by_layer + reps）。
- 汇总：`outputs/d43_mechanism/d43_results.json`。
- 脚本：`scripts/d43_mechanism_decomposition.py`（`--shard/--n-shards` 分片 + `--summarize`）。
- 打包：`data/d43_mechanism.tar.gz`。
- 复现：解包后 `python scripts/d43_mechanism_decomposition.py --summarize` 重算三套数字。
