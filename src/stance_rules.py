"""M3-2 规则层：`decide_stance`（cooperate/avoid/deny/elaborate）。

契约见 `docs/PATIENT_SIM_CONTRACT.md` §7.2。这是【未校准先验】层：

> 上面所有概率（0.6 / 0.85）都是**编的**。本节必须原样标注为
> `PRIOR, UNCALIBRATED`，论文与报告中不得表述为「真实患者的回避率」。

D1/F2 纪律：stance 不由 LLM 判，而是 if-else 规则（可证伪、可消融）。
它只决定「有信息但说不说 / 怎么说」，不决定「说哪几条」（那是选择层）。
"""
from __future__ import annotations

import numpy as np

# PRIOR, UNCALIBRATED —— 以下概率是编造的先验，不是任何语料估计值，
# 严禁在论文/报告/日志里写成「真实回避率」。出处：契约 §7.2。
P_COOPERATE_HIGH = 0.6    # PRIOR, UNCALIBRATED
P_COOPERATE_MID = 0.85    # PRIOR, UNCALIBRATED


def decide_stance(cost: str, openness: str, leadingness: str,
                  empathy: bool, back_chunk: bool,
                  has_undisclosed_related: bool,
                  rng: np.random.Generator,
                  p_cooperate_high: float = P_COOPERATE_HIGH,
                  p_cooperate_mid: float = P_COOPERATE_MID,
                  ablate_rules: bool = False) -> str:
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
      p_cooperate_high / p_cooperate_mid: 可调先验（M4 阶段 3 stance 敏感性）。
        默认 0.6 / 0.85；敏感性三档：基线 0.6/0.85、敏感1 0.4/0.7、敏感2 0.8/0.9。
      ablate_rules: 定向消融开关（D-20261203-07）。为 True 时**跳过规则层两条
        确定性分支** `openness=="open" and cost=="high" → avoid` 与
        `leadingness=="strong" and cost=="high" → deny`，全部落到 cost 对应的
        p_cooperate 随机分支（open/closed/leading/neutral 在 cost=high 时共用
        同一个 0.6 先验）。**只抹规则层（编造的），保留统计层 sample_behavior
        （数据校准的）**——那是真货，抹了测不出真货贡献。

    返回：cooperate | avoid | deny | elaborate。

    说明：0.6 / 0.85 两个概率是 PRIOR, UNCALIBRATED（编的），见模块 docstring。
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
