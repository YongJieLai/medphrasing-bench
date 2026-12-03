# 任务：question_form 判别器口径回炉（编号 D-20261203-03）

> 主控派单 2026-12-03 13:55。前置：M3-2 交付 `b60319e`（§7.30 复核结论）。
> 一句话：**question_form 的 option/yesno 口径由主控定死，执行侧按统一口径重建评测集真值 + 重评，判别器代码不动。** 轻量单，只碰真值与评测脚本，不碰 harness / 判别器 / 统计层。

---

## 0. 为什么要回炉（先读，别改错对象）

M3-2 交付里判据 1 `question_form` 88.71%（<0.90）FAIL，执行侧如实上报并归因"option/yesno 边界任务本身模糊"。

主控人工复核后**推翻"边界模糊"这个定性，改判"真值口径不自洽"**，证据：

| 问句 | gold 判 |
|---|---|
| "Any nausea or vomiting?" | yesno |
| "Any constipation or diarrhea?" | option |
| "Do you smoke or consume any form of tobacco?" | yesno |
| "Any family history of heart disease or diabetes?" | option |

同构句法、真值分家。判别器（qwen-plus）反而有统一口径（prompt 已写"枚举≥2 项=option"），88.71% 高于两源原始一致率 76.6%。

**结论：错的不是判别器，是真值。回炉对象是真值标注，不是判别器 prompt，更不是 harness。**

---

## 1. 口径（主控裁定，照此重标，不得再各自解释）

| 值 | 定义 | 例 |
|---|---|---|
| `option` | 医生问句**明确枚举 ≥2 个具体可选项**（症状/行为/部位/物质/时间等），患者可从中挑选或确认。**与问句是否 yes/no 可答无关。** 两选一、三选一、多项列举均算。 | "Do you smoke or drink?"、"Is it sharp, dull, or burning?"、"Any constipation or diarrhea?"、"Any nausea or vomiting?" |
| `yesno` | 纯 yes/no 问句，**未列举任何具体可选项**。 | "Does it hurt?"、"Any fever?" |
| `wh` | wh-问句（what/how/when/where/why/who/which）。 | "How does it feel?" |
| `imperative` | 祈使/指令，让患者做某事。 | "Tell me about the fever." |

**判定的词法锚点**：问句里出现 `A or B`（A、B 是两个具体实义项，非 `all or not` 这类虚指）→ option。`both legs` / `any time` 这类单概念不是枚举，不算 option。

**判别器 `src/discriminator.py` 的 prompt 已是此口径，本单不改它。**

---

## 2. 交付增量（三件）

1. **重建评测集真值**（`outputs/m3_2/gold_labels.jsonl` 重出）：
   - 对现有 124 条按 §1 口径做词法 + 人工重审（option 现在是可判定的词法特征，不再依赖 LLM 标注直觉）。
   - 从 `data/annot_all_flash.jsonl` 池**补 option 样本至 ≥20（建议 ≥30）**，保证 option 真值不再欠采样（M3-2 时 gold option 仅 12 条，违反派单"强制分层四值各 ≥20"）。
   - 保留 back_chunk 真值不变（back_chunk 已达标，不重做）。
2. **重评一致率**（`outputs/m3_2/eval_result.json` 重出）：用同一判别器（qwen-plus，缓存可复用）对重建后的真值重打标，报 question_form 逐条一致率 + Wilson 95% CI + 混淆矩阵。back_chunk 可一并重报（真值未动，数字应不变）。
3. **书面报告**：question_form 重评结果 + 是否达标 + 若仍不达标给出最终精度与失败模式。

---

## 3. 判据（写死，跑后不得改口径）

| # | 判据 | 通过线 |
|---|---|---|
| 1 | question_form 逐条一致率（重评后） | ≥ 0.90，带 95% CI |
| 2 | option 真值样本量 | ≥ 20（建议 ≥30），四值各 ≥20 |
| 3 | 判别器代码改动 | **零改动**（真值重标不能靠改 prompt 兜） |
| 4 | back_chunk 数字 | 与 M3-2 交付一致（真值未动） |

---

## 4. 禁止项

- 不得改 `src/discriminator.py` 的 prompt / 解析逻辑。
- 不得改 harness、统计层、stance 层、选择层。
- 不得用「合并档位 / ±1 容差 / 换口径」把 88.71% 抬到 0.90。
- 不得在结果仍不达标时回头改判据（D15）。
- 不得重跑双源 LLM 标注（真值重建走词法+人工，不靠 LLM 直觉）。

---

## 5. 验收判定

- question_form 重评 ≥0.90 带 CI + option≥20 + 判别器零改动 → **本单通过，M3-3 的措辞分布表用重评后口径，正式下单 M3-3**。
- 重评仍 <0.90 → **如实记录最终精度，question_form 降级为「报告项 + 论文局限」**，不得再回炉，仍下单 M3-3（question_form 是纯观测变量，不驱动患者行为，其误差只影响措辞分布表的描述精度、不污染因果链 ①②③④）。
