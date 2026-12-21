# D-102：写作逻辑与可读性深度诊断（CCFA-Skills humanization 全量执行）

> 触发：用户质疑上一轮只做了词频检索 + 数字算术，未真正检查写作逻辑可读性。
> 方法：逐段通读正文 §1–§6，按 `ccf-humanization/references/humanization-policy.md` 的
> 「Paragraph And Section Discipline」「Consolidated Writing Constraints」「各节职责」
> 逐项核对；并运行其官方脚本 `ccf-paper-writer/scripts/check_prose_quality.py`。

---

## 0. 脚本层面（表面模式）——基本干净

| 检查项 | 结果 |
|---|---|
| AI 腔词（delve/tapestry/pivotal/…） | 0 命中；`robust` 1 次 = "Robustness" 小标题，技术术语，非 AI 腔 |
| 开场填充词（"it is important to note"…） | 0 |
| 机械句式（not only…but also / first-second-third / 三标签） | 0 |
| 防御性模板（imagined reviewer / apologetic / denial-led / 空泛保证 / 堆叠弱化） | 0 |
| 分号密度 | **advisory**：45 个分号 / 4478 词 = 10.05/千词（阈值 2/千词） |

**结论：表面模式很干净，但正如用户指出的——这只是词频。真正的可读性问题在句间逻辑与段落结构里，grep 抓不到。下面才是正文。**

---

## 1. 段落结构：主题句 + "So what" 机械化过度（最主要问题）

**位置：§4 Experiments（全文 8 个 So what、17 个加粗主题句全部集中在此节）。**

| 指标 | 数值 | 判读 |
|---|---|---|
| §4 加粗主题句 `\textbf{...}` | **17 处**（其他 5 节合计 10 处） | 几乎每段都加粗开头 |
| §4 "So what:" 收束句 | **8 处**（全文 8 处全在这节） | 几乎每个小节段落都收束 |

**为什么是问题**（humanization-policy 第 91 行 "Do not force every paragraph to use one"；第 109 行反对机械序号）：

1. **加粗失去区分度**——当 17 个段落主题都加粗，加粗就不再指向"重点"，退化为格式噪声。读者无法用加粗快速定位"这一节的骨架"。
2. **So what 失去力度**——每段都喊 "So what"，等于没有真正的 "so what"。读者会跳过它，而真正关键的结论（§4.4 的 concealability 边界、§4.5 的 ECT）被淹没在同质化的收束句里。
3. 这**与用户要的"静老师式 takeaway"产生了张力**：静老师的做法是「节级 Summary（1 处）+ 分条失效分析（1 处）」，不是每段一个 So what。我们现在是"每段 So what + 节级 Summary 叠加"，takeaway 的层次被抹平了。

**建议**：§4 保留 2–3 个真正承载结论的 So what（§4.4 边界、§4.5 ECT、§4.7 复现），其余 5–6 个改成普通收束句（去掉 `So what:` 标签，保留句子本身）；加粗主题句降到"每个 subsection 1 个"，段落内其余主题句去粗体。

---

## 2. 孤儿句：§4.5 末尾一句话悬空

**位置：§4_experiments.tex 第 103 行。**

> "The headline effect is robust to closed-arm disclosure-rate perturbation: the open-versus-leading effect (+35.93 points) is invariant across all four closed-arm configurations (full table in Appendix F)."

**问题**：这是 ECT 小节（§4.5）末尾的一句话，无 So what、无承接，孤零零夹在 ECT 和 §4.6 Breadth-Pool 之间。读者读到它会停顿：这是 ECT 的收尾，还是新话题的开头？

**建议**：并入 §4.5 的 ECT 论证（作为阈值机制稳健性的一句佐证），或并入 §4.7 复现段。不要让它单独成段。

---

## 3. 括号旁白打断主线

**位置：§4_experiments.tex 第 46 行。**

> "The naive hypothesis---that phrasing moves diagnosis uniformly---fails here: the effect is confined by what kind of disease is being diagnosed... **(On non-shame topics the effect reverses, left to future work.)**"

**问题**：
1. 括号里的 future work 突然插入，打断"边界主结论"的展开；
2. 与 §5 "When the chain breaks (iii)" 内容重复（non-shame 反转），同一个信息出现了两处；
3. humanization-policy 第 91 行：不要在每个段落都加 future-work 句。

**建议**：删掉这个括号（§5 已完整覆盖 non-shame 反转），让 §4.4 专注于 concealability 边界。

---

## 4. 单句统计量过载（§4 多处）

**位置：§4 第 59、61、99、101 行。**

最典型的是第 59 行，一个句子里塞进：

> "open 0.9950 > closed 0.9271 > leading 0.6357 (all blind-judged) ... +35.93 (144:1, p=6.5×10⁻⁴²; CI [+27.8, +44.0]); substance +31.0, eating +54.5, behavioral +48.5; closed vs leading (119:3, p=1.1×10⁻³¹); open vs closed (+6.78pp, 28:1, p=1.1×10⁻⁷)"

**问题**：一句话 5 组统计量。数字都是红线（一个不能删），但**句式组织**让读者要反复对照才能跟上"主效应→分组→内部梯度"的递进。这是"分号密度 10/千词"的直接根因——分号在硬连接并列统计量。

**建议**：拆成 2–3 句，按逻辑递进：
1. 主效应：open > closed > leading，极端对比 +35.93；
2. 分组一致：三个诊断组同向（substance/eating/behavioral）；
3. 内部梯度：closed 居中，open-closed +6.78、closed-leading 119:3。
不删数字，只重新组织句子节奏。

---

## 5. 新名词无先行词（§4 第 59 行）

> "the three subgroups agree in direction (substance +31.0, eating +54.5, behavioral +48.5)"

**问题**："three subgroups" 指什么（substance-use / eating / behavioral-addiction 三个诊断类别），前文没有铺垫，读者要自己推断。humanization 政策第 108 行明确要求检查"new nouns / pronoun antecedents"。

**建议**：改成 "the three diagnostic families (substance use, eating, behavioral addiction) agree in direction (+31.0 / +54.5 / +48.5)"，让名词先行。

---

## 6. Discussion 开头 denial-led（§5 第 3 行）

> "The contribution is not 'open-ended questions are better.' It is a patient simulator ... and a boundary ..."

**问题**：开头先否定（not X）再肯定（It is Y），读者要先处理一个否定句才知道贡献是什么。humanization 政策第 3 条建议"直接陈述对象"、移除 unsolicited denial-led 定位。

**权衡**：这个 "not X but Y" 是在纠正一个**真实的常见误读**（读者可能以为本文结论是"开放式提问更好"），属于政策允许的"真实对比"。**可保留，但建议**把肯定句提前、否定句作补充：先一句话说清贡献，再补一句"这不等同于'开放式提问更好'"。

---

## 7. Related Work 引用堆叠（§2 第 5 行）

> "recent systems train clinicians that both diagnose and communicate~\cite{doctorr1,agentclinic,medagents,clinicalreasoners,direct,note2chat,midmed,meddialog}, on mature medical foundation models~\cite{medpalml,medpalm2,medprompt,meditron,bimediX,rulealign,askpatience,generalistbmed,medmml} and surveys~\cite{medllmsurvey,medllmevalsurvey,mmdb}"

**问题**：一句话 cite 20 个系统/模型/综述，读者无法分辨哪些是关键对比对象。humanization 政策第 95 行要求"establish the actual technical difference from the closest work"——应挑最相关的 1–2 个深入说差异，而非堆引用。

**建议**：每个类别挑 1–2 个代表（如 AMIE、CRAFT-MD 已单独说；doctorr1/agentclinic 在 §2.2 已说），其余归入一个 `(see surveys)` 的笼统引用。差异对比的笔墨应放在"最近的工作"上。

---

## 8. 各节职责核对（humanization 第 95–100 行）

| 节 | 职责 | 检查结论 |
|---|---|---|
| Abstract | 问题/贡献/机制/决定性证据 | ✅ 完整 |
| Introduction | 与最近工作的实际技术差异 + 贡献 | ⚠️ 缺 roadmap 句（贡献列完即止，无 "Section 2…" 导航）；贡献 (i) 一句嵌套过深（finding + protocol 埋在从句里） |
| Related Work | 技术差异 | ⚠️ 引用堆叠（见第 7 条） |
| Method | 操作/假设/配置 | ✅ 清晰，主题句加粗克制（5 处） |
| Experiments | 测试/观察/解释 | ⚠️ 结构机械化（第 1 条）+ 单句统计过载（第 4 条） |
| Discussion | 边界具体后果 | ✅ "When the chain breaks" 分条清晰 |
| Conclusion | 建立了什么/为什么重要 | ⚠️ 只有 3 行，"为什么重要"未展开（8 页约束下的取舍，可接受） |

---

## 9. 红线（禁止动）

诊断中涉及的所有数字均为红线，**任何修改都不得改动**：+35.93 / +1.46 / +39.00 / +28.75 / +55.78 / +34.92 / +32.91 / +40.95 / +6.78 / +6.17 / +11.2–+39.0 / 0.9950 / 0.6357 / 0.9416 / 0.9270 / 0.9670 / 0.5770 / 0.9962 / 0.7770 / 0.4426 / 0.9002 / 0.9214 / 0.3037 / 0.0219 / 0.6127 / 0.0865 / 0.817 / 0.506 / 0.994 / 0.789 / 0.020 / 0.960 / 144:1 / 398:8 / 46:0 / 222:0 / 119:3 / 28:1 / 各 p 值 / 各 CI / 各披露率。

---

## 10. 优先级建议

| 优先级 | 项 | 成本 | 收益 |
|---|---|---|---|
| ★ 高 | #1 §4 So what / 加粗去机械化 | 中（改 8 段） | 高——takeaway 层次恢复，读者真正看到骨架 |
| ★ 高 | #4 单句统计量过载拆句 | 中（改 3–4 段） | 高——§4 是审稿人读得最细的地方 |
| ☆ 中 | #2 孤儿句、#3 括号旁白、#5 名词先行 | 低（各 1 处） | 中——消除局部卡顿 |
| ☆ 中 | #6 Discussion 开头、#7 引用堆叠 | 中 | 中——提升 intro/related 顺滑度 |
| ○ 低 | #8 Introduction roadmap、贡献(i)拆句 | 低 | 低——锦上添花 |

**核心判断**：论文的逻辑和证据是扎实的（数字自洽、论证完整），可读性的短板集中在 §4 的**呈现方式**（结构机械化 + 单句过载），不是内容缺陷。改法是"重新组织句子节奏与层次"，不动任何数字与结论。
