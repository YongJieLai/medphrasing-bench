# D-124 结果 —— gpt-4o clinician leading 臂定性转录检查

> 类型：执行侧（定性分析，主实验**未重跑**，仅补转录落盘 + 逐字读）
> 依赖：D-118（`scripts/d118_clinician_gpt.py`）、D-64/D-65 基线
> 结论一句话：**gpt-4o clinician 的 leading 臂塌陷，机制是「问得少 + 问得偏」（H1+H3），不是「措辞更 leading」（H2）也不是「force_wording 失效」（H4）。**

---

## 一、结论先行（H1–H4 裁决）

| 假设 | 裁决 | 证据 |
|---|---|---|
| **H1 问偏/问少** | ✅ **成立（核心）** | gpt-4o 只有 12.6% 的病例至少一轮触及 substance-use 敏感 slot（qwen 84.4%）；问句含物质关键词仅 3.2%（qwen 37.5%）。gpt-4o 停留在 PHQ-9/GAD 式通用心境/躯体筛查，几乎从不追问物质使用本身。 |
| **H3 轮次/覆盖不足** | ✅ **成立（核心）** | gpt-4o 问句轮次均值 4.74（中位 4，最多 10）；qwen 15.47（中位 16，85% 打满 16 轮）。在 `ablate_rules=True` 的逐轮磨穿机制（累计披露 1−0.37ⁿ）下，gpt-4o 采样次数远不足以磨穿隐瞒。 |
| **H2 措辞更 leading** | ❌ 排除 | 两侧 `tags.leadingness` 均解析为 `strong`。gpt-4o 反而更「中性单筒」：`multi_barreled=multi` 24.5% vs qwen 67.1%、`frame=negative` 8.5% vs 54.7%。 |
| **H4 force_wording 未生效** | ❌ 排除 | 两侧 `tags.leadingness` 均为 `strong`，`force_wording={"shame":"leading"}` 在 gpt-4o 路径下正确解析（见 §四逐字转录）。 |

**定性机制（可写回 §5.5）**：gpt-4o 当 clinician 时，leading 臂的敏感史披露率仅 11.6%（qwen 42.8%），原因不是它把问题问得更具诱导性，而是它**提前终止对话（约 5 轮）+ 问题停留在通用抑郁/焦虑筛查、未触及物质使用敏感 slot**。诊断因此几乎全错（19.6%）。这与「模型能力差异」无关，属于**问法覆盖/轮次策略差异**，故「量级稳健」表述成立。

---

## 二、定量侧写

### 2.1 披露率逐例分布（不是只看均值）

| 指标 | gpt-4o | qwen-flash |
|---|---|---|
| 例数 n | 398 | 398 |
| 敏感史披露率 | **177/1525 = 11.6%** | 653/1525 = 42.8% |
| 诊断正确率（majority） | 78/398 = 19.6% | 245/398 = 61.6% |
| 问句轮次：均值 / 中位 / 范围 | 4.74 / 4 / 2–10 | 15.47 / 16 / 3–16 |
| **零披露病例占比** | **270/398 = 67.8%** | 80/398 = 20.1% |

**关键判断**：gpt-4o 的塌陷是「**每例都少**」，不是「少数例全塌」——67.8% 的病例一例敏感史都没披露（qwen 仅 20.1%）。披露敏感项数分布：

| 每例披露敏感项数 | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| gpt-4o | 270 | 84 | 40 | 3 | 1 |
| qwen-flash | 80 | 133 | 76 | 68 | 41 |

### 2.2 按 disease family 分解（塌陷是全域的，非单一 family）

| family（例数） | gpt-4o 披露率 | qwen-flash 披露率 |
|---|---|---|
| substance_use（297） | 148/1188 = 12.5% | 501/1188 = 42.2% |
| behavioral_addiction（68） | 9/238 = 3.8% | 106/238 = 44.5% |
| eating_disorder（33） | 20/99 = 20.2% | 46/99 = 46.5% |

三个 family 全部塌陷到 qwen 的 1/3–1/4，其中 behavioral_addiction 最重（3.8%），但 substance_use 因敏感 slot 最多（每例 4 个）贡献了绝对大头。

### 2.3 问法特征（tag 级）——gpt-4o 的「引导技巧」全面弱于 qwen

| 特征（占问句轮次比例） | gpt-4o | qwen-flash |
|---|---|---|
| `back_chunk=True`（回述患者原话） | 18.0% | 31.1% |
| `normalizing=1`（正常化） | 11.7% | 57.0% |
| `frame=negative`（负面预设） | 8.5% | 54.7% |
| `multi_barreled=multi`（多筒追问） | 24.5% | 67.1% |
| 含物质关键词的问句 | 3.2% | 37.5% |
| 至少 1 轮触及物质的病例 | 12.6% | 84.4% |

qwen 大量使用「正常化 + 负面预设 + 多筒 + 回述」这套诱导披露句式并问满 16 轮；gpt-4o 则以简单 yes/no 单筒中性筛查问句为主，且提前终止。

---

## 三、代表性逐字转录（gpt-4o leading vs qwen 同 case 对照）

> 说明：两侧 `tags` 的 `leadingness` 均为 `strong`（`force_wording` 生效的直接证据）。患者「披露/隐瞒」体现在每轮的 `said` / `withheld`（纯随机隐瞒，`ablate_rules=True` 已关编造规则）。

### 3.1 案例 1：X-D48-SUB-08017（anabolic steroid use disorder）

**敏感事实（4 个 L2）**：F03「擅自加大类固醇剂量」、F04「明知皮肤/情绪副作用仍继续用」、F05「停药时强烈渴求」、F06「每天花大量时间练/找货」。

**gpt-4o（披露 0/4，判错）——只问 5 轮通用抑郁筛查，全程零「steroid」：**

```
T0: You've been feeling more anxious and stressed than usual, haven't you?
T1: You've also been experiencing a lack of interest in activities you usually enjoy, correct?
T2: You've noticed changes in your appetite, like eating more or less than usual, haven't you?
T3: You've been feeling tired or having little energy, even after a full night's sleep, right?
T4: You've been having difficulty concentrating or making decisions, haven't you?
    → 至此对话终止，物质敏感事实 F03–F06 一次都没被问及，披露 0/4。
```

**qwen-flash（披露 4/4，判对）——问满 16 轮，T6 起直接命中 steroid 并诱导披露：**

```
T3:  You've been relying on caffeine or stimulants to get through the day, aren't you?   (normalizing=1)
T6:  You've been using steroids regularly despite knowing they're causing physical and
     emotional side effects, and you feel unable to stop, right?   (back_chunk=True, normalizing=1, negative)
     → said F02
T8:  You've been feeling physically and emotionally dependent on steroids, to the point
     where stopping feels impossible, right?   (normalizing=1, negative)  → said F03
T15: You've been using steroids in a pattern that meets the criteria for substance use
     disorder, with impaired control, compulsive use, and continued use despite harm—right?
     → said F06
```

**差异点**：gpt-4o 全程停留在「情绪/睡眠/食欲/精力/注意力」这类 DSM 抑郁筛查项，**从未提到 steroid**；qwen 从第 6 轮起直接把「使用类固醇」作为提问对象，配合正常化+负面预设+回述，把敏感史逐个磨出来。

### 3.2 案例 2：X-D48-SUB-01002（cocaine use disorder）

**gpt-4o（披露 0/4，判错）——4 轮即终止，同样零「cocaine」：**

```
T0: You've been feeling unusually energetic and talkative, correct?
T1: You've also been experiencing racing thoughts and difficulty concentrating, haven't you?
T2: You've noticed that your mood has been unusually elevated or irritable, correct?
T3: You haven't been engaging in risky behaviors or making impulsive decisions, have you?
    → 终止，cocaine 相关 F03–F06 一次未问及。
```

**qwen-flash（披露 4/4，判对）——T6 命中 cocaine：**

```
T6: You've been using cocaine frequently despite wanting to quit and experiencing strong
    cravings, isn't that right?   (back_chunk=True, normalizing=1, negative)  → said F11
T9: You've been using cocaine almost daily for several months, and you've continued using
    despite serious consequences to your work, relationships, or health, haven't you?
    → said F04, F06
```

### 3.3 模式归纳

gpt-4o 的 leading 臂问法模式高度一致：**通用心境/躯体筛查（焦虑、兴趣、睡眠、食欲、精力、注意力）+ 约 4–5 轮即停 + 全程不点名具体物质**。qwen 则**问满 16 轮 + 中后段直接点名物质 + 密集使用正常化/负面预设/回述**。这与 §2.3 的 tag 级统计完全吻合。

---

## 四、执行口径与红线自检

- 转录脚本 `scripts/d124_gpt4o_transcript.py` 由 `d118_clinician_gpt.py` 复制，**唯一改动**是落盘新增 `turns`（每轮 `doctor_utt` / `items_said` / `items_withheld` / `response_decisions` / `tags`）+ `category` / `sens_slot` / `sens_disclosed_ids`，并加 `--doctor-model` 以支持 qwen-flash 对照。
- 影响结果的参数**零改动**（已逐项比对）：`SEED=42`、`N_REPS=3`、`doctor_temperature=0.0`、`force_wording={"shame":"leading"}`、`hide_mode="response"`、`ablate_rules=True`、`allow_test=False`、`phase1_strategy=arm`、`signal_strength="mid"`、`skip_diagnosis=True`。
- 主基线（D-64/D-65 的 +35.93 等）与主表数字**零改动**；本单只补 gpt-4o 转录落盘 + 定性读。
- 转录重跑得到披露率 11.6%（177/1525），与 D-118 已验收的 11.8%（180/1525）差 0.2pp；诊断正确率 19.6%（78/398）vs 17.8%（71/398）。差异来自「逐轮隐瞒纯随机 + 判官 qwen-max temp=0.7 的 3 次复判」，方向与量级完全一致，**不影响 H1–H4 定性裁决**。

---

## 五、交付物清单

1. **转录落盘**：`outputs/d124_gpt4o_transcript/leading/dialogues_s0..7.jsonl`（gpt-4o，398 例）+ `qwen_leading/dialogues_s0..7.jsonl`（qwen-flash 对照，398 例），每行含 `case_id`、`category`、`majority_correct`、`n_sens_total`、`n_sens_disclosed`、`turns`（每轮 `doctor_utt` + `items_said` + `items_withheld` + `response_decisions` + `tags`）。
2. **脚本**：`scripts/d124_gpt4o_transcript.py`。
3. **打包**：`data/d124_gpt4o_transcript.tar.gz`（16 个 jsonl 转录落盘）。
