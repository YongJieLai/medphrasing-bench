# 回炉/裁定派单 D-20261203-07：M4 决定性全消融

> 主控 2026-12-03 22:53 复核 M4 跑批（D-20261203-06）后派发。只做一件事：**决定性全消融**，不重跑其他 job。

## 0. 背景与结论（主控裁定）

执行侧 M4 报告判定「效度论证未成立（判据 4/5 FAIL）」**正确**。但主控独立核对源码与原始数据后，发现执行侧**漏报一个致命混杂**，且掩盖了更深的结构性问题：

1. **leadingness 实验混杂**：`leading` 策略 prompt 必然产生封闭式问题（"是不是胸口疼，对吧？"），`neutral` 策略必然产生开放式问题。故 leading vs neutral 的 −8.08pp 是 openness 效应（closed vs open）的翻版，不是 leadingness 效应。证据：
   - leading 组 openness 分布 = closed 1600（100%）；neutral 组 = open 1257 + semi 297（98%）
   - leading acc 0.760 ≈ closed acc 0.758；neutral acc 0.848 ≈ open acc 0.820

2. **措辞→披露效应主要来自编造规则，不是数据校准统计层**：
   - 消融只抹平统计层（info_units/relevance）后，openness Δ 只缩 43%（+7.07 → +4.04pp），剩余 57% 来自 `stance_rules.py` 里 `openness=="open" and cost=="high" → avoid` 这个**确定性规则**（M3-2 契约 §7.2 就有的设计假设，非数据校准）。
   - leadingness 效应走 `not_asked`（医生没问，95 vs 0），`withheld` 无差异（162 vs 163）——根本没经过「患者披露」这一环。

## 1. 本单做什么（唯一任务）

**决定性全消融**：把「措辞→披露」的**全部人为机制**一次性抹平，看 open/leading 的诊断 Δ 还剩多少。

具体抹平两个层面（现有 `ablate_openness` / `ablate_leadingness` 只抹了统计层，本单要**再抹规则层**）：

| 层 | 现有消融 | 本单追加 |
|---|---|---|
| 统计层（conditional_simulator） | `ablate_openness()` 抹 info_units+relevance 的 openness 依赖；`ablate_leadingness()` 抹 definiteness | 保留 |
| **规则层（stance_rules）** | **未抹** | **新增：抹平 `openness=="open" and cost=="high" → avoid` 与 `leadingness=="strong" and cost=="high" → deny` 两条确定性规则**（改为走通用 `p_cooperate` 随机分支） |

实现建议：给 `decide_stance` 加一个 `ablate_rules: bool = False` 参数；为 True 时跳过 `open→avoid` 和 `strong→deny` 两条确定性分支，全部落到 `cost` 对应的 `p_cooperate` 随机分支。`run_dialogue` 透传该开关。

## 2. 跑什么 job（4 个，全部复用已落盘病例与 seed）

| job | 策略 | 消融 |
|---|---|---|
| `fullablate_open_42` | open | 统计层 + 规则层全抹 |
| `fullablate_closed_42` | closed | 统计层 + 规则层全抹 |
| `fullablate_lead_leading_42` | leading | 统计层 + 规则层全抹 |
| `fullablate_lead_neutral_42` | neutral | 统计层 + 规则层全抹 |

只跑这 4 个，各 100 例（B 类，同 seed=42，16 轮，开放诊断 + 双判官分层，doctor temperature=0）。不重跑 main/ablate/leading/stance/repeat 的任何既有 job。

## 3. 判据（写死，跑后不改）

| # | 判据 | 通过线 |
|---|---|---|
| A | 全消融后 openness Δ（open−closed 疾病层） | **趋 0**（\|Δ\| ≤ 2pp，或 CI 明显跨 0 且点估计 < 2pp）→ 坐实「措辞效应主要来自编造规则」 |
| B | 全消融后 leadingness Δ（leading−neutral 疾病层） | 同 A，趋 0 |
| C | 操纵检查 | open 组 open_rate 仍 ≥97%、closed 组 closed_rate 仍 ≥97%（确认全消融没误伤医生策略层） |

## 4. 两种结果 → 两种战略走向（供用户拍板）

- **若 A、B 均趋 0**：证明本项目的「措辞→披露→诊断」效应主要来自 `open→avoid`/`strong→deny` 两个**人为设计规则**，而非 MTS-Dialog 校准的连续分布。→ 项目转向**诚实报告**：这本身是与四家竞争者同病的方法学发现，可写成「患者模拟器里措辞效应的人为来源」。
- **若 A、B 不趋 0**：证明统计层（数据校准）有独立贡献，措辞效应部分真实。→ 继续，但须先修 leadingness 与 openness 的混杂（分离操纵）再谈归因。

**两种结果都不得删改**，如实上报。全消融结果出来后，主控再决定 M4 是「降级为方法学发现」还是「继续修混杂重证因果」。

## 5. 禁止项（继承 M3-0/M4 全部教训）

- 不得把「全消融后 Δ 趋 0」写成「无效应」——应写「效应主要来自规则层（人为设计）」
- 不得事后改判据、不得重抽病例、不得退回选择题诊断
- 不得只抹统计层不抹规则层（那样等于没做本单）
- 不得把 leadingness 的 −8.08pp 再当 leadingness 效应写（混杂，已裁定）
