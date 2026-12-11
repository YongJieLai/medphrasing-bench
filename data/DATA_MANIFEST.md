# data/ 清单（DATA MANIFEST）

> 本表登记 `data/` 全部文件，分「当前有效（论文 v14 引用）」与「历史中间产物」两段。
> 三列：文件名 / D 编号 · 内容一句话 / 是否论文引用。**只登记，不移动、不删除。**

## 一、当前有效（论文 v14 引用）

| 文件名 | D 编号 · 内容 | 论文引用 |
|---|---|---|
| `p2self_d48_deep.json` | D-48 · G1 深度池（398 例行为定义，12 诊断模板） | ✅ G1 主效应 +35.93 |
| `p2self_d48_broad.json` | D-48 · G3 广度池（5049 例，抽 1000 跑） | ✅ G3 广度池 +39.00 |
| `d63_decisive_experiments.tar.gz` | D-63 · 三项决定性实验逐例（M1 病史依赖 / M3 规则化 DSM） | ✅ M1 +22.50 / M3 +19.35 |
| `d63r_rework.tar.gz` | D-63R · 决定性实验 rework（口径修正） | ✅ 决定性实验 |
| `d64_main_rerun.tar.gz` | D-64 · 主实验重跑逐例（response_rng 修复后；含 M4 敏感性） | ✅ 主效应 / G3 / M4 |
| `d65_leading_rerun.tar.gz` | D-65 · leading 臂 force_wording 重跑逐例 | ✅ G1 +35.93 |
| `d67_g2_audit.tar.gz` | D-67 · G2 器质池构成核查（150 例逐例标注） | ✅ G2 池核查 |
| `d68_replication_rerun.tar.gz` | D-68 · 四组复现逐例（非盲 / 多种子 / 多判官 / backbone） | ✅ 复现四组 |
| `d69_g2_cleaned.tar.gz` | D-69 · G2 清洗后 137 例逐例（剔 13 例行为定义） | ✅ G2 +1.46（137 例） |

## 二、历史中间产物（可追溯，非论文当前引用）

### 病例池（p2self_ 系列，早期 pilot / 扩样 / routea 变体）

| 文件名 | D 编号 · 内容 |
|---|---|
| `p2self_pilot12_20261203.json` | 早期 · 12 例 pilot 试跑 |
| `p2self_pilot40_20261204.json` | 早期 · 40 例 pilot（加对照） |
| `p2self_pilot55_20261205.json` | 早期 · 55 例 pilot（剂量曲线） |
| `p2self_A35_20261203.json` | 早期 · A 类 35 例（「看一眼」对照） |
| `p2self_formal140_20261203.json` | 早期 · 正式池 140（B 100 / A 40） |
| `p2self_expand_20261208.json` | 早期 · 扩样池 +54 |
| `p2self_d63_m1.json` | D-63 · M1 病史依赖病例 |
| `p2self_nofe_20261209.json` | D-48 前后 · 无 feature 变体 |
| `p2self_main_routea_20261209.json` | D-48 · 主 routea 池（G2 非敏感史型来源） |
| `p2self_formal140_routea_20261209.json` | D-48 · 正式池 routea 变体 |
| `p2self_expand_routea_20261209.json` | D-48 · 扩样 routea 变体 |
| `p2self_pilot_routea_20261209.json` | D-48 · pilot routea 变体 |
| `p2self_pilot_routea_v2_20261209.json` | D-48 · pilot routea v2 |
| `*_layer_manifest.json`（4 个） | D-48 · 各 routea 变体的层清单 |

### 原始语料与真值集

| 文件名 | D 编号 · 内容 |
|---|---|
| `mtsdialog_parsed.json` | step1 · MTS-Dialog 解析（EACL 2023 语料） |
| `ddxplus_50.json` | step1 · DDxPlus 50 例（模拟器对照） |
| `aiu_truthset_20261126.json` | step1 · AIU 真值集 v1 |
| `aiu_truthset_v2_20261126.json` | step1 · AIU 真值集 v2 |
| `annot_all_flash.jsonl` | step1 · 全量标注（qwen-flash） |
| `annot_200_flash.jsonl` | step1 · 200 条复核标注（flash） |
| `annot_200_plus.jsonl` | step1 · 200 条复核标注（plus） |
| `simulator_probs_20261126.json` | M2 · 条件概率表 v1 |
| `simulator_probs_v2_20261126.json` | M2 · 条件概率表 v2 |
| `simulator_probs_v3_20261127.json` | M2 · 条件概率表 v3 |
| `_test10.jsonl` | 早期 · 测试文件 |
| `raw/train.parquet` | step1 · 原始语料训练集 |
| `raw/validation.parquet` | step1 · 原始语料验证集 |
| `raw/test.parquet` | step1 · 原始语料测试集 |

### 盲标 / 评审表单

| 文件名 | D 编号 · 内容 |
|---|---|
| `d25_m5_blind_form.csv` | D-25 · M5 盲标表单 |
| `d25_m5_blind_gold.csv` | D-25 · M5 盲标 gold |
| `d32_review_form.csv` | D-32 · 评审表单 |
| `d32_review_samples.csv` | D-32 · 评审样本 |
| `d32_review_instructions.md` | D-32 · 评审说明 |

### 历史实验逐例 tar.gz（d37~d58）

| 文件名 | D 编号 · 内容 |
|---|---|
| `d37_main_dialogues.tar.gz` | D-37 · 主对话 |
| `d38_phase1_dialogues.tar.gz` | D-38 · 阶段一对话 |
| `d39_patient_fidelity.tar.gz` | D-39 · 患者保真度 |
| `d40_phase2_dialogues.tar.gz` | D-40 · 阶段二对话 |
| `d41_ic_main.tar.gz` | D-41 · IC 主实验 |
| `d42_veracity_probe.tar.gz` | D-42 · 真实性探针 |
| `d43_mechanism.tar.gz` | D-43 · 机制分解 |
| `d44_b1_verification.tar.gz` | D-44 · B1 验证 |
| `d45_casepool_audit.tar.gz` | D-45 · 病例池审计 |
| `d46_judge_counterfactual.tar.gz` | D-46 · 判官反事实（G2 B 类来源） |
| `d47_anchor_synthesis.tar.gz` | D-47 · 锚定合成 |
| `d48_focus_expansion.tar.gz` | D-48 · 聚焦扩样 |
| `d49_main_conduction.tar.gz` | D-49 · 主实验传导（原始） |
| `d51_leverage_mechanism.tar.gz` | D-51 · 杠杆机制 |
| `d53_evidence_chain.tar.gz` | D-53 · 证据链 |
| `d55_review_rebuttal.tar.gz` | D-55 · 评审反驳 |
| `d57_two_stage.tar.gz` | D-57 · 两阶段 |
| `d58_multijudge.tar.gz` | D-58 · 多判官 |
