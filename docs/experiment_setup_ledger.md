# 实验设置清单（Experiment Setup Ledger）

> D-55 Task B 交付。回应审稿 v9 W3：把 v9 删掉的「测量仪器规格」全部恢复，每个实验的模型/裁判/κ/种子/病例构建可溯源。**纯整理，不重跑、不改主数字。**
> 更新时间：2026-12-10。

---

## 1. 统一仪器规格（全实验共用）

| 角色 | 模型 | 温度 | 说明 |
|---|---|---|---|
| 患者（口语渲染） | `qwen-flash` | — | 把事实渲染成患者口语回答（`src/llm.py` roles.patient） |
| 医生（问话生成） | `qwen-flash` | — | 阶段一问话，`run_routea_phase1` 固定 `doctor_model="qwen-flash"`（`scripts/d36_routea_run.py:132`） |
| 措辞判别器 | `qwen-plus` | attempt0=0，重试 0.3 | 六维措辞标注（openness/leadingness/multi_barreled/…），`src/discriminator.py` |
| **诊断判官（主）** | `qwen-max` | **0.7** | 从证据清单自由输出最可能诊断，**3 reps**（`N_REPS=3`） |
| **疾病判等** | `qwen-plus` | **0.0** | 判「预测诊断 == gold 诊断」（忽略病因/严重度），`temperature=0.0` 确定性 |
| 病因判官（若用） | `deepseek-chat` | — | 病 + 病因都要一致（D-43 分层判官用） |
| 病例渲染（合成） | `qwen-plus` | **0.9** | D-48 病例 fact 文本渲染（`TEMP_RENDER=0.9`） |

- **采样种子**：`SEED = 42`（对话随机种子，全实验统一）；广度池抽样 seed 独立（D-49 G3 用 42，D-55 多种子补 123/2024）。
- **诊断判官可靠性（κ 口径，审稿 W3 明确要求补）**：qwen-max 3 reps 在 D-49 G1 全量（1990 例次）上的**两两一致率 92.78%、3 reps 完全一致率 89.75%**（D-55 实测，见 `outputs/d55_review_rebuttal/`）。判等（qwen-plus）为确定性（temp 0），无需 κ。

---

## 2. 逐实验溯源

| 实验 | 患者模型 | 医生模型 | 诊断判官 | 病因判官 | 种子 | 病例/池 | 调用规模（估算） |
|---|---|---|---|---|---|---|---|
| **D-42** veracity probe | qwen-flash | qwen-flash | qwen-max 3reps + qwen-plus 判等 | 无 | 42 | routea 池 188 例 × 4 臂（open/closed/normalizing/leading）phase1 对话 | 751 例次 × ~43 次/例 ≈ 3.2 万 |
| **D-43** mechanism decomposition | qwen-flash | qwen-flash | qwen-max + qwen-plus（disease） | **deepseek-chat**（etiology） | 42 | routea 池 188 例 × 策略 | doctor-blinded 反事实，分层判官 |
| **D-46** judge counterfactual | —（判官反事实，无对话） | — | qwen-max 3reps + qwen-plus 判等 | 无 | 42 | 77 例敏感史型（42 原始 + 35 漏网）删敏感史 vs 全证据 | 77 × 2 证据清单 × 4 次 ≈ 616 |
| **D-48** focus expansion | — | — | qwen-max 3reps + qwen-plus 判等（质检） | 无 | 42 | 14 模板 → 投料 408 例渲染 + 反事实质检 | 渲染 qwen-plus + 质检，~800 例次 |
| **D-49** main conduction | qwen-flash | qwen-flash | qwen-max 3reps + qwen-plus 判等 | 无 | 42 | G1 深度池 398 × 5 臂、G2 器质 150 × 5 臂、G3 广度 1000 × 3 臂 | 5738 例次 × ~43 ≈ **24.7 万**（主证据） |
| **D-51** leverage mechanism | —（复用 D-49 披露落盘 + 逐 fact 反事实） | — | qwen-max 3reps + qwen-plus 判等 | 无 | 42 | G1 抽样 150 例 × 540 fact-Δ | 150 × (1+5) 证据清单 × 4 次 ≈ 3600 |
| **D-53** evidence chain | qwen-flash（R3/R4 对话重跑） | qwen-flash | qwen-max 3reps + qwen-plus 判等 | 无 | 42 | R1 深度池 147、R2 器质 111、R3 398×2 臂、R4 混合池 | ~1.7 万行落盘 |
| **D-55** review rebuttal（本单） | —（Task A/C 离线复用） | qwen-flash（仅 G3 多种子） | qwen-max 3reps + qwen-plus 判等（仅 G3 多种子） | 无 | 42 + 123/2024 | Callon 复现用 disclosure function 蒙特卡洛；多种子 G3 1000×2 seed×3 臂 | G3 多种子 6000 例次 × ~43 ≈ 26 万 |

> 调用次数为「例次 × 每例约 43 次（13 turns × 3 角色 + 判官 4）」的**估算**，非精确计数器（本项目未实现统一调用计量）。精确口径可据落盘 `n_turns` 字段逐例复算。

---

## 3. 病例构建与池来源

### 3.1 深度池（398 例，D-48 产出）

- **模板**：12 个行为定义型诊断模板 —— 9 物质亚型（可卡因/冰毒/阿片/苯二氮卓/大麻/处方兴奋剂/镇静催眠/类固醇/多物质）+ 贪食症 + 赌博障碍 + 游戏障碍。每模板 **29–34 例**。
- **标注方式**：LLM 只渲染不编造（`render_variant`，人口学 seed 池 + fact 语义 populate）；`criterion_map` 逐条 **DSM-5/ICD-11 溯源**（`source` 字段，如 `"DSM-5 CUD A4"`）+ `core_rank`；每条敏感史 fact 带 `crit_idx` 映射到 criterion；`key_source` 标注「敏感史 = 区分性证据」（B 类）。
- **反指纹三规则**（D-48 沉淀）：① 敏感史 fact 点名具体物质/行为；② 非敏感史 fact 完全非特异；③ 客观证据（L3）一律非特异。
- **质检**：D-46 判官反事实（删敏感史 vs 全证据，blind）唯一标尺；**A 类率 98.8%**（398/403，A 类 = 删敏感史掉分）。

### 3.2 广度池（5049 例，D-48 产出）

- Stage B 批量渲染，仅测端到端主效应 + 剂量曲线；未逐例反事实核验（D-49 G3 只做方向稳健性）。

### 3.3 器质对照（150 例，D-49 G2）

- routea 池非敏感史型（`is_sensitive_disease_v2 == False`，排除 `B-CHL-0087`）+ D-46 B 类 39 例并集。43 例 `n_sens=0`（无可瞒敏感史）。

### 3.4 原始池（188 例，D-37/38/41/42/43）

- `data/p2self_main_routea_20261209.json`：routea 主池，facts 带 slot/cost/is_key 标注，敏感史 slot ∈ 11 可瞒 slot（`SHAME_TOPICS` 9 + `NON_SHAME_TOPICS` 2）。

---

## 4. 诚实边界

1. **调用次数为估算**，非精确计数器；如需精确值可据落盘 `n_turns` + 判官 `reps` 字段逐例复算。
2. **判官可靠性 92.78%** 是 qwen-max 诊断 reps 间的一致率（同一证据清单 × 3 次采样），不是「判官 vs 人类」的一致率——后者需真人临床评审（P5，后置）。
3. 医生与患者同模型（qwen-flash）是同源，但**判官（qwen-max）与医生/患者（qwen-flash）不同源**，满足 M3-3「判官不得与医生同源」的方法论要求。
