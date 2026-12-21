# D-110 派单：最小规模人类医生复判子样本（闭环 review Major 3）

## 一句话目标
用 1–2 名人类医生对"盲判证据清单"的诊断读数，作为 LLM 法官读数的外部锚，回答 review Major 3：LLM 的诊断读数靠不靠谱。

## 核心思路
论文里每个诊断读数都是 LLM 法官（qwen-max 读 `evidence_text` → 出诊断 → 与 gold 判对错）。人类验证 = 让真人医生读**同一份** `evidence_text`，出诊断，与 gold 判对错，然后算"人类 vs LLM"的一致率。一致 → LLM 读数有外部锚；不一致 → 暴露 LLM 读数偏差（同样是有价值的发现，如实写）。

**盲判对齐**：医生只看 `evidence_text`（结构化证据清单），**看不到问法、看不到 gold 诊断**——与 LLM 法官的 blind judge 协议完全一致，这是本实验能被接受的关键。

## 谁做什么
| 角色 | 职责 |
|---|---|
| AI 侧（本仓库） | 抽样 → 生成盲判问卷 CSV → 回收后算一致率/κ → 写回论文 |
| **用户（你）** | 找 1–2 名医生 → 发问卷 → 回收填写结果 |

## 抽样方案（分层配对，覆盖关键差异）
从主池 G1（398 例，`/tmp/d64/outputs/d64_main_rerun/g1/{open,leading}` 各 398 例）配对抽样，**同一病例的 open 与 leading 两臂都要**，并强制覆盖 McNemar 翻转格（b:c = 144:1）：

- **翻转病例（关键）**：open 对、leading 错（b 格，144 例）→ 抽 15–20 对，这是边界翻转的"活证据"
- **一致病例**：两臂都对 + 两臂都错 → 抽 10–15 对（对/错各若干，避免全对造成天花板）
- 合计 **30–40 对 = 60–80 份**（每份 = 一个病例一条臂的证据清单）

规模取"最小可行"：医生每份 1–2 分钟，单人约 1–1.5 小时。

## 问卷形式（AI 侧生成 CSV）
复用 `data/d32_review_samples.csv` 的盲评格式，列改为：

```
sample_id, evidence_text, rater_id, diagnosis(医生填), correct_vs_gold(AI侧回填)
```

- `evidence_text` = 落盘 jsonl 的 `evidence_text` 字段原文（盲判清单，已天然不含问法/诊断）
- `rater_id`、`diagnosis` 留空给医生；`correct_vs_gold` 由 AI 侧与 gold 比对回填
- 附一份 `instructions.md`（照抄 d32 的"独立判、不讨论"要求，不引导）

## 评测指标（回收后 AI 侧算）
1. **人类准确率**（vs gold，作为 ground-truth 校验）
2. **人类 vs LLM 一致率**（Cohen's κ）——核心读数
3. **leading 臂上：人类 vs LLM、人类 vs 规则计数器**的一致率（review 点名的两个数字）
4. 若人类与 LLM 不一致的病例集中在某一格，单独列出（定性说明 LLM 偏差方向）

## 写回论文
- Limitation 第 6 条从"无人类验证"改为"已做最小人类复判子样本（n=60–80），人类与 LLM 一致率 κ=…"
- Conclusion 的 future work 同步移除"physician re-judging subsample"（已完成）
- 若一致率低，Discussion 加一句对 LLM 读数偏差的讨论（诚实，不掩盖）

## 前置依赖
- 主池 G1 落盘数据在 `/tmp/d64/outputs/d64_main_rerun/g1/`（open + leading 各 398 例），AI 侧可直接抽取 `evidence_text` 与 `majority_correct`。
- 若需先从仓库 `data/d64_main_rerun.tar.gz` / `/tmp` 恢复数据，AI 侧先解压对齐（约几分钟）。

## 验收标准
1. 问卷无任何 machine 标签（无 arm/问法/slot/gold 泄漏）。
2. 所有一致率/κ 从回收结果逐条重算，医生没填的不得编数据。
3. 结论如实写回论文，数字红线（+35.93/+1.46/+39.00 等）零改动，仅新增人类验证锚。
