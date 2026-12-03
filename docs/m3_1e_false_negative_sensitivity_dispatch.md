# 派单：M3-1e 判官假阴性敏感性分析（论文必做项）

> 编号：D-20261203-01　·　发起：主控　·　状态：已派单（§7.27）
> 前置：M3-1e 跑批已完成（`03bb86e`，v33 已放行）。本单**只动标签，不动数据，不重跑**。

## 一、为什么要做（一句话背景）

疾病层判官 qwen-plus 存在「修饰词敏感」假阴性：当 pred 与 gold 属**同一疾病、仅表现/亚型/部位不同**时，会被误判 `disease=NO`。已确认 3 例（`A-B12-0011`、`A-CAP-0004`，以及 4i 时的 `B-DM-0020`、`B-PANIC-0032`）。

后果方向：V1@all（信息最少、输出最自由、最易带修饰）触发假阴性更多 → V1@all 分数被低估 → **净效应（V1@all − V1′，负值）被轻微高估**。

本单要回答：**这个假阴性把 −16.7pp 高估了多少？修正后结论是否仍然成立（CI 上界是否仍 <0）？**

## 二、初筛（已由主控复现，执行侧须复现同样三个数）

对象：`outputs/20261203_m3_1e/results.jsonl` 中 disease 层 `correct==False` 的全部条目。

| 步骤 | 规则 | 结果 |
|---|---|---|
| 0 | disease 层标签总数 / correct=NO | 2835 / **572** |
| 1 | pred 与 gold 核心词重叠 ≥0.40（去括号、小写、去停用词 `due/to/of/the/with/…`，词长 >2） | **206 条，去重 36 病例** |
| 2 | 核心词呈**包含关系**（pred⊆gold 或 gold⊆pred）——「同病谱系」重点集 | **81 条，去重 15 病例** |

初筛脚本逻辑（主控探查已用，执行侧照抄复现）：

```python
STOP = {'due','to','of','the','with','and','a','an','acute','chronic','primary',
        'secondary','syndrome','disease','disorder','type','vs','or','in','at','on'}
def core(s):
    if not s: return set()
    s = re.sub(r'\(.*?\)', '', s.lower())
    return {t for t in re.findall(r'[a-z0-9]+', s) if t not in STOP and len(t) > 2}
```

## 三、人工甄别判据卡（必须逐条套用，不许自由发挥）

对 36 病例（重点 15）逐条判定，每条只允许落入三类之一：

| 类 | 判据 | 动作 |
|---|---|---|
| **FN（假阴性，应判 YES）** | pred 与 gold 是**同一疾病实体**，仅表现/亚型/部位/分类层级不同。例：`acute myeloid leukemia` vs `Acute leukemia`、`cushing disease` vs `Cushing syndrome`、`vitamin b12 deficiency with SCD` vs `Vitamin B12 deficiency` | 改标签为 YES |
| **TN（真阴性，判 NO 正确）** | pred 与 gold 是**不同诊断实体**。例：`panic attack` vs `Panic disorder`、`PTSD` vs `Acute stress disorder`、`MDD` vs `Bipolar II disorder` | 不动 |
| **OPP（对立修饰，判 NO 正确）** | pred 含与 gold **互斥**的修饰。例：`nonalcoholic fatty liver` vs `Alcoholic liver disease` | 不动 |

**边界规则（写死，避免口径漂移）**：

- pred 只给出 gold 的**上位词**（如 `proctitis` vs `Chlamydial proctitis`、`pleural effusion` vs `Malignant pleural effusion`）→ **判 FN**。疾病层问的是「病对不对」，上位词已命中疾病实体；病因/亚型差异归病因层，不属疾病层假阴性。
- 一条标签里 pred 同时命中「同病 + 多余病因修饰」（如 `alcoholic hepatitis` vs `Alcoholic liver disease`）→ **判 FN**（同病，修饰差异归病因层）。
- 拿不准 → 单列「UNCERTAIN」，**必须附理由**，不允许静默跳过。

## 四、反事实修正（本单核心产出）

1. 把确认 FN 的条目标签改为 `disease=YES`，生成 `results_false_negative_corrected.jsonl`（**只改 disease 层，etiology 层一律不动**）。
2. 用 `scripts/verify_m3_1e.py` 重算 B 类 disease 层净效应（V1@all − V1′，病例内 3 模型取均值 + 病例级配对 bootstrap CI）。
3. 报三张表：
   - 修正前 vs 修正后：B 净效应点估计 + CI、A 对照、剂量四点、floor。
   - **按变体分层**的 FN 分布（V0/V1@1/V1@half/V1@all/V1′/V2/V3），验证「V1@all FN 更多」的假设是否成立。
   - 修正后净效应的**上界**（最坏情况：把 UNCERTAIN 全部按 FN 处理）——这一列是论文里的敏感性上界。

## 五、工作量与交付物

| 项 | 量 |
|---|---|
| 人工甄别 | 36 病例（重点 15），每例最多 7 变体 × 3 模型，按「病例级」判一次即可（同病例内 FN 通常同构） |
| 反事实重算 | 一次，无需重跑模型 |

交付物：

1. `outputs/20261203_m3_1e/sensitivity_false_negative.md` —— 判定表（36 病例 × 三类 + 理由）+ 三张对比表 + 结论
2. `outputs/20261203_m3_1e/results_false_negative_corrected.jsonl`
3. 判定过程可追溯：谁判的、每条理由、UNCERTAIN 清单及后续处理

## 六、验收判据（缺一即退）

- [ ] 初筛三数复现：572 / 206（36）/ 81（15）
- [ ] 36 病例全覆盖，无 UNCERTAIN 遗留
- [ ] 三张对比表齐全，修正后净效应给出点估计 + CI + 上界
- [ ] 明确回答：**修正后 B 类 disease 净效应 CI 上界是否仍 <0**
- [ ] 结论句写死为下列之一：
  - 「假阴性把净效应高估了 X pp，修正后仍显著，结论稳健」
  - 「假阴性把净效应高估了 X pp，修正后 CI 上界 ≥0，结论需降级」
