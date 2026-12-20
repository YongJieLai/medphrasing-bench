# D-95 执行报告：fig1 数据小图风格修正 + 配色对齐手绘图

## 结论

按派单完成三项修正：① 去统计图化；② 图③ 改单面板、砍掉图②；③ 配色全部换成手绘图 WPS accent 色。数字照抄 ledger 零改动，纯绘图不跑实验。

---

## 一、去统计图化（所有图统一执行）

| 项 | 处理 |
|---|---|
| 网格线 | ✅ 删除（无 grid） |
| y 轴刻度数字 | ✅ 只留 0 / 1 两个端点刻度 |
| 纹理（斜线/点状） | ✅ 删除，彩色在线发表靠颜色区分 |
| p 值 | ✅ 图上不留，进正文/图注 |
| 双层图例 | ✅ 删除（柱色 + 组标签 + 柱下标自解释） |
| 底部结论句 | ✅ 删除，结论由主图文字讲 |
| 形状 | ✅ 圆角粗边纯色柱、空心描边大圆点、加大留白、加大字体 |

---

## 二、配色（手绘图 WPS accent 色，替换 Paul Tol muted）

| 语义 | 原 Paul Tol | 新 WPS accent |
|---|---|---|
| 措辞臂折线 | `#44AA99` | `#30C0B4` 深青绿 |
| 可瞒（翻转） | `#CC6677` 玫红 | `#E54C5E` 红 |
| 可瞒 Open | `#E8B4C4` | `#F6CFD5` 浅红 |
| 不可瞒（稳定） | `#332288` 靛蓝 | `#4874CB` 蓝 |
| 不可瞒 Open | `#C4B5E0` | `#C7D6EF` 浅蓝 |
| 文字 | 同 | `#333333` |
| 边框 | 同 | `#D9D9D9` |

- 蓝 `#4874CB` = 手绘图「客观证据」图标色 → 不可瞒（客观证据锁死）
- 红 `#E54C5E` = 手绘图红十字 → 可瞒（警戒/翻转）
- 红蓝对比色盲安全（不用红绿）

---

## 三、小图① 剂量梯度（改单线）

- 只保留披露率一条粗折线（线宽 3pt，`#30C0B4`）
- 3 个大空心圆点（open/closed/leading），点旁标 `1.00 / 0.78 / 0.44`
- 删准确率虚线、删 Callon 注释（Callon 锚定进图注）
- 单调下滑一眼可见

## 四、小图③ ECT 双结局（改单面板）

- 只用单面板（诊断准确率），双面板废弃
- 圆角粗边纯色柱：Concealable Open `#F6CFD5`/Leading `#E54C5E`；Non-concealable Open `#C7D6EF`/Leading `#4874CB`
- 柱顶数值：`0.995 / 0.636 / 0.942 / 0.927`
- 落差标注（短横线 + 文字，无 p 值）：Concealable `Δ +35.93`；Non-concealable `Δ +1.46 (n.s.)`
- 纵轴 0–1 全量程，刻度只留 0/1
- 信息量 0.68/0.31 不进图，图注一句话带过

## 五、小图② outlet 特异性：砍掉

- fig1 结构图已用「橙粗主链 vs 灰虚线旁路」表达「四路只有一路通」
- 定量（+35.93 vs <1pt）进正文 §4.2/§4.4 文字，不单独占图
- 已删除 `anchor2_outlet_specificity.png/.pdf`

---

## 六、组合版式

fig1 最终 = 结构图（上，整宽）+ 2 张数据小图（下，横排）：① 剂量梯度 + ③ ECT 单面板。`fig1_combined_preview.png` 已按此版式重画（结构图暂用占位框）。

---

## 七、文件清单

### 重画（覆盖）
```
docs/fig1_anchors/anchor1_dose_gradient.png / .pdf        # 单线折线
docs/fig1_anchors/anchor3_ect_outcome_single.png / .pdf   # 单面板
docs/fig1_anchors/fig1_combined_preview.png               # 两图横排 + 结构图占位框
docs/fig1_outcome/fig1_outcome_single.png / .pdf          # 单面板（与 anchor3 同规格）
scripts/d95_fig1_charts.py                                # 新增脚本（可复现）
```

### 删除（废弃）
```
docs/fig1_anchors/anchor2_outlet_specificity.png / .pdf   # 图② 砍掉
docs/fig1_anchors/anchor3_ect_outcome.png / .pdf          # 双面板废弃
docs/fig1_outcome/fig1_outcome.png / .pdf                 # 双面板废弃
```

---

## 八、数字红线核对（照抄 ledger，零改动）

| 数字 | 状态 |
|---|---|
| 1.0000 / 0.7770 / 0.4426 | ✅ 折线点值（图上标 1.00/0.78/0.44） |
| 0.9950 / 0.6357 / 0.9416 / 0.9270 | ✅ 柱高（图上标 0.995/0.636/0.942/0.927） |
| +35.93 / +1.46 | ✅ 落差标注 |
| 0.68 / 0.31 | ✅ 仅进图注，未扩展精确小数 |
| 纵轴不截断 | ✅ 0–1 全量程 |
| Paul Tol muted 残留 | ✅ 已全部替换为 WPS accent 色（grep 无 `#CC6677/#332288/#EE7733/#44AA99`） |
