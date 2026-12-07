# 隐瞒建模 v2 · 阶段 A 冒烟结果（D-20261204-09）

> 判据写死（`docs/concealment_model_fix_dispatch.md` 第三节），全过才进阶段 B。
> 配置：B 类 100 例前 30 例，seed=42，deepseek-chat 医生 / qwen-max 诊断 /
> qwen-plus 判别+信号判别 / qwen-flash 渲染，max_turns=16，中档信号（mid）。

## 一、逐判据结果

| 判据 | 定义 | 结果 | 通过 |
|---|---|---|---|
| **M1** | 状态性：latent_hide=1 事实被追问 N 次后披露概率不上升 | 恒 0（对照旧机制 1→0.37、10→0.99） | ✅ |
| **M2** | 信号可标：P(信号\|真瞒) 明显高于 P(信号\|真无) | 0.9346 vs 0.65，Δ=+0.2846 | ✅（附披露） |
| **M4** | 问法无关：open/closed 隐瞒率 Δ≈0 | 0.3687 ≈ 0.37，函数不读问法 | ✅ |

**结论：M1/M2/M4 全过，阶段 A 通过，可进阶段 B。**

## 二、M1 状态性（磨不穿）

| 追问次数 | v55 累计披露（磨穿） | v2 latent_hide（磨不穿） |
|---|---|---|
| 1 | 0.37 | **0.0** |
| 2 | 0.6031 | **0.0** |
| 3 | 0.75 | **0.0** |
| 5 | 0.9008 | **0.0** |
| 10 | 0.9902 | **0.0** |

- 代码级：`sample_latent_hide` 同 seed 复现（`sample_latent_hide(facts, rng(seed))` 两次结果一致）。
- 对话级补强：30 例共 14 条 `latent_hidden` 事实，**0 条**在后续轮次被披露
  （`disclosed_anyway=0`），与旧机制「下轮还能说」形成对照。

## 三、M2 信号可标

- 真瞒样本 n=153，信号率 **0.9346**；真无样本 n=100，信号率 **0.65**；Δ=**+0.2846**。
- 通过线（写死）：Δ>0.2 且真瞒信号率>0.5 → **通过**。

### 如实披露：真无信号率 0.65 偏高（特异性不足）

抽样「真无被判 signal=1」的样本，根因清楚——**统计层的 `definiteness=vague`
（正常不确定/记不清）与隐瞒层的淡化，在语言表面同构**，判别器单看文本无法区分：

- 「I think I might feel my heart flutter... but I'm not sure.」（正常 vague，判 signal=1）
- 「I'm not sure how long exactly—maybe...」（正常 vague，判 signal=1）
- 「I think my AST might have been around 120... but I'm not sure.」（正常 vague，判 signal=1）

这不是 bug，是**构念边界的真实暴露**：统计层「说多少」的含糊（vague definiteness）
与隐瞒层「瞒不瞒」的淡化（latent_hide）共用同一套语言特征（犹豫/模糊词/不确定）。

**这正是阶段 B 信号校准要解决的核心问题**——判别器需学会区分「正常不确定」
与「故意淡化」。阶段 A 只要求「能标且方向对」（已满足），不要求「标得干净」。

## 四、M4 问法无关

- `sample_latent_hide` 函数签名只读 `facts + rng`，**不读** openness/leadingness/
  multi_barreled，抽取发生在任何问法出现之前 → 与问法独立（恒等成立）。
- high 事实隐瞒率实测 0.3687（n=5 万次抽样），期望 0.37，偏差 < 0.002。

## 五、附带发现（如实记录）

1. **B-CHL-0087 不再缺失**：该性健康病例在旧渲染下触发内容安全 400（v55 缺失），
   latent 淡化渲染改变了表达方式（「Well... I did have something like gonorrhea...」），
   16 轮完整跑完。30 例无一缺失。
2. **信号持续性**：latent_hide 抽中后，医生反复追问（患者持续淡化），`signal_gt`
   持续=1（如 B-CHL-0087 有 13 轮 signal_gt=1）。这符合「磨不穿」设计，也为阶段 B
   的「识破」（医生觉察信号+换策略）提供了观测基础。

## 六、复现

```bash
# 跑 30 例 latent 对话（6 分片并行）
seq 0 5 | xargs -P 6 -I {} python3.11 scripts/d9_smoke.py \
  data/p2self_formal140_20261203.json --shard {} --n-shards 6 --out outputs/d9_smoke
# 汇总（含 M2 信号判别）
python3.11 scripts/d9_smoke.py data/p2self_formal140_20261203.json --report-only --out outputs/d9_smoke
```

产出：`outputs/d9_smoke/dialogues_latent_s*.jsonl` + `d9_smoke_report.json`。

## 七、待主控裁定（阶段 B 预告）

1. 接受「M2 通过但真无信号率 0.65 偏高」的诚实结论（阶段 B 校准点）。
2. 阶段 B 信号校准实验：三档旋钮 × 基线梯度，识破率落 0.2–0.8（理想 0.4–0.6）。
3. 识破指标落地：识破命中 = 医生对「露信号事实」在 signal 后发起同 slot 追问或命中该事实的检查。
