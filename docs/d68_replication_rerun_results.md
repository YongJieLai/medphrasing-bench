# D-68 —— 复现实验重算结果（非盲判官 / 多种子 / 多判官 / backbone 四组）

> 执行时间：2026-12-11
> 类型：实验（执行侧重跑 + 落盘）→ 论文侧回填（**待主控验收后另发指令**）
> 口径：全部 **majority 二值口径**（majority_correct，Δ=(b−c)/N，McNemar 精确 p），与 D-65 对齐
> harness：response_rng case_seed 修复（D-64）+ leading 臂 `force_wording={"shame":"leading"}`（D-65）

---

## 0. 一句话结论

四组复现全部跑完，**主效应的方向与显著性全部复现**；多判官/backbone 复现的幅度被 D-65 修复后**大幅拉高到与主效应同量级**（旧 placeholder 因 leading normalizing 污染被严重低估）。**唯一诚实的 caveat：多种子（广度池）幅度跨种子不稳（+11.2 ~ +39.0），方向稳、幅度敏感。**

---

## 1. A 非盲判官（§4.3）

398 例行为定义主池，判官读含措辞对话（非盲），leading 臂 force_wording=leading。

| | open | leading | Δ | b:c | McNemar p |
|---|---|---|---|---|---|
| **非盲判官（本次）** | 0.9347 | 0.4623 | **+47.24pp** | 189:1 | 2.4×10⁻⁵⁵ |
| 盲判官（D-65 对照） | 0.9950 | 0.6357 | +35.93pp | 144:1 | 6.5×10⁻⁴² |

**分解（对照盲判 D-65 open 0.9950 / leading 0.6357 / gap +35.93）：**

| 项 | 值 |
|---|---|
| open 臂格式损失（非盲 open − 盲 open） | **−6.03pp** |
| leading 臂总损失（非盲 leading − 盲 leading） | **−17.34pp** |
| leading 措辞污染净增（leading 总损失 − open 格式损失） | **−11.31pp** |
| spurious 效应合计（非盲 gap − 盲 gap） | **+11.31pp** |

**结论**：非盲判官把 open−leading 差距从 +35.93 虚高到 **+47.24**，凭空制造 **+11.31pp** 的伪效应（与 pre-fix +12.06 同向同量级）。**盲判协议在主池上是硬要求**——非盲判官会额外制造 11.31pp 的 spurious effect。

---

## 2. B 多种子（§4.6）

广度池（5,049 例）各抽样 1,000 例 × seeds 123/2024，open vs leading，修复后 harness。

| seed | open | leading | Δ | b:c | McNemar p |
|---|---|---|---|---|---|
| 42（D-65 对照） | 0.9670 | 0.5770 | **+39.00pp** | 398:8 | 2.1×10⁻¹⁰⁶ |
| 123（本次） | 0.9780 | 0.8070 | **+17.10pp** | 180:9 | 1.9×10⁻⁴² |
| 2024（本次） | 0.9680 | 0.8560 | **+11.20pp** | 118:6 | 4.4×10⁻²⁸ |

**结论**：方向在三种子全部一致为正且显著，但**幅度跨种子差异大（+11.2 ~ +39.0）**。seed 42 处于高值端。成因是双重种子依赖：①广度池抽样不同（不同 1,000 例样本，疾病构成不同）；②case_seed 不同（对话随机序列不同）。**诚实表述：广度池效应方向稳健、幅度对抽样种子敏感，不能把 +39.00 当作点估计。**

---

## 3. C 多判官（§4.7）

同一 398 例行为定义池的 evidence lists（D-64 open + D-65 leading 落盘，修复后 harness），换诊断判官重判。

| 判官 | open | leading | Δ | b:c | McNemar p |
|---|---|---|---|---|---|
| qwen-max（D-65 对照） | 0.9950 | 0.6357 | **+35.93pp** | 144:1 | 6.5×10⁻⁴² |
| qwen-plus（同厂商，本次） | 0.9724 | 0.6231 | **+34.92pp** | 141:2 | 1.8×10⁻³⁹ |
| deepseek-chat（跨厂商，本次） | 0.9548 | 0.6256 | **+32.91pp** | 133:2 | 4.2×10⁻³⁷ |

**结论**：主效应**跨判官、跨厂商强复现**（+32.91 ~ +35.93，三判官高度一致）。**pre-fix 旧值（qwen-plus +10.05、deepseek-chat +10.55）是被 leading normalizing 污染（52% 敏感事实走 normalizing 高披露行）严重低估的废值**，修复后多判官复现与主效应同量级，彻底排除"单一判官 artifact"。

---

## 4. D backbone 升级（§4.7）

clinician 由 qwen-flash 升级为 qwen-plus，重生成 open/leading 对话，判官固定 qwen-max。

| doctor | open | leading | Δ | b:c | McNemar p |
|---|---|---|---|---|---|
| qwen-flash（D-65 对照） | 0.9950 | 0.6357 | +35.93pp | 144:1 | 6.5×10⁻⁴² |
| qwen-plus（本次） | 0.9925 | 0.5829 | **+40.95pp** | 165:2 | 1.5×10⁻⁴⁶ |

**结论**：换 backbone 后效应**不减反微增**（+35.93 → +40.95），确认**效应不依赖 clinician backbone**。pre-fix 旧值 +13.07（55:3）同样是 leading normalizing 污染下的废值。

---

## 5. 硬判据核对（全部通过）

| 判据 | 结果 |
|---|---|
| 四组全部 majority 二值口径 | ✅ 全部 majority_correct |
| 每组逐例落盘 jsonl 供主控重算 | ✅ 见 §7 |
| 不复用任何 pre-fix 结果 | ✅ 全部修复后 harness 重跑 |
| 数据完整性（无 fatal_error） | ✅ 12 组数据 0 fatal_error，计数全对齐（398/398、1000/1000） |

---

## 6. 关键发现汇总（供论文侧回填参考，**回填待主控验收后另发指令**）

| 组 | 新值（本次） | 旧 placeholder | 变化性质 |
|---|---|---|---|
| A 非盲 | +47.24（189:1）｜spurious +11.31 | +28.14｜+12.06 | 同向同量级，spurious 仍 ~11pp |
| B 多种子 | seed123 +17.10、seed2024 +11.20 | 无数字 | **新增：方向稳、幅度敏感** |
| C 多判官 | qwen-plus +34.92、deepseek-chat +32.91 | +10.05 / +10.55 | **大幅上修（修复污染后）** |
| D backbone | +40.95（165:2） | +13.07（55:3） | **大幅上修（修复污染后）** |

**审稿人风险提示（建议主控定夺）**：B 多种子幅度跨种子 +11.2 ~ +39.0，是当前论文"复现性"章最需要谨慎措辞的一处——若把 +39.00 单独写死，审稿人按 seed 123/2024 复现会拿到 +17/+11，可能质疑夸大。建议在 §4.6 如实报三种子全值（+39.0 / +17.1 / +11.2，全显著）而非只报 +39.00。

---

## 7. 交付

- `outputs/d68_replication/d68_replication.json`：四组汇总。
- `outputs/d68_replication/{nonblind,multiseed,multijudge,backbone}/`：12 组逐例 jsonl（每例 case_id + diagnosis + majority_correct + b:c 口径字段）。
- `data/d68_replication_rerun.tar.gz`：上述逐例 jsonl 打包，供主控逐例重算。
- `scripts/d68_replication_rerun.py` + `run_d68_replication_rerun.sh`：执行脚本。

**下一步**：任务二（论文侧 placeholder 回填）**已暂停**，等主控逐例重算验收后另发回填指令。
