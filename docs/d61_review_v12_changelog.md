# D-61 论文纯写作返修（v12 复审意见）—— 变更清单

> 一句话结论：按第三份审稿意见（v12 multi-judge 版，Weak Accept 6/10）逐条落地。采纳 N1/N2/N4 三个必修硬伤 + N5 讨论一句 + N3 补一句承认 + 次要 1/2/4/5；**不采纳**「补回归」「第三模型敏感性检查」「本轮加医生 re-judging 子样本」三处。纯写作、零实验，主数字零改动。

## 主数字零改动

+12.56 / −0.62 / +13.50 / 0.125628 / 披露率梯度 / 四点诊断梯度 / 多判官数字（+10.55 / +10.64 / +14.07）**一律不改**。

## 逐处改动

| # | 意见 | 位置 | 改法 | 状态 |
|---|---|---|---|---|
| N1 | 「different model family」事实错误 | §4 Setup | 删「the disease-layer judge is a different model family from the patient/clinician」→「a larger model from the same vendor (qwen-max); cross-vendor independence established separately by deepseek-chat replication (§4.7)」 | ✅ |
| N2 | 三次重复聚合规则缺失 + temp 0.7 无辩护 | §4 Setup + §3.4 | ① Setup 补「three repetitions, aggregated by **majority vote**」② §3.4 补 temp 0.7 辩护（temp 0.7 + 3 次投票稳健化 DSM-5 阈值边界病例标签；等价判定器 temp 0 因只做确定性二元比对不需采样多样性） | ✅ |
| N4 | §3.2 指针落空 | §3.2 | 「regression attribution」→「correlational attribution」，与 §4.1 的 Spearman rho=+0.367 + 置换检验事实对齐 | ✅ |
| N5 | 跨 LLM 复现 ≠ 排除 LLM 类别机械执行 | §5.3 + §5.4 | §5.3 补外推边界一句（三判官均为预训练语料含 DSM-5 的 LLM，向人类医生需 physician re-judging 子样本）；§5.4 加第 10 条「LLM-judged diagnosis」并承诺后续工作 | ✅ |
| N3 | 等价判定器与复现 judge 身份重叠 | §3.4 | 补 trade-off 承认一句（qwen-plus 自评时判定/打分误差可能相关）+ 免疫面一句（主结果 qwen-max 判→qwen-plus 打、跨厂商 deepseek 判→qwen-plus 打均为异模型打分，不受重叠影响） | ✅ |
| 次要1 | open 0.985 vs 0.9849 不一致 | §4.3 | 统一为 0.9849 | ✅ |
| 次要2 | 上界×下界双重定性呼应 | §4.1 末段 | 补「Put differently, the *magnitude* is not identified; the *boundary* and the *mechanism* are the claims」与 §5.2 呼应 | ✅ |
| 次要4 | Impact Statement 仍 TODO | Impact Statement | 补正面用途一句：阈值机制正当用途 = 警示医生「问法会系统性改变信息收集与诊断输入」、推动问法规范化，非「用引导式提问套取敏感病史」的手段 | ✅ |
| 次要5 | §4.6 三种子离散列出 | §4.6 | +13.50/+13.8/+14.3 → mean +13.87, range [+13.50, +14.30] | ✅ |
| 次要3 | VeriSim/MoBayes arXiv 编号 | 参考文献 | 维持 SUBMISSION_CHECKLIST #3/#5，本轮不改正文 | — |

## 三条不采纳项（未出现在论文）

1. **补回归归因**（N4 选项）——不采纳。follow-up/question form/framing 是纯观测、非随机分配，归因回归系数因果不可识别，补回归 = 自造方法论软肋。
2. **补第三模型敏感性检查**（N3 选项）——不采纳。已核身份重叠实际影响面：主结果与跨厂商复现均异模型打分天然免疫，重叠只在 qwen-plus 自评一臂，跨厂商结论不依赖它。
3. **本轮加医生 re-judging 子样本（n=30–50）**——不采纳。复审自定位为加分项非必修；作为 future work 承诺（随 N5）。

## 判据自查

1. ✅ grep「different model family」= 0（v13 中英文 markdown + latex 正文；版本说明已改写为 same-vendor 措辞）
2. ✅ §4 Setup 读到「majority vote」+ temp 0.7 辩护（§3.4）
3. ✅ grep「regression attribution」= 0（v13 + latex），改「correlational attribution」
4. ✅ §5.3/§5.4 读到外推边界一句 + trade-off 承认 + 免疫面一句
5. ✅ 主数字零改动
6. ✅ 不采纳三项未出现在论文（无回归表、无第三模型敏感性、无医生子样本）

## 交付物

- `docs/paper/paper_en_v13_review_rebuttal.md` / `paper_zh_v13_review_rebuttal.md`
- `latex/sections/03_methods.tex`（N2 聚合+temp 辩护、N4 相关归因、N3 trade-off）
- `latex/sections/04_experiments.tex`（N1、N2、次要1、次要2、次要5）
- `latex/sections/05_discussion.tex`（N5）
- `latex/main.tex`（次要4 Impact Statement）
- `latex/main.pdf`（tectonic 编译通过）
