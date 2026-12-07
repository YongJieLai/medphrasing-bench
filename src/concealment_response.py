"""隐瞒响应建模 v3（D-20261204-11）：从「抽中恒瞒」到「问法响应」。

承接 D-20261204-10 的定位反转（`docs/concealment_response_dispatch.md`）：
用户指出「识破是伪命题，核心是巧妙问法诱导披露」，主控查证文献后确认
「问法→披露」有明确量化锚定（推翻此前「无文献」的错误结论）。

本模块把隐瞒从「患者固定属性（latent_hide 抽中恒瞒，对问法无响应）」改为
「对问法有概率响应，且话题特定」。

分层模型（派单 §2）：
  1. **先验层（保留）**：`latent_hide ~ Bernoulli(隐瞒率)`，high 37% / mid 16% /
     low 0%，来源 Software Advice n=3075，数字不变，含义 = 「该患者对该事实
     有隐瞒倾向」。仍由 src/latent_hide.py 抽取。
  2. **响应层（新增）**：该事实被问到时，实际披露 = f(倾向, 问法)，锚定 Callon
     2016（物质滥用 open/normalizing 100% vs closed 58% vs leading 22%；
     用药依从性方向相反：负向封闭问漏服 3.8×，宽泛 open/正向披露低）。

关键含义（派单 §2）：问法「双向」改变隐瞒——leading 让想说的也瞒（high），
open/normalizing 让想瞒的也说（high）；用药相反。「磨穿」「识破」两个旧难题
自然消失：区分度来自「医生是否用对问法」，正是主线要考的东西。

边界（派单 §0，禁止动）：
  - 统计层 `sample_behavior`（问法→说多少）不动（响应层只决定「瞒不瞒」，
    与「说多少」正交，且用独立 rng，不污染 sample_behavior 随机序列）。
  - 隐瞒率 37%/16%/0% 作为「倾向先验」保留（latent_hide 不改）。
  - 不回到「编造确定性规则」（open→100% avoid 那种）：全部概率 + 文献锚定，
    且留最小噪声（披露率 ∈ [0.05, 0.95]），无 100% 确定性。
"""
from __future__ import annotations

import numpy as np

from .latent_hide import (SHAME_TOPICS, NON_SHAME_TOPICS,
                          CONCEALABLE_TOPICS, P_HIDE_BY_SLOT)

# ---------------------------------------------------------------------------
# D-20261204-12 话题维度重构：响应层的「映射钥匙」从 cost（high/mid）改为
# topic_type（shame/non_shame），由 slot 推出。理由同 latent_hide.py（D-11 发现 3：
# cost 是「敏感度」标注而非「话题类型」标注，与 Callon 的羞耻型 vs 非羞耻型方向
# 反转错位）。披露概率数值沿用 D-11（Callon 锚定方向+量级），仅改 key 与映射入口。
#
#   shame（羞耻型：物质滥用/性史等）：open/normalizing 诱导披露，leading 诱导隐瞒
#   non_shame（非羞耻型：用药依从性）  ：neg_closed 诱导披露，broad_open/positive 诱导隐瞒
# ---------------------------------------------------------------------------
W_SHAME = ("open", "normalizing", "closed", "leading")
W_NON_SHAME = ("neg_closed", "closed", "broad_open", "positive")

# 向后兼容别名（D-11 冒烟脚本仍可能引用）
W_HIGH = W_SHAME
W_MID = W_NON_SHAME


def topic_type(slot: str | None) -> str | None:
    """从 slot 推出话题类型："shame" / "non_shame" / None（不可瞒）。"""
    slot = slot or ""
    if slot in SHAME_TOPICS:
        return "shame"
    if slot in NON_SHAME_TOPICS:
        return "non_shame"
    return None


# ---------------------------------------------------------------------------
# 披露概率表（p_disclose），锚定 Callon 2016。
#
# 结构：DISCLOSE_TABLE[topic_type][wording] = (p_disclose_hide0, p_disclose_hide1)
#   hide0 = latent_hide=0（本想坦白）时的披露率
#   hide1 = latent_hide=1（本想隐瞒）时的披露率
#
# 锚定逻辑（派单 §3 问题 1：以 slot 先验为无条件基线，Callon RR 为调制因子）：
#   - closed = 中性基线问法。hide0 几乎总说（0.95 披露），hide1 几乎总瞒
#     （0.05/0.10 披露）→ 边际隐瞒率 ≈ slot 先验（T3 的锚，见 §3 期望）。
#   - shame open/normalizing：hide1 披露率 0.05→0.80（诱导披露，Callon
#     open/normalizing 100% vs closed 58% 的方向）。
#   - shame leading：hide0 披露率 0.95→0.60（诱导隐瞒，Callon leading 22%）。
#   - non_shame neg_closed：hide1 披露率→0.80（诱导披露，Callon 负向封闭 3.8×）。
#   - non_shame broad_open/positive：hide0 披露率→0.60（诱导隐瞒，Callon
#     宽泛 open/正向披露低）。
#
# 数字带最小噪声（0.05/0.95 而非 0/1），满足 T5「无 100% 确定性规则」；
# 具体数值是「方向 + 量级」锚定，非精确复制 Callon（判据 T2 只要求方向/量级一致）。
# ---------------------------------------------------------------------------
DISCLOSE_TABLE: dict[str, dict[str, tuple[float, float]]] = {
    "shame": {
        "open":       (0.95, 0.80),
        "normalizing": (0.95, 0.80),
        "closed":     (0.95, 0.05),
        "leading":    (0.60, 0.05),
    },
    "non_shame": {
        "neg_closed": (0.95, 0.80),
        "closed":     (0.95, 0.10),
        "broad_open": (0.60, 0.05),
        "positive":   (0.60, 0.05),
    },
}


def wording_type(topic: str, openness: str, leadingness: str,
                 frame: str, normalizing: str) -> str:
    """把判别器标签映射到「问法类型」（shame/non_shame 话题特定）。

    输入：
      topic      话题类型（"shame" / "non_shame"，由 slot 推出）
      openness   openness 标签（open/semi/closed）
      leadingness leadingness 标签（neutral/mild/strong）
      frame      D-11 新增维度（negative/positive/neutral）
      normalizing D-11 新增维度（"0"/"1"）

    shame（羞耻型：物质滥用/性史）：
      normalizing=1                       → "normalizing"（预设行为发生，只问时间/频率）
      leadingness ∈ {strong, mild}        → "leading"    （引导向非使用，诱导隐瞒）
      openness == "open"                  → "open"       （开放式，诱导披露）
      其余                                → "closed"     （中性基线）

    non_shame（非羞耻型：用药依从性）：
      frame=="negative" 且 openness∈{closed,semi} → "neg_closed"（问漏服，诱导披露）
      frame=="positive"                        → "positive"  （问规律服药，诱导隐瞒）
      openness=="open"                         → "broad_open"（宽泛开放，诱导隐瞒）
      其余                                     → "closed"    （中性基线）

    topic 为 None（不可瞒）不参与隐瞒响应，返回 "closed"（占位，不会被调用方使用）。
    """
    if topic == "shame":
        if normalizing == "1":
            return "normalizing"
        if leadingness in ("strong", "mild"):
            return "leading"
        if openness == "open":
            return "open"
        return "closed"
    if topic == "non_shame":
        if frame == "negative" and openness in ("closed", "semi"):
            return "neg_closed"
        if frame == "positive":
            return "positive"
        if openness == "open":
            return "broad_open"
        return "closed"
    return "closed"


def p_disclose(topic: str, wording: str, latent_hide: bool) -> float:
    """返回给定 topic_type/wording/latent_hide 下的披露概率。"""
    row = DISCLOSE_TABLE.get(topic, DISCLOSE_TABLE["shame"])
    p0, p1 = row.get(wording, row["closed"])
    return p1 if latent_hide else p0


def sample_disclose(topic: str, wording: str, latent_hide: bool,
                    rng: np.random.Generator) -> bool:
    """掷一次披露骰子（独立 rng 注入，不污染统计层 sample_behavior 的随机序列）。"""
    return bool(rng.random() < p_disclose(topic, wording, latent_hide))


def marginal_concealment(topic: str, wording: str,
                         p_hide: float | None = None) -> float:
    """无条件边际隐瞒率 = P(hide=1)·(1−p1) + P(hide=0)·(1−p0)。

    供 T3 校验：closed 中性问法下的边际隐瞒率应 ≈ slot 先验。
    p_hide 缺省用 shame 0.37 / non_shame 0.16。
    """
    if p_hide is None:
        p_hide = 0.37 if topic == "shame" else 0.16
    p0, p1 = DISCLOSE_TABLE[topic][wording]
    return p_hide * (1.0 - p1) + (1.0 - p_hide) * (1.0 - p0)
