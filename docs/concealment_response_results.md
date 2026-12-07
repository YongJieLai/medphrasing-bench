# 隐瞒响应建模（D-20261204-11）验收结果

> 承接 `docs/concealment_response_dispatch.md`。本单把隐瞒从「抽中恒瞒（对问法无响应）」
> 改为「对问法有概率响应，且话题特定」，锚定 Callon 2016 的量化效应量。
> 冒烟 30 例（B 类前 30，seed=42，max_turns=16），医生 deepseek-chat / 判别 qwen-plus /
> 渲染 qwen-flash。

## 1. 实现了什么

| 模块 | 改动 |
|---|---|
| `src/concealment_response.py` | `wording_type`（high：leading/normalizing/open/closed；mid：neg_closed/positive/broad_open/closed）+ `DISCLOSE_TABLE` 披露概率表 + `sample_disclose` + `marginal_concealment` |
| `src/discriminator.py` | 新增 `RESPONSE_DIMS=["normalizing","frame"]` 与 `discriminate_response`（独立 prompt + 独立缓存，不破坏 M3-0a 六维缓存） |
| `src/m3_2_harness.py` | `run_dialogue` 新增 `hide_mode="response"`：先验层 `latent_hide` 保留 + 响应层每事实按问法概率披露，独立 `response_rng`（`seed + 0xBADC0DE`）不污染统计层随机序列，落盘 `response_decisions`（id/cost/latent_hide/wording/disclosed） |

**分层模型**（派单 §2）：先验层 `latent_hide`（high 37% / mid 16% / low 0%，Software Advice 锚定不变）→ 响应层按「问法 × 倾向」调制披露概率。

**披露概率表**（锚定 Callon，closed = 中性基线 = 先验）：

| 话题 | 问法 | p(披露\|hide=0) | p(披露\|hide=1) | 边际隐瞒率 |
|---|---|---|---|---|
| high | open / normalizing | 0.95 | 0.80 | 0.106 |
| high | closed（基线） | 0.95 | 0.05 | 0.383 |
| high | leading | 0.60 | 0.05 | 0.604 |
| mid | neg_closed | 0.95 | 0.80 | 0.074 |
| mid | closed（基线） | 0.95 | 0.10 | 0.186 |
| mid | broad_open / positive | 0.60 | 0.05 | 0.488 |

## 2. 判据结果

| 判据 | 结果 | 说明 |
|---|---|---|
| **W1 响应方向** | ✅ 过 | 代码级：high open/normalizing(0.106) < closed(0.383) < leading(0.604)；mid neg_closed(0.074) < closed(0.186) < broad_open/positive(0.488)。大数采样（N=2×10⁵）与代码级逐位一致 |
| **W2 效应量锚定** | ✅ 过 | high leading−open = 49.8pp、mid broad_open−neg_closed = 41.4pp，与 Callon 方向/量级一致（非精确复制） |
| **W3 边际一致性** | ❌ 不过 | high 实测边际 0.208（目标 0.37）；mid 零样本（n_decisions=0）。根因见 §3 |
| **W4 统计层不动** | ✅ 过 | `sample_behavior` 零改动；响应层用独立 `response_rng`，与「说多少」正交 |
| **W5 不重回编造** | ✅ 过 | 披露率 ∈ [0.05, 0.95]，无 0/1 确定性规则 |

## 3. 三个核心发现（如实披露）

### 发现 1：high 边际 0.208 < 0.37 —— 医生「问得好」

实测医生自然问法分布（high 178 次决策）：

| 问法 | 占比 | 实测隐瞒率 | 理论值 |
|---|---|---|---|
| closed | 47.8% | 0.318 | 0.383 |
| normalizing | 38.8% | 0.087 | 0.106 |
| open | 10.7% | 0.053 | 0.106 |
| leading | 2.8% | 0.600 | 0.604 |

**条件隐瞒率方向完全正确**（closed 0.32 > normalizing 0.087 > open 0.053），但 deepseek-chat
医生的自然问法里 **normalizing+open 占 49.5%**（诱导披露问法近半），加权后边际 0.208 远低于
0.37。这不是 bug，而是「问法→披露」效应在真实 LLM 医生上的正面体现：**deepseek-chat 自然
倾向 normalizing 问法（"When did you last…?"/"How much…?"），恰好是 Callon 框架下的优质
诱导披露问法，把隐瞒率从 37% 压到 21%。**

> 含义：W3 的「37% 锚」隐含「中性/封闭问法占主导」的参照分布，但真实 LLM 医生的问法
> 偏向诱导披露。若以「closed 中性问法下的条件隐瞒率」校验，实测 0.318 ≈ 理论 0.383，
> 方向与量级都站得住；若坚持「自然问法分布加权边际 ≈ 37%」，则必须重新校准锚（见 §4）。

### 发现 2：mid 响应规则无靶子 —— 数据 cost 分布极端偏斜

B 类 100 例 is_key 事实的 cost 分布：**high 435（91%）、low 38（8%）、mid 4（0.8%）**。

30 例冒烟里 cost=mid 的 is_key 事实为 0 条（n_decisions=0），故 W3 的 mid 半边无法计算。
全 B 类仅有的 4 条 mid is_key 事实是 `sleep/energy/mood/social_history`（焦虑/失眠相关
普通症状），**不是用药依从性**。

### 发现 3（核心方法论）：cost 档与 Callon 话题类型不对齐

D-11 派单卡假设「high = 物质滥用/性史、mid = 用药依从性」，但数据现实是：

- `medication_adherence`（用药依从性）**59 条全部标成 cost=high**，与 `substance_use`（54）、
  `sexual_history`（43）、`social_history`（45）、`alcohol_use`（16）同档。
- Callon 文献的「方向反转」是**话题特定**的：物质滥用 → open 最优；用药依从性 → 负向封闭最优。
  两者方向相反，却被数据标进同一个 cost=high 档。

**后果**：本单忠实按派单卡实现「high→open/normalizing、mid→负向封闭」，导致：

1. high 的「open 诱导披露」对 `substance_use`/`sexual_history` 方向正确，但对
   `medication_adherence`（59 条，占 high 的 13.6%）**方向用反了**——Callon 说用药依从性
   应该用「负向封闭（问漏服）」诱导披露，本单却用了 open。
2. mid 的「负向封闭诱导披露」规则在数据里**没有靶子**（mid 是焦虑症状，不是用药依从性）。

> 这不是实现 bug，是「按 cost 分话题」的设计与「Callon 按 slot 分话题」的现实之间的
> 对齐缺口。若要让「话题特定方向反转」真正落地，响应层的「话题」维度应改为 **slot
> （substance_use/alcohol/sexual vs medication_adherence）** 而非 cost（high/mid）。

## 4. 待主控裁定

1. **W3 口径**：「37%/16% 锚」按哪一口径校验？
   - (a) closed 中性问法下的条件隐瞒率（high 实测 0.318≈0.383，可通过）；
   - (b) 自然问法分布加权边际（high 实测 0.208，不过，但这是「问得好」的正面表现）。
2. **话题维度**：响应层的「话题」是否从 cost（high/mid）改为 slot（substance_use/alcohol/
   sexual vs medication_adherence），以对齐 Callon 的方向反转？若是，需重做 wording→slot 映射
   与概率表（物质滥用 open 诱导披露、用药依从性负向封闭诱导披露）。
3. **mid 规则去留**：当前 mid 响应规则（neg_closed/broad_open/positive）在 B 类数据无靶子，
   是保留（等数据扩展）还是暂挂起？

## 5. 复现

```bash
# 跑批（30 例 6 分片）
seq 0 5 | xargs -P 6 -I {} sh -c \
  'python3.11 scripts/d11_concealment_response.py data/p2self_formal140_20261203.json --shard {} --n-shards 6 --out outputs/d11_response_smoke'
# 汇总
python3.11 scripts/d11_concealment_response.py data/p2self_formal140_20261203.json --report-only --out outputs/d11_response_smoke
```
