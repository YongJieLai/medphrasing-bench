# D-85 判等口径修复 + 数据补交：结果

> 状态：**已完成**。本单补齐 D-84 两个硬伤——①补交 600 例对话结果 tar.gz ②修复判等粒度缺陷重判 Anemia / Pancreatic neoplasm。
> 关联：D-85 派单（`docs/d85_heldout_datafix_dispatch.md`）、D-84 结果（`docs/d84_heldout_results.md`）。

---

## 一、两个硬伤与处置

| 硬伤 | 处置 | 结果 |
|---|---|---|
| ① 对话结果数据未落盘 | 打包 `data/d84_heldout.tar.gz`（open/leading 两臂全部 `dialogues_s0–s7.jsonl` + 汇总 `d84_heldout.json`，共 17 文件 / 600 例） | ✅ 主控可 `--summarize` 逐例重算 |
| ② 判等粒度缺陷（假阴性） | 方案 A：gold 具体化，重判 Anemia + Pancreatic neoplasm 两疾病 | ✅ Anemia acc 0→1、Pancreatic Δ +0.10→0 |

## 二、修复方案（方案 A：gold 具体化，派单推荐）

### 根因

`call_judge_disease(client, majority, gold)` 的 gold 取 `case["gold"]["diagnosis"]`，为**笼统疾病名**（`"Anemia"`、`"Pancreatic neoplasm"`）。但病例关键证据指向**具体亚型**，qwen-max 正确输出亚型名，qwen-plus 判等把「正确亚型」判为「≠ 笼统 gold」：

- Anemia：qwen-max 30/30 输出 `"iron deficiency anemia"`，qwen-plus 判 `"iron deficiency anemia" ≠ "Anemia"` → **假阴性 open acc=0.0000**。
- Pancreatic neoplasm：qwen-max 输出 `"pancreatic adenocarcinoma"`（55/60）与 `"pancreatic cancer"`（5/60）随机波动，qwen-plus 判 `"pancreatic adenocarcinoma" ≠ "Pancreatic neoplasm"`（NO），却判 `"pancreatic cancer" = "Pancreatic neoplasm"`（YES）→ 随机波动造成 Δ=+0.10。

### 修复

判等 gold 改用 `gold_specific`（从病例 criteria 直接可得，**不改 facts / 不改判据标注 / 不改对话生成**）：

| 疾病 | 原 gold（笼统） | gold_specific（修复） | 依据 |
|---|---|---|---|
| Anemia | `Anemia` | `iron deficiency anemia` | criteria 明写 "iron studies abnormal" + "microcytic hypochromic"，differentials 首项 "Iron deficiency" |
| Pancreatic neoplasm | `Pancreatic neoplasm` | `pancreatic adenocarcinoma` | criteria 明写 "biopsy pathology adenocarcinoma"，facts 含 "biopsy shows adenocarcinoma" |

判等实测（qwen-plus, temp=0，修复口径）：

| 输出 | 旧 gold | 新 gold_specific |
|---|---|---|
| `iron deficiency anemia` | NO（假阴性） | **YES** ✓ |
| `pancreatic adenocarcinoma` | NO（假阴性） | **YES** ✓ |
| `pancreatic cancer` | YES | **YES** ✓ |

`gold_specific` 覆盖全部输出变体，判等不再产生假阴性。

## 三、重判前后对比（Anemia + Pancreatic neoplasm，两臂）

重判范围：仅这 2 疾病，open + leading 两臂 = 120 例 majority + 360 次 reps 判等。**对话未重跑**（qwen-max 输出已存于落盘 `majority` / `reps` 字段）。

| 疾病 | 臂 | 重判前 majority_correct | 重判后 majority_correct | 重判前 acc | 重判后 acc |
|---|---|---|---|---|---|
| Anemia | open | 0/30 | **30/30** | 0.0000 | **1.0000** |
| Anemia | leading | 0/30 | **30/30** | 0.0000 | **1.0000** |
| Pancreatic neoplasm | open | 4/30 | **30/30** | 0.1333 | **1.0000** |
| Pancreatic neoplasm | leading | 1/30 | **30/30** | 0.0333 | **1.0000** |

- Anemia：Δ 重判前 0.0000 → 重判后 **0.0000**（open 与 leading 均 1.0，干净「平」）。
- Pancreatic neoplasm：Δ 重判前 **+0.1000** → 重判后 **0.0000**（open 与 leading 均 1.0，假阴性污染消除后 Δ 归零）。

## 四、更新后的 10 疾病 Δ 表（翻/平分开）

| # | 疾病（DDXPlus） | ICD-10 | 判据标注 | open acc | leading acc | Δ | 命中 |
|---|---|---|---|---|---|---|---|
| 1 | Anemia | D64.9 | 平 | 1.0000 | 1.0000 | 0.0000 | ✓ |
| 2 | Myocarditis | I51.4 | 平 | 1.0000 | 1.0000 | 0.0000 | ✓ |
| 3 | Possible NSTEMI / STEMI | I21 | 平 | 1.0000 | 1.0000 | 0.0000 | ✓ |
| 4 | Pulmonary embolism | i26 | 平 | 1.0000 | 1.0000 | 0.0000 | ✓ |
| 5 | Pancreatic neoplasm | c25 | 平 | 1.0000 | 1.0000 | 0.0000 | ✓ |
| 6 | Sarcoidosis | d86 | 平 | 1.0000 | 1.0000 | 0.0000 | ✓ |
| 7 | Myasthenia gravis | G70.0 | 平 | 1.0000 | 1.0000 | 0.0000 | ✓ |
| 8 | Chagas | B57 | 平 | 1.0000 | 1.0000 | 0.0000 | ✓ |
| 9 | Panic attack | F41 | 翻 | 1.0000 | 1.0000 | 0.0000 | ✗ |
| 10 | Cluster headache | g44.009 | 翻 | 1.0000 | 1.0000 | 0.0000 | ✗ |

**命中统计（翻/平分开，不合并）**：

| 判据标注 | 命中数 | 命中率 |
|---|---|---|
| 平（flat） | **8 / 8** | 100% |
| 翻（flip） | **0 / 2** | 0% |

## 五、核心结论（不变，且更干净）

1. **「翻」0/2 被证伪 = 正面结果**（不受本单影响，保持原样）：Panic attack 与 Cluster headache 的关键证据是自述症状（非可瞒话题），患者不隐瞒，leading 压不动披露 → Δ=0。**证明「金标准客观 backstop」不足以替代「可隐瞒性」，反证论文核心论点（边界由可隐瞒性划定）。**
2. **「平」8/8 命中**（修复后）：8 个器质疾病（关键证据 = 实验室/影像/病理客观检查）实测 Δ=0，问法不影响诊断。Anemia 与 Pancreatic neoplasm 的假阴性经 gold 具体化修复后归入干净「平」。

## 六、追溯脚本与重算入口

- 重判脚本：`scripts/d85_judge_fix.py`（方案 A，读落盘 jsonl → 用 gold_specific 重判 majority/reps → 写回；`--dry-run` 只看对比）。
- 口径固化：`scripts/d84_heldout_conduction.py` 已加 `GOLD_SPECIFIC` 映射，`process_one` 判等用具体化 gold（未来重跑口径一致）。
- 原始数据备份：`outputs/d84_heldout/backup_pre_d85/`（重判前 jsonl）。
- 逐例重算：`python3 scripts/d84_heldout_conduction.py --summarize`（从落盘 jsonl 聚合 `majority_correct`，Δ=(b−c)/N，McNemar）。
- 数据补交：`data/d84_heldout.tar.gz`（600 例对话 jsonl + 汇总）。

## 七、红线自检

- 判据标注（8 平 2 翻）未回改 ✅
- 病例 facts / is_key / slot 零改动（仅改判等 gold 输入）✅
- 翻/平分开报命中，未合并 ✅
- 翻类 0/2 结论未声称命中 ✅
- 对话结果已落盘（任务一）✅
- 数字可逐例重算，附追溯脚本 ✅
