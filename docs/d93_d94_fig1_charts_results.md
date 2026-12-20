# D-93 / D-94 执行报告：fig1 数据图（收尾双结局 + 三张数据锚点小图）

## 结论

两个绘图单全部完成，纯绘图、不跑实验、不重算。数字照抄 `docs/paper/paper_en_v14_numerical_ledger.md`（v14），配色 Paul Tol muted，与手绘框架图同源。共产出 **13 个文件**（6 PNG + 6 PDF + 1 拼版预览）。

---

## 一、D-93：fig1 收尾数据图（可瞒 vs 不可瞒 双面板）

### 图定位
fig1 的收尾（诊断之后的结局对比）：左半 = 手绘框架图（措辞→模拟器→证据→诊断）；右半 = 本数据图。

### 双面板设计（`fig1_outcome.png/.pdf`）
- 面板 (a) 披露率：Concealable Open 1.000 / Leading 0.443；Non-concealable Open 0.68 / Leading 0.31（**约数，图注标 approximate，未写成 0.6800/0.3100**）
- 面板 (b) 诊断准确率（纵轴 0–1 不截断）：Concealable Open 0.995 / Leading 0.636；Non-concealable Open 0.942 / Leading 0.927
- 落差标注：Concealable `Δ +35.93 (p = 6.5×10⁻⁴²)`；Non-concealable `Δ +1.46 (p = 0.625, n.s.)`

### 版本 B 单面板（`fig1_outcome_single.png/.pdf`）
- 仅诊断准确率（0.995 / 0.636 / 0.942 / 0.927），落差标注同上
- 信息量 0.68/0.31 不进图，图注一句话带过

### 配色（Paul Tol muted，与框架图终点框同色）
| 组 | Open | Leading |
|---|---|---|
| Concealable | `#E8B4C4` 浅玫红 | `#CC6677` 玫红 |
| Non-concealable | `#C4B5E0` 浅靛蓝 | `#332288` 靛蓝 |

黑白打印第二通道：可瞒斜线纹理、不可瞒点状纹理。

---

## 二、D-94：三张数据锚点小图

### 定位（三张 = 论文三个 claim 的证据锚点）
| 小图 | 发现节点 | 对应 claim |
|---|---|---|
| ① 剂量梯度 | 措辞 → 披露 | 措辞真的在改变披露（单调梯度） |
| ② outlet 特异性 | 四出口 → 诊断 | 只有 disclosure 传导到诊断 |
| ③ ECT 双结局 | 可瞒 vs 不可瞒 | 边界落在可瞒性（翻 vs 稳） |

### 小图① 剂量梯度（折线图）
- 横轴 open/closed/leading；双序列同轴
- 披露率实线：1.0000 → 0.7770 → 0.4426；准确率虚线：0.9950 → 0.9271 → 0.6357
- 青绿系渐进（open `#99CCBB` → leading `#44AA99`，**未用玫红/靛蓝**）
- 图内标注 `direction anchored by Callon field survey (open 100% > closed 58% > leading 22%)`

### 小图② outlet 特异性（柱状图）
- 横轴 Disclosure / Completeness / Spillover / Agreement
- Disclosure 橙 `#EE7733` = +35.93；三个旁路灰 `#BDBDBD`，柱顶只标 `<1pt`（**不写杜撰精确 Δ**）
- 一眼传达「四路只有一路通」

### 小图③ ECT 双结局（复用 D-93）
- 直接复用 D-93 的数字与配色，输出双版本：
  - `anchor3_ect_outcome.png/.pdf`（双面板）
  - `anchor3_ect_outcome_single.png/.pdf`（单面板）

---

## 三、文件清单

### `docs/fig1_outcome/`（D-93，4 文件）
```
fig1_outcome.png            # 双面板预览 ≥300 dpi
fig1_outcome.pdf            # 双面板矢量终稿
fig1_outcome_single.png     # 单面板（版本 B）预览
fig1_outcome_single.pdf     # 单面板矢量终稿
```

### `docs/fig1_anchors/`（D-94，9 文件）
```
anchor1_dose_gradient.png / .pdf        # 小图① 剂量梯度
anchor2_outlet_specificity.png / .pdf   # 小图② outlet 特异性
anchor3_ect_outcome.png / .pdf          # 小图③ 双面板（复用 D-93）
anchor3_ect_outcome_single.png / .pdf   # 小图③ 单面板（复用 D-93）
fig1_combined_preview.png               # 三张横排拼版预览
```

---

## 四、数字红线核对（照抄 ledger，零改动）

| 数字 | 出处 | 状态 |
|---|---|---|
| 1.0000 | 披露率 open | ✅ |
| 0.4426 | 披露率 leading | ✅ |
| 0.7770 | 披露率 closed（小图①） | ✅ |
| 0.68 / 0.31 | 不可瞒披露约数 | ✅ 约数，未扩展精确小数 |
| 0.9950 / 0.6357 | 可瞒准确率 open/leading | ✅ |
| 0.9271 | 可瞒准确率 closed（小图①） | ✅ |
| 0.9416 / 0.9270 | 不可瞒准确率 open/leading | ✅ |
| +35.93 (p=6.5×10⁻⁴²) | 可瞒 Δ | ✅ |
| +1.46 (p=0.625, n.s.) | 不可瞒 Δ | ✅ |

> 说明：柱高按派单要求用两位小数展示（0.995/0.636/0.942/0.927），Δ 标注照抄 ledger 精确值（+35.93/+1.46）。0.942−0.927 的视觉差 1.50 与 Δ+1.46 的差异源于 ledger 原文 0.9416−0.9270=0.0146 的四舍五入，非数字改动。

---

## 五、红线核对汇总

| 红线 | 状态 |
|---|---|
| 禁改任何数字 | ✅ 零改动 |
| 不可瞒披露率 0.68/0.31 保持约数 | ✅ 图注标 approximate / * |
| 纵轴不截断 | ✅ 面板(b) 与两图纵轴均 0 起全量程 |
| 不跑实验 | ✅ 纯绘图 |
| 小图② 旁路只写 <1pt | ✅ 未杜撰精确 Δ |
| 配色 Paul Tol muted | ✅ 与结构图/D-93 同源 |
