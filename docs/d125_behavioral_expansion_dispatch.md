# D-125 派单：Behavioral Addiction 家族扩数据，坐实第二个计数判据家族

## 一、背景（v7 审稿 Major 1）

审稿人指出 ECT 机制的强证据（order-robust break）主要来自单一判据家族：

| 家族 | 例数 | 判据 | deletion-order 断崖（Table 9） |
|---|---|---|---|
| substance-use | 297（9 模板） | ≥2/11 计数 | **yes**（order-robust） |
| behavioral | 68（2 模板） | ≥3 计数 | **marginal**（+0.205 → +0.029） |
| bulimia | 33（1 模板） | 合取（binge AND compensatory） | **no**（非计数判据，无计数断崖） |

已完成的写作整改（v7 Major1，commit 9065497）：把 headline 精确化为「计数判据家族」——substance（≥2/11）sharp + behavioral（≥3）marginal；bulimia 的 "no" 已重述为「合取判据无计数断崖」的机制预测。**bulimia 不动（合取判据数学上无计数断崖，补数据无用）。**

本单目标：**把 behavioral（≥3）的断崖从 "marginal" 做回 "held"，让计数判据家族从 1 个 strong 坐实到 2 个**，正面回应「ECT 证据单一判据家族」的批评。

## 二、现状与根因

**现状**：behavioral 68 例 = Gaming disorder（34）+ Gambling disorder（34），仅 2 模板。

**marginal 根因**（已定位，非猜测）：
1. **criteria 数量少**：behavioral 模板每个约 4 个关键 facts（F08–F11，如 preoccupation / loss of control / lying to conceal / chasing losses），而 substance-use 是 11 个 criteria 分散。criteria 越少，单个 fact 的删除越容易扰动断崖位置。
2. **单决定性事实**：Table 9 的 Cause 列写明 "decisive fact kept last"——least-first 删除时，那个决定性事实（如 chasing losses / lying to conceal）被留到最后，单个事实就足以跨越 ≥3 阈值，断崖消失。

对照 substance-use：11 个 criteria 分散，删除任意 1–2 个 fact 都不足以改变"≥2"是否跨越，所以 order-robust。

## 三、执行方案

### 3.1 新增 behavioral addiction 模板（2 → 4–5 个）

在现有 Gaming（ICD-11）、Gambling（DSM-5）之外，新增 2–3 个模板，候选（按 criteria 可分散度排序）：

| 候选模板 | 判据来源 | criteria 分散度 |
|---|---|---|
| Internet use disorder | ICD-11 游戏障碍同构 | 高（可拆多维度） |
| Compulsive sexual behavior disorder | ICD-11 冲动控制障碍 | 中 |
| Compulsive buying / shopping disorder | 文献常用操作性判据 | 中 |
| Exercise addiction | 文献操作性判据 | 低（不推荐） |

**关键要求**：每个新模板的 criterion_map 设计成 **≥3 of ≥6 个 criteria**，criteria 尽量分散、无单一决定性 fact——让删除任意 1 个 fact 都不足以独立翻转断崖（这是 substance-use order-robust 的结构原因，也是本单要复制的结构）。

### 3.2 保持判据类型不变

- 判据仍是 **count-based（≥3）**，**不得**改成合取（那会退化成 bulimia 的 "no"）。
- 病例的 `DISCLOSE_TABLE` 基准、shame 标签、concealment prior **零改动**。
- 只新增模板 + 病例，不改已有 68 例的任何字段。

### 3.3 目标规模

- 新增模板每模板 ≥30 例，behavioral 家族 **68 → 150–180 例**。
- 无需追平 substance 的 297；150 例足够跑 deletion-order 敏感性（Table 9 用的是 150-case sample）。

## 四、要跑的实验（复用既有口径）

1. **三臂**：open / closed / leading（复用 D-64 / D-121 / D-65 的 harness 与 judge 配置，零改动）。
2. **deletion-order 敏感性**（对应 Table 9）：对扩后的 behavioral 子集，重跑 most-first vs least-first 删除，输出每家族的 criterion gap，看 behavioral 的 Held 列能否 "marginal" → "yes"。
3. **口径统一**：majority 二值 + McNemar 精确 p；deletion-order 的 criterion gap 定义与 Table 9 caption 一致（accuracy at DSM-5 criterion count minus one fact below）。

## 五、红线（不得触碰）

1. 主表 Table 3 已填数字 **不回改**（本单是追加附录 E 的敏感性证据，不动 headline 主表）。
2. 病例判据 ≥3 不变、`DISCLOSE_TABLE` 不变、判据标注零改动。
3. 新增病例的 gold 判据、shame 标签须经与既有 68 例相同的 validate 流程（is_key = criterion_map 并集）。
4. 数字零编造：所有新数字从落盘 jsonl 逐例重算，汇总 json 必须能被 dialogues 复现。

## 六、交付物

1. `data/d125_behavioral_expansion.tar.gz`：新增模板的病例定义 + 三臂 dialogues + deletion-order 敏感性结果 + 汇总 json。
2. `docs/d125_behavioral_expansion_results.md`：新增模板清单、behavioral 扩后例数、三臂 acc、deletion-order 新表（含 behavioral 的 Held 列新值）。

## 七、诚实预期（重要）

**本单可能不成功**，原因如实告知：

- 行为成瘾的 DSM-5/ICD-11 criteria 天然比物质使用障碍少（赌博 9 个 ≥4、游戏 ICD-11 仅 3 核心特征），「criteria 分散到 6 个以上」可能与临床真实性存在张力。
- 若新增模板后 behavioral 的断崖**仍 marginal**（因为行为成瘾的 criteria 结构本质如此），则**接受现状**：headline 维持已写好的精确化表述（substance sharp + behavioral 方向一致 marginal），并在 rebuttal 中如实说明「计数判据家族中，≥2/11（substance）是 strong order-robust 证据，≥3（behavioral）是方向一致但 order-robustness 较弱的次级证据」——这是诚实的、可辩护的立场，不是失败。

**执行侧先跑，跑完回来填数字；无论 marginal 是否消除，都用真实结果写回附录 E，不粉饰。**
