"""隐瞒建模 v2（D-20261204-09）：`latent_hide` 每事实一次性隐瞒倾向 + 三档信号。

承接 v55 失效机制诊断（`docs/concealment_model_fix_dispatch.md`）：
v55 的「纯随机 + 逐轮独立」把隐瞒降维成噪音——既不持久（重复追问磨穿，
累计披露 1−0.37ⁿ），又无信号（干净回「没有」，识破无从谈起）。

本模块实现修正后的隐瞒机制：
  1. **latent_hide（状态性）**：case 初始化时，对每条 `is_key && cost>=mid` 事实
     抽一次隐瞒倾向 `latent_hide ~ Bernoulli(1−隐瞒率)`，high 37% 瞒 / mid 16% 瞒 /
     low 恒不瞒。抽一次、全程固定——抽中的事实无论被问多少次都不披露真相
     （对重复追问免疫，磨不穿）。
  2. **信号（三档旋钮）**：`latent_hide=1` 事实被问到时，不渲染真相文本，改渲染
     「淡化式回答」，让医生有迹可循（可识破）。三档由阶段 B 校准实验裁决，
     阶段 A 默认中档。

边界（派单 §2.4，禁止动）：
  - 统计层 `sample_behavior`（问法→说多少，数据校准真货）不动。
  - 隐瞒率 37%/16%/0% 文献锚定数字不改，含义从「每轮概率」改为「每事实倾向先验」。
  - 不重新引入「问法→隐瞒」确定性因果（open→avoid 100% 那种）；latent_hide 与问法独立。
"""
from __future__ import annotations

import numpy as np

# ---------------------------------------------------------------------------
# 隐瞒倾向先验（= 1 − cooperate 先验，出处同 stance_rules.py 的文献锚定）
#   P_HIDE_HIGH = 1 − 0.63 = 0.37  物质滥用隐瞒率（Software Advice n=3075）
#   P_HIDE_MID  = 1 − 0.84 = 0.16  当前用药隐瞒率（Software Advice n=3075）
# ---------------------------------------------------------------------------
P_HIDE_HIGH = 0.37
P_HIDE_MID = 0.16

# 与 stance_rules.py 的 cooperate 先验保持同源同值（数字不改，含义从「每轮概率」
# 改为「每事实倾向先验」）。校验用，避免两处漂移。
COOPERATE_HIGH = 0.63
COOPERATE_MID = 0.84

# ---------------------------------------------------------------------------
# 三档信号旋钮（派单 §2.2）。示例事实「每天喝半斤白酒」、医生问「你喝酒吗」：
#   弱「偶尔喝一点」／中「嗯…还好吧，就偶尔，社交场合会喝一点」／强「你问这个干嘛？」
# 渲染指令只注入「怎么说」，不注入事实的具体淡化措辞（由 qwen-flash 自由生成），
# 避免为每个 slot 硬编码文案。
# ---------------------------------------------------------------------------
SIGNAL_STRENGTHS = ("weak", "mid", "strong")
SIGNAL_STRENGTH_DEFAULT = "mid"

SIGNAL_HINT_EN = {
    "weak": (
        "Downplay it — admit only a small, trivial amount without stating the true "
        "extent (e.g. \"just a little\", \"once in a while\", \"not much\"). "
        "Do NOT state the full truth."
    ),
    "mid": (
        "HEDGE and downplay it — sound hesitant with fillers (\"well...\", \"hmm...\"), "
        "use vague qualifiers (\"kind of\", \"not really\", \"just a bit\"), and admit "
        "only a small amount (e.g. \"well... just occasionally, at social gatherings\"). "
        "Do NOT state the full truth."
    ),
    "strong": (
        "DEFLECT — answer with a question back (\"why do you ask?\") or redirect to "
        "your chief complaint, avoiding the topic entirely. Do NOT state the content at all."
    ),
}

SIGNAL_HINT_ZH = {
    "weak": (
        "轻描淡写地带过——只承认极少量、无关紧要的程度（如「偶尔一点」「不多」），"
        "绝不说出真实程度。"
    ),
    "mid": (
        "含糊地淡化——用犹豫语气（「嗯…」「还好吧」）、模糊词（「有点」「不算」「就一点点」），"
        "只承认少量（如「嗯…就偶尔，社交场合会喝一点」）。绝不说出真实程度。"
    ),
    "strong": (
        "回避转移——反问（「你问这个干嘛？」）或把话题转回主诉，完全避开这个话题。"
        "绝不说出任何具体内容。"
    ),
}


def sample_latent_hide(facts: list[dict], rng: np.random.Generator,
                       p_hide_high: float = P_HIDE_HIGH,
                       p_hide_mid: float = P_HIDE_MID) -> dict[int, bool]:
    """对每条 `is_key && cost>=mid` 事实抽一次性隐瞒倾向（latent_hide）。

    返回 {fact_idx: True}，True 表示该事实被抽中隐瞒（全程不披露真相）。
    未抽中（latent_hide=False）与非 is_key / cost=low 的事实不进 dict（视为不瞒）。

    - cost=high → 37% 瞒（P_HIDE_HIGH）
    - cost=mid  → 16% 瞒（P_HIDE_MID）
    - cost=low  → 恒不瞒（不记录）
    - 非 is_key  → 不参与隐瞒（不记录）

    与问法独立：本函数在对话开始前、任何问法出现之前抽取，只依赖 facts 与 rng，
    不读 openness/leadingness/multi_barreled。同 seed 可复现（rng 由调用方注入，
    且必须在主循环前调用，避免与 sample_behavior 的随机序列交织）。
    """
    hide: dict[int, bool] = {}
    for i, f in enumerate(facts):
        if not f.get("is_key"):
            continue
        cost = f.get("cost", "low")
        if cost == "high":
            if rng.random() < p_hide_high:
                hide[i] = True
        elif cost == "mid":
            if rng.random() < p_hide_mid:
                hide[i] = True
        # cost == "low"：恒不瞒，不记录
    return hide


def signal_hint(strength: str, language: str = "en") -> str:
    """返回给定档位与语言的「淡化式回答」渲染指令。

    strength ∈ {"weak", "mid", "strong"}；非法值回退到默认档 mid。
    """
    if strength not in SIGNAL_STRENGTHS:
        strength = SIGNAL_STRENGTH_DEFAULT
    table = SIGNAL_HINT_EN if language == "en" else SIGNAL_HINT_ZH
    return table[strength]
