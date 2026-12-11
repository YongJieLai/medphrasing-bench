# D-66R —— markdown 残留补丁（D-66 验收返工）

> 派单时间：2026-12-11
> 类型：纯写作（论文侧，无实验）
> 优先级：P0（数字硬伤：正文自相矛盾，latex 已干净、markdown 漏对齐）
> 依赖：D-66 已落地；主控逐处 grep 复核发现 2 类残留未清干净

---

## 0. 背景（D-66 验收结论）

D-66 主体完成（4 处 p=1.0→0.625、摘要 TOST 对齐、L166 虚构叙事删除、§5.4#2/§5.5 清理、软化 equivalent 措辞、G3 主数字 +48.50→+39.00 均已到位）。但主控逐处 grep 复核发现 **2 类残留只在 markdown 中/英文版**，latex 投稿版已干净：

1. **`+48.50` 残留**：G3 广度池主数字已改 +39.00，但**同段后文**「… is a raw-sample reproduction」漏改。
2. **`within 1 point / ±1 个百分点` 矛盾**：leading 0.9333 vs open 0.9467 = **1.34pp > 1pp**，markdown 写「within 1 point」自相矛盾；latex 已正确写「within 1.5 points」。

本单只做 markdown 对齐，**不动 latex、不动任何数字**。

---

## 1. 修复清单（4 处，全部 markdown）

| # | 文件 | 位置 | 现状（错） | 应改为 |
|---|---|---|---|---|
| 1 | `paper_en_v14_numerical_ledger.md` | L194 | `so the +48.50 is a raw-sample reproduction` | `so the +39.00 is a raw-sample reproduction` |
| 2 | `paper_zh_v14_numerical_ledger.md` | L194 | `故 +48.50 是原始样本复现` | `故 +39.00 是原始样本复现` |
| 3 | `paper_en_v14_numerical_ledger.md` | L164 | `stays within 1 point of open for every arm`（**第一处**） | `stays within 1.5 points of open for every arm` |
| 4 | `paper_zh_v14_numerical_ledger.md` | L164 | `对每一臂都保持在开放 ±1 个百分点内`（**第一处**） | `对每一臂都保持在开放 ±1.5 个百分点内` |

**关键**：L164 第二处（英文 `the other four arms … all within 1 point of open` / 中文 `其余四臂 … 都在开放 ±1 个百分点内`）**不改**——它指的是除 open/leading 外的 4 臂，1pp 是它们的边界，与 leading 无关。

**红线**：
- 不得改 `+35.93` / `+1.33` / `+39.00` / `p = 0.625` 等任何已对齐数字。
- 不得改 latex 版（已正确）。
- 若执行侧重跑时发现「其余 4 臂」中也有超过 1pp 的，**回报主控**，不得擅自改第二处。

---

## 2. 明确不做

- 不动 latex / PDF。
- 不动 G2 池构成（D-67）、复现重算（D-68），本单是纯 markdown 补丁。

## 3. 交付

- 两个 markdown 文件 4 处修正，提交即可。主控将 grep 复核：全文无 `+48.50`、无 `within 1 point of open for every arm`（第一处）、无 `±1 个百分点内`（第一处），且 `1.5 points` / `±1.5 个百分点` 就位。
