# 派单：补 judge 维度（D-115 glm-4-plus + D-116 gpt-4o）

## 背景与对称性目标

主表 Table 3 的 Panel (b) 要覆盖「同一 398 例 G1，换评分链路里的模型，主效应 +35.93 是否稳定」。三个模型角色最终对称如下：

| 角色 | 主模型 | 已替换（已落盘） | 待补（本次/之前派单） |
|---|---|---|---|
| **judge（诊断判官）** | qwen-max | qwen-plus、deepseek-chat | **glm-4-plus（D-115）、gpt-4o（D-116）** |
| clinician（医生） | qwen-flash | qwen-plus | deepseek-chat（D-113） |
| patient（病人） | qwen-flash | deepseek-chat | qwen-plus（D-114） |

本次补 **judge 维度**：在 qwen-plus（同厂商）、deepseek-chat（跨厂商）之外，再补 **glm-4-plus**（智谱，第三家厂商）与 **gpt-4o**（OpenAI，第四家厂商）。判官维度最终覆盖 4 家厂商，这是整条评分链路里最核心、最有说服力的一环。

---

## 关键口径（必须严格遵守）

1. **「换判官」换的是「生成诊断」的模型**：脚本里 `call_diag_model(judge_client, text, judge_model)` 这一步——用 `judge_client`（qwen-plus / deepseek-chat / glm-4-plus / gpt-4o）根据 evidence_text 生成诊断结论。
2. **判等层固定 qwen-plus，不随判官变**：`call_judge_disease(client, pred, gold)` 内部硬编码 `model="qwen-plus"`（`scripts/d47_anchor_synthesis.py:747`），只负责「判诊断是否等于金标准」。所以唯一变量是「生成诊断的模型」，与主判官 qwen-max 完全对称隔离。
3. **复用 evidence_text，不重新生成对话**：直接复用 D-64（open 臂）与 D-65（leading 臂）落盘的 `evidence_text`，只换判官重打分。成本最低，且严格隔离变量（对话内容一字不动）。
4. **铁律（数字红线）**：所有数字必须从落盘 jsonl **逐例重算**，零手填、零编造。口径与主表 Panel (b) 现有行完全一致：`majority` 二值（`majority_correct`）、Δ=(b−c)/N、McNemar 精确双侧 p。判官参数与现有判官一致：`temperature=0.7`、`max_tokens=120`、`N_REPS=3`。

---

## 数据源准备（跑之前先解压）

evidence_text 源在 data 目录的归档里，需先解压到 outputs/（d68 脚本按 `outputs/d64_main_rerun`、`outputs/d65_leading_rerun` 路径读取）：

```bash
tar -xzf data/d64_main_rerun.tar.gz     # → outputs/d64_main_rerun/g1/open/dialogues_s*.jsonl（含 evidence_text + diagnosis）
tar -xzf data/d65_leading_rerun.tar.gz  # → outputs/d65_leading_rerun/g1/leading/dialogues_s*.jsonl
```

确认：`dialogues_s*.jsonl` 每行含 `evidence_text` 与 `diagnosis` 字段（已核验在位）。

---

## 实验 1（D-115）：judge → glm-4-plus

**目标**：把诊断判官换成智谱 **glm-4-plus**（第三家厂商），复用 D-64/D-65 evidence_text 重打分，验证 +35.93 方向与断点是否稳定。判等层固定 qwen-plus。

**脚本**：复制 `scripts/d68_replication_rerun.py` → `scripts/d115_glm_judge.py`，改 3 处：

1. import 行加 `_glm_client`：
   ```python
   from src.m3_2_harness import MAX_TURNS, _deepseek_client, _glm_client, _qwen_client, run_dialogue
   ```
2. `JUDGES` 加 glm（第 64–67 行）：
   ```python
   JUDGES = {
       "glm-4-plus": {"client": _glm_client, "model": "glm-4-plus"},
   }
   ```
   （可只留 glm，也可保留 qwen-plus / deepseek-chat；`--judge glm-4-plus` 只跑 glm 那一路。）
3. 第 55 行 `OUTDIR = "outputs/d68_replication"` → `OUTDIR = "outputs/d115_glm_judge"`（避免覆盖 D-68 现有数据）。

**环境变量**：`GLM_API_KEY`（智谱 bigmodel；`_glm_client` 已用默认 base_url `https://open.bigmodel.cn/api/paas/v4`，无需另设 `GLM_BASE_URL`）。

**跑法**（Task C，judge=glm-4-plus，open/leading 各 8 shard）：

```bash
for arm in open leading; do
  for shard in 0 1 2 3 4 5 6 7; do
    python scripts/d115_glm_judge.py --task c --judge glm-4-plus --arm $arm --shard $shard --n-shards 8
  done
done
python scripts/d115_glm_judge.py --analyze
```

**落盘**：`outputs/d115_glm_judge/multijudge/glm-4-plus/{open,leading}/judge_s*.jsonl`

---

## 实验 2（D-116）：judge → gpt-4o（电脑端 + VPN）

**目标**：把诊断判官换成 OpenAI **gpt-4o**（第四家厂商）。⚠️ **本实验必须在电脑端跑**：沙箱/手机端无 VPN，连不上 OpenAI 官方 API。

**脚本**：复制 `scripts/d68_replication_rerun.py` → `scripts/d116_gpt_judge.py`，改 3 处：

1. 加 OpenAI client（harness 里没有现成的 `_openai_client`，在脚本内补一个）：
   ```python
   def _openai_client():
       key = os.getenv("OPENAI_API_KEY")
       if not key:
           raise RuntimeError("缺少 OPENAI_API_KEY")
       base_url = os.getenv("OPENAI_BASE_URL") or "https://api.openai.com/v1"
       return OpenAI(api_key=key, base_url=base_url)
   ```
   （`OpenAI` 已在脚本顶部 `from openai import OpenAI` 导入，或从 `src.m3_2_harness` 里 import。）
2. `JUDGES` 加 gpt（第 64–67 行）：
   ```python
   JUDGES = {
       "gpt-4o": {"client": _openai_client, "model": "gpt-4o"},
   }
   ```
   **模型名说明**：默认 `gpt-4o`；执行者可按账号可用配额换成同档通用对话模型（如 `gpt-4.1`），但必须保持「通用对话 + 支持 `temperature`/`max_tokens`」与其它判官同档，并在交付时**明确写清最终用的模型名**。
3. 第 55 行 `OUTDIR = "outputs/d68_replication"` → `OUTDIR = "outputs/d116_gpt_judge"`。

**环境变量**：`OPENAI_API_KEY`（OpenAI 官方），**需 VPN / 科学上网**。`OPENAI_BASE_URL` 可选，默认官方端点。

**跑法**（同 D-115，Task C judge=gpt-4o）：

```bash
for arm in open leading; do
  for shard in 0 1 2 3 4 5 6 7; do
    python scripts/d116_gpt_judge.py --task c --judge gpt-4o --arm $arm --shard $shard --n-shards 8
  done
done
python scripts/d116_gpt_judge.py --analyze
```

**落盘**：`outputs/d116_gpt_judge/multijudge/gpt-4o/{open,leading}/judge_s*.jsonl`

---

## 交付物（返回给我）

对每个实验，按以下格式返回（数字精确到 4 位小数 / 科学计数法）：

```
D-115 judge→glm-4-plus（判等层=qwen-plus，复用 D-64/D-65 evidence_text）
  G1 open acc=____ (n=398)  leading acc=____ (n=398)
  Δ=+____  b:c=____:____  p=____

D-116 judge→gpt-4o（最终模型名=____，判等层=qwen-plus）
  G1 open acc=____ (n=398)  leading acc=____ (n=398)
  Δ=+____  b:c=____:____  p=____
```

连同落盘 jsonl / 汇总 json 路径一并返回。我会据此把数字写进主表 Panel (b)，并核对 Δ 与 b:c 的算术自洽（Δ 应等于 (b−c)/N×100）。

---

## 最终 Panel (b) 预期矩阵（本轮补完后）

| Switched role | 模型 | 厂商 | 状态 |
|---|---|---|---|
| judge → qwen-plus | qwen-plus | 阿里 | ✅ 已落盘 |
| judge → deepseek-chat | deepseek-chat | 深度求索 | ✅ 已落盘 |
| judge → glm-4-plus | glm-4-plus | 智谱 | ⏳ D-115 |
| judge → gpt-4o | gpt-4o | OpenAI | ⏳ D-116（电脑端 VPN） |
| clinician → qwen-plus | qwen-plus | 阿里 | ✅ 已落盘 |
| clinician → deepseek-chat | deepseek-chat | 深度求索 | ⏳ D-113 |
| patient → deepseek-chat | deepseek-chat | 深度求索 | ✅ 已落盘 |
| patient → qwen-plus | qwen-plus | 阿里 | ⏳ D-114 |

判官维度 4 家厂商、clinician/patient 各 2 个替代，三个角色对称；判官作为核心评分环节覆盖最全。
