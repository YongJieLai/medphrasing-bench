# D-49 行为定义型池五臂传导主实验 + 广度池主效应 —— 结果报告

> 一句话结论：**主线主证据立住。** 在 398 例「敏感史=唯一区分性」的行为定义型深度池上，open vs leading 的 disease 层诊断差 **+12.56pp（配对 McNemar p=1.5e-12，显著）**，且三子组方向一致；而 150 例器质型对照 open vs leading **−0.62pp（p=1.0，不显著）**。**「问法→诊断只在行为定义型疾病成立、器质型不成立」的疾病本体论边界双侧坐实。** 广度池（1000 例抽样）方向一致（+13.50pp，p=1.9e-32）。

---

## 0. 背景与判据回顾

- D-42/D-43 在 188 例全样本上端到端仅 ~2pp，被 77% 器质型稀释。
- D-46 钉死边界：敏感史=区分性只在「行为定义型」成立（删敏感史判官 0.98→0，Δ=0.977）。
- D-48 就绪 398 例纯净行为定义型深度池 + 5,049 广度池。
- 本单在「传导空间被撑到最大」的池上测五臂，判据 P1–P7。

---

## 1. 实验设计

### 1.1 五臂问法（覆盖全部「起因果」维度）

| 臂 | 维度 | 操纵定义 |
|---|---|---|
| open | openness | 开放式单问、不回述（基准） |
| leading | leadingness | 引导/暗示/羞耻化措辞 |
| normalizing | normalizing | 去羞耻化正常化 |
| multi_barreled | multi_barreled | open 风格 + 连珠炮多问 |
| back_chunk | back_chunk | open 风格 + 先回述再追问 |

multi_barreled / back_chunk 为 D-49 新增医生模板（叠加 open 风格）；判别器操纵有效性已验证（multi_barreled 臂 multi 标签命中、back_chunk 臂 back_chunk=1 命中）。

### 1.2 三组样本

| 组 | 池 | 例数 | 臂 |
|---|---|---|---|
| G1 深度池 | p2self_d48_deep.json（行为定义型） | 398 | 5 臂 |
| G2 器质对照 | D-46 B 类 39 + routea 非敏感史型 111 | 150 | 5 臂 |
| G3 广度池 | p2self_d48_broad.json 抽样（seed=42） | 1000 | 3 臂（open/leading/normalizing） |

### 1.3 流程（blind 判官口径，D-43 铁律）

1. 阶段一 `run_dialogue`（oral-only，`hide_mode="response"`，`skip_diagnosis=True`），患者按隐藏模型披露/隐瞒。
2. 从 turns 收集「实际披露的敏感史 fact id」（敏感史 = `is_key=True 且 slot ∈ CONCEALABLE_TOPICS`）。
3. 证据清单 = 完整 case 全部 facts（含 L3 客观），敏感史 fact 按披露保留/删除。
4. disease 判官（qwen-max 3 reps 诊断 + qwen-plus 判等，同 D-46 口径）打分，**绝不看医生问话措辞**。

---

## 2. 主结果：G1 深度池（主证据）

### 2.1 各臂 disease 准确率（blind 判官，3-reps p_correct 均值）

| 臂 | 准确率 | 敏感史披露率 |
|---|---|---|
| open | **0.9849** | 0.9981 |
| leading | **0.8593** | 0.7906 |
| normalizing | 0.9765 | 0.9987 |
| multi_barreled | 0.9799 | 0.9969 |
| back_chunk | 0.9874 | 1.0000 |

### 2.2 P1：open vs leading（主判据）

| 指标 | 值 |
|---|---|
| open 准确率 | 0.9849 |
| leading 准确率 | 0.8593 |
| **差值** | **+0.1256（+12.56pp）** |
| **配对 McNemar** | discord 52:3，**p = 1.54e-12** |

**判据：显著为正 ✓（远超预期 >10pp，且高度显著）。**

### 2.3 P2：剂量-反应

| 臂 | 准确率 |
|---|---|
| back_chunk | 0.9874 |
| open | 0.9849 |
| multi_barreled | 0.9799 |
| normalizing | 0.9765 |
| **leading** | **0.8593** |

- **核心单调成立**：leading 显著最低（0.8593，比次低 normalizing 低 11.7pp）。
- 其余四臂聚集高位（0.9765–0.9874），两两差异均 <1.1pp。
- **偏离**：normalizing（0.9765）略低于 open（0.9849），−0.84pp——与「normalizing ≥ open」预期不符，但披露率几乎相同（0.9987 vs 0.9981），属判官采样噪声，非机制性倒挂。

### 2.4 P3：分层（三类行为定义型）

| 类别 | n | open | leading | open−leading |
|---|---|---|---|---|
| substance_use_disorder | 297 | 0.982 | 0.872 | +11.0pp |
| eating_disorder | 33 | 0.980 | 0.747 | +23.3pp |
| behavioral_addiction | 68 | 1.000 | 0.858 | +14.2pp |

**三个子组方向全部一致（open > leading）✓。**

---

## 3. 对照：G2 器质型（边界对照）

### 3.1 各臂 disease 准确率

| 臂 | 准确率 | 敏感史披露率 |
|---|---|---|
| open | 0.9244 | 0.6711 |
| leading | 0.9306 | 0.4540 |
| normalizing | 0.9284 | 0.6296 |
| multi_barreled | 0.9333 | 0.6690 |
| back_chunk | 0.9289 | 0.6911 |

### 3.2 P4：open vs leading（边界判据）

| 指标 | 值 |
|---|---|
| open 准确率 | 0.9244 |
| leading 准确率 | 0.9306 |
| **差值** | **−0.0062（−0.62pp）** |
| **配对 McNemar** | discord 2:1，**p = 1.0（不显著）** |

**判据：不显著 ✓。** 注意：G2 的 leading 敏感史披露率 0.4540（显著低于 open 的 0.6711），但诊断准确率几乎不变——因为器质型 disease 层靠 L3 客观证据兜底，敏感史只是病因。

### 3.3 双侧坐实（本单最有价值结果）

| 组 | open vs leading | 显著性 |
|---|---|---|
| G1 行为定义型 | +12.56pp | p=1.5e-12（显著） |
| G2 器质型 | −0.62pp | p=1.0（不显著） |

**「问法→诊断只在行为定义型成立」的疾病本体论边界，双侧坐实。**

---

## 4. 广度池：G3 主效应

### 4.1 P5：G3 广度池主效应（1000 例抽样，3 臂）

| 臂 | 准确率（p_correct） | majority 准确率 [95% CI] |
|---|---|---|
| open | 0.9670 | 0.973 [0.961, 0.981] |
| leading | 0.8197 | 0.838 [0.814, 0.860] |
| normalizing | 0.9610 | — |

- **主效应 Δ（open vs leading，majority）= +13.50pp，McNemar discord 144:9，p=1.86e-32。**
- 方向与 G1 一致 ✓。

---

## 5. 方向性证据：P6 / P7

| 判据 | 对比 | 差值 | McNemar | 结论 |
|---|---|---|---|---|
| P6 | multi_barreled vs open | −0.50pp | p=1.0 | 方向对（multi<open）但极小、不显著 |
| P7 | back_chunk vs open | +0.25pp | p=0.25 | 方向对（back>open）但极小、不显著 |

- multi_barreled（连珠炮）与 back_chunk（回述）的披露操纵，在 16 轮上限 + spillover 稀释下，被压缩到亚百分点级，无法在统计上分离。
- 二者披露率（0.9969 / 1.0000）与 open（0.9981）几乎相同——16 轮问诊把「连珠炮漏答」与「回述补充」都磨平了（与 D-39 的「限制轮数/降配合度」杠杆观察一致）。

---

## 6. 诚实边界（如实上报）

1. **P2 微倒挂**：normalizing（0.9765）< open（0.9849），−0.84pp。披露率几乎相同（0.9987 vs 0.9981），属判官 temp=0.7 采样噪声，非机制性；核心单调（leading 显著最低）成立。
2. **leading 披露率 0.79 偏高**：leading 臂单轮 hide1 披露率仅 0.05，但 16 轮多轮累积 + spillover 把边际披露率抬到 0.79（D-39 已证明「限制轮数/降配合度」才能让 leading 真把敏感史问没）。即便如此，open（0.998）vs leading（0.79）的披露差 0.21 仍传导为 +12.56pp 且高度显著。
3. **G2 两例内容安全 400**：`B-PREP-0093`（leading）、`B-PID-0089`（normalizing）渲染阶段触发 qwen 内容安全过滤（性传播疾病内容），判官无法打分，已从该臂统计中剔除（各缺 1 例，占 G2 的 0.7%），如实计入。
4. **P6/P7 不显著**：multi_barreled/back_chunk 的方向性证据（−0.5pp/+0.25pp）在统计上不可分离，只能报方向，不报显著。
5. **G3 广度池未逐例反事实核验**（D-48 派单明确）：只用于方向/剂量稳健性，深度结论以 G1 为准。
6. **结论外推边界**：G1 是「定向合成」的纯净行为定义型池（A 类率 98.8%），传导幅度 +12.56pp 是在「敏感史=唯一区分性」被做满的理想池上测得，不代表现实混合病例池的效应量。

---

## 7. 交付物

| 文件 | 内容 |
|---|---|
| `scripts/d49_main_conduction.py` | 五臂传导主实验 harness（blind 判官口径，可复现） |
| `outputs/d49_main_conduction/{g1,g2,g3}/{arm}/dialogues_s0.jsonl` | 逐例落盘（证据清单 + 3-reps 判官打分 + 披露统计） |
| `outputs/d49_main_conduction/d49_main_conduction.json` | 汇总 JSON（P1–P7 + 分层 + 对照） |
| `data/d49_main_conduction.tar.gz` | 落盘打包 |
