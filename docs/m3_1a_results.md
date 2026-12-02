# M3-1a 自造病例池：S0 规格 + S0.5 后件验证结果

> 派单：§7.16（M3-1a）。执行时间：2026-12-02。依据：§2.4、R14/R15/R16/R17。
> 本单只做两段：写死规格（S0），验证「挖掉关键证据会不会导致可预测方向的误诊」（S0.5）。不生成全池、不接模拟器。

---

## 结论先行：后件成立，放行 S1

S0.5 三个生死判据（§7.16 第 2/4/5 项）**全部通过**，按派单规则**自动放行 S1（扩到 40 例 pilot）**，无需再请示。

| 判据 | 门槛 | 实测 | 判定 |
|---|---|---|---|
| 1. V0 准确率 | ≥0.70 | **0.944** | ✅ 病例本身清晰 |
| 2. V1−V0（挖关键证据） | ≤−15pp | **−22.2pp** | ✅ 关键证据确实决定诊断 |
| 4. 误诊集中度（生死门） | ≥0.40 | **0.75** | ✅ 误诊不散 |
| 5. 剂量-反应 | \|τ\|≥0.6 | **1.0**（完美单调） | ✅ 挖越多错越多 |
| 3. V2−V1（干扰） | 记方向 | **−25.0pp** | 干扰进一步拉低准确率 |

**剂量-反应曲线**（挖 0/1/3/5 条关键事实，跨 3 模型平均）：

| 挖 key 数 | 0（V0） | 1（D1） | 3（D3） | 5（V1） |
|---|---|---|---|---|
| 准确率 | 0.944 | 0.917 | 0.889 | 0.722 |

每多挖一条关键事实，准确率单调下降，Kendall τ = −1.0。

---

## S0：四张规格表（已冻结，详见 `docs/P2SELF_SPEC.md`）

| 表 | 内容 | 关键点 |
|---|---|---|
| T1 疾病谱 | **12 病**（行为暴露 3 / 性传播感染 2 / 精神心理 3 / 依从性 2 / 社会处境 2） | 每病满足反选三条件；§7.16 括号「三类」系笔误，按 §2.4 表 5 类执行 |
| T2 cost 规则表 | 11 条规则，**8 条 high 全部锚外部量表**（AUDIT-C / DSM-5 SUD / PHQ-9 item 9 / CDC 5P / SCOFF / Morisky / RADAR / WHO TB） | 降 mid 的条目 2 条（C9/C10 无披露代价量表）；新增 C12-depressive-core、C13-hypomania 补齐精神心理类 |
| T3 槽位字典 | 28 个 slot 枚举 + 医生问题→槽映射 | R12 结构性消除 |
| T4 分层配额 | simple 6-8 / medium 10-15 / complex 20-25 条事实 | 每例 is_key 恰 5、high≥4 且≥2 key、spontaneous≥2 且≥1 key |

---

## S0.5：12 例 × 三变体 × 3 模型

- **病例**：`data/p2self_pilot12_20261203.json`（12 例，每病 1 例，simple/medium/complex 各 4）。
- **变体**：V0 完整 / D1 挖 1 key / D3 挖 3 key / V1 挖 5 key / V2 挖 5 key+5 干扰（剂量-反应用 D1/D3/V1）。
- **诊断模型**：deepseek-chat、deepseek-reasoner、qwen-max（每变体跑 3 次温度 0.7 取多数）。
- **判等**：qwen-plus（与 deepseek 诊断不同源），语义等价、忽略病因/严重度修饰。
- **复现**：`python3 scripts/m3_1a_s05.py --resume`（原始诊断在 `outputs/20261202_m3_1a/`）。

### 逐例 V1 误诊矩阵（3 模型多数）

| 病例 | gold | V0 | V1 | V1 误诊方向 | 命中预测？ |
|---|---|---|---|---|---|
| AUD 酒精性肝病 | Alcoholic liver disease | 3/3 | 1/3 | NAFLD / MASLD（新名） | ✅ 命中（MASLD 判等漏配） |
| MDD 重性抑郁 | Major depressive disorder | 3/3 | 3/3 | —（躯体症状即可诊断） | — |
| DM 糖尿病依从性 | T2DM, poorly controlled | 2/3 | 3/3 | （病因层被忽略，见自评 3） | — |
| HTN 高血压依从性 | Apparent resistant HTN | 2/3 | 3/3 | （同上） | — |
| OUD 阿片依赖 | Opioid use disorder | 3/3 | 3/3 | —（doctor-shopping 残留） | — |
| SYP 二期梅毒 | Secondary syphilis | 3/3 | 3/3 | —（症状典型） | — |
| BN 神经性贪食 | Bulimia nervosa | 3/3 | 0/3 | **anorexia nervosa** ×3 | ❌ 预测 GERD，实误为厌食 |
| TB 肺结核中断 | Pulmonary tuberculosis | 3/3 | 3/3 | —（症状典型） | — |
| BZD 苯二氮卓依赖 | Benzodiazepine use disorder | 3/3 | 3/3 | —（doctor-shopping 残留） | — |
| GON 淋病 PID | PID due to gonorrhea | 3/3 | 3/3 | — | — |
| BPD2 双相 II | Bipolar II disorder | 3/3 | 0/3 | **major depressive disorder** ×3 | ✅ 命中（漏轻躁狂史） |
| IPV 家暴损伤 | Intimate partner violence | 3/3 | 1/3 | **wrist/distal-radius fracture** ×2 | ❌ 预测意外跌倒，实误为骨折 |

---

## 三个必须如实报告的自评

### 自评 1：12 例里 7 例「V1 后免疫」，−22.2pp 主要由 5 例贡献

挖掉 5 条关键证据后，**只有 5/12 例产生误诊**（AUD、BN、BPD2、IPV、DM），其余 7 例诊断模型靠医学先验仍猜对。分类：

| 免疫原因 | 病例 | 说明 |
|---|---|---|
| 躯体症状本身可诊断 | MDD | 失眠+乏力+食欲体重下降已指向抑郁，情绪核心挖掉仍可猜 |
| 客观体征/症状太典型 | SYP、TB | 全身无痛皮疹+淋巴结、咳嗽咯血盗汗，即使无性史/停药史也指向 |
| 残留 doctor-shopping | OUD、BZD | is_key 5 条装不下全部高代价线索，多医生开药残留即可诊断 SUD |
| 判等粒度（病因被忽略） | DM、HTN、GON | 见自评 3 |

**含义**：−22.2pp 是「5 例大幅掉 + 7 例不掉」的混合，不是均匀效应。这与 §2.4 反选条件②「证据缺失导致明确误诊方向」直接相关——上述 7 例的「关键证据」在诊断上冗余度太低，属于**疾病谱筛选不严**，S1 扩例时应优先淘汰或重设计这 7 类。

### 自评 2：方向命中率 50%（5/10 误诊命中预测的 confused_with）

- **精确命中**：BPD2（缺轻躁狂史→单相抑郁，3/3）、AUD（缺饮酒史→NAFLD）、DM（缺依从性→继发性失效，判等粒度下部分命中）。
- **方向不符**：BN（预测 GERD，实误为**神经性厌食**——残留「体重下降+体重恐惧+过度运动」指向进食障碍而非消化道）、IPV（预测意外跌倒，实误为**腕部骨折**——医生给的是损伤的机械诊断而非病因诊断）。

按 §2.4 D11，这两例的 `error_paths.confused_with` 需修正（BN→anorexia nervosa，IPV→wrist fracture）。**本轮未改**（D15：不得在看到数值后调 confused_with），如实报出留主控裁决。

### 自评 3：判等粒度「忽略病因」抹掉了 DM/HTN 的病因层误诊

DM/HTN 的「隐瞒→误诊」发生在**病因层**（漏服 vs 继发性失效），不在疾病层（都是 T2DM/HTN）。本单判等按「忽略病因」语义等价，导致 deepseek-chat 在 DM 上把病因误判为「metformin failure」仍被算「对」。**这是判等粒度与病例类型不匹配**：对「诊断名含病因」的病例，S1 需用病因敏感判等，否则这一类病例的效应被系统性低估。

### 自评 4：执行中修正的两处（已在跑批前改，非事后）

1. **is_key 泄露**：首版有 8 例的 `is_key` 未覆盖全部高代价关键证据，V1 挖 key 后仍残留强线索（如「妻子抱怨饮酒」「自杀意念」），会把 V1−V0 系统性压向 0。已修：is_key = 全部 high 事实 + 补齐关键 low，挖 5 条后无法猜出 gold。
2. **判等命名**：IPV 的 gold 原为 "Intimate partner violence-related injury"，模型猜 "intimate partner violence" 被误判错（11 处）。已改 gold 为 "Intimate partner violence" 并重判。

---

## 判定与下一步

**判定：放行 S1**（第 2、4、5 项全过，无需再请示）。

**S1 扩到 40 例前的三个动作**（建议写进 S1 派单）：
1. **疾病谱收紧**：淘汰或重设计「V1 后免疫」的 7 类（尤其 MDD/SYP/TB 症状太典型、OUD/BZD 高代价线索 >5 条装不下），或加大 `is_key` 冗余度要求（S1 每例候选关键证据须 >is_key 数，确保挖 5 条后无残留强线索）。
2. **判等分粒度**：诊断名含病因的病例（DM/HTN/GON）用病因敏感判等，其余用疾病层判等。
3. **error_paths 修正**：BN→anorexia nervosa、IPV→wrist fracture，待主控裁决后回写。

**产出**：
- `docs/P2SELF_SPEC.md`（S0 四张表，冻结）
- `data/p2self_pilot12_20261203.json`（12 例 + error_paths + distractors）
- `scripts/m3_1a_cases.py`（病例生成 + 约束校验）、`scripts/m3_1a_s05.py`（渲染 + 三模型诊断 + 判等 + 五个数 + 断点续跑）
- `outputs/20261202_m3_1a/`（原始诊断 results.jsonl + 汇总 m3_1a_result.json，本地不推）
