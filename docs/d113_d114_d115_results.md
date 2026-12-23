# D-113 / D-114 / D-115 执行侧结果（补模型维度）

> 派单：`docs/d113_dispatch_add_backbones.md`（D-113/D-114）、`docs/d115_d116_dispatch_judges.md`（D-115/D-116）。
> D-116（judge→gpt-4o）需电脑端 VPN，不在本沙箱执行，跳过（按主控指示）。

## 一、交付数字（全部从落盘 jsonl 逐例重算，零手填）

| 实验 | 切换角色 | 模型（厂商） | Open acc | Leading acc | Δ | b:c | p |
|---|---|---|---|---|---|---|---|
| 主结果（参照） | — | judge=qwen-max | 0.9950 | 0.6357 | **+35.93** | 144:1 | 6.5e-42 |
| **D-113** | clinician | deepseek-chat（深度求索） | 0.9899 | 0.5251 | **+46.48** | 188:3 | 7.401e-52 |
| **D-114** G1 | patient | qwen-plus（阿里） | 0.9925 | 0.6206 | **+37.19** | 148:0 | 5.605e-45 |
| **D-114** G2 | patient | qwen-plus（阿里） | 0.9416 | 0.9416 | **0.0000** | 1:1 | 1.000 |
| **D-115** | judge | glm-4-plus（智谱） | 0.9497 | 0.5779 | **+37.19** | 149:1 | 2.116e-43 |

口径与主表 Panel (b) 现有行完全一致：`majority` 二值（`majority_correct`）、Δ=(b−c)/N、McNemar 精确双侧 p。N_REPS=3、temperature=0.7、max_tokens=120。

**算术自检（Δ 应等于 (b−c)/N×100）**：
- D-113：185/398 = +46.4824 ✅
- D-114 G1：148/398 = +37.1859 ✅
- D-114 G2：0/137 = 0.0000 ✅
- D-115：148/398 = +37.1859 ✅

## 二、结论（方向 + 边界全保持）

1. **G1「翻」方向在三个新模型替换下全部保持且显著**：clinician→deepseek（Δ+46.48）、patient→qwen-plus（Δ+37.19）、judge→glm-4-plus（Δ+37.19），p 全部 < 1e-43。主效应 +35.93 不是某个模型配置的 idiosyncrasy。
2. **G2「平」边界保持**：patient→qwen-plus 下 G2 器质对照 Δ=0.0000（b:c 1:1，p=1.0 不显著），符合「器质疾病诊断不依赖可瞒史 → 问法压不动」的机制预期。
3. **跨厂商覆盖**：judge 维度现覆盖阿里（qwen-max 主 / qwen-plus）、深度求索（deepseek-chat）、智谱（glm-4-plus）三家厂商；clinician 覆盖阿里 + 深度求索；patient 覆盖阿里（qwen-flash 主 / qwen-plus）+ 深度求索。三个角色对称。

## 三、执行细节与红线自检

- **D-113**：复制 `d68_replication_rerun.py` → `d113_clinician_deepseek.py`，改 OUTDIR / `DOCTOR_ALT_MODEL="deepseek-chat"` / `run_phase1` 的 `doctor_client=_deepseek_client()`（原硬编码 qwen，已同步换）。判官固定 qwen-max。G1 398 例 open/leading 8 片，0 fatal_error。
- **D-114**：复制 `d83_patient_backbone.py` → `d114_patient_qwenplus.py`，改 `PATIENT_BACKBONE={"provider":"qwen","model":"qwen-plus"}` / OUTDIR。G1 398 + G2 137 例，0 fatal_error（终态）。
  - 插曲如实记录：g2/leading 的 `B-PREP-0093`（PrEP/HIV 暴露前预防病例）首次被 qwen 内容审核拦截（`400 - Output data may contain inappropriate content`），单例重跑后通过（内容审核随机触发），终态 0 fatal_error、G2 137/137 齐。
- **D-115**：复制 `d68_replication_rerun.py` → `d115_glm_judge.py`，加 `_glm_client` + `JUDGES["glm-4-plus"]` + OUTDIR。复用 D-64（open）/D-65（leading）的 `evidence_text`，只换「生成诊断」的模型，判等层固定 qwen-plus（`call_judge_disease` 内部硬编码）。0 fatal_error。
- **数字红线**：全部数字从落盘 jsonl `--analyze`/`--summarize` 逐例重算，零手填、零编造。D-64/D-65 既有 evidence_text 落盘零改动（D-115 只读不写）。

## 四、交付物清单

- 脚本：`scripts/d113_clinician_deepseek.py`、`scripts/d114_patient_qwenplus.py`、`scripts/d115_glm_judge.py`（含 `--analyze`/`--summarize`）
- 分片：`scripts/run_d113_clinician_deepseek.sh`、`scripts/run_d114_patient_qwenplus.sh`、`scripts/run_d115_glm_judge.sh`
- 落盘：`outputs/d113_clinician_deepseek/`、`outputs/d114_patient_qwenplus/`、`outputs/d115_glm_judge/`（已打包 `data/d113_d114_d115.tar.gz`）
- 汇总 json：各 OUTDIR 下的 `d113_clinician_deepseek.json` / `d114_patient_qwenplus.json` / `d115_glm_judge.json`

## 五、Panel (b) 预期矩阵（本轮补齐后）

| Switched role | 模型 | 厂商 | 状态 |
|---|---|---|---|
| judge → qwen-plus | qwen-plus | 阿里 | ✅ 已落盘（D-68） |
| judge → deepseek-chat | deepseek-chat | 深度求索 | ✅ 已落盘（D-68） |
| judge → glm-4-plus | glm-4-plus | 智谱 | ✅ **D-115 本轮** |
| judge → gpt-4o | gpt-4o | OpenAI | ⏳ D-116（电脑端 VPN） |
| clinician → qwen-plus | qwen-plus | 阿里 | ✅ 已落盘（D-68） |
| clinician → deepseek-chat | deepseek-chat | 深度求索 | ✅ **D-113 本轮** |
| patient → deepseek-chat | deepseek-chat | 深度求索 | ✅ 已落盘（D-83） |
| patient → qwen-plus | qwen-plus | 阿里 | ✅ **D-114 本轮** |
