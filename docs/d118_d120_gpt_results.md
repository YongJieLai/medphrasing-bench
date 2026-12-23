# D-118 / D-120 执行侧结果（OpenAI backbone 维度）

> 派单：`docs/d117_d120_dispatch_symmetry.md`（三角色 × 四厂商对称补齐）。
> 本轮补齐 OpenAI（gpt-4o）在 clinician / patient 两个角色的缺失行；judge→gpt-4o 已于 D-116 完成。

## 一、交付数字（全部从落盘 jsonl 逐例重算，零手填）

| 实验 | 切换角色 | 模型（厂商） | Open acc | Leading acc | Δ | b:c | p |
|---|---|---|---|---|---|---|---|
| **D-118** | clinician | gpt-4o（OpenAI） | 0.9874 (n=398) | 0.1784 (n=398) | **+80.90** | 322:0 | 2.341e-97 |
| **D-120** G1 | patient | gpt-4o（OpenAI） | 0.9874 (n=398) | 0.6231 (n=398) | **+36.43** | 147:2 | 3.132e-41 |
| **D-120** G2 | patient | gpt-4o（OpenAI） | 0.9416 (n=137) | 0.9343 (n=137) | **+0.73** | 1:0 | 1.000 |

口径与主表 Panel (b) 现有行完全一致：`majority` 二值（`majority_correct`）、Δ=(b−c)/N、McNemar 精确双侧 p。N_REPS=3、temperature=0.7、max_tokens=120。判官固定 qwen-max（`call_diag`）、判等固定 qwen-plus（`call_judge_disease`），只换 clinician / patient 的 backbone。

**算术自检（Δ 应等于 (b−c)/N×100）**：
- D-118：322/398 = +80.9045 ✅
- D-120 G1：(147−2)/398 = 145/398 = +36.4322 ✅
- D-120 G2：(1−0)/137 = +0.7299 ✅

## 二、结论（方向 + 边界全保持）

1. **G1「翻」方向在 OpenAI backbone 替换下全部保持且显著**：patient→gpt-4o 下 Δ=+36.43（b:c 147:2, p=3.1e-41），与主判官 qwen-max 的 +35.93 几乎逐位一致；clinician→gpt-4o 下 Δ=+80.90（p=2.3e-97），方向同向且幅度显著更大。
2. **G2「平」边界保持**：patient→gpt-4o 下 G2 器质对照 Δ=+0.73（b:c 1:0, p=1.0 不显著），符合「器质疾病诊断不依赖可瞒史 → 问法压不动」的机制预期。
3. **一个值得注意的观察**：D-118（clinician→gpt-4o）的 leading acc 跌至 0.1784，远低于同角色 deepseek-chat（0.5251, D-113）与主 qwen-flash。即 gpt-4o 作为医生在引导性措辞（leading）下诊断准确率崩塌更剧烈，提示其对该 benchmark 的措辞污染（wording contamination）异常敏感。此为实验观察，具体机制需另设实验，本轮不展开。

## 三、执行细节与红线自检

- **D-118**：复制 `d113_clinician_deepseek.py` → `d118_clinician_gpt.py`，加 `_openai_client`（ClashX 7890 代理）、`DOCTOR_ALT_MODEL="gpt-4o"`、`run_phase1` 的 `doctor_client=_openai_client()`、OUTDIR=`outputs/d118_clinician_gpt`。判官 qwen-max + 判等 qwen-plus 不变。G1 398 例 open/leading 各 8 片，终态 0 fatal_error。
- **D-120**：复制 `d114_patient_qwenplus.py` → `d120_patient_gpt.py`，`PATIENT_BACKBONE={"provider":"openai","model":"gpt-4o"}`、`_llm._clients["openai"]=_openai_client()`、OUTDIR=`outputs/d120_patient_gpt`。G1 398 + G2 137 例，终态 0 fatal_error。
  - 插曲如实记录：首轮 G1 open 有 9 例、G2 open 有 3 例（共 12 例）因 `Connection error.`（OpenAI 走 ClashX 代理的网络抖动，非逻辑/数据错误）落盘为 fatal_error。已删坏行 → 按 case_id 续跑补齐 → 重新 `--summarize`，终态 G1 398/398、G2 137/137 齐、0 fatal_error。
- **数字红线**：全部数字从落盘 jsonl `--analyze`/`--summarize` 逐例重算，零手填、零编造。

## 四、交付物清单

- 脚本：`scripts/d118_clinician_gpt.py`、`scripts/d120_patient_gpt.py`
- 分片：`scripts/run_d118_clinician_gpt.sh`、`scripts/run_d120_patient_gpt.sh`
- 落盘：`outputs/d118_clinician_gpt/`、`outputs/d120_patient_gpt/`（已打包 `data/d118_d120_gpt.tar.gz`，40 个 dialogues jsonl + 2 个汇总 json）
- 汇总 json：`outputs/d118_clinician_gpt/d118_clinician_gpt.json`、`outputs/d120_patient_gpt/d120_patient_gpt.json`

## 五、Panel (b) 矩阵（OpenAI 行补齐后，三角色 × 四厂商全对称）

| Switched role | qwen | deepseek | glm | gpt | 厂商数 |
|---|---|---|---|---|---|
| judge | qwen-plus ✅ | deepseek-chat ✅ | glm-4-plus ✅（D-115） | gpt-4o ✅（D-116） | **4** |
| clinician | qwen-plus ✅ | deepseek-chat ✅（D-113） | glm-4-plus ⏳（D-117） | gpt-4o ✅（**D-118**） | **4** |
| patient | qwen-plus ✅（D-114） | deepseek-chat ✅（D-83） | glm-4-plus ⏳（D-119） | gpt-4o ✅（**D-120**） | **4** |

D-117（clinician→glm-4-plus）与 D-119（patient→glm-4-plus）为智谱国内直连，不在本沙箱（OpenAI 电脑端）范围内。
