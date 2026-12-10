# D-55 审稿返修（执行侧）：Callon 外部效度复现 + 实验设置清单 + 统计稳健性

> 一句话：审稿人 v9 意见（Borderline Accept 6/10）的 P0/P1 落到执行侧的三件事——**Task A 用现有 disclosure function 定量复现 Callon 锚数字（堵「外部效度=内部一致性」的致命伤）**、**Task B 整理完整实验设置清单（堵「结果不可核查」）**、**Task C 补统计稳健性（模板 cluster / 亚组区间 / 多种子）**。全部不改主数字，五臂数据主控已重算锁死。

## 0. 背景与判据总览

审稿人 3 个致命点，对应本单 3 个 Task：

| Task | 对应审稿 | 做什么 | 判据 |
|---|---|---|---|
| **A** | W1（P0） | Callon held-out 定量复现 | 复现方向 + 量级，不调参凑锚 |
| **B** | W3（P0） | 实验设置清单 | 每个实验的模型/裁判/κ/种子/病例构建可溯源 |
| **C** | W5（P1） | 统计稳健性 | cluster bootstrap / 亚组 CI / 多种子 |

---

## Task A：Callon 锚数字 held-out 定量复现（P0，本单核心）

### 为什么

审稿人 W1 是三个致命点里最重的一个：§4.1 的「Patient Fidelity」证据（openness→披露 rho=+0.367）是**统计层自己写入的条件分布**，replay 消融跳不出构造循环。唯一能证明「模拟器像真实患者」的证据形态是——**在训练语料之外，用现有 disclosure function 直接跑，看它自然复现多少已发表的人类 phrasing 效应**。

### 锚数字（不许改、不许凑）

| 话题 | 来源 | 锚数字 |
|---|---|---|
| **shame**（物质使用） | Callon et al. 2016 *JGIM* 31(10):1141-1147 | open/normalizing 准确披露率 **100%**、closed **58%**、leading **22%** |
| **non-shame**（ARV 依从性） | Callon et al. 2016 *AIDS Behav* 20(5):1108-1115 | neg_closed（负面框定）比 positive 高 **3.8×**（p<0.0001） |

### 做法

1. **held-out 原则**：直接用现有 `src/concealment_response.py`（DISCLOSE_TABLE）与 `src/latent_hide.py` 的 disclosure function **原样**跑，**不调任何参数**去 fit 锚数字。这是「复现」与「fit」的分界线——调了就不是外部效度证据。
2. **shame 复现**：对物质使用话题，分别以 open/normalizing / closed / leading 三类问法驱动模拟器，统计「准确披露率」（= 患者说出真实物质使用情况的比率），与 100/58/22 对比。
3. **non-shame 复现**：对服药依从话题，neg_closed vs positive 两类问法，统计披露率比值，与 3.8× 对比。
4. **判据（分档，不许含糊）**：
   - **复现成功** = shame 方向单调（open ≥ normalizing > closed > leading，且 open/closed/leading 在同一数量级）+ non-shame 方向反转（neg_closed > positive）。
   - **复现失败** = 方向反了，或量级差一个数量级以上。**如实报告差距与方向，绝不调参凑**。
5. **附加（审稿 Q1）**：给 §4.1 一个「反事实零模拟」下界——shuffle phrasing labels 后重算 openness→披露相关，作为 rho=+0.367 的零分布对照。

### 交付物

- `outputs/d55_callon_heldout/`：复现逐例落盘 + `d55_callon_heldout.json`（shame 三类披露率、non-shame 比值、方向单调判定、零模拟下界）。
- `docs/d55_callon_heldout_results.md`：结果 + 诚实边界（复现到什么程度、差多少、朝哪个方向）。

---

## Task B：实验设置清单（P0）

### 为什么

审稿人 W3：v9 把模型名、调用次数、裁判 κ、采样种子、病例构建方式全删了，以「测量仪器」自居的论文仪器规格缺失 = 致命。这些信息**都在脚本与历史文档里，是整理不是重跑**。

### 做法

逐实验整理一份 `experiment_setup_ledger.md`，每个实验覆盖：

| 字段 | 内容 |
|---|---|
| 实验 | D-42/43/46/48/49/51/53 各实验 |
| 患者模型 | 哪个模型/如何采样 |
| 医生模型 | 哪个模型 |
| 诊断判官 | 哪个模型、几个 reps、温度 |
| 病因判官（若用） | 哪个模型、可靠性（κ 或一致性） |
| 调用次数 | 各实验实际 API 调用数 |
| 采样种子 | 各 seed 值 |
| 病例构建 | 模板数 / 每模板病例数 / 标注方式 / criterion_source 溯源 |
| 池来源 | 398 深度池与 5,049 广度池各自怎么来 |

**判官可靠性数据必须补**：κ 或判等一致率（D-46/49 用的是 qwen-max 3 reps + qwen-plus 判等，把 reps 间一致率算出来）。这是审稿人明确要求「更应该保留」的。

### 交付物

- `docs/experiment_setup_ledger.md`（论文侧据此写回正文/附录，正文至少留指针）。

---

## Task C：统计稳健性（P1）

### 为什么

审稿人 W5：McNemar 假设病例独立，但 398 例由模板化生成，同模板内错误可能相关；eating 亚组 n=33 报 +23.3pp 应带区间；广度池只报 seed 42 单种子。

### 做法

1. **模板 cluster 稳健性**：以「模板 ID」为 cluster，cluster bootstrap（重抽样模板）重算 G1 open vs leading 的 52:3 配对差，报告 cluster-robust 的 p 与区间。
2. **亚组区间**：substance/eating/behavioral 三类的效应量各带 95% CI（尤其 eating n=33）。
3. **广度池多种子**：G3 1,000 抽样换 seed 123 / 2024 重跑（复用 D-49 harness，只改 seed），报告 +13.50pp 是否跨种子稳健。

### 交付物

- 上述三组数字并入 `docs/d55_*_results.md` 或单独 `outputs/d55_robustness/`。

---

## 铁律（不许违反）

1. **主数字一律不改**：+12.56 / −0.62 / +13.50 / 0.125628 / 剂量表 / 84% 单 fact 冗余——这些是 D-49/D-51/D-53 已验收的数字，本单只补证据不重算主数字。
2. **五臂数据主控已锁死**（供 Task B 与论文侧报告 W4 用，执行侧可落盘正式化但不许改值）：
   - G1：open 0.9849 / leading 0.8593 / normalizing 0.9765 / multi_barreled 0.9799 / back_chunk 0.9874
   - G2：open 0.9244 / leading 0.9306 / normalizing 0.9284 / multi_barreled 0.9333 / back_chunk 0.9289
3. **Callon 复现不调参**：held-out 原则，复现失败如实报，绝不改 disclosure function 凑锚数字。
4. 坏结果全量落盘：复现失败、cluster 不稳、多种子不稳健——都要如实写，这是审稿返修的诚实底线。

---

## 验收标准

- Task A：Callon 复现方向 + 量级 + 零模拟下界，判定「复现成功/失败」有明确依据，失败也如实报。
- Task B：ledger 覆盖全部实验、判官 κ 补齐、可被论文侧直接引用。
- Task C：cluster bootstrap p/CI、三亚组 CI、多种子结果齐全。

> 依赖：无（Task A/C 复用现有 harness 与落盘；Task B 纯整理）。与 D-56（论文侧整合返修）的关系：D-56 依赖本单的 Callon 结果（决定 §4.1 怎么改）与实验设置清单（写回附录）。
