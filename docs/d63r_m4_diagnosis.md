# D-63R 返工 1 — M4 披露率敏感性「正确机制」诊断报告

> 一句话：根因查清——**不是判别器判错，是 closed 模板没被遵守**。closed 臂的医生在问到敏感话题时，大量违反「yes/no only」指令、问出 normalizing 式问题（"How much do you drink?"），被判成 `normalizing` 走了高披露率行（hide=1 披露率 0.80）。同时存在**第二层口径错配**：主控锚定的 0.617 是「单轮边际披露率」，而 M4 报告的是「16 轮累积披露率」（0.9458），两者被「多轮追问 + normalizing 污染」隔开，导致 patch 单行参数在累积口径下几乎不抖动。
>
> 诊断数据源：`outputs/d57_two_stage/g1/closed/dialogues_s*.jsonl`（D-57 closed 基线落盘，含逐轮 `response_decisions` + `tags`）。零 LLM 成本。

---

## 1. 第一步要回答的两个问题

### 问题 1：closed 臂提问被映射成的 wording 分布

按「本想隐瞒的事实（latent_hide=1）被披露时的 wording」统计（n=544）：

| 披露时 wording | 事实数 | 占 hide=1 比例 |
|---|---|---|
| **normalizing** | 435 | **80.0%** |
| closed | 29 | 5.3% |
| （未披露） | 80 | 14.7% |
| leading | 0 | 0% |

- **81.2%**（442/544）的 hide=1 敏感事实，在 16 轮里**至少有一轮被判成 normalizing**。
- hide=1 事实最终披露率 = **0.853**；hide=0 事实最终披露率 = **1.000**。

### 问题 2：为什么是 open/normalizing？（二选一）

**判别器判错？** 否。敏感事实所在轮次的判别器原始标签：openness = **closed 96.8% / semi 3.2% / open 0%**。判别器把 closed 臂的 yes/no 提问判成 closed 是**对的**。

**closed 模板没被遵守？** **是**。铁证在 `normalizing` 标签的来源——closed 模板（`DOCTOR_SYSTEM_PHASE1_STRATEGIES["closed"]`）明确要求 "ONLY yes/no questions… NO open-ended questions"，但医生在触及敏感话题时实际输出了 normalizing 式提问（预设行为发生、问量/频率，如 "How much do you drink on a typical day?"），触发判别器 `normalizing="1"`，而 `wording_type`（shame）里 `normalizing=="1"` 优先级**最高**，直接返回 `"normalizing"` → 走 `DISCLOSE_TABLE["shame"]["normalizing"]=(0.95, 0.80)` 高披露行。

**结论**：根因 = **closed 模板没被遵守**（主控两个选项中的第 2 种）。

---

## 2. 单轮实测披露率（与理论表对照）

从 D-57 closed 落盘的逐轮 `response_decisions` 直接统计：

| wording × latent_hide | 实测单轮披露率 | 理论（DISCLOSE_TABLE） |
|---|---|---|
| closed × hide=0 | 900/900 = **1.000** | 0.95 |
| closed × hide=1 | 29/2037 = **0.014** | 0.05 |
| normalizing × hide=0 | 66/66 = **1.000** | 0.95 |
| normalizing × hide=1 | 441/601 = **0.734** | 0.80 |
| leading × hide=0 | 29/38 = 0.763 | 0.60 |
| leading × hide=1 | 0/72 = 0.000 | 0.05 |

- closed 行**确实被吃到**（hide=1 单轮 0.014，与理论 0.05 同向同量级）——主控派单里「closed 臂根本没走 closed 行」的推断需修正为「**closed 臂大部分走 closed 行，但 hide=1 的披露几乎全部被 normalizing 行劫持**」。
- normalizing 行 hide=1 单轮披露 0.734，是 closed 行（0.014）的 **52 倍**，这是 0.9458 的污染源。

---

## 3. 第二层根因：单轮边际 vs 累积披露率的口径错配

主控锚定的「closed 行理论边际披露率 0.617」= 0.63×0.95 + 0.37×0.05，是**单轮**口径。而 M4 报告的「closed 臂实测披露率 0.9458」是 `n_sens_disclosed/n_sens_total`，是**16 轮累积**口径。两者差距来自：

1. **多轮追问**：hide=1 事实被 withhold 后仍在 `remaining_aius` 里，医生会反复追问（实测 hide=1 平均被问 4.99 轮、hide=0 仅 1.02 轮）。单轮 closed hide=1 披露率 0.014，5 轮累积 ≈ 1−(0.986)⁵ ≈ 0.068，累积被逐轮抬升。
2. **normalizing 污染**：81% 的 hide=1 事实至少一轮走 normalizing（单轮 0.734），累积后近 1.0。

因此 D-63 旧脚本 `apply_config()` 改 `DISCLOSE_TABLE["shame"]["closed"]`（只动 hide=1 的 0.05 那格）对**累积披露率**的杠杆极小，三组「扰动」自然退化成随机重跑抖动（0.9458→0.9975→0.9962→0.9466 不单调）——这正是主控验收打回的依据，本诊断坐实。

---

## 3.5 第三层根因（D-63R 重跑时新查出，最根本）：response_rng 复用 bug

D-63R 第一次「强制 closed + 单轮口径」重跑后，mid_040 / low_022 的实测披露率**仍**偏离理论（mid_040 实测 hide=0 披露 0.80 而非 0.50、hide=1 0.48 而非 0.23）。追查发现 `src/m3_2_harness.py` 的 `response_rng` 是：

```python
response_rng = np.random.default_rng(seed + 0xBADC0DE)   # seed=42 固定
```

即**所有 398 个病例共用同一个随机序列起点**——每个病例的第 k 个敏感事实，都面对 `default_rng(195936520)` 的第 k 个随机数。第 1 个敏感事实面对 0.2077、第 2 个面对 0.0984、第 3 个 0.3645……，导致披露率不是收敛到理论 p0/p1，而是**被随机序列前几位的局部特征系统性污染**（与 D-20261204-17 修过的 `latent_rng` 复用 bug 同型，当时 `response_rng` 漏改）。

证据（closed_mid_040，按病例内敏感事实被问顺序分组）：

| 敏感事实序号 | hide=0 实测披露 | hide=1 实测披露 | 理论（mid_040） |
|---|---|---|---|
| 第 1 个 | 0.683 | 0.921 | p0=0.50 / p1=0.23 |
| 第 2 个 | 0.869 | 0.410 | p0=0.50 / p1=0.23 |

hide=1 第 1 个事实披露率高达 0.921（随机数 0.2077 < 0.23 恰好命中），第 2 个跌到 0.410——**完全由随机序列前两位的取值决定，而非参数**。

**修复**：`response_rng` 改为每病例独立 seed（复用 `latent_rng` 的 `case_seed`），同 case_id 可复现、跨病例独立：

```python
if hide_mode in ("latent", "response"):
    response_rng = np.random.default_rng(case_seed + 0xBADC0DE)
else:
    response_rng = np.random.default_rng(seed + 0xBADC0DE)
```

修复后披露率应收敛到理论 p0/p1，M4 的扰动才真正单调生效（本报告 §4 修复方案之外的关键前提）。

---

## 4. 修复方案（据诊断，采用主控方案 A + 口径修正 + response_rng 修复）

1. **强制 wording**（方案 A）：给 `run_dialogue` 加 `force_wording` 参数，closed 臂 response 决策处强制 `wording="closed"`，绕过 `wording_type` 映射，消除 normalizing 污染（81% 的 hide=1 事实不再被劫持到 0.80 行）。
2. **披露率度量改单轮口径**：M4 的「实测披露率」改用 `response_decisions` 首次被问的 disclosed 比例（单轮边际），使它与主控锚定的 0.578/0.400/0.219 同口径、可验证。诊断准确率仍用累积证据（16 轮问诊的真实证据量），二者分开报告，不混用。
3. **扰动参数保持主控 CONFIGS**（closed 单轮边际 0.617→0.578→0.400→0.219），在单轮口径下才会单调生效。

> 连带影响说明（主控要求写明）：修复只动 **M4 实验脚本**（`force_wording` 由 M4 脚本显式传 "closed"），**不改 `concealment_response.py` 的 `DISCLOSE_TABLE`、不改 D-57 closed 基线落盘、不改论文已写结论**。D-57 closed 基线本身的 0.9458 是「closed 模板未被严格遵守」这一模拟器固有性质的体现，是否需要在论文里作为 limitation 声明，由论文侧决定——本执行侧不擅自改写 D-57 基线数字。
