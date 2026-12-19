# D-87 派单：patient backbone 成文措辞修正（避免与 judge 复现数字撞车）

## 背景

主控复核 D-86 时发现：§4.7 patient backbone 成文写的是 `+34.92, 141:2`，与 Appendix C 表格里 judge 复现 qwen-plus 的 `+34.92, 141:2` **完全同数**。

主控已逐例核实（case_id 级对比 + 脚本审查），结论：

1. **数据是真的，不是串味**：patient backbone 与 judge 复现是两组不同数据（open 判读 14 例不同、leading 判读 120 例不同），脚本也确实把 patient 渲染层换成了 deepseek-chat。
2. **但 Δ 与 McNemar 恰好撞在 +34.92 (141:2)**：patient backbone open=393/398, leading=254/398；judge 复现 qwen-plus open=387/398, leading=248/398。两者 open、leading 正确数恰好各差 6（393−387=6，254−248=6），使 Δ 分子 `b−c` 都落在 139，b:c 都落在 141:2。
3. **危险**：正文与附录出现两个完全相同的 `+34.92, 141:2`，审稿人会误以为是数据抄串，反而削弱 patient backbone 这个稳健性证据的可信度。

## 任务：§4.7 只改 patient backbone 那一句，改用绝对值表述

**当前**（`latex/sections/04_experiments.tex` L119 的 patient backbone 分句）：

> `Switching the \emph{patient} rendering backbone from qwen-flash to deepseek-chat (cross-vendor), holding clinician, discriminator, and judge fixed, keeps the direction and boundary intact---the behavior-defined side still flips (\textbf{$+34.92$}, 141:2) and the organic side stays flat (\textbf{$0.00$}, 1:1)---so the effect is not a patient-model artifact.`

**改为**（定稿，逐字）：

> `Switching the \emph{patient} rendering backbone from qwen-flash to deepseek-chat (cross-vendor), holding clinician, discriminator, and judge fixed, keeps the direction and boundary intact---the behavior-defined side still flips (open 0.9874 vs.\ leading 0.6382, $\approx$$+35$pp) and the organic side stays flat ($0.00$pp)---so the effect is not a patient-model artifact.`

要点：
- 用 open/leading **绝对准确率**（0.9874 / 0.6382）+ 约数 Δ（$\approx$$+35$pp），不再写精确的 `+34.92, 141:2`。
- 器质侧写成 `$0.00$pp`（保留 pp 单位，与行为侧对称；原 `0.00, 1:1` 的 McNemar 删去）。
- 其余句子（跨 judge 复现、clinician backbone、non-blind judge 部分）**一字不动**。

## 红线

1. **不得改动 judge 复现的数字**（qwen-plus +34.92 141:2、deepseek-chat +32.91 133:2 在 §4.7 正文与 Appendix C 表格均保留，那是合法的、且是本文的复现证据）。
2. **不得改动** +35.93 / +1.46 / +39.00 / +28.75 / +55.78 等任何已对齐数字。
3. **只改 patient backbone 这一句**；若附录（Appendix C 表格或其它表格）里也出现 patient backbone 行，同步改为绝对值表述，但**不得把 judge 复现行误改成绝对值**。
4. 正文仍 ≤8 页；改完重编译，Overfull 无新增。

## 验收标准

- §4.7 patient backbone 分句与定稿逐字一致；judge 复现数字零改动。
- 全文 `+34.92, 141:2` 的组合只出现在 judge 复现语境（正文 judge 部分 + Appendix C），patient backbone 不再出现该组合。
- 正文 ≤8 页，重编译干净。

## 交付

`docs/d87_patient_backbone_wording_results.md`：列出改动前后对照 + 全文 `+34.92`/`141:2` 出现位置的核对清单（确认 judge 复现保留、patient backbone 已改）+ 重编译页数/Overfull 检查。
