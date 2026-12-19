# D-87 结果：patient backbone 措辞修正（绝对值表述）

## 改动前后对照

**文件**：`latex/sections/04_experiments.tex` §4.7（L119 末分句）

| | 内容 |
|---|---|
| **改动前** | `the behavior-defined side still flips (\textbf{$+34.92$}, 141:2) and the organic side stays flat (\textbf{$0.00$}, 1:1)` |
| **改动后（定稿逐字）** | `the behavior-defined side still flips (open 0.9874 vs.\ leading 0.6382, $\approx$$+35$pp) and the organic side stays flat ($0.00$pp)` |

改动要点：
- 行为侧改用 open/leading **绝对准确率** 0.9874 / 0.6382 + 约数 Δ ≈+35pp，不再写精确 `+34.92, 141:2`。
- 器质侧写 `$0.00$pp`（保留 pp 单位，与行为侧对称），删去 McNemar `1:1`。
- 其余句子（跨 judge 复现、clinician backbone、non-blind judge）**一字未动**。

## 全文 `+34.92` / `141:2` 出现位置核对

| 位置 | 内容 | 语境 | 处理 |
|---|---|---|---|
| `04_experiments.tex` L119 | `qwen-plus at $+34.92$` | judge 复现（无 141:2，D-86 已精简） | **保留**（合法复现证据） |
| `04_experiments.tex` L119 | patient backbone 分句 | —— | **已改为绝对值**（不再出现 +34.92/141:2） |
| `appendix_details.tex` L41 | `Judge & qwen-plus & $+34.92$ & 141:2` | Appendix C 表格 judge 复现行 | **保留**（合法复现证据） |
| `appendix_details.tex` L59 | `qwen-plus at $+34.92$ (141:2, ...)` | Appendix C 正文 judge 复现描述 | **保留** |
| `appendix_details.tex` L107 | `$+28.39$ to $+34.92$` | M4 敏感性区间 | 保留（与 judge 无关，是 closed−leading 区间） |

结论：`+34.92, 141:2` 组合现**只出现在 judge 复现语境**（Appendix C），patient backbone 不再出现该组合。符合验收标准。

## 重编译检查

- `undefined citation`：0
- `Overfull`：0
- 总页数：19
- 正文分界：§6 Conclusion + Future work 完整落第 8 页，附录/Competing Interests 自第 9 页起

## 红线核对

- judge 复现数字（qwen-plus +34.92 141:2、deepseek-chat +32.91 133:2）**零改动**。
- +35.93 / +1.46 / +39.00 / +28.75 / +55.78 等已对齐数字**零改动**。
- 仅改 patient backbone 一句。
