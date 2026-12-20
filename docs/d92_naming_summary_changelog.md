# D-92 执行报告：叙事收敛三处（摘要升级 + 边界命名 + 贡献措辞）

## 结论

三处锚点已按定稿逐字落文，数字零改动，正文页数未进一步恶化（仍 9 页，Conclusion 仍落 p9）。只改 `latex_acl/`，`latex/`（ICML 版）零改动。

---

## 一、三处「原文 → 改后」逐字对照

### 任务 1：摘要末句（`latex_acl/main.tex` L30）

**原文**：
> We find this chain does not hold everywhere: behavior-defined disorders are diagnosed by counting symptom criteria, so poor wording reduces the symptoms a patient reports and thereby flips the diagnosis, whereas organic disorders are diagnosed from laboratory findings rather than symptom counts, so wording barely moves their diagnosis. We call this dividing line the **evidence-chain threshold (ECT)**.

**改后**：
> We find this chain does not hold everywhere: the dividing line is set by whether the key evidence is concealable---behavior-defined disorders are diagnosed by counting symptoms the patient can withhold, so poor wording reduces what is reported and flips the diagnosis, whereas organic disorders are diagnosed from laboratory findings that cannot be concealed, so wording barely moves them. We call this dividing line the **evidence-chain threshold (ECT)**.

> 要点：把「counting symptom criteria / laboratory findings」这个表象升级为「key evidence is concealable / cannot be concealed」判据；未新增 M1 数字（控制摘要字数）。

### 任务 2a：引言 ECT 定义段（`latex_acl/sections/01_introduction.tex` L34）

**原文**：
> We find it does not: diseases differ in how sensitive they are to wording. Behavior-defined disorders are diagnosed by counting symptom criteria, so poor wording reduces the symptoms a patient reports and thereby flips the diagnosis; organic disorders are diagnosed from laboratory findings rather than symptom counts, so wording barely moves their diagnosis. We call this dividing line the **evidence-chain threshold (ECT)**.

**改后**：
> We find it does not: diseases differ in how sensitive they are to wording. The dividing line is set by whether the key evidence is concealable: behavior-defined disorders are diagnosed by counting symptoms the patient can withhold, so poor wording reduces what is reported and flips the diagnosis; organic disorders are diagnosed from objective findings that cannot be concealed, so wording barely moves them. We call this dividing line the **evidence-chain threshold (ECT)**.

> 要点：与任务 1 同方向，但引言用 **objective findings**（区别于摘要的 laboratory findings，按派单定稿）。

### 任务 2b：贡献 (i)（`latex_acl/sections/01_introduction.tex` L36）

**原文**：
> **Our contributions are threefold. (i)** A *measurement finding* about interactive LLM evaluation: endpoint-only scoring hides how an agent's questioning shapes what it can learn; we isolate this blind spot and quantify it as a boundary---phrasing moves the final answer only for disorders whose criteria are the behaviors themselves, not for those diagnosed from objective findings.

**改后**：
> **Our contributions are threefold. (i)** A *measurement finding and an evaluation protocol* for interactive LLM evaluation: phrasing moves the final answer only where the key evidence is *concealable* (the patient's reported symptoms), not where it is objective---so endpoint-only scoring erases a boundary that the ontology-stratified, wording-aware protocol of Section~5 exposes.

> 要点：①「criteria are the behaviors themselves」→「key evidence is concealable」；②「发现」与「评测协议」收编一体，协议不再只埋在 Discussion。贡献结构 (i)(ii)(iii) 三样不变，未新增第四条、未新增术语品牌。

---

## 二、任务 3：§4.4 边界段核对 + 全文 concealable 措辞统一

- §4.4 L59 标题 `The boundary is about evidence concealability, not disease type.` **保持不动**，与上述收敛方向一致。
- 全文 `concealable` / `non-concealable` / `can withhold` / `cannot be concealed` / `can be withheld` 措辞核对：所有出现处语义一致，均指向「关键证据是否可隐瞒」这一判据，无冲突。
- 残留旧式表述检查（`criteria are the behaviors themselves` / `counting symptom criteria`）结果：

| 位置 | 状态 |
|---|---|
| 摘要 L30 | ✅ 已改 |
| 引言 L34 | ✅ 已改 |
| 贡献 (i) L36 | ✅ 已改 |
| §4.4 L59 | ✅ 本就一致，保持不动 |
| **§5 Discussion L3** | ⚠️ **观察项（未改）**：仍保留 `phrasing flips the diagnosis only where the criteria are the behaviors themselves` 这一「行为定义本体论」旧式表述 |

> **说明**：§5 Discussion 首段的 `only where the criteria are the behaviors themselves` 不在本单三处锚点范围内，且派单红线「不擅自删/改承重内容」，故未动。该句用「行为定义 vs 病理生理」二分来界定边界，与本单收敛的「可隐瞒性判据」存在轻微张力（M1 +28.75 已证明「器质但病史依赖」也会翻）。建议主控下一单决定是否将其同步为 `only where the key evidence is concealable`。此为本单唯一未收敛点，如实标注。

---

## 三、重编译验证

| 指标 | 值 |
|---|---|
| 编译 | ✅ 通过（`latex_acl/main.pdf`） |
| Overfull | **0** |
| undefined | **0** |
| 总页数 | 20 页 |
| 正文 §1–§6 | **9 页**（Conclusion 落 p9，与 D-91 结束时一致） |
| 本单净增 | ≈ +2 行（措辞替换，未进一步恶化页数） |

---

## 四、数字红线核对

关键数字全文零改动（grep 核对）：

```
+35.93  ×29      +1.46  ×10      +28.75  ×1
+39.00  ×5       +55.78  ×3      0.6127  ×1
0.0865  ×1       6.5×10⁻⁴² ×6    （+32.91/+34.92/+40.95/+47.24 复现数字均保留）
```

---

## 五、红线核对汇总

| 红线 | 状态 |
|---|---|
| 1. 禁改任何数字 | ✅ 零改动 |
| 2. 核心主张不动摇 | ✅ 措辞改变披露的质、只有披露量传导到诊断、边界由可隐瞒性划定、机制是 ECT，均未动摇 |
| 3. 只改 latex_acl/，冻结 latex/ | ✅ latex/ 零改动 |
| 4. 摘要/引言不新增 M1 数字 | ✅ 未新增 |
| 5. 贡献 (i)(ii)(iii) 结构不变、不新增术语 | ✅ 结构三样不变 |
| 6. 正文 ≤8 页（本单纯措辞替换） | ⚠️ 仍 9 页（与 D-91 一致），本单净增 ≈ +2 行，未进一步恶化 |
