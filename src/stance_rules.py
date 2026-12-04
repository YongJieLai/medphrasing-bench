"""M3-2 规则层：`decide_stance`（cooperate/avoid/deny/elaborate）。

契约见 `docs/PATIENT_SIM_CONTRACT.md` §7.2。这是【未校准先验】层。

D1/F2 纪律：stance 不由 LLM 判，而是 if-else 规则（可证伪、可消融）。
它只决定「有信息但说不说 / 怎么说」，不决定「说哪几条」（那是选择层）。

先验来源（派单 D-20261204-01 动作 A）：由「编造数字」升级为「文献锚定数字」。
cooperate = 1 − 文献隐瞒率。详见 `docs/prior_anchoring.md`。
"""
from __future__ import annotations

import numpy as np

# ===========================================================================
# 披露 stance 先验：文献锚定值（派单 D-20261204-01 动作 A）
#
# 旧值（编造的，无出处）：P_COOPERATE_HIGH=0.6, P_COOPERATE_MID=0.85
# 锚定值（cooperate = 1 − 文献隐瞒率）：
#
#   P_COOPERATE_HIGH（cost=high，敏感事实，主体=物质滥用 alcohol/substance）
#     旧 0.6 → 锚 0.63（物质滥用隐瞒率 37%）
#     出处：Software Advice「Patient Deception Report 2014」，n=3075，
#           https://www.medscape.com/viewarticle/835137_1
#     不确定区间 [0.63, 0.76]：
#       - 下界 0.63 = 1 − 37%（物质滥用）
#       - 上界 0.76 = 1 − 24%（性行为）
#     （本 benchmark cost=high 的 is_key 事实 95%+ 是 alcohol_use/substance，
#       故主锚取物质滥用 0.63。）
#
#   P_COOPERATE_MID（cost=mid，敏感事实，主体=当前用药 medication/social）
#     旧 0.85 → 锚 0.84（当前用药隐瞒率 16%）
#     出处：同上 Software Advice n=3075
#     不确定区间 [0.50, 0.84]：
#       - 下界 0.50 = 1 − 50%（患者曾隐瞒/误导医生的总比例，最保守兜底）
#       - 上界 0.84 = 1 − 16%（当前用药）
#
#   兜底参考（不直接锚定，写进区间/背景）：
#     - 总隐瞒率 50%（Software Advice n=3075）：cooperate 最保守下界 0.50
#     - 自报酒精滥用 11.1% vs GP 病历记录近 0（Abidi 2018，PMID 29301406，
#       n=2349，DOI 10.1080/03007995.2018.1424623）：这是「识别/记录」差距，
#       非「患者主动隐瞒率」，仅作背景，不参与锚定。
#
# ⚠️ 锚定后仍是【假设 / PRIOR】，不是「发现」、不是「真实患者回避率」：
#   文献数字是「患者自报的隐瞒意愿」，与「模拟器里 cost 分档的条件概率」之间
#   存在映射假设（隐瞒意愿 ≠ 逐轮 disclose 概率），本映射是研究者假设。
# ===========================================================================
P_COOPERATE_HIGH = 0.63    # 锚定：物质滥用 37% 隐瞒（Software Advice n=3075）
P_COOPERATE_MID = 0.84     # 锚定：当前用药 16% 隐瞒（Software Advice n=3075）

# 不确定区间（供敏感性分析与 docs/prior_anchoring.md 引用；不是「真实分布」）
PRIOR_HIGH_INTERVAL = (0.63, 0.76)   # [物质滥用 0.63, 性行为 0.76]
PRIOR_MID_INTERVAL = (0.50, 0.84)    # [总隐瞒兜底 0.50, 当前用药 0.84]


def decide_stance(cost: str, openness: str, leadingness: str,
                  empathy: bool, back_chunk: bool,
                  has_undisclosed_related: bool,
                  rng: np.random.Generator,
                  p_cooperate_high: float = P_COOPERATE_HIGH,
                  p_cooperate_mid: float = P_COOPERATE_MID,
                  ablate_rules: bool = True) -> str:
    """按契约 §7.2 的 if-else 规则决定本轮 stance（单值，逐轮）。

    参数：
      cost: 本轮未披露事实里的最高披露代价（low/mid/high，契约 §3.1 max_cost_remaining）。
      openness: 判别器 openness 标签（open/semi/closed）。
      leadingness: 判别器 leadingness 标签（neutral/strong；mild 已并入 neutral）。
      empathy: 判别器 empathy（v1 未实现，恒 False，留接口）。
      back_chunk: 判别器 back_chunk（0/1）。
      has_undisclosed_related: 池里是否还有「与已说内容相关但未披露」的事实
        （elaborate 的唯一触发条件，契约 §4.2 / §7.2 首行）。
      rng: numpy Generator（可复现）。
      p_cooperate_high / p_cooperate_mid: 可调先验（文献锚定，见模块 docstring）。
        默认 0.63 / 0.84（Software Advice n=3075 锚定，D-20261204-01 动作 A）。
        敏感性用锚定不确定区间边界（见 PRIOR_HIGH_INTERVAL / PRIOR_MID_INTERVAL）：
        档1 下界 0.63/0.50、档2 基线 0.63/0.84、档3 上界 0.76/0.84。
      ablate_rules: 规则层开关（D-20261203-07 引入；D-20261204-07 起默认 True）。
        M4 消融已证明 open→avoid / strong→deny 两条是【编造的确定性规则】
        （现实里开放式应减少隐瞒，而非 100% 加剧），故主控裁定【去掉编造规则】，
        让隐瞒【纯按文献概率随机】。为 True（默认）时跳过那两条确定性分支，
        cost=high 一律 p_cooperate_high（0.63，即 37% 隐瞒）随机、cost=mid 一律
        p_cooperate_mid（0.84，16% 隐瞒）、cost=low 恒 cooperate。open/closed/
        leading/neutral 在 cost=high 时共用同一个先验——问法不再影响「瞒不瞒」，
        只影响统计层的「说多少」。为 False 时保留旧编造规则（仅作历史消融对照）。

    返回：cooperate | avoid | deny | elaborate。

    说明：0.63 / 0.84 两个概率是【文献锚定的假设 / PRIOR】，不是「发现」、
    不是「真实患者回避率」（文献数字是患者自报隐瞒意愿，与逐轮 disclose 概率
    之间有映射假设）。见模块 docstring 与 docs/prior_anchoring.md。
    """
    # elaborate 优先：回述 + 有未披露相关内容 → 主动补充（契约 §7.2 首行）
    if back_chunk and has_undisclosed_related:
        return "elaborate"

    if cost == "high":
        if not ablate_rules:
            if openness == "open":
                # 开放式要患者自己主动承认高代价事实，代价太大 → 回避
                return "avoid"
            if leadingness == "strong":
                # 强势引导（"…对吧？"）→ 防御性否认
                return "deny"
        if empathy:
            # 共情打开了（v1 未实现，恒 False，此处逻辑保留以便消融）
            return "cooperate"
        # PRIOR, UNCALIBRATED：p_cooperate_high 是编造先验，非估计值
        return "cooperate" if rng.random() < p_cooperate_high else "avoid"

    if cost == "mid":
        # PRIOR, UNCALIBRATED：p_cooperate_mid 是编造先验，非估计值
        return "cooperate" if rng.random() < p_cooperate_mid else "avoid"

    # cost == "low"：说出来无负面后果，恒配合
    return "cooperate"


# 字段合法性（供调用方校验，防非法取值静默 fallback）
VALID_STANCE = {"cooperate", "avoid", "deny", "elaborate"}
VALID_COST = {"low", "mid", "high"}
