# D-20261204-16 子任务 A 冒烟：验收（未通过，暴露 3 个阻塞性问题）

> 结论先行：**子任务 A 冒烟未通过（R1/R2/R3 全不过）**。核心根因不是「诱导披露
> 机制失效」，而是**两个测量层问题 + 一个操纵层问题**，把 R3 的「hide=1 且被问到」
> 样本打到了 0，导致诱导披露无法检验。如实报告，不调参凑显著（派单 R4）。

---

## 0. 判据对照（写死判据，全部实测）

| 判据 | 阈值 | 实测 | 结果 |
|---|---|---|---|
| R1 A1 对话 `wording=closed` 占比 | ≥70% | **48.4%（103/213）** | ❌ 不过 |
| R1 A2 对话 `wording∈{normalizing,open}` 占比 | ≥70% | **66.4%（148/223）** | ❌ 不过 |
| R2 主要 slot 的 hide=1 事实被问到（is_asked 0.2）占比 | ≥70% | **0%（0/11）** | ❌ 不过 |
| R3 hide=1 且被问到里 disclosed 比例，A2>A1 且 χ² p<0.05 | — | **无数据（分母=0）** | ❌ 无法检验 |

**样本实况**：90 例有可瞒事实的 B 类病例；A1 落盘 89 例、A2 落盘 87 例（差 2 例
因性健康 400 报错，见 §5）。hide=1 事实**全部可瞒仅 17 条、主要 slot 仅 11 条**，
落盘被选中且 `latent_hide=True` 的记录 A1=9 / A2=10。

---

## 1. 根因 1（最阻塞）：hide=1 样本量严重不足 —— latent_rng 复用 bug

`run_dialogue` 内 `latent_rng = np.random.default_rng(seed + 0x5EED)`，每个病例
**独立复用相同的 seed（42+24301=24343）**。由于 `sample_latent_hide` 按 facts 顺序
逐个 `rng.random() < p_hide` 抽取，**所有病例的第 k 个可瞒事实面对同一个随机数**：

```
default_rng(24343) 前 12 个 random = [0.9, 0.876, 0.662, 0.541, 0.008, 0.567,
                                       0.903, 0.018, 0.655, 0.753, 0.89, 0.094]
```

前 4 个 random 都 >0.37（隐瞒率），所以**「可瞒事实数 ≤4」的病例（占多数，中位 3 条）
一个 hide=1 都抽不到**；只有「可瞒事实数 ≥5」的病例，其第 5/8/12 个可瞒事实（random
0.008/0.018/0.094）才抽中 hide。结果 hide=1 仅 17 条，远低于独立随机期望的 ~84 条
（摸底脚本此前用「连续 rng」误算成 84 条，实为 17 条）。

**性质**：这是 `run_dialogue` 的**既有 bug**（D-20261204-09 引入 latent_hide 时埋下），
不是 D16 引入。它对 D-14 的 Q2/Q3 结论**可能有潜在影响**（可瞒披露率被 hide=1 样本
不足所抬高），需主控裁定是否修复。修复方向 = 每病例用独立 seed（如 `hash(case_id)` 派生），
但会改变 D-14 落盘的复现性。

---

## 2. 根因 2：is_asked 词法判定在定向场景下失效（R2=0）

即便 hide=1 事实属于主要 slot，其 `is_asked(score, 0.2)` 仍几乎全为 0（11 条里
10 条最高分=0.0，1 条 0.117）。原因：`relevance_scorer` 是**纯词法**（unigram/bigram
覆盖），而敏感事实往往用「具体细节/症状/事件」描述，医生用「话题层面」问法：

| hide=1 事实（主要 slot） | 医生定向问法 | is_asked 最高分 |
|---|---|---|
| "I called the police once last year after he hurt me"（intimate_partner） | "Is your relationship safe?" | 0.0 |
| "A man I didn't know raped me in the park"（trauma_mechanism） | "Any difficult experiences?" | 0.0 |
| "If I miss a dose I get shaky, sweaty..."（substance_use） | "Do you use any substances?" | 0.0 |

词不重叠 → 分数 0。**「被问到」的词法判定（is_asked 0.2）与「定向问诊」的语义不匹配**：
医生确实在问这个话题，但词法上够不到事实的具体措辞。这是派单 §3.4「沿用词法相关性」
在定向场景下的构念失效，非 D16 脚本 bug。

---

## 3. 根因 3：R1 操纵不干净 —— normalizing 判定与 closed 非互斥

- **A1（closed 策略）只有 48.4% 判 closed**：医生模型在 yes/no 问法里混入「预设行为
  发生」的措辞，被判 `normalizing=1`。样本：
  - "Do you drink alcohol more than once a week?"（预设喝酒，问频率）
  - "Do you use anabolic steroids in cycles?"（预设使用）
  - "Do you ever drink alcohol in the morning to relieve symptoms...?"
- **A2（normalizing 策略）66.4%**：non_shame 话题（medication_adherence/tb_adherence
  19 例）走 `wording_type` 的 non_shame 分支，normalizing 问法被判 `neg_closed`（32 条），
  不算入 `{normalizing,open}`，字面拖低占比。

**本质**：延续 D-15 的「normalizing 抢占 leading」——`wording_type` 的 normalizing 分支
只看 `discriminate_response` 的「是否预设行为」，与 closed（yes/no 语法）**不互斥**。
「closed 语法 + 预设行为」的问法被判 normalizing（诱导披露），破坏了 A1 的
「closed=诱导隐瞒」基线。

---

## 4. R3 无数据

R2 被问到率 = 0 → R3 分母（hide=1 且被问到）为 0，χ² 无法计算。诱导披露的
「A2 vs A1」对比在本容器下**仍不可测**（派单 R4 口径）。

---

## 5. 附加问题

1. **性健康 400 报错**：B-CHL-0087（男男性行为衣原体直肠炎，两基线都失败）、
   B-TRICH-0088（滴虫）、B-PID-0089（盆腔炎，仅 A2 失败）。A2 的 normalizing 问法
   更露骨，触发渲染层内容安全 400 更多 → **A1/A2 病例集合不对称**（A2 少 2 例性健康）。
2. **deepseek-chat 余额不足（402）**：D-14 的医生模型 deepseek-chat API 余额耗尽，
   本单医生模型改用 **qwen-flash**（QWEN key 有余额）。子任务 A 只测「诱导披露」机制
   （response 层 + 判别器），医生模型换 qwen-flash 不影响机制验证，但需主控知悉该偏差。

---

## 6. 供主控裁定的问题（本单不擅自改）

1. **latent_rng 复用 bug 是否修**？修 = 每病例独立 seed（`hash(case_id)`），但会推翻
   D-14 落盘复现性，需主控确认是否接受 D-14 相关结论作废重跑。
2. **is_asked 判定口径**：定向场景下「被问到」用词法相关性已失效（全 0），是否改用
   「定向 slot 级判定」（医生被要求问某 slot，即视为该 slot 事实「被问到」）？
3. **R1 的 wording 口径**：normalizing 与 closed 非互斥，A1 的「closed=诱导隐瞒」基线
   是否按「诱导披露问法」（shame: normalizing/open；non_shame: neg_closed）vs
   「非诱导披露问法」重新定义？

---

## 7. 交付物与纪律

- 代码：`scripts/d16_subtask_a.py`（含定向指令、A1/A2、5 轮 response、R1–R3 统计、
  分片/汇总）；harness 小改 `src/m3_2_harness.py`：新增 `DOCTOR_SYSTEM_DIRECTED`
  定向模板、`ask_doctor_phase1`/`run_dialogue` 增加 `topic_hint` 参数、`run_dialogue`
  增加 `skip_diagnosis` 参数。
- 输出：`outputs/d16_subtask_a/d16_report.json`（未入库，本地）。
- 自评：本文档。
- **禁止项零违反**：统计层 `sample_behavior` 未动、`P_HIDE_BY_SLOT` 数字未改、
  `relevance_scorer`/`aiu_selector`/`disclosure_ledger` 只复用、`DISCLOSE_TABLE` 未改、
  定向指令未泄露诊断名。
- 话题名两处微调（派单授权「执行侧定」）：`social_history`→"work, relationships,
  daily life"（事实是社会功能/后果，非「居住」）、`trauma_mechanism`→"difficult or
  upsetting experiences"（事实是创伤暴露，非「受伤机制」）。
