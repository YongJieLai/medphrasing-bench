# D-56 论文侧返修（分期一）变更清单：v9 → v10 两段式叙事

> 对应派单 `docs/d56_paper_two_stage_dispatch.md`，证据结果 `docs/d57_two_stage_reframe_results.md`。
> 主线：把「问法→诊断」重构为「问法→信息收集→条件性诊断」两段式，各自独立证据。
> 头号数字未动（+12.56 / −0.62 / +13.50 / 0.125628）。

---

## 1. 逐节改动对照

| 位置 | 原文（v9） | 改后（v10） | 为什么 |
|---|---|---|---|
| §3.2 八维框架 | 5 维"起因果"+3 维"观测"一刀切 | 三出口归属：openness/leadingness/normalizing→披露率、multi_barreled→完整性、back_chunk→主动补充、question_form/follow_up/frame→纯观测 | 派单 §2：不得把 5 维并列成"起因果"一刀切（multi/back 的出口在过程层） |
| §4.1 标题 | Patient Fidelity: The Simulator Behaves Like a Patient | **Simulator Fidelity**；正文首句改为"internal-validity check, not a claim of external validity"；so-what 末尾补"外部效度（Callon 复现）留白待 D-55" | 红线 3 + 审稿 W1；不编造 Callon 复现（红线 6） |
| §4.2 标题 | Diagnosis Depends on Asking: CoBench | **How Phrasing Shapes Information Collection, and When It Reaches the Diagnosis** | 派单 §2 |
| §4.2 正文 | 只讲 CoBench | 分两段：**第一段**披露率梯度（1.0000/0.9962/0.9458/0.7929）+ completeness（0.9002/0.9214）+ spillover（0.3037/0.0219），标注"效应出口特定"；**第二段**CoBench −17.33pp 作第二段前提 | 派单 §1 第一段证据 |
| §4.4 主发现 | open vs leading 两端 | **四点单调梯度** open 0.9849 > normalizing 0.9765 > closed 0.9615 > leading 0.8593；补 closed vs leading 50:7 p=4.2e-9、open vs closed 9:3 p=0.146 | 派单 §2 |
| §4.4 G2 对照 | 只提 −0.62 两端 | **六臂全不显著**：open 0.9244 / normalizing 0.9284 / closed 0.9279 / leading 0.9306 / multi 0.9333 / back 0.9289，全 p=1.0 | 派单 §2 |
| §5.3 机制解读 | 无 closed 中间档 / 出口特定 | 补两句：closed 居梯度中间未跌破阈值（印证"丢 1–2 条不掉分"）；multi/back 不传导诊断是"出口特定"非建模失败 | 派单 §2 |

## 2. 数字口径自检表（与派单 §3 逐项核对）

| 数字 | 派单要求 | v10 实测 | 状态 |
|---|---|---|---|
| 披露率梯度 | 1.0000 / 0.9962 / 0.9458 / 0.7929 | 中英 latex 均含 | ✅ |
| 四点诊断梯度 | 0.9849 / 0.9765 / 0.9615 / 0.8593 | 中英 latex 均含 | ✅ |
| closed vs leading | 50:7, p=4.2e-9 | 中英 latex 均含 | ✅ |
| open vs closed | 9:3, p=0.146 | 中英 latex 均含 | ✅ |
| completeness | G1 0.9002 vs 0.9214；G2 0.9017 vs 0.9172 | 中英 latex 均含 | ✅ |
| spillover | G1 0.3037 vs 0.0219；G2 0.3983 vs 0.0966 | 中英 latex 均含 | ✅ |
| G2 六臂 | 0.9244/0.9284/0.9279/0.9306/0.9333/0.9289 | 中英 latex 均含 | ✅ |
| p 值保守表述 | 不写 p<1e-300，写 p<1e-20 | 统一 10⁻²⁰ | ✅ |
| 主数字 | +12.56 / −0.62 / +13.50 / 0.125628 不改 | 未动 | ✅ |

## 3. 禁止项核对（派单 §4，1–7）

| # | 禁止项 | 核对 |
|---|---|---|
| 1 | 主数字不改 | ✅ 未动 |
| 2 | 不写 p<1e-300 | ✅ 用 10⁻²⁰ |
| 3 | 不写"空转/坏了/没用" | ✅ 用"效应出口特定" |
| 4 | 不把 multi/back 过程层偷换诊断层 | ✅ 明确"<1pp 诊断差" |
| 5 | 不写"closed 劣于 open 次优" | ✅ 写"中性基线档/梯度中间点" |
| 6 | §4.1 不编造 Callon 复现 | ✅ 留白标注待 D-55 |
| 7 | 不覆盖 v9，另存 v10；latex 同步可编译 | ✅ 另存 v10；latex 编译 8 页成功 |

## 4. 额外完成（用户要求）

- **Conflict of Interest Disclosure 段**：按 ICML 2026 官方规范（`Author Instructions`）加在 Introduction 末尾，匿名版按「无相关财务冲突」占位。查证结论：匿名投稿阶段**不写具体基金**，funding 声明仅 camera-ready 才加。
- **提交前待办清单** `docs/SUBMISSION_CHECKLIST.md`：集中记录 CoI 基金问题（已解答）、Abidi 引用错配、标题定稿、camera-ready、§4.1 外部效度（D-55）、实验设置恢复（审稿 W3）等开放项。

## 5. 未做（待分期二 / 主控）

- **§4.1 外部效度正文**：Callon 复现结果（D-55 未完成），留白 pending。
- **实验设置恢复**（审稿 W3 P0）：需执行侧/主控补材料。
- **摘要/§1 Intro 是否同步两段式**：主数字与核心主张未变，本单未改摘要；如需在摘要体现两段式待主控裁定。

## 6. 交付物清单

- `docs/paper/paper_en_v10_two_stage.md`（新增，v9 未动）
- `docs/paper/paper_zh_v10_two_stage.md`（新增，v9 未动）
- `latex/sections/01_introduction.tex`（+CoI 段）
- `latex/sections/03_methods.tex`（§3.2 三出口）
- `latex/sections/04_experiments.tex`（§4.1/4.2/4.4）
- `latex/sections/05_discussion.tex`（§5.3）
- `latex/main.pdf`（重编译，8 页，US letter）
- `latex/README.md`（CoI 条目更新）
- `docs/SUBMISSION_CHECKLIST.md`（新增）
- `docs/d56_paper_two_stage_changelog.md`（本文档）
