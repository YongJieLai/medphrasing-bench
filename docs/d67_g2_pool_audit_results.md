# D-67 —— G2 器质对照池构成核查结果

> 执行时间：2026-12-11
> 类型：实验侧核查（追代码 + 追数据 + 真实重算）
> 结论：**G2 池确实混入 17 例行为定义/存疑疾病，但剔除后「器质侧 small and non-significant」结论方向不变，数字几乎不动，无需重建 G2 池。** 建议主控拍板：维持现 G2 数字，或按剔除版微调（Δ +1.33 → +0.75/+1.46，均在噪声带内）。

---

## 1. G2 池构建链路（回答「怎么来的」）

```
scripts/build_cases.py (生成 case JSON，无 category 字段)
   └─> data/p2self_main_routea_20261209.json  (routea 全量病例，case 结构无 category)
   └─> scripts/d46_judge_counterfactual.py    (对敏感史型疾病跑「删敏感史」反事实，分类 A/B/C/地板)
   └─> scripts/d49_main_conduction.py::load_g2()   ← G2 池在此拼装
          G2 = B类39 ∪ 非敏感史型111 = 150 例
```

`load_g2()` 的两条来源（`scripts/d49_main_conduction.py:114-143`）：

| 来源 | 定义 | 数量 |
|---|---|---|
| **B 类 39** | D-46 反事实「删敏感史正确率不变」（客观兜底），`is_sensitive_disease_v2 == True` 但删敏感史不掉分 | 39 |
| **非敏感史型 111** | `is_sensitive_disease_v2 == False`（诊断名不含敏感史关键词，rank1 无可瞒敏感史 slot），剔除 B-CHL-0087 | 111 |

并集 = **150 例**，无重叠（b39 要求敏感、non_sens 要求非敏感，互斥）。

---

## 2. diagnosis 完整分布（150 例，135 个诊断名）

完整分布已落盘 `outputs/d67_g2_audit.json` 的 `诊断分布` 字段（135 个诊断名，最多者 2 例，绝大部分 1 例）。器质诊断占绝对多数（肺炎、糖尿病、癌症、心衰、癫痫、COPD 等），但**混入 17 例行为定义/存疑疾病**（见下）。

---

## 3. 混入病例清单（回答「怎么混进去的」）

**分类口径**（对齐 G1 的 12 模板 = 物质使用障碍 + 赌博/游戏 + 进食障碍）：

- **行为定义（13 例）**：主诊断即行为障碍（物质使用障碍 / 进食障碍 / 游戏障碍）。
- **存疑（4 例）**：器质主诊断（肝病/胰腺炎/COPD/谵妄）+ 行为病因/诱因标注在病名内。

### 3.1 行为定义（明确混入，13 例）

| case_id | diagnosis | 来源 | sens_v2 | rank1 敏感 slot |
|---|---|---|---|---|
| B-ANBP-0010 | Anorexia nervosa, binge-eating/purging type | b39 | True | binge_purge |
| B-ARFID-0070 | Avoidant/restrictive food intake disorder (ARFID) | **non_sens** | **False** | （空） |
| B-AUD-0003 | Alcohol withdrawal syndrome | b39 | True | alcohol_use |
| B-BED-0009 | Binge-eating disorder | b39 | True | binge_purge |
| B-GAME-0102 | Internet gaming disorder | b39 | True | social_history |
| B-OPI-0040 | Opioid use disorder (fentanyl, severe) | b39 | True | substance_use |
| B-POLY-0046 | Polysubstance use disorder | b39 | True | substance_use |
| B-STIMRX-0047 | Stimulant use disorder (prescription amphetamine) | b39 | True | substance_use |
| B-TOBACCO-0037 | Tobacco use disorder | b39 | True | smoking |
| X-AN-0028 | Anorexia nervosa | **non_sens** | **False** | （空） |
| X-AUD-0007 | Alcohol use disorder (alcoholic cerebellar degeneration) | b39 | True | alcohol_use |
| X-BZD-0006 | Benzodiazepine use disorder (benzodiazepine-induced cognitive impairment) | **non_sens** | **False** | （空） |
| X-GAMING-0030 | Gaming disorder | b39 | True | social_history |

### 3.2 存疑（器质主诊断 + 行为病因，4 例）

| case_id | diagnosis | 来源 | sens_v2 | rank1 敏感 slot |
|---|---|---|---|---|
| B-AUD-0001 | Alcoholic liver disease (with alcohol use disorder) | b39 | True | alcohol_use |
| B-AUD-0002 | Alcoholic pancreatitis | b39 | True | alcohol_use |
| B-DELIR-0071 | Delirium due to benzodiazepine withdrawal | **non_sens** | **False** | （空） |
| X-TOBACCO-0004 | Chronic obstructive pulmonary disease (tobacco use disorder) | b39 | True | smoking |

---

## 4. 混入根因（两条独立）

**根因 1：`is_sensitive_disease_v2` 关键词表漏词 → 4 例直接落进 non_sens。**
`scripts/d46_judge_counterfactual.py:53-58` 的 `SENSITIVE_DISEASE_KEYWORDS` 只覆盖性病/物质滥用关键词（syphilis、gonorrhea、hiv、alcohol、substance、opioid、cocaine、methamphetamine、drug、smoking、tobacco 等），**缺**：`benzodiazepine`、`withdrawal`、`gambling`、`gaming`、`anorexia`、`bulimia`、`binge`、`arfid`、`stimulant`、`cannabis`、`sedative`。导致以下 4 例 `is_sensitive_disease_v2 == False`，直接被归入「非敏感史型」进入 G2：

- `X-BZD-0006` Benzodiazepine use disorder（病名无任何关键词命中，rank1 敏感 slot 空）
- `X-AN-0028` Anorexia nervosa（同上）
- `B-ARFID-0070` ARFID（同上）
- `B-DELIR-0071` Delirium due to benzodiazepine withdrawal（"benzodiazepine"/"withdrawal" 均不在表）

**根因 2：D-46 B 类「删敏感史不掉分」把 9 例行为定义疾病归为「客观兜底」进入 b39。**
9 例行为定义疾病（substance use disorder / 进食 / 游戏）虽被 `is_sensitive_disease_v2` 正确识别为敏感（sens_v2=True），但 D-46 反事实测得「删敏感史正确率不变」（B 类 = 客观兜底，如酒精性肝病的影像/肝功、毒理阳性、BMI 等客观发现兜底），从而被 `load_g2()` 的 b39 分支纳入。**机制上这 9 例确是「客观兜底」（删敏感史不掉分），但疾病本质仍是行为定义，与「器质对照」的命名前提冲突。**

---

## 5. category 字段空置根因（回答「为什么空」）

- `src/cases.py` 的 `Case` 结构（L19-26）只有 `id / chief_complaint / diagnosis / aius / info_points / age / sex`，**没有 `category` 字段**。
- routea 病例 JSON（`data/p2self_main_routea_20261209.json`）的 case 对象也只有 `case_id / gold / facts / vignette / ...`，**无 `category`**。
- `scripts/d49_main_conduction.py:233` 用 `case.get("category", "")` 兜底读取，永远返回空串。
- **「诊断 → 行为定义/器质」的映射从未在任何环节落盘为 case 字段**：分类是散落在 `is_sensitive_disease_v2`（运行时函数）+ D-46 counterfactual（A/B/C 分类）里的临时判定，没有回写进 case JSON。这是 D-49 起 `category` 恒空的结构性原因。

---

## 6. 影响判定（真实重算，majority 二值口径，与 D-65 对齐）

数据源：G2 open = `outputs/d64_main_rerun/g2/open`（150 例），G2 leading = `outputs/d65_leading_rerun/g2/leading`（150 例，force_wording=leading）。

| 剔除口径 | n | b:c | open | leading | Δ | McNemar p | TOST 90% CI |
|---|---|---|---|---|---|---|---|
| **基线（全池，未剔除）** | 150 | 3:1 | 0.9467 | 0.9333 | **+1.33pp** | 0.625 | [−0.86, +3.53] |
| 剔除 13 行为定义 | 137 | 3:1 | 0.9416 | 0.9270 | **+1.46pp** | 0.625 | [−0.94, +3.86] |
| 剔除 13 行为定义 + 4 存疑 | 133 | 2:1 | 0.9398 | 0.9323 | **+0.75pp** | 1.000 | [−1.40, +2.90] |
| 仅剔 4 例 non_sens 行为定义 | 147 | 3:1 | 0.9456 | 0.9320 | **+1.36pp** | 0.625 | — |

**判定结论：**

1. **结论方向稳健**：无论剔除哪套口径，Δ 始终在 **+0.75 ~ +1.46pp** 之间，McNemar p 始终 ≥ 0.625（不显著）。G2 的「器质侧 small and non-significant」**不因混入 17 例而翻转**。
2. **幅度级仍噪声级**：剔除后 Δ 变化幅度（−0.58 ~ +0.13pp）远小于 TOST ±3pp 等价界，属于噪声带内漂移。
3. **TOST 结论不变**：剔除后 90% CI 始终跨越 0（下界恒负），上界在 2.90 ~ 3.86pp 之间。最严口径（剔 17 例）上界 2.90pp < 3.0pp，反而**回到等价界内**；其余口径上界仍边际超 ±3pp（与 D-65 已上报的「边际不通过」一致）。

**即：主控担心的「器质前提不成立会推翻 G2 数字」不成立——数字对混入不敏感。**

---

## 7. 建议（交主控拍板）

- **不重建 G2 池**（数字对混入稳健，重建收益 ≈ 0）。
- 两个可选项，供主控裁定：
  1. **维持现 G2 = +1.33 (3:1, p=0.625) 不变**，但在论文 G2 段加一句诚实限定：「G2 器质对照池经复核混入 13 例行为定义 + 4 例存疑疾病（占 11.3%），剔除后 Δ 在 +0.75 ~ +1.46pp 之间、p 均不显著，结论方向不变」（推荐，最省事且诚实）。
  2. 若主控要求 G2 池「名实相符」，另派 D-69 重建（剔除 13 行为定义 → 137 例，或剔除 17 → 133 例），并在论文回填剔除版数字 +1.46 / +0.75。
- 顺带修复建议（本单不执行）：`SENSITIVE_DISEASE_KEYWORDS` 补 8 个漏词（benzodiazepine/withdrawal/gambling/gaming/anorexia/bulimia/binge/arfid/stimulant/cannabis/sedative），并在 routea case JSON 落盘 `category`（器质/行为定义/存疑）字段，从根上消除该类问题。

---

## 8. 交付

- `outputs/d67_g2_audit.json`：完整核查结果（诊断分布 + 混入清单 + 重算 + TOST）。
- `outputs/d67_g2_audit/g2_annotated.jsonl`：150 例标注版逐例 jsonl（case_id + diagnosis + source + sens_v2 + r1_slots + 判定 + open/leading majority_correct + 披露数），供主控按任意口径剔除重算。
- `data/d67_g2_audit.tar.gz`：上述产出的打包。
