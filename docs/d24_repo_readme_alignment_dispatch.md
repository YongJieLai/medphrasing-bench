# D-20261208-24 派单：仓库自述对齐（README + STATUS + 声明↔文件映射表）

> 主控 · 2026-12-08 · 给执行侧。**纯文档任务，禁动代码、禁重跑实验。**

## 0. 背景与目标

审稿人 v2 复审（会点开 GitHub 的 AC）去核了仓库，发现 **5 个"论文声明 ↔ 仓库事实不一致"问题（A–E）**，并明说"论文诚实度应向自己仓库的 README 对齐"。

主控逐条核验后判定：**根因不是论文造假，是 README / STATUS 严重过时**——README 停在 12-02 的 step1 状态、STATUS 停在 12-03 的 M3-2 派单状态，都没更新到 12-04~08 的 CoBench 完整 benchmark（D-14→D-23）。

**目标**：把两份过时文档对齐到代码真实状态，并补一张"论文声明 ↔ 仓库文件"映射表，让 AC 一眼能定位每个数字的脚本/数据/落盘。

**判据（本单唯一验收标准）**：AC 按映射表点开对应脚本，能看到与论文一致的数字，无"声明与仓库脱节"。

---

## 1. 动作 1：更新 `README.md`（逐句写死，禁止自由发挥）

### 1.1 顶部命名对齐（论文叫 CoBench）

在 README 标题 `# MedPhrasingBench` 正下方、三行 blockquote 之前，新增一行：

> **本仓库在论文中称为 CoBench。**（MedPhrasingBench 是仓库名，CoBench 是 benchmark 名，同一物。）

### 1.2 §2 L3 关系层：改"全部空白"→"已实现"

**原文**：`### L3 关系层：患者愿不愿意说（**全部空白**）`

**改为**：`### L3 关系层：患者愿不愿意说（已实现）`

L3 表格的"状态"列，四行 `⬜ 待补` 需按**真实实现**改写。真实实现不是 R1–R4 四维逐一做完，而是以下两个统计锚（写进表格上方一行说明，替换原"全部空白"）：

> L3 的实现走的是**文献锚定的统计层**，不是 prompt 规则：`src/latent_hide.py`（P_HIDE_BY_SLOT：substance/alcohol 0.37、sexual 0.24、medication 0.16，状态性一次性隐瞒）+ `src/concealment_response.py`（DISCLOSE_TABLE，Callon 2016 锚定：羞耻话题 open/normalizing 诱导披露、非羞耻话题 neg_closed 诱导披露）。

原表格 R1–R4 四行保留，但"状态"列改为：`🔶 已由 latent_hide + concealment_response 覆盖（非四维逐一实现）`。

### 1.3 §2「现有覆盖的问题」整段替换

**原文**（"四维全部落在 L1 与 L2，L3 一维未做……补上 L3 才是问诊能力……L3 也是与现有工作拉开距离最干净的地方"整段）

**改为**：

> 原 step1 阶段只做了 L1/L2，L3 曾空白。M2 起已补上 L3（文献锚定隐瞒率 + 问法诱导披露），并据此测出诱导披露效应 OR 11.5–17（p=6.4e-23，见 `docs/d19_elicitation_gradient_results.md`）。L3 是「问法→披露」评测的核心承重层。

### 1.4 §3 H1「⚠️是定义性」：保留但加澄清

H1 表格行 `⚠️ 是` **保留不动**（它是 step1 的操纵检查，诚实标注是对的）。

在 §3 表格下方、`> 关键区别：H1 说…` 那段之前，新增一句澄清：

> 说明：H1 是 **step1 真实语料测量的操纵检查**（证明标注有效），不是论文的核心发现。CoBench 的「说多少」轴是**问法→披露→诊断的传导设计**（配对、每例自为对照），与 H1 不是一回事，见 `docs/BENCHMARK_FINAL_CONCLUSION.md`。

### 1.5 §4.1「真实英文医患对话」→ 改措辞（审稿人附带点属实）

**原文**：`MTS-Dialog（1501 段真实英文医患对话，逐轮对齐）`

**改为**：`MTS-Dialog（EACL 2023，1501 段由医学注释员与临床医生合作撰写的模拟医患对话，逐轮对齐）`

> 事实核验：MTS-Dialog 公开描述明确为「由医学注释员和临床医生合作生成、为合成数据」，不是逐字记录的真实对话。原"真实"措辞必须改。

### 1.6 §4.1「⚠️没控制 P5」：保留但补澄清

`> ⚠️ 这批结果目前没有控制对话阶段（P5）……对外只能写「观测到关联」。` **保留**（对 step1 成立）。

其后补一句：

> 注意：此限制仅针对 **step1 的真实语料测量**。CoBench（M3/M4，D-14→D-23）用的是**配对设计**（同一病例自为对照），时机天然控制，不适用本条限制。

### 1.7 §4.2 E3「⚠️这是循环论证」：删自曝、改"已替换"

**原文**：`> ⚠️ 这是循环论证：src/patient.py 的 system prompt 里直接写了「开放式要多展开、封闭式要简短」……`

**改为**：

> 说明：该对照是 M2 改造**之前**的管线自检（system prompt 硬编码规则）。M2 起 `src/patient.py` 已改为从 `ConditionalSimulator`（3 维条件概率表 + Laplace 平滑）采样行为，system prompt 只留中立约束，循环规则已删除。此表仅作历史记录保留。

### 1.8 §5「L3（规划中）」与「关系维度 无」：改已实现

- 表格行 `| 关系维度 | 无 | L3（规划中） |` → `| 关系维度 | 无（门控） | L3 文献锚定隐瞒率 + 问法诱导披露（已实现） |`
- 表格行 `| 隐瞒建模 | 开关（说/不说）… | **由措辞驱动的连续函数**… |` 保留不动（正确）。

### 1.9 §6 快速开始：补 CoBench 复现入口

在 §6 代码块后新增一段：

```markdown
### CoBench 复现（论文数字）

# 完整 benchmark（7 基线 × B 类病例，Q1/Q4/Q5 判据）
python3 scripts/d14_rerun.py --cases data/p2self_formal140_20261203.json --outdir outputs/d20_subtask_b
# 扩样本（说多少传导 +7.33pp p=0.0347）
python3 scripts/d23_expand_cases.py   # 用 data/p2self_expand_20261208.json
python3 scripts/d23_summarize.py
# 诊断错误归因 / 功效分析（离线，复用落盘）
python3 scripts/d21_error_attribution.py
python3 scripts/d22_power_analysis.py
```

> 完整复现说明与声明↔文件映射见 `docs/REPO_PAPER_MAPPING.md`。

### 1.10 §7 目录：补 CoBench 脚本/数据

在目录代码块里补（保持原 step1 条目不动，新增区块）：

```
# CoBench（M3/M4，D-14→D-23）
scripts/d14_rerun.py            # 7 基线 harness + Q1/Q4/Q5 判据
scripts/d23_expand_cases.py     # 新造病例扩样（+54 例）
scripts/d23_summarize.py        # 扩样汇总 + McNemar
scripts/d21_error_attribution.py # 诊断错误归因（E1/E2/E3）
scripts/d22_power_analysis.py   # 功效分析
scripts/m4_check.py             # 检查兜底（Q4）
data/p2self_formal140_20261203.json   # 正式池 140（B 100 / A 40）
data/p2self_expand_20261208.json      # 扩样池 +54
docs/BENCHMARK_FINAL_CONCLUSION.md    # benchmark 最终结论
docs/REPO_PAPER_MAPPING.md            # 论文声明 ↔ 仓库文件映射
```

### 1.11 §8 下一步：更新为已完成

**原文**：`- [ ] M1 … ← 最高优先 / - [ ] M2 … / - [ ] M3 …` 三行

**改为**：

```
- [x] M1 补 P5（时机）协变量 → 已过（H2 0.982 / H3 1.214 / H4 0.685 / H5 0.649）
- [x] M2 条件概率表替换 prompt 规则 → 已完成（ConditionalSimulator）
- [x] M3 自由问诊 harness → 已完成（d14_rerun.py + m4_check.py）
- [x] L3 隐瞒建模 → 已完成（latent_hide + concealment_response，OR 11.5–17）
- [ ] L1 的 F4 预设负载 / F6 否定形式 → 仍待补（非主线）
- [ ] 人工盲标 200 条 → 仍待补（非主线）
- [ ] 换第三方模型做 AIU 抽取 → 仍待补（非主线）
```

---

## 2. 动作 2：更新 `STATUS.md`

STATUS 是一页纸白话版，停在 12-03 M3-2。**不要重写全文**（它记录的项目早期踩坑史有留存价值），只做两件事：

1. **顶部"更新"时间戳**改为 `2026-12-08`，并加一句指向最新结论：

   > ⚠️ 本页记录到 M3-2 为止的进展。M3/M4 完整 benchmark（CoBench，D-14→D-23）的最终结论见 [BENCHMARK_FINAL_CONCLUSION.md](docs/BENCHMARK_FINAL_CONCLUSION.md) 与 [REPO_PAPER_MAPPING.md](docs/REPO_PAPER_MAPPING.md)。

2. **"现在到哪一步"表**（§第 21-36 行）追加三行（M3/M4 行已存在则更新）：

   | 阶段 | 内容 | 状态 |
   |---|---|---|
   | M3/M4 主结果 | 挖掉「只能靠问」的关键证据，诊断掉 −17.33pp；阴性对照 0.0 | ✅（`docs/m4_results.md`） |
   | CoBench 三维度 | 说多少 0.989>0.950 / 诱导披露 OR 11.5–17 / 检查兜底 1.0 vs 0.028 | ✅（`docs/BENCHMARK_FINAL_CONCLUSION.md`） |
   | 端到端 A→C | 说多少传导 +7.33pp p=0.0347（扩样 150 例坐实）；检查兜底传导 2.0pp 未坐实 | ⚠️ 方向全正、部分坐实 |

---

## 3. 动作 3：新建 `docs/REPO_PAPER_MAPPING.md`（核心交付物）

一张表，让 AC 能定位每个论文数字 → 脚本 → 数据 → 落盘报告。**必须逐条写死，不许留空或写"见报告"**：

| 论文声明 | 数值 | 承载脚本 | 数据文件 | 落盘报告 |
|---|---|---|---|---|
| 说多少：不可瞒披露率 open > closed | 0.989 vs 0.950 | `scripts/d14_rerun.py`（Q1_efficiency） | `data/p2self_formal140_20261203.json` | `docs/d20_subtask_b_close_results.md` |
| 诱导披露 normalizing vs closed | OR 11.5–17.0，p=6.4e-23 | `scripts/d14_rerun.py`（R3，directed_slot 定向模式） | 同上 | `docs/d19_elicitation_gradient_results.md` |
| 检查兜底：精准 vs 广谱 | 1.000 vs 0.028 | `scripts/d14_rerun.py`（Q4_check_bailout）+ `scripts/m4_check.py` | 同上 | `docs/d20_subtask_b_close_results.md` |
| 说多少传导（扩样后） | +7.33pp，p=0.0347，n=150 | `scripts/d23_expand_cases.py` + `scripts/d23_summarize.py` | `data/p2self_expand_20261208.json` | `docs/d23_expand_results.md` |
| 披露→诊断净效应（旧主结果） | 疾病 −17.33pp / 病因 −20.67pp | `scripts/m4_run.py` + `scripts/m4_check.py` + `scripts/verify_m3_1e.py` | `data/p2self_formal140_20261203.json` | `docs/m4_results.md`、`docs/m3_1e_results.md` |
| 诊断层噪声上限（E1） | 1−acc(V0)=0.110 | `scripts/d21_error_attribution.py` | D-20 落盘 `outputs/d20_subtask_b/` | `docs/d21_error_attribution_results.md` |
| 功效分析（说多少传导） | 0.405 < 80%（n=98） | `scripts/d22_power_analysis.py` | —（纯计算） | `docs/d22_elicitation_transfer_power_results.md` |

映射表开头必须加一段**口径说明**：

> 论文的 benchmark 名 = CoBench；仓库名 = MedPhrasingBench，同一物。主结果分两段叙事：① 旧主结果 B→C「挖关键证据→诊断掉 −17.33pp」（M3/M4）；② 新评测框架「三维度给问法打分」（说多少 / 诱导披露 / 检查兜底，D-14→D-23）。诊断层（A→C 端到端）是方向性效度证据，非主判据——V0 全信息天花板仅 0.89，诊断判官自带 ~11% 噪声，效应 2–9pp 被其淹没（D-21 坐实）。

---

## 4. 禁动区（写死，防止误伤）

1. **禁改任何代码**（src/ scripts/ data/ 全部不动）。
2. **禁重跑任何实验**。
3. **禁改 `docs/` 下除 README/STATUS/新映射表之外的其他文档**（各实验报告、BENCHMARK_FINAL_CONCLUSION、PAPER_HANDOVER、PROJECT_CHARTER 都不动）。
4. **禁改 §3 H1「⚠️是」的诚实标注**（那是 step1 的正确自省，不是错误）。
5. **禁删 STATUS 的历史踩坑内容**（只加时间戳指针 + 追加表格行）。

---

## 5. 验收判据

| # | 判据 | 通过标准 |
|---|---|---|
| A | README §2 L3 | 不再出现"全部空白/一维未做"，出现 latent_hide + concealment_response + OR 11.5–17 |
| B | README §4.2 | 不再出现"这是循环论证"，改为"M2 已替换为条件概率表" |
| C | README §4.1 | MTS-Dialog 措辞改为"模拟对话"，不再写"真实" |
| D | README §7/§8 | 目录含 d14_rerun/d23_expand_cases/m4_check + 数据文件；下一步 M1/M2/M3 勾选完成 |
| E | STATUS | 时间戳 12-08 + 指向最终结论 + M3/M4、CoBench 三维度、端到端三行 |
| F | 映射表 | 7 行全填，无"见报告"空行；口径说明含"诊断层是方向性证据非主判据" |
| G | 命名 | README 顶部说明"论文称 CoBench" |
| H | 自检 | `git diff --stat` 仅含 README.md、STATUS.md、docs/REPO_PAPER_MAPPING.md 三个文件 |

---

## 6. 交付

- 提交信息建议：`docs: repo self-description alignment - README/STATUS update + paper-repo mapping (D-24)`
- 推送后回报主控：改动文件清单 + 三个文件的 diff 摘要（关键句改前/改后对照）。
