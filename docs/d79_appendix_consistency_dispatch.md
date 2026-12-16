# D-79 派单：附录与正文一致性修复（纯写作，3 处）

## 目标

D-78 加了「第四 outlet：agreement」后，有两处附录文本 + 一处正文段没有同步。本单把这三处对齐，**数字零改动**（除附录 E 的 agree 行需从落盘数据提取分池值，见任务二）。

---

## 任务一：附录 I 第 2 条改「四 outlet」（`latex/sections/appendix_setup.tex` L9）

现状标题与正文都是「Three」，漏了 agreement。改为：

- 标题：`\noindent\textbf{2.\ Three information-collection outlets (\S4.2).}` → **`Four information-collection outlets`**
- Intervention 句：`three manipulated dimensions act on distinct outlets: openness/leadingness/normalizing on the disclosure rate of sensitive history, multi-barreledness on completeness, back-chunking on spillover.` → 补第四维：`... back-chunking on spillover, leadingness on agreement.`
- Readout 句：`the disclosure outlet does; completeness and spillover differ from open by under 1 point` → **`the disclosure outlet does; completeness, spillover, and agreement differ from open by under 1 point`**

---

## 任务二：附录 E 表 `tab:outlets` 的 Agreement 行补分池值（`latex/sections/appendix_details.tex` L126）

现状（Agreement 行的 Organic control 列是 `---`，且 Behavior-defined 列的 `0.6127` 实为 G1+G2 混合值）：

```latex
Agreement     & leading & 0.6127 (open 0.0865, closed 0.1125) & --- & No ($iu{=}0$) \\
```

对比同表 Completeness / Spillover 两行，它们都是**分池两列**（Behavior-defined 列 + Organic control 列各有值）。Agreement 行应与之对齐。

**要求**：
1. 从落盘数据 `data/d78_agree_outlet.tar.gz` 的 turns 逐例重算，提取 **G1（行为定义 398 例）与 G2（器质 137 例）分开**的 leading / open / closed 三臂 agreement 率（与 D-78 报告同口径：问句轮内 `behavior.definiteness == "agree"` 的占比）。
2. 把 Agreement 行改成与 Completeness / Spillover 相同的两列格式，例如：

```latex
Agreement     & leading & 0.XXXX (open 0.XXXX, closed 0.XXXX) & 0.YYYY (open 0.YYYY, closed 0.YYYY) & No ($iu{=}0$) \\
```

   其中左列填 G1 分池值，右列填 G2 分池值（用你重算出的精确值，**禁自编、禁沿用 0.6127 混合值**）。
3. 若分池后某臂某组样本极小导致率不稳定，允许在该格标注 `n`（分母）或在表注说明；但必须分池，不得回退成混合值。

---

## 任务三：§4.1 H1–H5 段补显式 `So what`（`latex/sections/04_experiments.tex`）

现状 H1–H5 段结尾（这段是 D-78 新增，缺少其他实验段都有的斜体 So what 落点）：

> The clinically sharpest is leadingness: the more leading the question, the more the patient merely agrees, so the information is *contaminated*, not just reduced.

在该句后补一句（与全文 So what 格式一致，`\emph{So what:}`）：

> `\emph{So what: phrasing changes the \emph{quality} of disclosure along orthogonal dimensions, not a single scalar—the H2/H3 effects (information contamination and loss), not the H1 quantity effect, carry the clinical weight.}`

措辞可微调，但必须包含「多维、质而非量、H2/H3 是临床代价」这个落点。

---

## 红线

1. **禁改任何已对齐结论数字**（+35.93 / +1.46 / +39.00 / +28.75 / +55.78 / H1–H5 表内数字 / 三臂 disclosure 率等一律不动）。
2. 任务二的 agree 分池值**必须从 `data/d78_agree_outlet.tar.gz` 逐例重算**，禁自编、禁沿用旧的混合值 0.6127。
3. 中/英文 markdown 版（`docs/paper/` 下）如有对应表述，**一并同步**；latex 是投稿主源，优先保证 latex 正确。
4. 正文仍 ≤8 页（任务三是加一句，不顶超页数；若超，压缩 §4.1 其他冗余句，不得删 H1–H5 表）。

## 验收标准

- `grep -nE "Three information-collection outlets" latex/sections/appendix_setup.tex` 无匹配；
- 附录 E Agreement 行出现 G1/G2 分池两列值，且与我（主控）从同一份数据重算的分池值一致；
- §4.1 出现 `So what:` 且含「quality / orthogonal / H2/H3」落点。
