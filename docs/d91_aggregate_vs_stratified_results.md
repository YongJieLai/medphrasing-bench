# D-91 任务 C 结果：聚合 vs 分层定量对比（逐 case_id 重算）

## 一句话结论

从落盘 jsonl 逐 case_id 重算，聚合口径 $\Delta = +27.10$ pp，与主控参考值一致。**聚合 = 分层两池的并集（G1 398 + G2 137 = 535），不是独立新样本、不是新实验、不是新 claim。**

## 三行对比表

| 口径 | N | open | leading | $\Delta$ (pp) |
|---|---|---|---|---|
| G1（行为定义，分层） | 398 | 396/398 = 0.9950 | 253/398 = 0.6357 | **+35.93** |
| G2（器质，分层） | 137 | 129/137 = 0.9416 | 127/137 = 0.9270 | **+1.46** |
| 聚合（G1 $\cup$ G2） | 535 | 525/535 = 0.9813 | 380/535 = 0.7103 | **+27.10** |

关键点：聚合 $\Delta$（+27.10）落在分层 G1（+35.93）与分层 G2（+1.46）之间，且**不等于任何一层的值**——证明「只看聚合准确率会抹平措辞翻转的结构」。这正是 Step 1（分层）的必要性铁证。

## 数据来源与口径

| 池 | 数据文件 | 判读字段 |
|---|---|---|
| G1 open | `data/d64_main_rerun.tar.gz` → `.../g1/open/dialogues_s*.jsonl` | `majority_correct`（逐 case_id） |
| G1 leading | `data/d65_leading_rerun.tar.gz` → `.../g1/leading/dialogues_s*.jsonl` | `majority_correct`（逐 case_id） |
| G2 | `data/d69_g2_cleaned.tar.gz` → `.../g2_cleaned_137.jsonl` | `open_majority_correct` / `leading_majority_correct` |

- **G1 与 G2 的 case_id 零交集**（398 + 137 = 535，无重叠），聚合是干净并集。
- G1 翻转方向：open 正确且 leading 错误 144 例，反向 1 例 → McNemar 144:1（与正文 §4.4 一致）。
- G2 翻转方向：open 正确且 leading 错误 3 例，反向 1 例 → McNemar 3:1（与 d69 内嵌汇总 b=3/c=1 一致）。

## 追溯脚本

`scripts/d91_aggregate_vs_stratified.py`（可直接复现）：

```bash
python3 scripts/d91_aggregate_vs_stratified.py
```

输出（实测）：

```
G1/G2 case_id 交集: 0 （应 = 0）

口径                               N     open    leading     Δ(pp)
G1 (behavior-defined, stratified)   398   396/398     253/398   +35.93
G2 (organic, stratified)            137   129/137     127/137    +1.46
Aggregate (G1 ∪ G2)                 535   525/535     380/535   +27.10

校验：聚合 open = G1 open + G2 open = 396 + 129 = 525
校验：聚合 leading = G1 leading + G2 leading = 253 + 127 = 380
校验：G1 Δ = 35.93 | G2 Δ = 1.46 | 聚合 Δ = 27.10
```

脚本从 `data/` 下三个 tar.gz 解包重算，不采信任何预存汇总值（d69 的 json 内嵌汇总仅作交叉核对）。

## 诚信红线

- 535 例的 G1/G2 分池数字此前已逐例验证，本单只是把两个已验证池合并为聚合口径。
- 聚合不是独立样本、不是新实验、不是新 claim，仅用于 Step 1（分层）必要性的定量论证。
