# D-124 —— gpt-4o clinician leading 臂定性转录检查

> 类型：执行侧（定性分析，主实验**不重跑**，只补转录落盘 + 逐字读）
> 依赖：D-118 clinician backbone→gpt-4o（`scripts/d118_clinician_gpt.py`，落盘 `data/d118_d120_gpt.tar.gz`）、D-64 open / D-65 leading 基线
> 目的：v6 审稿建议 5——「补 gpt-4o clinician 定性转录检查，统一"量级稳健"表述」。现在 §5.5 只把 gpt-4o 标成 outlier（leading 塌到 0.18、差距拉到 +80.90），**没解释为什么**。本单把原因查出来，让"量级稳健"的表述有据可依。

---

## 一、为什么跑（问题定位）

§5.5 的 clinician backbone 换 gpt-4o 时出现一个 2.3× 的 outlier（主控已从落盘逐例重算确认）：

| clinician backbone | open acc | leading acc | Δ (b:c, p) |
|---|---|---|---|
| qwen-flash（基线，D-64/D-65） | 0.9950 | 0.6357 | +35.93 (144:1, 6.5e-42) |
| **gpt-4o（D-118）** | **0.9874** | **0.1784** | **+80.90 (322:0, 2.3e-97)** |

**关键量化线索（主控已逐例重算，零编造）**：leading 臂的敏感史披露率

| clinician | leading 臂披露率 |
|---|---|
| qwen-flash | 44.13%（673/1525） |
| **gpt-4o** | **11.80%（180/1525）** ← 只有 qwen 的 1/3.7 |

也就是说，gpt-4o 当 clinician 时，leading 臂里 PhrSim 患者的敏感史披露率**暴跌到 11.8%**（远低于 qwen 的 44.1%），诊断因此几乎全错（0.1784）。**问题不在判官，在 clinician 问出来的问题让患者披露得更少。**

这里有个必须查清的机制疑点：`force_wording={"shame":"leading"}` 是传给 simulator 的 lookup key，**理论上与 clinician 是哪个模型无关**——但实测两个 clinician 的披露率差 3.7 倍。说明披露并不只由 `force_wording` 标签决定，还受 doctor 实际问的问题内容影响（问到了哪些 slot、问了几轮、措辞是否真 leading）。这正是本单要定性查清的东西。

---

## 二、已知的机制背景（供分析时对照）

- 落盘数据源：`data/p2self_d48_deep.json`（G1 深度池，398 例）。
- `run_dialogue(..., force_wording={"shame":"leading"}, hide_mode=默认 per_turn, ablate_rules=True)`：在 per_turn + ablate_rules 机制下，隐瞒=纯随机（close→avoid / strong→deny 编造规则已关），问法只影响统计层"说多少"，逐轮追问会磨穿（累计披露 1−0.37ⁿ）。
- `doctor_temperature=0.0`：gpt-4o clinician 是确定性生成，理论上应遵守 leading 指令。
- `_resolve_wording(force_wording, topic_type, openness, leadingness, ...)`：shame 话题强制 `leading`，非 shame 话题按原 openness/leadingness 计算。

**待查疑点**：在 `force_wording` 相同、`hide_mode` 相同、`ablate_rules=True` 相同的前提下，gpt-4o 与 qwen 的披露率为何差 3.7 倍？候选假设：

- **H1（问偏/问少）**：gpt-4o 问的问题没覆盖到敏感史 slot（跳过 substance use 相关追问、或提前终止对话），导致敏感事实根本没被问及 → 无披露。
- **H2（措辞更 leading）**：gpt-4o 的 leading 措辞比 qwen 更极端（更封闭/更否定预设），触发更强的隐瞒响应。
- **H3（轮次/覆盖差异）**：gpt-4o 问诊轮次更少或每轮问的 slot 更少，统计层"说多少"的采样次数不足。
- **H4（force_wording 未生效）**：gpt-4o 路径下 `force_wording` 没被正确解析（需对照落盘措辞标签验证）。

---

## 三、实验设置（本单只补转录，不重跑主实验）

**现状**：D-118 落盘 record 只有 `evidence_text`（最终证据列表），**没存每轮 `doctor_utt`**（医生问话原文）——所以现在无法定性。

**任务 A（先做）**：从 `run_dialogue` 返回的 `phase1["turns"]` 提取并落盘 gpt-4o clinician leading 臂的完整转录。两种取法任选其一：

- **A1（推荐，最省）**：若执行侧能访问 gpt-4o（`OPENAI_API_KEY` + ClashX 代理 `OPENAI_PROXY_URL`，见 `d118_clinician_gpt.py` 的 `_openai_client()`），改 `d118_clinician_gpt.py` task d 的落盘逻辑，把 `turns`（含 `doctor_utt` / `items_said` / `items_withheld` / `response_decisions` / `tags`）一并写进 record，重跑 `--task d --arm leading`（398 例，约 20–30 分钟）。
- **A2（不重跑）**：若 gpt-4o 不可访问，检查 `outputs/d118_clinician_gpt/` 下是否有残留的 phase1 中间落盘；若没有，退回只做定量侧写（按 slot 分解披露率，见任务 B）。

**任务 B（必做）**：定性分析，产出结论。至少覆盖：

1. 逐例对比 gpt-4o vs qwen 的 leading 臂：`n_sens_disclosed / n_sens_total` 的分布差异（不是只看均值，看是"每例都少"还是"少数例全塌"）。
2. 按 3 个 disease family（substance-use 297 / behavioral 68 / bulimia 33）分解披露率，看塌陷是否集中在某个 family。
3. 逐字读 3–5 例 gpt-4o leading 的 `doctor_utt` 全文，判定 H1–H4 哪个成立（或组合成立）。
4. 对照 qwen 同 case 的 `doctor_utt`，给出"gpt-4o 问法与 qwen 问法"的差异点（措辞、覆盖、轮次）。

---

## 四、交付物

1. **转录落盘**：`outputs/d124_gpt4o_transcript/leading/dialogues_s*.jsonl`，每行含 `case_id`、`category`、`majority_correct`、`n_sens_total`、`n_sens_disclosed`、`turns`（每轮 `doctor_utt` + `items_said` + `items_withheld` + `response_decisions` + `tags`）。（若走 A2 无转录，此项省略）
2. **结果文档**：`docs/d124_gpt4o_transcript_results.md`，含：
   - 披露率逐例分布 + 按 family 分解；
   - 3–5 例代表性转录（gpt-4o leading 的 doctor_utt 全文 + 患者回应 + 披露判定），并附 qwen 同 case 对照；
   - H1–H4 的裁决结论（哪个成立，或组合）。
3. **打包**：`data/d124_gpt4o_transcript.tar.gz`。

---

## 五、成本

| 项 | 规模 | 估计 |
|---|---|---|
| 任务 A1（重跑转录落盘，可选） | 398 例 × 1 臂 | ~20–30 分钟 |
| 任务 B（定性读 + 侧写） | 纯分析 | 人工/脚本 1–2 小时 |

---

## 六、红线（自检）

- 数字逐例从落盘 jsonl 重算，零编造零改动
- 病例、`DISCLOSE_TABLE`、判据标注**零改动**
- **主实验不重跑**：open/leading 主基线（D-64/D-65）与主表数字（+35.93 等）**零改动**；本单只补 gpt-4o 转录落盘 + 定性读
- 若重跑 D-118 leading 臂只为提转录，**不得改动** `force_wording`、`hide_mode`、`seed`、`doctor_temperature` 等任何影响结果的参数（否则转录与已验收的 0.1784/11.80% 对不上）

---

## 七、写回（执行侧完成后，主控负责）

拿到定性结论后，主控把 §5.5 的 gpt-4o 从"未解释 outlier"升级为"有定性解释的 outlier"（例如：gpt-4o 的 leading 问法导致敏感史披露率仅 11.8%，远低于 qwen 的 44.1%，故其 leading 臂塌陷是措辞极端化而非模型能力差异），统一"量级稳健"表述。
