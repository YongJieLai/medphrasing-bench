# D-61 论文纯写作返修：v12 复审意见（Weak Accept 6/10）逐条取舍

> 一句话结论：第三份审稿意见（v12 multi-judge 版）给出 Weak Accept 6/10。主控逐条对照 v12 原文核实后裁定——**采纳 N1/N2/N4 三个必修硬伤 + N5 讨论一句 + N3 只补一句承认 + 次要 1/2/4/5 写作收尾**；**不采纳**「N4 补回归归因」「N3 补第三模型敏感性检查」「本轮加医生 re-judging 子样本」三处（理由见「不采纳」节）。纯写作、零实验，主数字零改动。

## 主数字零改动

+12.56 / −0.62 / +13.50 / 0.125628 / 披露率梯度 / 四点诊断梯度 / 多判官数字（+10.55 / +10.64 / +14.07）**一律不改**。本次只修事实性表述、补聚合规则、改指针措辞、补讨论边界与 Impact Statement。

---

## 一、采纳项（必修）

| # | 意见 | 改动位置 | 具体改法 |
|---|---|---|---|
| N1 | 「different model family」事实错误 | §4 Setup（L111） | 删「the disease-layer judge is a different model family from the patient/clinician」，改为「a larger model from the same vendor (qwen-max); cross-vendor independence is established separately by the deepseek-chat replication (§4.7)」。与 L105 已有的「qwen-plus (same vendor, different model) / deepseek-chat (different vendor)」口径对齐，不得再出现 "different model family" |
| N2 | 三次重复的聚合规则缺失 + temp 0.7 无辩护 | §4 Setup（L111）或 §3.4 判官协议 | ① 补聚合规则：qwen-max 在 temp 0.7 下重复 3 次，**多数投票（majority vote）** 聚合为最终诊断标签（代码事实：`src/m3_2_harness.py:573` `Counter(norm).most_common(1)`），McNemar 的 52:3/43:3/47:5 均基于多数投票后的标签；② 补一句 temp 0.7 辩护：判分型任务用 temp 0.7 + 3 次多数投票是为在贴近 DSM-5 阈值的边界病例上稳健化标签（多数投票降单次采样噪声，重复间一致率 92.78% 即报告该稳健性），而等价判定器用 temp 0 是因为它只做确定性的「诊断 vs gold」二元比对、不需采样多样性 |
| N4 | §3.2 指针落空 | §3.2（L91） | 「reserved for a natural-questioning **regression attribution** of the disclosure gradient (§4.1)」→「…**correlational attribution**…」。§4.1 实际只做了 Spearman（rho=+0.367）+ 置换检验，措辞与事实对齐；**不补回归**（见「不采纳」①） |

## 二、采纳项（讨论层）

| # | 意见 | 改动位置 | 具体改法 |
|---|---|---|---|
| N5 | 跨 LLM 复现 ≠ 排除「LLM 作为一个类别」的机械执行 | §5.3 或 §5.5 | 补一句外推边界：「本结论的外推边界是 *LLM 判读下的诊断*——三个 judge 均来自预训练语料含 DSM-5 的 LLM，向人类医生判读的外推需要 physician re-judging 子样本」；并在 Limitations/Future work 明确承诺该子样本为后续工作 |
| N3 | 等价判定器（qwen-plus, temp 0）与复现 judge 身份重叠 | §4.7 或 §3.4 | 补一句承认 trade-off：「当 qwen-plus 作为复现 judge 时，其诊断由同一模型（temp 0）打分，判定误差与生成误差可能相关」；随后一句点破免疫面：「主结果（qwen-max 判 → qwen-plus 打）与跨厂商复现（deepseek 判 → qwen-plus 打）均为异模型打分，不受此重叠影响」。**只补这一句，不做第三模型敏感性检查**（见「不采纳」②） |

## 三、采纳项（次要，顺手）

| # | 意见 | 改动位置 | 具体改法 |
|---|---|---|---|
| 次要1 | 「open 0.985」vs「0.9849」四舍五入不一致 | §4.3 / §4.4 | 统一为同一精度（0.9849 或 0.985 二选一，全文一致） |
| 次要2 | 「上界×下界」双重定性呼应 | §4.1 末段 | 收尾统一一句：「the magnitude is not identified; the *boundary* and *mechanism* are the claims」，与 §5.2 末句呼应 |
| 次要4 | Impact Statement 仍 TODO | Impact Statement 段 | 正面划定临床沟通边界：本文阈值机制的正当用途是**警示**医生「问法会系统性改变信息收集与诊断输入」、推动问法规范化，**不得**被解读为「可用引导式提问套取敏感病史」的可行手段；负向提问 3.8× 更有效的锚点须在此框架下解读 |
| 次要5 | §4.6 三种子离散列出 | §4.6 | +13.50 / +13.8 / +14.3 → 以 mean ± range 形式报告，与正文其它 CI 化表述统一 |
| 次要3 | VeriSim / MoBayes arXiv 编号 | 参考文献 | 维持 SUBMISSION_CHECKLIST #3/#5，camera-ready 前核实，本轮不改正文 |

---

## 四、不采纳项（执行侧禁止去做）

> 主控裁定：以下三处是「迎合审稿人」而非「修正真问题」，明确不做。

1. **N4 的「补回归归因」选项不采纳，只改措辞。** follow-up / question form / framing 三个维度是**纯观测、非随机分配**的，对其做归因回归系数在因果上不可识别——这恰是 §4.1 那条「披露率不可从真实对话学」论证的同款内生性。补回归等于自造方法论软肋，与全文诚实定位直接冲突。**改措辞为 correlational attribution 是唯一正确路径。**

2. **N3 的「补第三模型敏感性检查」不采纳，只补一句承认。** 已核身份重叠的实际影响面：主结果 +12.56（qwen-max 判 → qwen-plus 打）与跨厂商 +10.64（deepseek 判 → qwen-plus 打）**均为异模型打分、天然免疫**；重叠只发生在 qwen-plus 自评的 +10.55 这一臂，而跨厂商结论不依赖它。补检查是冗余迎合，不补。

3. **「本轮加小规模临床医生 re-judging 子样本（n=30–50）」不采纳。** 复审结论自己将其定位为「加分项」而非 Weak Accept→Accept 的必修项（必修只有 N1+N2+讨论一句）。真实医生参与牵涉成本、周期与伦理，且论文已在 §4.7 诚实收窄到「LLM 判读下的诊断」。作为 future work 承诺（随 N5）即可。

---

## 判据

1. N1 修复后，全文（markdown + latex）grep "different model family" = 0 命中；qwen-flash / qwen-max 的身份描述统一为「same vendor, larger model」。
2. N2 修复后，§4 Setup（或 §3.4）能读到「majority vote」三字 + temp 0.7 的一句辩护；McNemar 52:3 的聚合口径写清。
3. N4 修复后，§3.2 "regression attribution" = 0 命中，改 "correlational attribution"，与 §4.1 的 Spearman + 置换检验事实一致。
4. N5/N3 修复后，§5 或 §4.7 能读到外推边界一句 + trade-off 承认一句 + 免疫面一句。
5. 主数字 +12.56 / −0.62 / +13.50 / 0.125628 / 披露率梯度 / 四点梯度 / 多判官数字**零改动**。
6. 不采纳三项**不得**出现在论文里（尤其不得新增回归表、不得新增第三模型等价判定敏感性结果、不得新增医生子样本实验）。

## 交付物

- `docs/paper/paper_en_v13_review_rebuttal.md` / `paper_zh_v13_review_rebuttal.md`（v12 基础上改，产出 v13）
- `latex/sections/03_methods.tex`（N1/N2/N4/N3 涉及 §3 部分）
- `latex/sections/04_experiments.tex`（N1/N2/次要1/次要5 涉及 §4 部分）
- `latex/sections/05_discussion.tex`（N5 + 次要2）
- Impact Statement 段（次要4）
- `docs/d61_review_v12_changelog.md`
- `latex/main.pdf`（编译通过）
