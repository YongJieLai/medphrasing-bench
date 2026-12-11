# D-70 —— 仓库门面文档同步 + 目录归档整理

> 派单时间：2026-12-11
> 类型：纯文档 / 归档整理，**禁改代码、禁重跑实验、禁删历史数据**
> 优先级：P1（投稿前仓库整洁度，AC 会点开 GitHub 核对）
> 依赖：**D-69 完成后执行**（本单要同步的 G2 数字是 D-69 清洗后的 137 例 / +1.46）

---

## 0. 背景与目标

主控盘点仓库，发现**三份门面文档全部停在 D-24（12-08）状态**，数字是旧主结果，与论文 v14 严重脱节：

| 文档 | 现状 | 问题 |
|---|---|---|
| `README.md` | 停在 12-08，主结果是旧 B→C「−17.33pp / +7.33pp / OR 11.5–17」 | 未同步论文 v14 的 +35.93 / +1.46 / +39.00 |
| `STATUS.md` | 停在 12-08，记录到 M3-2 | 未指向最新主结果 |
| `docs/REPO_PAPER_MAPPING.md` | 映射的是旧脚本 d14_rerun / d23_expand_cases / m4_check | 主实验早已换成 d64/d65/d68 |

另有 3 处「乱」：
1. **顶层散落 5 个 `run_*.sh`** 临时运行脚本（d63r/d64/d65/d68 的），应在 scripts/ 下归档。
2. **`data/` 无清单**：20+ 个 tar.gz + 一堆 p2self_*.json，分不清哪些是论文引用的当前数据、哪些是历史中间产物。
3. **`docs/paper/` 堆了 20 个版本**（v5~v14 中英），当前主稿是 v14，其余应归档。

**目标**：把门面文档同步到论文 v14 真实状态，把目录整理清爽，让任何点开 GitHub 的人（AC / 审稿人 / 复现者）能一眼定位每个论文数字 → 脚本 → 数据 → 报告。

**本单唯一原则**：**只归档、登记、同步，不删任何文件。** 数据全是 git 跟踪的审计线索，删了反而丢证据链；真要「仓库瘦身」另开一单讨论。

---

## 1. 权威数字源（锁死，执行侧从论文抄，禁自编）

**唯一数字源 = `docs/paper/paper_en_v14_numerical_ledger.md`**。执行侧写进 README/STATUS/MAPPING 的所有数字必须与该文件逐字一致。以下为主控逐例重算验收后的锁定值，供执行侧对照（若与论文 v14 有出入，**以论文 v14 为准，并停下回报**）：

| 结果 | 锁定值 |
|---|---|
| **G1 深度池主效应**（398 例行为定义池） | **+35.93pp**（McNemar 144:1，p=6.5×10⁻⁴²），三臂 open 0.9950 > closed 0.9271 > leading 0.6357 |
| **G2 器质对照**（D-69 清洗后 137 例） | **+1.46pp**（3:1，p=0.625，small and non-significant；TOST 90% CI [−0.94, +3.87] 边际超 ±3pp） |
| **G3 广度池**（5049 池抽 1000，seed 42） | **+39.00pp**（398:8，p=2.1×10⁻¹⁰⁶） |
| 三项决定性实验 | M1 病史依赖 +22.50（36:0）；M3 规则化 DSM 复现 +19.35（77:0）；M4 披露率参数敏感性（p1 0.05→0 单调降） |
| D-68 复现四组 | 非盲 +47.24（189:1）；多种子 +17.10 / +11.20；多判官 qwen-plus +34.92 / deepseek-chat +32.91；backbone +40.95（165:2） |
| 阶段二前提（B→C，保留为背景） | 挖关键证据 −17.33pp；阴性对照 −0.95pp（**是不同量纲，与 +35.93 不可直接比**） |

> ⚠️ **G2 数字依赖 D-69**：论文 v14 摘要仍写 150 例 / +1.33，D-69 完成后才是 137 例 / +1.46。本单排在 D-69 之后，README 直接写 137 / +1.46，避免二次返工。

---

## 2. 任务一（核心）：`README.md` 同步到论文 v14

README 现有结构（§1 问题 / §2 维度 / §3 假设 / §4 证据 / §5 分野 / §6 快速开始 / §7 目录 / §8 下一步 / §9 参考）**保留不动**，只做以下更新：

### 2.1 §4 证据后新增「CoBench 主结果（论文 v14）」小节

在 §4.2 模拟器对照之后、§5 分野之前，插入一节，内容**逐字对齐论文 v14 摘要**（三池边界 + 三项决定性实验 + 复现），核心三行：

```markdown
### 4.3 CoBench 主结果（论文 v14）

- **行为定义病（398 例深度池）**：open vs leading 使疾病级准确率移动 **+35.93pp**（McNemar 144:1，p=6.5×10⁻⁴²）；三臂单调 open 0.9950 > closed 0.9271 > leading 0.6357。
- **器质对照（137 例）**：同一对比移动 **+1.46pp**（3:1，p=0.625，small and non-significant）——效应被疾病本体边界锋利地调制。
- **广度池（5049 池抽 1000，seed 42）**：方向复现 **+39.00pp**（398:8，p=2.1×10⁻¹⁰⁶）。
- 机制：0.56 的披露差经「均匀压制 × 阈值断裂」放大为 35.93pp 诊断差；三项决定性实验（M1 病史依赖 +22.50、M3 规则化 DSM +19.35、M4 披露率单调）+ 四组复现（非盲/多种子/多判官/backbone）全部闭环。
```

### 2.2 §6「CoBench 复现（论文数字）」命令替换

现存的 `python3 scripts/d14_rerun.py …` 等 5 行命令，替换为**当前主实验的复现入口**（脚本名以 scripts/ 实际存在为准）：

```bash
# 主实验：398 例深度池，三臂 open/closed/leading（盲判，response_rng 已修复）
bash run_d64_main_rerun.sh
bash run_d65_leading_rerun.sh      # leading 臂 force_wording 重跑（修复 normalizing 污染）
# 复现四组：非盲判官 / 多种子 / 多判官 / backbone
bash run_d68_replication_rerun.sh
# G2 器质池清洗（150→137，剔 13 例行为定义）
# 见 docs/d69_g2_cleanup_backfill_dispatch.md
```

### 2.3 §7 目录：补最新脚本与数据

在目录代码块补（保留原 step1 / 早期 CoBench 条目，追加新区块）：

```
# CoBench 主实验（论文 v14，D-64→D-69）
scripts/d64_main_rerun.py        # 主实验重跑（response_rng 修复后）
scripts/d65_leading_rerun.py     # leading 臂重跑（normalizing 污染修复）
scripts/d68_replication_rerun.py # 复现四组（非盲/多种子/多判官/backbone）
scripts/d67_g2_audit.py          # G2 器质池构成核查
data/p2self_d48_deep.json        # G1 深度池（398 例行为定义）
data/p2self_d48_broad.json       # G3 广度池（5049 例）
docs/paper/paper_en_v14_numerical_ledger.md  # 论文当前主稿
```

### 2.4 §8 下一步：更新

把「下一步」里的旧待办清掉，改为指向当前收口状态 + camera-ready 待办（ICML 双盲匿名化 / COI 声明 / icml2026.sty），并删掉已过时的「换第三方模型做 AIU 抽取」等 step1 时代旧待办（已在主实验里闭环）。

---

## 3. 任务二：`STATUS.md` 刷新（只加指针，不重写全文）

STATUS 一页纸保留其早期踩坑史（有留存价值），只做两件事：

1. 顶部「更新 2026-12-08」→ `2026-12-11`，并把「本页记录到 M3-2 为止」那句后的指针，追加指向论文 v14：
   > 最新主结果（论文 v14）：G1 深度池 +35.93（144:1）／ G2 器质对照 +1.46（p=0.625）／ G3 广度池 +39.00（398:8）。见 [paper_en_v14_numerical_ledger.md](docs/paper/paper_en_v14_numerical_ledger.md)。
2. 「现在到哪一步」表追加一行主结果（数值以 §1 锁定值为准）。

---

## 4. 任务三：重写 `docs/REPO_PAPER_MAPPING.md`（核心交付物）

把旧映射表的 7 行（d14_rerun 时代）**整表替换**为新数字 → 脚本 → 数据 → 落盘报告的映射。必须逐条写死，禁留空、禁写「见报告」：

| 论文声明 | 数值 | 承载脚本 | 数据文件 | 落盘报告 |
|---|---|---|---|---|
| G1 深度池主效应 | +35.93pp（144:1，p=6.5×10⁻⁴²） | `scripts/d64_main_rerun.py` + `scripts/d65_leading_rerun.py` | `data/p2self_d48_deep.json`（398 例） | `docs/d65_leading_rerun_results.md` |
| G2 器质对照 | +1.46pp（3:1，p=0.625，137 例） | `scripts/d67_g2_audit.py`（+ D-69 黑名单过滤） | `data/d67_g2_audit.tar.gz` | `docs/d67_g2_pool_audit_results.md` |
| G3 广度池 | +39.00pp（398:8） | `scripts/d64_main_rerun.py`（breadth 分支） | `data/p2self_d48_broad.json`（5049 池） | `docs/d64_main_rerun_results.md` |
| M1 病史依赖对照 | +22.50（36:0） | `scripts/d63_m1_history_dependent.py` | `data/d63_decisive_experiments.tar.gz` | `docs/d63_decisive_experiments_results.md` |
| M3 规则化 DSM 复现 | +19.35（77:0） | `scripts/d63_m3_rule_counter.py` | 同上 | 同上 |
| M4 披露率敏感性 | p1 0.05→0 单调降 | `scripts/d64_m4_sensitivity.py` | `data/d64_main_rerun.tar.gz` | `docs/d64_main_rerun_results.md` |
| D-68 复现四组 | 非盲 +47.24 / 多种子 +17.10,+11.20 / 多判官 +34.92,+32.91 / backbone +40.95 | `scripts/d68_replication_rerun.py` | `data/d68_replication_rerun.tar.gz` | `docs/d68_replication_rerun_results.md` |

表头保留原口径说明，但把「旧主结果 B→C −17.33」降级为**背景**（明确标注「不同量纲，与 +35.93 不可直接比」，与论文 §4.3 的 −17.33 是 counterfactual removal、+35.93 是 between-arm difference 一致）。

---

## 5. 任务四：顶层 `run_*.sh` 归档

顶层 5 个脚本：`run_d63r_m4_all.sh`、`run_d64_m4_sensitivity.sh`、`run_d64_main_rerun.sh`、`run_d65_leading_rerun.sh`、`run_d68_replication_rerun.sh`。

- `git mv` 到 `scripts/` 下（与它们调用的 .py 同目录）。
- 归档前先 `grep -rn "run_d63r_m4_all\|run_d64_\|run_d65_\|run_d68_"` 确认无文档/脚本按旧路径引用；若有引用，同步改路径。
- 移动后 README §2.2 的复现命令相应改路径（`bash scripts/run_d64_main_rerun.sh`）。

---

## 6. 任务五：新建 `data/DATA_MANIFEST.md`（数据清单）

一张表，登记 `data/` 全部文件（约 50 个），三列：**文件名 / D 编号·内容一句话 / 是否论文引用**。分两段：

- **当前有效（论文 v14 引用）**：`p2self_d48_deep.json`、`p2self_d48_broad.json`、`d63_decisive_experiments.tar.gz`、`d63r_rework.tar.gz`、`d64_main_rerun.tar.gz`、`d65_leading_rerun.tar.gz`、`d67_g2_audit.tar.gz`、`d68_replication_rerun.tar.gz`。
- **历史中间产物（可追溯，非论文当前引用）**：其余 d37~d62 tar.gz、p2self_ 早期版本、ddxplus/mtsdialog/aiu 原始语料等，各注一行来源。

**只登记，不移动、不删除。**

---

## 7. 任务六：`docs/paper/` 版本归档

- 新建 `docs/paper/archive/`，把 **v5~v13** 的中英文版本 `git mv` 进去（`paper_en_v5_narrative.md` 到 `paper_en_v13_review_rebuttal.md`，及对应中文），**只留 v14 中英文在根目录**作为当前主稿。
- 归档前 `grep -rn "paper_en_v1[0-3]\|paper_zh_v1[0-3]\|paper_en_v[5-9]\|paper_zh_v[5-9]" docs/ *.md` 确认无文档按旧路径引用；若有，改为 archive 路径或改指向 v14。

---

## 8. 禁动区（写死，防误伤）

1. **禁改任何代码**（`src/`、`scripts/*.py`、`data/*.json` 内容一律不动；run_*.sh 仅 `git mv` 改位置，不改内容）。
2. **禁重跑任何实验**。
3. **禁删任何文件**——只 `git mv` 归档 + 新增清单，不 `git rm`。
4. **禁改论文 v14 内容**（那是 D-69 写作侧的活，本单只「引用」其数字，不改它）。
5. **禁改 `docs/` 下除 README/STATUS/MAPPING/新建清单之外的其他文档**（各实验报告、changelog 一律不动）。

---

## 9. 验收判据

| # | 判据 | 通过标准 |
|---|---|---|
| A | README 数字同步 | grep 不再出现旧主结果「+7.33 / OR 11.5–17 / −17.33 作为主结果」；出现 +35.93 / +1.46 / +39.00 |
| B | README 复现入口 | §6 命令指向 d64/d65/d68 脚本，非 d14_rerun/d23_expand_cases |
| C | STATUS | 时间戳 12-11 + 指向论文 v14 的指针 |
| D | MAPPING | 新表 7 行全填、数字与 §1 锁定值一致、旧脚本名（d14_rerun 等）不再作为主映射 |
| E | 顶层脚本 | `ls *.sh` 为空（5 个 run_*.sh 已进 scripts/），无残留旧路径引用 |
| F | data 清单 | `data/DATA_MANIFEST.md` 存在，当前有效 8 个文件全登记 |
| G | paper 归档 | `docs/paper/` 根目录只剩 v14 中英文，archive/ 含 v5~v13 |
| H | 自检 | `git diff --stat` 只含门面文档（README/STATUS/MAPPING）+ 归档动作（git mv）+ 新增 DATA_MANIFEST.md，无代码改动 |

---

## 10. 交付

- README.md / STATUS.md / docs/REPO_PAPER_MAPPING.md 更新
- 顶层 5 个 run_*.sh 归档进 scripts/
- 新增 data/DATA_MANIFEST.md
- docs/paper/archive/ 归档 v5~v13

提交信息建议：`docs: repo facade sync to paper v14 + directory archive (D-70)`
推送后回报主控：改动文件清单 + git diff --stat 摘要 + 每个验收判据 A–H 的自检结果。
