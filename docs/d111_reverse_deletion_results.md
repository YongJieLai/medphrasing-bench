# D-111 —— C5 反向删除顺序对照结果

> **一句话结论**：反向删除顺序（least-discriminative-first）下，**substance-use（60/150，最大类）的阈值破断位置稳健保持在 k=1→2（≥2/11 判据线）**；但 **behavioral-addiction 与 bulimia 的破断表观位置对删除顺序敏感**（漂移）。因此「破断位置与删除顺序无关」**在主要类别上成立、在小类上不成立**，C5 质疑**部分成立**，§4.5 的 "prospectively reproduce" 措辞需收紧。

---

## 0. 背景与检验目标

内部 review v2 Minor 意见 **C5**：§4.5 前瞻阈值实验的删除优先级继承自观察性剂量分解（Appendix K #6 "prioritizing the most discriminative facts first"），优先删最有判别力的事实正是让曲线最陡的顺序，故 "prospectively reproduce" 高估独立性。

本单新建 `scripts/d111_reverse_deletion.py`，复制 D-53 R1 逻辑，**仅把排序键翻转**（`sorted(sids, key=lambda fid: -deltas)` → `sorted(sids, key=lambda fid: deltas)`），复用同一 150 例抽样（seed=42）+ 同一 D-51 逐 fact Δ 表 + 同一 blind 判官口径（qwen-max 3 reps 多数投票 + qwen-plus 判等，只喂干净证据清单），验证破断位置是否与删除顺序无关。

**数据诚信**：只跑反向顺序这一新臂，未重跑、未改动 D-51 / D-53 已落盘数据；150/150 例全跑完，0 fatal_error。

---

## 1. 整体剂量曲线对比

| 保留 k 条敏感史 fact | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| 现有（most-discriminative-first，锁定） | 0.000 | 0.400 | 0.631 | 0.938 | 0.967 |
| 反向（least-discriminative-first） | 0.000 | **0.678** | **0.962** | **0.984** | **0.989** |

反向顺序的曲线**更早爬升**（k=1 即 0.678、k=2 即 0.962），符合直觉：反向顺序先把最冗余（Δ≈0）的 fact 删掉，保留的少量 fact 正是最有判别力的，故「保留少」也能高准确率。这本身**印证了 C5 的前提**——删除顺序确实改变曲线形状。

---

## 2. 分类别破断位置对比（判据线对齐）

| 类别（n） | 现有顺序曲线 | 反向顺序曲线 | 判据线 gap（acc(N)−acc(N−1)） | 破断位置 |
|---|---|---|---|---|
| substance-use（60，≥2/11） | 0.000→0.506→0.817→0.872→0.950 | 0.000→0.622→0.950→0.983→0.983 | 现有 +0.311 → 反向 **+0.328** | **保持 1→2 ✅** |
| behavioral（57，≥3） | 0.000→0.520→0.789→0.994→1.000 | 0.000→0.591→0.965→0.994→1.000 | 现有 +0.205 → 反向 **+0.029** | **漂移（gap 近消失）⚠️** |
| bulimia（33，AND 合取） | 0.000→0.000→0.020→0.960 | 0.000→0.929→0.980→0.970 | 现有 +0.940 → 反向 **−0.010** | **漂移（gap 反转）❌** |

- **substance-use（最大类）破断位置稳健**：无论删除顺序如何，保留 1 条（<2 判据）时准确率只有 ~0.51–0.62，保留 2 条（≥2 判据）才跳到 ~0.82–0.95，判据线 gap 甚至略增（+0.311→+0.328）。**「阈值是判据算术」在最大类别上成立，与删除顺序无关。**
- **behavioral 破断 gap 从 +0.205 缩到 +0.029**：反向顺序下保留 2 条（最判别力的两条）已 0.965，接近 ≥3 的 hold 线。
- **bulimia 破断 gap 从 +0.940 反转到 −0.010**：反向顺序下保留 1 条即 0.929，破断「前移」到 0→1。

---

## 3. 漂移的机制（为何 bulimia 破断前移，非神秘）

bulimia 的 3 条敏感史 fact 的 D-51 逐 fact Δ 高度集中（33 例一致）：

| fact | 语义 | 逐 fact Δ |
|---|---|---|
| F03 binge（暴食） | "eat huge amounts in a short time" | 通常 0.0 / 0.33 |
| F04 compensatory（补偿） | "after those episodes, I make myself throw up" | **1.0（决定性）** |
| F05 体型/体重在意 | "how I look/weight define my worth" | 0.0 或负 |

- **现有顺序**（先删 Δ 大）：先删 F04（compensatory），保留 2 条时只剩 F03+F05（无补偿）→ 崩（0.020）。
- **反向顺序**（先删 Δ 小）：F04 留到最后，保留 1 条时只剩 F04——其文本「大餐后催吐」**单条就同时暗示暴食+补偿**，qwen-max 语义推断出 bulimia（0.929）。

> 即：bulimia 的 AND 合取里，compensatory 是「决定性一半」（Δ=1.0），binge 在 compensatory 的文本中已被隐含（故其 Δ=0）。删除顺序决定「判据线以下保留的是决定性 fact 还是冗余 fact」，从而决定崩溃深度——**这是 C5 质疑在 bulimia 上成立的精确机制**。

---

## 4. 结论与对论文的写回建议

**派单验收（substance-use 锚定 k=1→2）**：✅ 通过——substance-use 的破断位置在反向顺序下稳健保持。

**C5 部分成立**：删除顺序对破断位置的影响是**类别依赖**的——

1. **判据线算术本质不变**：三类疾病的 DSM-5 判据数（≥2/11、≥3、AND 合取）本身与删除顺序无关；破断的本质始终是「诊断所需的最少关键 fact 数」。
2. **但破断的「表观深度」依赖删除顺序**：当关键 fact 高度集中（bulimia 的 compensatory 单条即决定性），反向顺序把关键 fact 留到最后，使「判据线以下」仍能靠单条关键 fact 诊断，破断表观前移；当关键 fact 分散（substance-use 11 条判据），单条不足以诊断，破断位置稳健。

**写回建议（交主控/论文侧定稿）**：§4.5 的 "prospectively reproduce" 应**收紧**，改为类似：

> "The threshold break is order-robust on the largest class (substance-use, ≥2/11: the break holds at k=1→2 under both most- and least-discriminative-first deletion, gap +0.31→+0.33), but the apparent break depth is deletion-order-sensitive on behavioral addictions and bulimia, whose single decisive fact (e.g. compensatory behavior) suffices when retained last. The criterion line itself—an arithmetic property of DSM-5—does not change with deletion order."

（这是方向性建议，最终措辞由论文侧定，数字以本表为准。）

---

## 5. 交付物与可复现

| 文件 | 内容 |
|---|---|
| `scripts/d111_reverse_deletion.py` | 反向删除顺序对照脚本（`--analyze` 汇总） |
| `outputs/d111_reverse_deletion/rev_s0.jsonl` | 150 例逐例逐档落盘（含 drop_ids，可逐例重算） |
| `outputs/d111_reverse_deletion/d111_reverse_deletion.json` | 汇总（整体 + 分类别曲线 + 判据线 gap） |
| `data/d111_reverse_deletion.tar.gz` | 落盘打包 |

复现：`python scripts/d111_reverse_deletion.py --analyze`（读取落盘重算，数字从 jsonl 逐例得出，未自编）。
