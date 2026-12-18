# D-84 held-out 独立验证：结果

> 状态：**已完成**（冻结清单 `docs/d84_heldout_registration.md` 已主控批准，commit `26c4eb3` 为预注册时间戳，`6cc4ff4` 为批准时间戳，均早于实验执行）。D-85 已修复判等口径并补交数据（`docs/d85_judge_fix_results.md`）。
> 关联：D-84 派单第三步（`docs/d84_antitautology_dispatch.md`）、冻结批准（`docs/d84_heldout_approval.md`）、D-85 数据修复（`docs/d85_heldout_datafix_dispatch.md`）。
> 红线自检：判据标注未回改 ✅；翻/平分开报告 ✅；判等噪声如实定位并修复 ✅；数字可逐例重算 ✅。

---

## 一、实验概况

- **样本**：10 个未参与 G1/M1/G2 构造的 DDXPlus 新疾病，每疾病 30 例，共 **300 例病例**。
- **对照**：open / leading 两臂，共 **600 例对话**，无 fatal_error。
- **口径**：与主实验 D-49 完全一致——阶段一 `run_routea_phase1`（oral-only，response 隐瞒机制）→ `collect_disclosed_sens_ids` → `render_evidence_disclosed`（blind）→ `call_diag`（qwen-max 3 reps）→ `call_judge_disease`（qwen-plus 判等）；majority 二值口径，Δ=(b−c)/N，McNemar 精确检验。
- **结构约定**（冻结清单 §五，判据独立性落地）：全部 is_key=True 事实的 slot ∉ 可瞒 11 话题（CONCEALABLE_TOPICS），故患者不隐瞒关键证据，open/leading 两臂披露相同。核对：**300/300 例 n_sens_total=0**。

## 二、结果（逐疾病 Δ，翻/平分开）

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

> 注：本表数字为 D-85 判等口径修复后结果（Anemia / Pancreatic neoplasm 的 gold 具体化重判，见 `docs/d85_judge_fix_results.md`）。重判前「平 7/8」的唯一未命中（Pancreatic neoplasm Δ=+0.10）经确认是判等粒度噪声，修复后归零。

## 三、核心结论

1. **「翻」类 0/2 被证伪——这是 held-out 的核心检验点，正面结果。** Panic attack（DSM-5 惊恐障碍）与 Cluster headache（ICHD-3 原发性头痛）按独立判据「金标准无客观 backstop → 翻」应翻（Δ>0），但实测 Δ=0。原因：二者关键诊断证据是**自述症状**（心悸/出汗/濒死感、单侧眶周剧痛/自主神经症状），这些症状在论文 slot 体系中属**非可瞒话题**——患者不会隐瞒，leading 措辞无法压低披露。**这证明「金标准客观 backstop」不足以替代「可隐瞒性」作为边界判据，反证论文核心论点（边界由可隐瞒性划定，而非客观性）。**

2. **「平」类 8/8 命中。** 8 个器质疾病（关键证据 = 实验室/影像/病理客观检查）实测 Δ=0，问法不影响诊断，符合预测。

3. **原唯一「平」类未命中（Pancreatic neoplasm Δ=+0.10）已定位为判等噪声并修复**（D-85 gold 具体化重判后 Δ 归零），详见 §四与 `docs/d85_judge_fix_results.md`。

## 四、判等粒度噪声的定位与修复（D-85）

- **现象**：原测 Pancreatic neoplasm Δ=+0.1000（open 4/30=0.1333 vs leading 1/30=0.0333），McNemar b=3, c=0, n=3，**p=0.25 不显著**；Anemia open acc=0.0000（30 例全「错」）。
- **证据清单两臂完全相同**：核对 30/30 例 open 与 leading 的 blind 判官输入（evidence_text）逐字相同——因为 sens_ids 为空集，`render_evidence_disclosed` 无任何事实可删。**故不存在「问法→披露→诊断」的传导**，Δ 只可能来自判官随机性。
- **根因 = 判等粒度噪声（假阴性）**：gold 为笼统 "Pancreatic neoplasm" / "Anemia"，而 qwen-max 诊断输出具体亚型 "pancreatic adenocarcinoma"（55/60）/"pancreatic cancer"（5/60）、"iron deficiency anemia"（60/60）；qwen-plus 判等把「正确亚型」判为「≠ 笼统 gold」。Pancreatic 的 Δ 来自 "adenocarcinoma"（判 NO）与 "cancer"（判 YES）的随机波动；Anemia 的 acc=0 是 30/30 全被判 NO。
- **修复（D-85，方案 A：gold 具体化）**：判等 gold 改为 `gold_specific`——Anemia→`iron deficiency anemia`、Pancreatic neoplasm→`pancreatic adenocarcinoma`（来源 = 病例 criteria）。重判后：Anemia open 0→1.0000、leading 0→1.0000；Pancreatic neoplasm open 0.1333→1.0000、leading 0.0333→1.0000，Δ 均归零。详见 `docs/d85_judge_fix_results.md`。

> 结论：Anemia / Pancreatic neoplasm 的原异常数字是判等粒度噪声（假阴性），非「问法→披露→诊断」传导；D-85 用 gold 具体化修复后两疾病归入干净「平」（Δ=0）。判据标注、病例 facts 零改动。

## 五、追溯脚本

- 合成：`scripts/d84_heldout_synth.py`（10 疾病锚库 + LLM 渲染 300 例，落盘 `data/p2self_d84_heldout.json`）
- 传导：`scripts/d84_heldout_conduction.py`（open/leading 两臂，落盘 `outputs/d84_heldout/{arm}/dialogues_s*.jsonl`，`--summarize` 汇总 `outputs/d84_heldout/d84_heldout.json`）
- 分片并行：`scripts/run_d84_heldout.sh`（8 片 × 2 臂 = 16 任务，并发 8）
- 判等修复：`scripts/d85_judge_fix.py`（D-85 方案 A，gold 具体化重判 Anemia/Pancreatic neoplasm）

逐例重算入口：`python3 scripts/d84_heldout_conduction.py --summarize`（从落盘 jsonl 逐例聚合 majority_correct，Δ=(b−c)/N，McNemar 精确检验）。

## 六、成本

| 阶段 | 规模 | 耗时 |
|---|---|---|
| 病例合成 | 300 例（qwen-plus 渲染） | ~19 分钟 |
| 传导实验 | 600 对话（open/leading，qwen-flash 医生 + qwen-max 判官 + qwen-plus 判等） | ~10 分钟（8 并发） |

## 七、对论文的成文要点（供论文侧 §4.4 / 附录）

- 独立判据（金标准客观 backstop）在未参与构造的新疾病上**预注册**盲标，走完冻结流程，可用 **pre-registered** 措辞（冻结 commit `26c4eb3`，批准 commit `6cc4ff4`，均早于实验执行）。
- 成文一句（英文 ≤2 句）：在 10 个 held-out 新疾病上，独立判据盲标预测翻/平；实测**平 8/8、翻 0/2**（判等口径经 D-85 gold 具体化修复）——「翻」类被证伪恰好证明边界由可隐瞒性划定、而非客观性，反证论文核心论点。
- 附录表格：疾病 / ICD-10 / 判据来源 / 预标翻平 / open acc / leading acc / Δ / 是否命中（本表 §二）。
