# D-96 fig1 证据来源对比小图 — 执行结果

> 一句话：fig1 新增第 3 锚点小图，对比可瞒 / 不可瞒两类疾病的关键证据来源构成（对话 oral vs 客观 objective），描述性结构分析，非主实验 Δ。

## 数据重算（逐例，gold_components 的 source 字段）

脚本 `scripts/d96_fig1_evidence_source.py` 从论文当前引用的两个 json 重算，未硬编码：

| 疾病类别 | 数据源 | n | oral 均值 | objective 均值 |
|---|---|---|---|---|
| 可瞒 Concealable | `data/p2self_d48_deep.json`（G1） | 398 | **1.00**（398/398） | **0.00**（0/398） |
| 不可瞒 Non-concealable | `data/p2self_formal140_20261203.json` 中 `key_source == "A"` | 35 | **0.00**（0/35） | **1.11**（39/35 ≈ 1.1143） |

重算输出（脚本 stdout）：
```
可瞒   Concealable (G1)     n=398: oral=1.0000  objective=0.0000
不可瞒 Non-concealable (A) n=35: oral=0.0000  objective=1.1143
```

验证锚点（脚本内 `assert`，全部通过）：
- G1(398) 的 `gold_components` source 全为 `oral`，objective 计数 = 0。
- class A(35) 的 source 全为 `objective`，oral 计数 = 0。
- 未使用 `p2self_main_routea_20261209.json`（非当前引用，脚本内零引用）。

## 图设计（anchor4）

- **类型**：2 组 × 2 柱十字交叉分组柱状图（机制说明图，非结果图）。
- **横轴**：2 组 —— Concealable / Non-concealable；每组 2 根柱 —— Oral / Objective。
- **纵轴**：Mean key evidence per case，0 起全量程（ylim 0–1.42 容纳 1.11），刻度只留 0 / 1。
- **柱高**：可瞒 Oral 1.00（青绿高柱）/ Objective 0.00（空位）；不可瞒 Oral 0.00（空位）/ Objective 1.11（蓝高柱）。
- **0 值处理**：不画柱，柱位留空，柱根部标灰色 `0.00`；非 0 柱顶标数值 `1.00` / `1.11`。
- **视觉结果**：两根高柱对角交叉（可瞒=青绿高、不可瞒=蓝高），一眼看懂「可瞒靠对话、不可瞒靠客观」。
- **去统计图化**（延续 D-95）：无网格、无纹理、无 p 值、无误差棒、圆角粗边纯色柱 + 一行极简图例。

## 配色（手绘图 WPS accent，延续 D-95）

| 语义 | 颜色 |
|---|---|
| 对话证据 oral | `#30C0B4` 青绿 |
| 客观证据 objective | `#4874CB` 蓝 |
| 文字 / 边框 / 背景 | `#333333` / `#D9D9D9` / `#FFFFFF` |

青绿 vs 蓝为色盲安全（非红绿）；未引入新色（红线 6）。

## 一句话要传达

> 可瞒病的关键证据只能靠问诊（对话）获得，措辞一压就丢；不可瞒病的关键证据靠客观发现兜底，措辞压不动。

## 组合版式

`fig1_combined_preview.png` 已更新为三图横排（左→右）：
① 剂量梯度（措辞→披露）→ **④ 证据来源结构** → ③ ECT 单面板（翻转 vs 稳定），上方结构图占位框。

## 交付物

- `docs/fig1_anchors/anchor4_evidence_source.png` + `.pdf`（≥300 dpi / 矢量）
- `docs/fig1_anchors/fig1_combined_preview.png`（三图横排，已更新）
- 脚本 `scripts/d96_fig1_evidence_source.py`（从两个 json 重算并画图，可复现）

## 红线核对

1. ✅ 数字零改动：1.00 / 0.00 / 0.00 / 1.11 与 n=398 / n=35 一律来自 json 重算，未硬编码。
2. ✅ 未使用 `p2self_main_routea_20261209.json`。
3. ✅ 不跑实验、不新增实验 claim（描述性结构统计）。
4. ✅ 不标 p 值、不标误差棒。
5. ✅ 纵轴不截断（0 起全量程，1.11 完整显示）。
6. ✅ 配色只用青绿 `#30C0B4` + 蓝 `#4874CB`。
