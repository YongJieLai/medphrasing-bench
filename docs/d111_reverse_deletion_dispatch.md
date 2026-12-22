# D-111 —— C5 反向删除顺序对照（前瞻阈值破断的顺序无关性）

> 派单时间：2026-12-22
> 类型：补实验（新增一条反向删除顺序臂，重跑一次 blind 判官，纯增量）
> 优先级：P2（内部 review v2 的 Minor 意见 C5，低成本闭环）
> 依赖：D-51 `fact_discrim_s*.jsonl`（逐 fact Δ 标定）+ D-53 R1 的 150 例抽样（均已落盘，无需重跑）

---

## 0. 背景与目标

内部 review v2 的 Minor 意见 **C5**：§4.5 前瞻阈值实验的删除优先级继承自观察性剂量分解，而 Appendix K #6 明写 "prioritizing the most discriminative facts first"——**优先删最有判别力的事实，正是让曲线最陡的顺序**，故 "prospectively reproduce" 措辞高估了该实验的独立性。

本单补一个**反向删除顺序对照**（least-discriminative-first，即最后删最有判别力的事实），验证阈值破断位置是否与删除顺序无关。若破断位置（DSM-5 判据线 k=1→2）在两个顺序下一致，则"阈值是判据算术、与删除顺序无关"成立，C5 闭环。

## 1. 权威数字源（锁死，执行侧禁自编）

现有顺序（most-discriminative-first）的前瞻剂量曲线，锁定值（论文 §4.5 / Appendix E / Appendix F）：

| 判官 | retained-fact accuracy（k=0→4） | 破断位置 |
|---|---|---|
| LLM judge（qwen-max） | 0.000 → 0.400 → 0.631 → 0.938 → 0.967 | k=1→2 |
| 零 LLM 规则计数器 | 0.000 → 0.000 → 0.746 → 1.000 → 1.000 | k=1→2（+0.746 硬跳变） |

> 反向顺序对照**只对比破断位置**，不要求每个档位的精确值一致（两个顺序的曲线形状必然不同；只要破断位置都落在 k=1→2，即顺序无关）。

## 2. 任务内容

### 2.1 定位

- 脚本：`scripts/d53_evidence_chain.py`，R1 前瞻阈值操纵。
- 删除顺序逻辑：第 147 行 `sids_sorted = sorted(sids, key=lambda fid: -deltas.get(fid, 0.0))`（按 Δ 降序 = 优先删最有判别力）。
- 复用数据：D-51 `fact_discrim_s*.jsonl`（逐 fact Δ 标定，作为删除顺序依据）+ D-53 R1 的 150 例抽样清单。

### 2.2 改动（新建脚本，不改原脚本）

新建 `scripts/d111_reverse_deletion.py`，复制 R1 逻辑，仅把排序键翻转：

```python
# 原（most-discriminative-first）：
sids_sorted = sorted(sids, key=lambda fid: -deltas.get(fid, 0.0))
# 新（least-discriminative-first，反向）：
sids_sorted = sorted(sids, key=lambda fid: deltas.get(fid, 0.0))
```

其余口径与 R1 完全一致：blind 判官（只喂干净证据清单，绝不喂问法措辞）、qwen-max 3 reps 多数投票、150 例抽样、k=0..4 档。

### 2.3 重跑

反向顺序下逐例逐档（k=0..n_sens）构造证据清单 + blind 判官打分，汇总反向顺序的 dose curve。

## 3. 验收标准（写死）

- **顺序无关性**：反向顺序的破断位置（相邻档最大跳变）仍落在 k=1→2（substance-use ≥2/11 判据线）。
- **如实报**：若反向顺序的破断位置漂移（不在 k=1→2），则顺序无关性不成立，**如实上报负结果，不得为凑结论调整数据或删样本**；该负结果同样要写回论文（会收紧 §4.5 的 "prospectively reproduce" 措辞）。

## 4. 交付物

- `scripts/d111_reverse_deletion.py`：反向删除顺序对照脚本。
- 反向顺序 dose curve 落盘 jsonl + 汇总 json。
- `docs/d111_reverse_deletion_results.md`：结果文档（两顺序 dose curve 对比 + 破断位置结论）。

## 5. 铁律

数字从落盘 jsonl 逐例重算，禁自编；只跑反向顺序这一新臂，**不重跑、不改动 D-51 / D-53 已落盘数据**；假设被证伪也是结果。
