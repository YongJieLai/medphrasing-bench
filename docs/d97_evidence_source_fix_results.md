# D-97 fig1 证据来源小图修正 — 执行结果

> 一句话：D-96 的 2×2 十字交叉分组柱状图不适配「可瞒/不可瞒 证据来源互斥」数据，
> 本单改图型为两根柱（可瞒=青绿 oral、不可瞒=蓝 objective），删除所有 0 空位。

## 根因确认

可瞒（behavior-defined）的 `gold_components` 定义上全为 `oral`、不可瞒（class A）全为 `objective`，
数据完全互斥，2×2 四格必有 2 个 0。分组柱状图硬凑 2×2 必然出现 0 空位/0 柱。图型选错，非执行侧错误。

## 数据（重算，不变）

脚本 `scripts/d97_fig1_evidence_source_fix.py` 复用 D-96 的 `compute_source_stats`（从两个 json 逐例重算）：

| 类别 | 数据源 | n | 关键证据均值 |
|---|---|---|---|
| 可瞒 Concealable | `data/p2self_d48_deep.json`（G1） | 398 | 对话 oral **1.00**（398/398） |
| 不可瞒 Non-concealable | `data/p2self_formal140_20261203.json` key_source=A | 35 | 客观 objective **1.11**（39/35） |

脚本 stdout：`可瞒 n=398: oral=1.0000；不可瞒 n=35: objective=1.1143`。assert 验证锚点全通过。

## 图型改动（2×2 → 两根柱）

- 删 2×2 四格、删 2 个 0 空位、删 2 个灰色 `0.00` 占位。
- 两根柱：可瞒=青绿 `#30C0B4` 柱（高 1.00，柱顶上方标 `oral`）、不可瞒=蓝 `#4874CB` 柱（高 1.11，柱顶上方标 `objective`）。
- 柱顶数值 `1.00` / `1.11`；来源标签放柱外顶部（颜色对应，避免柱内截断）。
- 纵轴 0 起全量程（ylim 0–1.56，容纳 1.11 + 标注），刻度只留 0 / 1。
- 去统计图化（延续 D-95）：无网格、无纹理、无 p 值、无误差棒、圆角粗边纯色柱 + 一行极简图例。

## 交付物

- 覆盖重画 `docs/fig1_anchors/anchor4_evidence_source.png` + `.pdf`
- 更新 `docs/fig1_anchors/fig1_combined_preview.png`（三图横排）
- 脚本 `scripts/d97_fig1_evidence_source_fix.py`（D-96 脚本保留，其 `compute_source_stats` 被复用）

## 红线核对

1. ✅ 数字零改动：1.00 / 1.11 与 n=398 / n=35 来自 json 重算，未硬编码。
2. ✅ 禁止 0 值柱/0.00 空位占位（本单核心修正，已删除全部）。
3. ✅ 未用 `p2self_main_routea_20261209.json`。
4. ✅ 不跑实验、不标 p 值、不标误差棒。
5. ✅ 纵轴不截断。
6. ✅ 配色只用青绿 `#30C0B4` + 蓝 `#4874CB`。
