# D-117 / D-119 执行侧结果（clinician / patient 补 glm-4-plus）

> 派单：`docs/d117_d120_dispatch_symmetry.md`（D-117/D-118/D-119/D-120 四实验，三角色厂商对称补齐）。
> D-118（clinician→gpt-4o）、D-120（patient→gpt-4o）需电脑端 VPN，不在本沙箱执行，跳过（同 D-116 口径）。
> 本轮只做国内直连可跑的 **D-117**、**D-119** 两个 glm 单。

## 一、交付数字（全部从落盘 jsonl 逐例重算，零手填）

| 实验 | 切换角色 | 模型（厂商） | Open acc | Leading acc | Δ | b:c | p |
|---|---|---|---|---|---|---|---|
| 主结果（参照） | — | judge=qwen-max | 0.9950 | 0.6357 | **+35.93** | 144:1 | 6.5e-42 |
| **D-117** | clinician | glm-4-plus（智谱） | 0.9950 | 0.6457 | **+34.92** | 139:0 | 2.870e-42 |
| **D-119** G1 | patient | glm-4-plus（智谱） | 0.9824 | 0.5879 | **+39.45** | 160:3 | 1.235e-43 |
| **D-119** G2 | patient | glm-4-plus（智谱） | 0.9343 | 0.9489 | **−1.46** | 0:2 | 5.000e-01 |

口径与主表 Panel (b) 现有行完全一致：`majority` 二值（`majority_correct`）、Δ=(b−c)/N、McNemar 精确双侧 p。N_REPS=3、temperature=0.7、max_tokens=120。D-119 按派单额外跑 G2 137 例验证「平」边界。

**算术自检（Δ 应等于 (b−c)/N×100）**：
- D-117：139/398 = +34.9246 ✅
- D-119 G1：(160−3)/398 = 157/398 = +39.4472 ✅
- D-119 G2：(0−2)/137 = −2/137 = −1.4599 ✅

## 二、结论（方向 + 边界全保持）

1. **G1「翻」方向在 glm-4-plus 替换下保持且显著**：clinician→glm（Δ+34.92，p=2.9e-42）、patient→glm（Δ+39.45，p=1.2e-43），p 全部 < 1e-41。与既有 clinician→deepseek（Δ+46.48）、patient→qwen-plus（Δ+37.19）、judge→glm（Δ+37.19）方向一致，主效应 +35.93 进一步排除了「智谱厂商模型」的 idiosyncrasy。
2. **G2「平」边界保持**：patient→glm 下 G2 器质对照 Δ=−1.46%（b:c 0:2，p=0.5 不显著），符合「器质疾病诊断不依赖可瞒史 → 问法压不动」的机制预期；仅 2 例不一致且方向混杂，无统计意义。
3. **厂商对称补齐**：本轮后 clinician、patient 两个维度均覆盖阿里（qwen）、深度求索（deepseek）、智谱（glm）三家厂商；加上 judge 已覆盖 4 家，Panel (b) 矩阵离「三角色 × 四厂商」仅差 gpt-4o 一列（D-116 已落盘 judge、D-118/D-120 待电脑端 VPN）。

## 三、执行细节与红线自检

- **D-117**：复制 `d113_clinician_deepseek.py` → `d117_clinician_glm.py`，改 OUTDIR / `DOCTOR_ALT_MODEL="glm-4-plus"` / `run_phase1` 的 `doctor_client=_glm_client()`（D-113 原硬编码 deepseek，已同步换）。判官固定 qwen-max。G1 398 例 open/leading 8 片，0 fatal_error、0 `__ERR__`。
- **D-119**：复制 `d114_patient_qwenplus.py` → `d119_patient_glm.py`，改 `PATIENT_BACKBONE={"provider":"glm","model":"glm-4-plus"}` / OUTDIR，并**额外向 `_llm._CFG["providers"]` 注入 glm 端点**（`config/models.yaml` 未登记 glm provider，按 D-115 `_glm_client` 口径补 `base_url=https://open.bigmodel.cn/api/paas/v4` + `api_key_env=GLM_API_KEY`）。patient 语言层经 `renderer.chat("patient")` 走该 provider；判官仍 `_qwen_client()`（qwen-max）。G1 398 + G2 137 例，0 fatal_error、0 `__ERR__`。
- **数字红线**：全部数字从落盘 jsonl `--analyze`/`--summarize` 逐例重算，零手填、零编造。D-64/D-65 既有 evidence_text 落盘零改动（本轮不涉及 D-64/D-65）。
- **环境**：`GLM_API_KEY` 已配置（沙箱直连 bigmodel 端点成功），无需 VPN。

## 四、交付物清单

- 脚本：`scripts/d117_clinician_glm.py`、`scripts/d119_patient_glm.py`（含 `--analyze`/`--summarize`）
- 分片：`scripts/run_d117_clinician_glm.sh`、`scripts/run_d119_patient_glm.sh`
- 落盘：`outputs/d117_clinician_glm/`、`outputs/d119_patient_glm/`（已打包 `data/d117_clinician_glm.tar.gz`、`data/d119_patient_glm.tar.gz`）
- 汇总 json：`outputs/d117_clinician_glm/d117_clinician_glm.json`、`outputs/d119_patient_glm/d119_patient_glm.json`

## 五、Panel (b) 预期矩阵（本轮补齐后）

| Switched role | 模型 | 厂商 | 状态 |
|---|---|---|---|
| judge → qwen-plus | qwen-plus | 阿里 | ✅ 已落盘（D-68） |
| judge → deepseek-chat | deepseek-chat | 深度求索 | ✅ 已落盘（D-68） |
| judge → glm-4-plus | glm-4-plus | 智谱 | ✅ D-115 |
| judge → gpt-4o | gpt-4o | OpenAI | ✅ D-116（电脑端 VPN，主控侧） |
| clinician → qwen-plus | qwen-plus | 阿里 | ✅ 已落盘（D-68） |
| clinician → deepseek-chat | deepseek-chat | 深度求索 | ✅ D-113 |
| clinician → glm-4-plus | glm-4-plus | 智谱 | ✅ **D-117 本轮** |
| clinician → gpt-4o | gpt-4o | OpenAI | ⏳ D-118（电脑端 VPN） |
| patient → deepseek-chat | deepseek-chat | 深度求索 | ✅ 已落盘（D-83） |
| patient → qwen-plus | qwen-plus | 阿里 | ✅ D-114 |
| patient → glm-4-plus | glm-4-plus | 智谱 | ✅ **D-119 本轮** |
| patient → gpt-4o | gpt-4o | OpenAI | ⏳ D-120（电脑端 VPN） |
