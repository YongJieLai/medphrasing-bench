# D-57 主线两段式重构：补 closed 臂 + 过程层落盘

> 一句话结论：主线从「问法→诊断」重构为「**问法→信息收集→条件性诊断**」两段式。
> 本单补两样东西让 8 维各归其位：① 补 **closed 臂**，把问法梯度补成
> open ≈ normalizing > closed > leading 的单调四点（正面回应审稿 W4「草人对比」）；
> ② 重跑对话落盘**完整 turns**，提取 multi_barreled 的完整性效应、back_chunk 的
> 主动补充效应（坐实它们作用在过程层，而非诊断层）。
> **不重跑诊断判官**（open/leading/normalizing/multi/back 五臂复用 D-49 已落盘的
> p_correct），只有 closed 臂需要新跑判官。

---

## 0. 为什么派这一单（背景，执行侧必须理解）

D-49 五臂结果（G1 深度池 398 例，blind 判官）：

| 臂 | p_correct | vs open |
|---|---|---|
| open | 0.9849 | 基准 |
| leading | 0.8593 | −12.56pp |
| normalizing | 0.9765 | −0.84pp |
| multi_barreled | 0.9799 | −0.50pp |
| back_chunk | 0.9874 | +0.25pp |

主控深挖代码后确认，这不是「模拟器坏了 / 三臂空转」，而是两个结构性问题：

1. **问法梯度断了（缺 closed 中间档）**：Callon 2016 的真实结论是一条单调梯度
   open/normalizing(100%) > closed(58%) > leading(22%)。模拟器忠实复现了这条梯度
   （边际披露率 ≈89% > 62% > 40%），但 D-49 只测了两端（open 与 leading），中间那档
   closed 压根没进实验。所以现在只有「最好 vs 最坏」两个点，不是完整梯度。

2. **效应出口特定（multi/back 测错了指标）**：三个维度各有下游出口，本不该都指向
   「诊断对错」：
   - openness / leadingness / normalizing → 敏感史**披露率**（`concealment_response.py`
     的 `wording_type` / `DISCLOSE_TABLE`，Callon 锚定）；
   - multi_barreled → 信息**完整性**（`sample_behavior` 的 `completeness`，NICHD 锚定）；
   - back_chunk → **主动补充**量（`decide_stance` 的 `elaborate → spillover`，动机性访谈锚定）。

   D-49 用「深度池 + 诊断准确率」去测全部 5 臂，而深度池里敏感史=唯一区分性证据、
   诊断只对「披露」敏感，所以完整性/补充维度的效应被天然压死 → 看起来「没用」。
   **真相是它们作用在过程层，不传导到诊断层。**

据此主线重构为两段式（已写进 `CONTROLLER_HANDOVER.md` §6 红线）：

```
问法 → 信息收集（第一段，全体成立，8 维各归其位）
         ├─ openness/leadingness/normalizing → 披露率
         ├─ multi_barreled → 完整性
         └─ back_chunk → 主动补充
      → 诊断（第二段，条件性传导：只在行为定义型 × 敏感史=区分性证据时成立）
```

---

## 1. 任务分解

### Task A：G1 深度池（398 例）全 6 臂对话重跑 + closed 判官

- 6 臂 = open / normalizing / **closed** / leading / multi_barreled / back_chunk。
- 复用 D-49 的对话 harness（`run_routea_phase1` → `run_dialogue`，hide_mode="response"，
  seed=42，max_turns=16），**唯一改动：落盘完整 `turns`**（含 `tags` / `behavior` /
  `response_decisions` / `items_said` / `items_withheld`），不要像 D-49 的 `process_one`
  那样只提 `n_sens_disclosed` 而丢弃 turns。
- closed 臂的医生模板已存在（`m3_2_harness.py` 的 strategy 集合含 "closed"），直接用。
- closed 臂跑 blind 判官（qwen-max 3 reps 诊断 + qwen-plus 判等，同 D-49 口径）。
- open/leading/normalizing/multi/back 五臂**不重跑判官**，复用 D-49 已落盘的
  `outputs/d49_main_conduction/{g1}/{arm}/dialogues_s*.jsonl` 的 `p_correct`。

### Task B：G2 器质对照（150 例）全 6 臂对话重跑 + closed 判官

- 同上。验证器质型在 closed 臂也不传导（边界对照稳健性）。
- open/leading/normalizing/multi/back 五臂诊断复用 D-49 G2 落盘。

### Task C：过程层汇总（本单的核心新增证据）

从 6 臂落盘的 turns 提取（分臂统计，G1 深度池为主）：

- **披露率梯度**：open / normalizing / closed / leading 四臂的敏感史披露率
  （`n_sens_disclosed / n_sens_total`，per-case mean 口径，与 D-49 一致）。
- **completeness 率**：multi_barreled vs open 两臂的「答全率」
  （turns 里 `behavior.completeness == 1` 的比例）。
- **spillover 率**：back_chunk vs open 两臂的「主动补充率」
  （turns 里 `behavior.relevance == "spillover"` 的比例）。

### Task D：四点梯度诊断汇总

- G1 深度池 open / normalizing / closed / leading 四点诊断准确率 + 配对 McNemar
  （open vs closed、closed vs leading、normalizing vs open）。
- G2 器质对照六臂诊断准确率（验证全不显著）。

---

## 2. 验收判据

| # | 判据 | 预期 |
|---|---|---|
| P1 | closed 敏感史披露率 | **显著低于 open、高于 leading**（中间档） |
| P2 | closed 诊断准确率 | **介于 open 与 leading 之间**，四点单调 open ≈ normalizing > closed > leading |
| P3 | multi_barreled 的 completeness 率 | **显著低于 open**（连珠炮降低答全率） |
| P4 | back_chunk 的 spillover 率 | **显著高于 open**（回述促进主动补充） |
| P5 | G2 器质型六臂诊断 | **全部不显著**（closed/leading 等对器质型均不传导） |

> P3/P4 是「方向性 + 显著性」双判据：显著性用配对检验（同病例不同臂）或按实际
> 数据结构选合适检验，如实报；若 P3/P4 只有方向不显著，仍落盘报方向，不算单失败
> （因为它们是过程层新证据，不是主证据）。P1/P2 是硬判据（closed 必须落中间档）。

---

## 3. 红线与禁止项（违反 = 单失败）

1. **主数字一律不改**：+12.56pp / −0.62pp / +13.50pp / 剂量分解 0.125628 必须与
   D-49/D-51 完全一致。closed 是新数字，open/leading 复用 D-49，不得重跑判官制造新值。
2. **诊断判官必须 blind**（D-43 铁律）：closed 判官只喂证据清单，不看医生问话措辞。
3. **不得把 multi/back 的「过程层效应」偷换成「诊断效应」**：它们诊断不显著就写
   不显著，其下游出口是 completeness/spillover。
4. **closed 是「中性基线档」**（Callon 58% 锚点），不是被淘汰的旧臂——不得在报告里
   把 closed 写成「劣于 open 的次优问法」而忽略它是梯度中间点。
5. **8 维归类不得擅自改动**：openness/leadingness/normalizing/multi_barreled/back_chunk
   是起因果（有下游出口），question_form/follow_up/frame 是纯观测（描述性刻画）。
   这条已在 D-54 主控裁定，本单沿用。

---

## 4. 交付物

- `docs/d57_two_stage_reframe_results.md`：结果文档（P1–P5 判据逐项 + 四点梯度表 +
  过程层效应表 + 8 维各归其位的总表 + 诚实边界）。
- `outputs/d57_two_stage/`：6 臂完整 turns 落盘（含过程字段）+ closed 判官落盘 +
  汇总 JSON。
- `data/d57_two_stage.tar.gz`：落盘打包。

---

## 5. 成本预估（执行侧落地时自评，不必精确）

- 对话重跑：G1 398×6 + G2 150×6 = 3,288 例对话（qwen-flash 医生 + 渲染，便宜）。
- 判官：仅 closed 新跑 = 548 例 × 3 reps ≈ 1,644 次诊断 + 判等（qwen-max/qwen-plus）。
- open/leading/normalizing/multi/back 五臂判官零成本（复用 D-49）。

---

## 6. 依赖与顺序

- 独立单（不依赖 D-55 Callon 复现）。但 D-56（论文侧返修）依赖本单的 closed 臂 +
  过程层落盘，决定 §4 两段式叙事的写法。
- 执行侧可与 D-55 并行，也可先做本单（closed 是硬缺口，优先级不低）。
