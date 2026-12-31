# D-127 —— 图 3c / 图 4b / 表 9 / CoBench 统一 majority 二值口径

> 类型：执行侧（补跑实验 + 离线重算）
> 依赖：D-53 混合池与直接删除病例、D-111 反向删除、CoBench 原始病例、D-64/D-65 修复后 harness
> 目的：消除三次运行平均正确率 `p_correct` 与逐例多数投票 `majority_correct` 混用。不得用四舍五入或修改分母掩盖问题。

---

## 一、问题定位

当前论文声明 headline 结果均为逐例二元多数投票，但下列数值来自三次运行均值：

| 项目 | 当前论文值 | 已确认的来源口径 |
|---|---|---|
| 图 3c，50% 混合池 | +6.17pp | D-53 R4，200 例逐例 `p_correct` 的均值，等价于 600 个 run-case 的均值 |
| 图 4b | 0.631111 等 | D-53 R1，150 例 × 3 runs，等价于 450 个 run-case 的均值 |
| 表 9 | 删除顺序 criterion gap | 与前述直接删除实验相同的运行均值体系，需重新核实 |
| CoBench | -16.3 / -0.95 等 | model-case 或 run-case 汇总，论文未声明该分母，不能按 100/35 例二元多数投票解释 |

这些数值本身有日志来源，但与当前论文声明的统计单位不一致。本单统一为：**先对三次诊断文本做 majority，再对 majority 诊断与 gold 做一次判等，得到每例唯一的 `majority_correct`。**

---

## 二、统一口径与红线

1. `N_REPS=3`，诊断判官 temperature=0.7，seed=42；判等层 qwen-plus、temperature=0。
2. 每例必须保存三次原始诊断文本、majority 诊断文本、gold、`majority_correct`；禁止只保存均值。
3. 所有 headline 数字只使用 `majority_correct`，Δ=(b−c)/N，McNemar 精确双侧 p。
4. `p_correct` 可以作为辅助诊断字段保留，但**不得进入论文表格、图或效应量计算**。
5. 零 fatal_error；所有数字从逐例 jsonl 重算，零手填、零编造。
6. 旧结果不回改、不覆盖。新结果写回论文前必须由主控验收。

---

## 三、任务 A：图 3c —— 50/50 混合池按当前 harness 重跑

### 病例与设计

- 使用 `scripts/d53_evidence_chain.py::build_mixed_pool()` 的同一批 100 behavior-defined + 100 organic 病例，保持 case_id 与 50/50 构成不变。
- 不复用 D-53 旧对话作为最终结果，因为旧轮还横跨旧 harness 与 `p_correct` 口径。
- open 臂：复用 D-64 的 `response_rng case_seed` 修复配置。
- leading 臂：复用 D-65 的 `force_wording={"shame":"leading"}`，确保敏感事实不落入 normalizing 行。
- qwen-flash 扮演 patient/clinician，qwen-plus 评分，qwen-max 盲判，最多 16 turns。
- 其他三点（0%、~13%、100%）本单不重跑，仅在新 50% 点验收后与现有 +1.46 / +1.1 / +35.93 并列检查口径。

### 交付

- `outputs/d127_mixed50/{open,leading}/dialogues_s*.jsonl`
- `outputs/d127_mixed50/mixed50_summary.json`
- 汇总 open/leading accuracy、Δ、b:c、McNemar p，并明确 N=200。

### 硬判据

- 200/200 例两臂齐全；每例有且仅有一个 `majority_correct`。
- Δ×200 必须为整数；若得到 6.17pp 这类非 0.5pp 步长数值，直接判失败，不得写回。
- leading 敏感事实 `sens_wording` 100% 为 leading，normalizing 残留 0。

---

## 四、任务 B：图 4b 与表 9 —— 直接删除实验重判

### 输入与变体

- 使用 D-53 R1 的同一批 150 例、同一删除顺序与 k=0..4 的证据变体。
- 使用 D-111 的同一批反向删除变体，保持病例、删除顺序和事实集合一致。
- 本任务只重跑诊断判官，**不重新生成患者/医生对话**。
- 若旧证据变体文件缺失，必须按原 case_id、criterion_map 和删除顺序确定性重建，并记录每例 retained/deleted fact IDs 与内容哈希；不得换成新样本。

### 判官与计算

- qwen-max、qwen-plus、deepseek-chat 三个判官分别重判。
- 每个判官、每例、每变体均执行三次诊断文本 majority + qwen-plus 判等。
- 图 4b：报告三个判官在 k=0..4 的 majority accuracy。
- 表 9：报告 most-first / least-first 的 criterion gap、判据类别、样本量和 b:c；不得复用旧 `p_correct` 均值。

### 交付

- `outputs/d127_deletion/{qwen-max,qwen-plus,deepseek-chat}/{most_first,least_first}/per_case.jsonl`
- `outputs/d127_deletion/deletion_summary.json`
- 更新图源数据所需的 `fig_threshold_panel_b.csv` 与 `deletion_order.csv`，但暂不覆盖论文图。

### 硬判据

- 每个 k 的分母明确；150 例完整时，accuracy 只能落在 k/150 上。
- 任一数值不能用声明分母和二元多数投票复现时，该组判失败。
- 图 4c 已按 D-73 修为 0/0/0.746/1/1，**本任务不得再改图 4c**。

---

## 五、任务 C：CoBench —— 统一为逐例配对多数投票

### 病例与变体

- 使用原 CoBench 100 个 class-B 与 35 个 class-A 病例。
- 保留四类输入：full history、remove key oral facts、remove equal-volume filler、chief complaint only。
- objective-slot assertion 必须通过；不得把检查、检验、影像事实误删。
- 使用 qwen-max 主判官，三次诊断文本 majority，qwen-plus 判等；不再按 model-case/run-case 混池报告准确率。

### 计算与交付

- 逐例配对 full vs 每个 deletion 变体，分别报告 A/B 两类 accuracy、Δ、b:c、N。
- `outputs/d127_cobench/per_case.jsonl`
- `outputs/d127_cobench/cobench_summary.json`

### 硬判据

- class-B 的配对差必须以 1/100 为最小单位，class-A 必须以 1/35 为最小单位。
- -0.95pp 若继续出现，必须能解释为整数例差除以 35；否则不得写回。
- 另附一份可选的 model-case 分析只能标为 supplementary sensitivity，不能与主结果混用。

---

## 六、结果文档与写回

1. `docs/d127_majority_metric_unification_results.md`
   - 分 A/B/C 三部分列旧值、新值、样本量、统计单位和是否变化。
   - 明确哪些差异来自口径修正，哪些来自当前 harness 重跑。
2. 打包：`data/d127_majority_metric_unification.tar.gz`，含全部逐例输出、汇总 json 和运行配置。
3. 主控验收后再更新：
   - `latex_acl_v2/figs/fig_boundary.pdf` 的 50% 点；
   - `latex_acl_v2/figs/fig_threshold.pdf` 的 panel b；
   - `tab:deletion_order`；
   - §5.1 与 Appendix J 的 CoBench 数值。
4. 写回前保留探索性定位，不得借新数值把阈值机制升级为已证实机制。
