# D-96 fig1 新增证据来源对比小图（可瞒 vs 不可瞒：对话证据 vs 客观证据）

> 一句话：新增一张 fig1 机制锚点小图，对比可瞒 / 不可瞒两类疾病的关键证据来源构成——
> 对话可得（oral）vs 客观可得（objective）。这是论文 AOE/FOE 框架的直接可视化，
> 用论文当前引用的病例池 gold_components 的 source 字段统计，属描述性结构分析，非主实验 Δ。

## 前置

- 数字源（论文当前引用，非历史中间产物）：
  - 可瞒：`data/p2self_d48_deep.json`（G1 behavior-defined 主池，398 例）
  - 不可瞒：`data/p2self_formal140_20261203.json` 中 `key_source == "A"` 的 35 例（客观可恢复 class A）
- 纯绘图单，不跑实验。执行侧须写脚本从上述 json 重算，保证精确，不得硬编码偏离。
- 图性质：**机制说明图（fig1 锚点）**，非结果图——不标 p 值、不标误差棒，只表达证据来源结构。
- ⚠️ 禁用 `data/p2self_main_routea_20261209.json`（189 例，DATA_MANIFEST 标注"非论文当前引用"）。

## 数据（逐例重算，gold_components 的 source 字段）

| 疾病类别 | 数据源 | n | 对话证据 oral（均值/例） | 客观证据 objective（均值/例） |
|---|---|---|---|---|
| 可瞒 Concealable | p2self_d48_deep（G1） | 398 | **1.00**（398/398） | **0.00**（0/398） |
| 不可瞒 Non-concealable | p2self_formal140 的 key_source=A | 35 | **0.00**（0/35） | **1.11**（39/35） |

- 口径：`gold_components[]` 中 `source == "oral"` 记为对话证据，`source == "objective"` 记为客观证据。
- 验证锚点：
  - G1（398）gold_components 的 source 应全为 `oral`，objective 计数 = 0。
  - class A（35）gold_components 的 source 应全为 `objective`，oral 计数 = 0。
- 图上标注用两位小数（1.00 / 0.00 / 0.00 / 1.11）；图注注明「均值 per case，n=398 / n=35」。

## 图设计：分组柱状图（2 组 × 2 柱，十字交叉）

- 横轴：2 组 —— Concealable（可瞒）/ Non-concealable（不可瞒）。
- 每组 2 根柱：对话证据（oral，青绿）/ 客观证据（objective，蓝）。
- 纵轴：关键证据平均数量（0 起，全量程，刻度只留 0 / 1）。
- 柱高（数据）：
  - 可瞒：对话 `1.00`（青绿高柱）/ 客观 `0.00`（蓝柱，空位标 0）
  - 不可瞒：对话 `0.00`（青绿柱，空位标 0）/ 客观 `1.11`（蓝高柱）
- 0 值处理：不画柱，柱位留空，柱下标 `0.00`（灰色小字）；非 0 柱顶标数值。
- 视觉结果：两根高柱对角交叉（可瞒=青绿高、不可瞒=蓝高），一眼看懂「可瞒靠对话、不可瞒靠客观」。
- 去统计图化（沿用 D-95 规格）：无网格、无纹理、无 p 值、无图例（或一行极简图例）、圆角柱粗边。

## 配色（手绘图 WPS accent，延续 D-95）

| 语义 | 颜色 | 说明 |
|---|---|---|
| 对话证据 oral | `#30C0B4` 青绿 | 呼应手绘图 PhrSim/问诊青绿 |
| 客观证据 objective | `#4874CB` 蓝 | 呼应手绘图"客观证据"指纹/放大镜蓝 |
| 文字 / 边框 / 背景 | `#333333` / `#D9D9D9` / `#FFFFFF` | — |

- 青绿 vs 蓝色盲安全（不是红绿）。

## 一句话要传达

> 可瞒病的关键证据只能靠问诊（对话）获得，措辞一压就丢；不可瞒病的关键证据靠客观发现兜底，措辞压不动。

这正是正文「organic 病诊断靠 laboratory findings 而非 symptom counts，所以措辞几乎不动其诊断」的图示。

## 组合版式

- 本图作为 fig1 第 3 张数据锚点小图，与 D-95 的 ① 剂量梯度、③ ECT 单面板 横排一行。
- 顺序（左→右）：① 剂量梯度（措辞→披露）→ 本图（证据来源结构）→ ③ ECT 单面板（翻转 vs 稳定）。
- 三张等高、等字号、同轴风格。
- 出 `fig1_combined_preview.png`（三图横排 + 结构图占位框），供主控看版式。

## 输出

- `docs/fig1_anchors/anchor4_evidence_source.png` + `.pdf`
- 更新 `docs/fig1_anchors/fig1_combined_preview.png`（三图横排）
- 脚本：新增 `scripts/d96_fig1_evidence_source.py`（从上述两个 json 读 gold_components 重算并画图）
- PNG ≥ 300 dpi；PDF 矢量。

## 红线（禁做）

1. 禁改数字：1.00 / 0.00 / 0.00 / 1.11 与 n=398 / n=35 一律不动（脚本须从 json 重算）。
2. 禁用 `p2self_main_routea_20261209.json`（非当前引用）。
3. 不跑实验、不新增实验 claim——本图是描述性结构统计。
4. 不标 p 值、不标误差棒（机制说明图，非结果图）。
5. 纵轴不截断。
6. 配色只用青绿 `#30C0B4` + 蓝 `#4874CB`，不引入新色。

## 交付物

- `docs/fig1_anchors/anchor4_evidence_source.png/.pdf` + 更新后的三图拼版预览 + 脚本。
- 提交说明写清：数据源 G1（398）+ class A（35）的 gold_components source 统计，描述性结构分析，fig1 第 3 锚点。
