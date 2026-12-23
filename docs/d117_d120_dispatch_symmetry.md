# D-117 ~ D-120 补派单：clinician / patient 补 glm-4-plus 与 gpt-4o（三角色厂商对称）

> 目标：主表 Table 3 Panel (b) 目前 judge 维度覆盖 4 家厂商（qwen / deepseek / glm / gpt），
> 但 clinician 与 patient 维度各只有 2 家。补 4 个实验后，三个角色都覆盖 4 家厂商，完全对称。

## 一、现状（Panel b 已落盘）

| 角色 | 主模型 | 已落盘替代模型 | 厂商 | 待补 |
|---|---|---|---|---|
| judge | qwen-max | qwen-plus / deepseek-chat / glm-4-plus(D-115) / gpt-4o(D-116) | 4 家 | ✅ 齐 |
| clinician | qwen-flash | qwen-plus / deepseek-chat(D-113) | 2 家 | **glm-4-plus / gpt-4o** |
| patient | qwen-flash | deepseek-chat / qwen-plus(D-114) | 2 家 | **glm-4-plus / gpt-4o** |

## 二、本次 4 个实验

| 实验 | 角色 | 替代模型 | 厂商 | 脚本基座 | 环境 |
|---|---|---|---|---|---|
| **D-117** | clinician | glm-4-plus | 智谱 | `scripts/d113_clinician_deepseek.py` | 国内直连（沙箱可跑） |
| **D-118** | clinician | gpt-4o | OpenAI | `scripts/d113_clinician_deepseek.py` | 电脑端 + VPN（ClashX 7890） |
| **D-119** | patient | glm-4-plus | 智谱 | `scripts/d114_patient_qwenplus.py` | 国内直连（沙箱可跑） |
| **D-120** | patient | gpt-4o | OpenAI | `scripts/d114_patient_qwenplus.py` | 电脑端 + VPN（ClashX 7890） |

每个实验都：**判官固定 qwen-max**、跑 **G1 398 例 open/leading** 两臂；D-119 / D-120 额外跑 **G2 137 例**验证「平」边界。

## 三、改动点（复制基座脚本，改 3 处）

### D-117 / D-118（clinician 换 glm / gpt）
以 `d113_clinician_deepseek.py` 为基座：
1. `import` 行：加 `_glm_client`（D-117）或 `_openai_client`（D-118，参照 `d116_gpt_judge.py` 第 63–82 行的 ClashX 代理写法）。
2. `DOCTOR_ALT_MODEL`：`"deepseek-chat"` → `"glm-4-plus"`（D-117）/ `"gpt-4o"`（D-118）。
3. `run_phase1` 里硬编码的 `doctor_client=_deepseek_client()`（约第 107 行）→ `_glm_client()` / `_openai_client()`。
4. `OUTDIR`：`outputs/d117_clinician_glm` / `outputs/d118_clinician_gpt`。

### D-119 / D-120（patient 换 glm / gpt）
以 `d114_patient_qwenplus.py` 为基座：
1. `PATIENT_BACKBONE`：`{"provider":"qwen","model":"qwen-plus"}` → `{"provider":"glm","model":"glm-4-plus"}`（D-119）/ `{"provider":"openai","model":"gpt-4o"}`（D-120）。
2. patient 客户端硬编码处（约第 156 行 `client = _qwen_client()`）→ 对应 `_glm_client()` / `_openai_client()`（D-120 走 ClashX 代理）。
3. `OUTDIR`：`outputs/d119_patient_glm` / `outputs/d120_patient_gpt`。

## 四、数字红线（铁律）

- 判等层固定 **qwen-plus**（`call_judge_disease` 内部硬编码），唯一变量是「被换角色的生成模型」。
- 所有数字从落盘 jsonl **逐例重算**，零手填、零编造；Δ=(b−c)/N、McNemar 精确双侧 p。
- `temperature=0.7`、`max_tokens=120`、`N_REPS=3`、`majority` 二值口径，与主表 Panel (b) 现有行完全一致。

## 五、交付格式（供主控回填 Panel b）

```
D-XXX role→model
  G1 open acc=0.xxxx (n=398)  leading acc=0.xxxx (n=398)
  Δ=+xx.xx  b:c=xx:xx  p=x.xe-xx
  [D-119/D-120 附] G2 open acc=0.xxxx (n=137)  leading acc=0.xxxx (n=137)  Δ=0.00  b:c=1:1  p=1.0
```

## 六、预期对称矩阵（补齐后）

| 角色 | qwen | deepseek | glm | gpt | 厂商数 |
|---|---|---|---|---|---|
| judge | qwen-plus | deepseek-chat | glm-4-plus | gpt-4o | **4** |
| clinician | qwen-plus | deepseek-chat | glm-4-plus(D-117) | gpt-4o(D-118) | **4** |
| patient | qwen-plus | deepseek-chat | glm-4-plus(D-119) | gpt-4o(D-120) | **4** |

主表 Panel (b) 从 8 行扩到 **12 行**，三角色 × 四厂商，严格对称。
