# 论文提交前待办清单（Submission Checklist）

> 集中记录投稿（ICML 2026）前必须研究/处理的开放项。按优先级排序，标注来源。

## 高优先级（投稿前必须定）

| # | 待办 | 现状 | 来源 |
|---|---|---|---|
| 1 | **匿名阶段 CoI 是否写具体基金资助** | ✅ 已查证 ICML 2026 官方要求：匿名投稿阶段**不写**具体基金（funding 声明仅 camera-ready 才加）；正文 Introduction 末尾的 `Conflict of Interest Disclosure` 段按「无相关财务冲突」匿名占位即可 | 用户 2026-12-10 + ICML Author Instructions |
| 2 | **标题最终定稿** | 候选 1（Where Questioning Changes the Diagnosis…）仍为工作标题 | D-52 起挂起 |
| 3 | **SMILE 性史 0.24 引用错配** | v11 已临时写「SMILE (n=2,349) for sexual history (0.24)」，但 SMILE 是否为 0.24 的正确出处未核实（原 Abidi 2018 是酒精文献）；D-62 W5 一并核实 3.8× 出处（Callon [16] 表号/页码 + 是否覆盖 medication adherence） | 历史遗留 + D-59 验收 |
| 4 | **camera-ready 切换** | `\usepackage[accepted]{icml2026}` + 填真实作者 + 加回 GitHub 链接 | latex/README |
| 5 | **VeriSim / MoBayes 参考文献核实** | VeriSim 标「EMNLP 2026 Findings」检索仅确认 arXiv:2604.10441 预印本；MoBayes arXiv:2604.20022 编号未逐一核验 | D-59 验收 + v12 复审次要3 |

## 中优先级（随分期补）

| # | 待办 | 现状 | 来源 |
|---|---|---|---|
| 6 | **§4.1 外部效度** | ✅ 已解决：D-55 Task A 定性循环论证 → D-59 T7 改「文献锚定参数化模型」诚实定位 + 三层论证，§4.1 标题 "Literature-Anchored, Not Learned" | D-55/D-59 |
| 7 | **实验设置恢复（模型/裁判/调用/κ/病例构建）** | ✅ 已解决：D-55 Task B 产 `experiment_setup_ledger.md`（判官 κ=92.78%），D-59 T3 写回 §4 开头 Setup 段 | D-55/D-59 |
| 8 | **D-58 多判官结果写回论文** | ✅ 已完成（D-60，v12）：§3.4 判官协议 + §4.7 多判官/跨 backbone 稳健性 + §5.4 局限，主数字零改动 | D-58/D-60 |
| 11 | **v12 复审意见返修（N1/N2/N4 必修 + N5/N3 讨论 + 次要）** | ✅ 已完成（D-61，v13）：N1 同厂商判官身份修正、N2 majority-vote + temp 0.7 辩护、N4 相关归因、N5 外推边界 + future work、N3 trade-off、次要 1/2/4/5；不采纳补回归/第三模型敏感性/医生子样本 | v12 复审（Weak Accept 6/10） |
| 12 | **第四轮数字底账清账 + 零成本写作（D-62）** | 已派 D-62：全文 Δ 与 McNemar 统一 majority 二值口径（headline +12.56→+12.31、器质 −0.62→+0.67、五处 Δ=(b−c)/N 闭合）；class-A 术语改名、伦理声明、补引 DIPSY/ClinVerse/US Triage Bench + 弱化 first/continuous、breadth 池筛选状态、删 closing exactly、CoBench 口径、3.8× 出处、写清披露函数查表机制 | 第四轮意见 A（Weak Reject 3/10 M1–M8）+ B（Weak Accept 6/10 W7/Q4/Q5） |
| 13 | **三项决定性实验（D-63）** | 已派 D-63：M1 病史依赖非行为定义对照（不典型冠脉/甲亢/狼疮/MS）、M4 披露率参数敏感性（closed=0.58）、M3 规则化 DSM 计数器复现 headline；依赖 D-62 新口径；不做 M2 对话增量/医生重判/W4 非 qwen 生成端。**与 D-62R 可并行**，M1 等价界已同步 ±3pp | 第四轮意见 A（M1/M3/M4 Must+Should） |
| 14 | **D-62 返工（D-62R）** | ✅ 验收通过：①TOST ±2pp→±3pp（CI [−1.245,+2.588]，±3pp 过/±2pp 不过）；②附录 12 模板剂量明细 52:3→49→+12.31；③§4.3 非盲 +28.14/−7.54/−15.83。主数字零改动 | D-62 验收 |
| 15 | **D-63 三项实验返工（D-63R）** | ✅ 已做，验收后发现更深问题：M4 修复机制对（`response_rng` case_seed + force_wording），但**扰动方向做反**（同时压 p0 抬 p1，把 closed 改成 leading，报出的"U 型"是 artifact）；且挖出 `response_rng` 复用 bug 是**全局 harness bug**——引出 D-64 | D-63 验收 |
| 16 | **主实验重跑 + M4 修正 + closed 结论改写（D-64）** | ✅ 已做，验收发现 2 处未闭环：①主实验重跑对齐（headline +12.31→+16.08(64:0)、G3 +17.60(185:9)、G2 +0.67）；②M4 敏感性单调下降通过；③closed 结论改三臂有序梯度；**但** leading 臂 52% normalizing 污染未消除（headline 仍低估）+ 论文 leading 披露率残留旧值 0.7929（L146 梯度自相矛盾） | D-63R 验收 |
| 17 | **leading 臂 force_wording 重跑 + 论文残留修复（D-65）** | 已派 D-65：①leading 臂 force_wording=leading 重跑（消除 52% normalizing 污染，与 closed 臂同款修复，headline 预期进一步放大）；②论文 leading 披露率 0.7929→重跑新值 + L146 梯度自相矛盾修复 + headline 回填 | D-64 验收 |

## 低优先级（camera-ready 可处理）

| # | 待办 | 来源 |
|---|---|---|
| 9 | 附录 B 降级为不可引用（D-31 P-4③，历史遗留，未动） | D-31 |
| 10 | 84% vs 86.1% 单事实冗余口径（已按 84% 主口径，86.1% 括号补注） | D-54 |
