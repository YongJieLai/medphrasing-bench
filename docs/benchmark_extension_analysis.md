# 是否需要把工作拓展成 benchmark：判断

## 结论先行

**本论文（返修阶段）不建议、甚至不应做成 benchmark；但"protocol 可复用 + 未来 benchmark 化预告"应该写进论文。** 长期看，从探针到 benchmark 是自然且值得的下一步，但有三个硬前置条件。

---

## 我们离 benchmark 差什么

一个可被社区反复使用的 benchmark 至少要有四要素，逐一对照：

| 要素 | benchmark 要求 | 我们现状 | 差距 |
|---|---|---|---|
| 固定公开数据集 | 可下载、可复现、多疾病多本体、真实/半真实混合病例池 | 398 例 **directed synthetic** pool + 137 例 organic control；PhrSim 是 hand-parameterized 的合成模型 | 大（Limitations 自认 "does not extrapolate to real mixed-case pools"） |
| 评估指标 + 基线 | 固定 metric + 多模型系统性 baseline | IQE + QSM 有了，但只做了 4 厂商 × 3 角色的消融，非 leaderboard | 中 |
| 规模 | 通常几千上万例 | 535 例 | 大 |
| 排名/社区定位 | 供社区反复排名模型 | 我们明确 "neither rank models nor claim a better one" | 定位相反 |

---

## 做与不做的权衡

**做的收益（pros）**：
1. 影响力/引用：benchmark 类工作（CRAFT-MD、AgentClinic、MedDialBench）被大量引用，"第一个 phrasing-aware 医学问诊 benchmark" 是很硬的贡献。
2. 贡献升级：从"探针"到"benchmark"，paper 的 resource 型贡献更实。

**做的代价/风险（cons）**：
1. **工作量**：把 PhrSim 从 hand-parameterized 扩成覆盖多疾病、真实混合病例池的大数据集 + 补几十个模型 baseline + leaderboard + 文档/许可证/版本——几个月的工作量，返修周期装不下。
2. **主线冲突**：我们现在是**发现驱动**（受控探针 → 边界 → ECT 机制），明确 "不排名模型"；做成 benchmark 必然要排名，与主线自相矛盾。
3. **synthetic 硬伤**：PhrSim 是参数化合成模型，直接当 benchmark 会被社区质疑"在 PhrSim 上得高分能否反映真实临床能力"——这正是我们 Limitations 已承认的泛化问题。
4. **时间**：ACL 返修周期不允许。

---

## 关键洞察：探针与 benchmark 是同一件事的两个阶段

我们现在的"探针"和未来的"benchmark"**不是二选一，而是先后两个阶段**：

- **阶段一（本论文）＝ 探针**：证明 phrasing 这个变量**值得被评测**——量出边界（concealable vs objective）和机制（ECT），说明"忽略它会有边界地测错"。
- **阶段二（下一步）＝ benchmark**：把已经**被验证重要**的评测，固化成社区标准（公开数据集 + leaderboard）。

先有探针证明"该测"，才有 benchmark 让"大家来测"。跳步直接做 benchmark，等于在变量还没被认可时就要求社区用它排名，审稿人和社区都会问"凭什么"。

---

## 建议

**本论文做三件事（不 claim benchmark）**：
1. 保留 "protocol 可复用" 的表述（instrument / controlled probe / evaluation protocol，措辞已在 `novelty_claims_rectification.md` 统一）。
2. 在 Conclusion / Future work 点一句预告：scaling PhrSim + IQE into a public phrasing-aware benchmark over real mixed-case pools 是下一步。
3. 不碰 "we release a benchmark"。

**若做阶段二，三个硬前置条件**：
1. **换数据**：PhrSim 的 disclosure function 从 hand-parameterized 换成从更大真实对话语料估计，或上真实病例 + 医生标注；扩到多疾病、多本体的**真实混合病例池**（几千例），解决 "directed synthetic pool" 泛化问题。
2. **建基线**：补几十个主流模型（含开源）的系统性 baseline，出 leaderboard。
3. **翻转定位**：把 "neither rank models" 改成 "rank models on the phrasing dimension"，强调这是 phrasing-aware 评测，而非通用诊断排名。

满足这三点后，才能安全 claim "第一个 phrasing-aware 医学问诊 benchmark"。
