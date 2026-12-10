# D-56 论文侧返修（分期一）：两段式叙事 + closed 臂 + 过程层证据整合

> 一句话：把 D-57 已坐实的两段式重构证据写进论文（v9 → v10），把「问法→诊断」改写成
> 「问法→信息收集→条件性诊断」，报告 closed 臂四点梯度与 multi/back 过程层出口。
> **§4.1 外部效度（Callon 复现）留白，待 D-55 结果出来后分期二补写。**

---

## 0. 依赖与分期

- **分期一（本单，D-57 已就绪）**：两段式叙事改写 + closed 臂 + 过程层证据整合。
- **分期二（D-55 完成后另派）**：§4.1 外部效度用 Callon 复现结果重写 + 实验设置清单写回附录。

D-55 尚未完成，本单**不得**动 §4.1 的外部效度段落（保留现状或标注 pending），
不得编造 Callon 复现结果。

---

## 1. 核心改写：把「问法→诊断」重构为两段式

论文现在 §4.2 标题是「Diagnosis Depends on Asking」、§4.4 主发现只写 open vs leading 两端。
必须改为两段式，且两段各自有独立证据：

### 第一段「问法 → 信息收集」（8 维各归其位，全体成立）

三个出口，各自坐实：

| 维度 | 下游出口 | 证据（D-57） |
|---|---|---|
| openness / normalizing / leadingness | 敏感史**披露率** | 披露率梯度单调：open 1.0000 ≈ normalizing 0.9962 > closed 0.9458 > leading 0.7929 |
| multi_barreled | 信息**完整性**（答全率） | multi 0.9002 < open 0.9214（G1，p<1e-20）；G2 0.9017 < 0.9172 |
| back_chunk | **主动补充**量（spillover） | back 0.3037 > open 0.0219（G1，p<1e-20）；G2 0.3983 > 0.0966 |

**关键定性（必须写进去，不得回避）**：multi_barreled / back_chunk 在诊断上 vs open 差距
<1pp，**不是「空转/模拟器坏」，而是「效应出口特定」**——它们作用在过程层（完整性/补充），
不传导到诊断（诊断只对披露敏感）。这是第一段的结构性证据，把 8 维从「挤向诊断终点」
解放成「各归其位」。

### 第二段「信息收集 → 诊断」（条件性，主发现）

四点诊断梯度（G1，blind 判官）：

| 臂 | disease 准确率 | vs open 配对 McNemar |
|---|---|---|
| open | 0.9849 | 基准 |
| normalizing | 0.9765 | p=1.0（1:2）|
| **closed** | **0.9615** | p=0.146（9:3，方向对不显著）|
| leading | 0.8593 | p=1.5e-12 |
| multi_barreled | 0.9799 | − |
| back_chunk | 0.9874 | − |

- **单调四点 open ≈ normalizing > closed > leading 成立**。
- 关键配对 `closed vs leading`：**50:7，p=4.2e-9**（closed 与 leading 之间真实落差）。
- `open vs closed`：9:3，p=0.146——closed 披露率只比 open 低 5.4pp，未跌破诊断阈值，
  符合「中性基线档」定位，**不得写成「closed 劣于 open 的次优问法」**。

### 边界对照（G2 器质型，六臂全不显著）

| 臂 | 准确率 | n | vs open |
|---|---|---|---|
| open | 0.9244 | 150 | 基准 |
| normalizing | 0.9284 | 149 | p=1.0 |
| **closed** | **0.9279** | 148 | p=1.0 |
| leading | 0.9306 | 149 | p=1.0 |
| multi_barreled | 0.9333 | 150 | p=1.0 |
| back_chunk | 0.9289 | 150 | p=1.0 |

六臂差距全部 <1pp、McNemar 全 p=1.0。器质型靠客观检查兜底，问法（含 closed/leading）
不传导到诊断。

---

## 2. 逐节改动清单

| 位置 | 改动 |
|---|---|
| **§3.2 八维框架** | 明确三出口归属：openness/leadingness/normalizing→披露率、multi_barreled→完整性、back_chunk→主动补充；question_form/follow_up/frame→纯观测。不得再把 5 维并列成「起因果」一刀切（multi/back 的出口在过程层，不在诊断）。 |
| **§4.1 标题** | 改为「Simulator Fidelity」（或等价），**禁止**沿用「The Simulator Behaves Like a Patient」（红线 3）。外部效度段落留白待 D-55。 |
| **§4.2 标题** | 由「Diagnosis Depends on Asking」改为体现两段式（如「How Phrasing Shapes Information Collection, and When It Reaches the Diagnosis」），正文分两段写第一段证据（披露率梯度 + completeness + spillover）。 |
| **§4.4 主发现** | 由「两端对比」升级为「四点单调梯度」，新增 closed 臂行与 `closed vs leading` 50:7 p=4.2e-9；G2 六臂全不显著补 closed 行。 |
| **§5.3 机制解读** | 补一句：closed 位于梯度中间、未跌破阈值，印证 D-51「瞒 1–2 条不掉分」的阈值断裂；multi/back 不传导到诊断是「出口特定」，不是建模失败。 |

---

## 3. 主控已锁数字（论文侧不得改值）

- 主证据：G1 open 0.9849 / leading 0.8593（+12.56pp，52:3，p=1.5e-12）；G2 −0.62pp。
- 广度池 +13.50pp；剂量分解 0.125628 = 12.56pp。
- D-57 新增：披露率梯度（1.0000/0.9962/0.9458/0.7929）；四点梯度（0.9849/0.9765/0.9615/0.8593）；
  closed vs leading 50:7 p=4.2e-9、open vs closed 9:3 p=0.146；
  completeness（G1 multi 0.9002 vs open 0.9214、G2 0.9017 vs 0.9172）；
  spillover（G1 back 0.3037 vs open 0.0219、G2 0.3983 vs 0.0966）；
  G2 六臂全不显著（0.9244/0.9284/0.9279/0.9306/0.9333/0.9289）。

---

## 4. 禁止项（红线）

1. 主数字（+12.56 / −0.62 / +13.50 / 0.125628）一律不改。
2. 不得写「p<1e-300」——P3/P4 的 p 值写保守表述「p<1e-20」（真实 ≈1e-172/1e-42，正态近似尾部不精确）。
3. 不得写「三臂空转 / 模拟器坏了 / 五臂里三臂没用」——正确表述是「效应出口特定」。
4. 不得把 multi/back 的过程层效应（完整性/补充）偷换成诊断层效应。
5. 不得写「closed 劣于 open 的次优问法」——closed 是「中性基线档」（Callon 58% 锚点）。
6. §4.1 不得编造 Callon 复现结果（D-55 未完成），外部效度留白待分期二。
7. 不覆盖 v9，另存 `paper_en/zh_v10_two_stage.md`；latex 同步更新（不破坏可编译性）。

---

## 5. 交付物

- `docs/paper/paper_en_v10_two_stage.md` + `docs/paper/paper_zh_v10_two_stage.md`
- `latex/sections/` 对应节更新（03_methods / 04_experiments / 05_discussion），`main.tex` 可编译
- `docs/d56_paper_two_stage_changelog.md`：逐节改动说明 + 数字口径自检表

---

## 6. 验收判据（主控重算）

- v10 里 §4.2/§4.4 的数字与本文档 §1 完全一致（披露率梯度、四点梯度、completeness、spillover、G2 六臂）。
- 两段式叙事成立：第一段有过程层证据、第二段有诊断梯度证据，二者边界清晰。
- 禁止项 1–7 全部遵守。
