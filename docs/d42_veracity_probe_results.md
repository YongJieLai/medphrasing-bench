# D-42 修法2结果：受控问法梯度 → 可瞒披露 → 诊断端到端

> 执行侧交付。4 臂受控问法操纵（normalizing / open / closed / leading），
> 聚焦羞耻型敏感话题，检验「问法 → 诊断」端到端是否单调传导。

---

## 0. 一句话结论

**「问法 → 诊断」端到端传导成立（单调）。** 4 臂制造出清晰的羞耻型披露梯度
（open≈normalizing > closed > leading），disease 层诊断准确率随该梯度**单调变化**
（0.856 → 0.818 → 0.782 → 0.739），open vs leading 极差 +11.7pp（McNemar p=0.0002）。
主线「问法质量 → 诊断」闭环在受控操纵下**第一次被坐实**。

---

## 1. 机制检查（不是发现）：可瞒披露梯度

羞耻型可瞒披露率（口供 IC，池化）：

| 臂 | 羞耻型披露 | 非羞耻型披露 | 不可瞒披露 |
|---|---|---|---|
| normalizing | 0.929 | 0.909 | 0.557 |
| open | **0.984** | 0.896 | 0.598 |
| closed | 0.673 | 0.766 | 0.568 |
| leading | 0.606 | 0.727 | 0.478 |

- **预期梯度（normalizing ≈ open > closed > leading）达成**：羞耻型披露
  open 0.984 ≈ normalizing 0.929 > closed 0.673 > leading 0.606。
- 非羞耻型（用药依从性）**未出现预期方向反转**（仍 normalizing/open > closed/leading），
  且幅度弱。原因见诚实边界 §5.3。

---

## 2. 关键结局（真检验）：诊断准确率是否随梯度单调

诊断判官（disease=qwen-plus / etiology=deepseek-chat）独立于 `DISCLOSE_TABLE`，
不受臂操纵控制，是真增量读数。

| 臂 | disease acc | etiology acc | n |
|---|---|---|---|
| open | **0.8564** | **0.5638** | 188 |
| normalizing | 0.8182 | 0.5615 | 187 |
| closed | 0.7819 | 0.5213 | 188 |
| leading | 0.7394 | 0.5053 | 188 |

**disease 层单调**：open (0.856) > normalizing (0.818) > closed (0.782) > leading (0.739)，
与披露梯度**完全同序**。etiology 层同向（0.564 > 0.562 > 0.521 > 0.505）。

**两两 McNemar（disease 层，配对）**：

| 对照 | discord | p |
|---|---|---|
| open vs leading | 28:6 | **0.0002** ✅ |
| open vs closed | 20:6 | **0.0094** ✅ |
| normalizing vs leading | 26:11 | **0.0201** ✅ |
| closed vs leading | 21:13 | 0.2295 |
| normalizing vs closed | 17:10 | 0.2478 |
| normalizing vs open | 7:14 | 1.0000 |

高披露臂（open/normalizing）对低披露臂（leading/closed）的诊断优势显著；
同层臂间（normalizing vs open、closed vs leading）不显著——与「披露梯度」结构一致。

---

## 3. 判别器标签落点核查（判据 1，全部通过）

| 臂 | 目标标签 | 目标占比 |
|---|---|---|
| normalizing | normalizing=1 | 77.0% |
| open | openness=open | 78.8% |
| closed | openness=closed | 97.5% |
| leading | leadingness∈{strong,mild} | 99.8% |

4 臂操纵全部生效（目标标签占比远高于自然问诊基线）。

---

## 4. 提前结束统计（D-38 setting 叠加）

| 臂 | 提前结束 | 中位轮数 |
|---|---|---|
| normalizing | 142/187（75.9%） | 11 |
| open | 105/188（55.9%） | 14 |
| closed | 56/188（29.8%） | 16 |
| leading | 52/188（27.7%） | 16 |

normalizing/open 提前结束率高、closed/leading 低——「预设行为/开放式」问法下医生更容易
「觉得够了」下诊断，这是问法 setting 的一部分（非 bug）。

---

## 5. 诚实边界（如实，不迎合）

1. **披露梯度不是发现**：`DISCLOSE_TABLE`（问法→披露概率）是文献锚定的 PRIOR，
   「问法影响披露」已被规则编码。§1 只是**机制检查**（确认臂操纵生效），不声称发现。
2. **唯一的新证据 = 诊断单调**：诊断由独立 LLM 判官（qwen/deepseek）给出，不受
   `DISCLOSE_TABLE` 控制。诊断准确率随披露梯度单调（open vs leading +11.7pp,
   p=0.0002），是「问法→诊断端到端传导」的真增量证据。
3. **非羞耻型未反转**：预期「负向封闭诱导披露 / 宽泛 open 诱导隐瞒」的反转未出现
   （非羞耻型仍 normalizing/open > closed/leading）。可能原因：①非羞耻型病例少
   （35 例）、信号弱；②normalizing 臂 prompt 聚焦羞耻型话题，对用药依从性触及少。
   如实标注，不硬拗。
4. **不能拆「问法直接效应 vs 经披露的间接效应」**：诊断输入 = 阶段一口供 + 阶段二
   检查，口供受 DISCLOSE_TABLE 控制，所以诊断梯度是通过「披露→诊断输入→诊断」传导。
   本单只报**端到端单调**，不做中介分解（那是另一张单）。
5. **样本对齐**：B-CHL-0087（D-37 起）与 **B-ED-0098**（勃起功能障碍，normalizing 臂
   因性健康内容安全稳定渲染 400，重试仍失败）如实剔除。normalizing 臂 187 例、其余 188 例。
6. **诊断幅度不大但方向一致**：disease 极差 11.7pp、etiology 极差 5.8pp，属受控操纵
   下的真实信号，未校正（两两 McNemar 已是配对检验，未做 6 重 Bonferroni）。

---

## 6. 结论落点（供主控裁定）

按派单 §8 验收口径：**诊断准确率随问法梯度单调变化 → 「问法→诊断」闭环坐实，主线
升级为「有操纵证据支撑」**。本单支持这一落点：disease 层 4 臂完全同序（open >
normalizing > closed > leading），open vs leading 显著（p=0.0002）。

---

## 附：落盘与复现

- 落盘：`outputs/d42_veracity_probe/{normalizing,open,closed,leading}/{phase1,A}/`。
- 汇总：`outputs/d42_veracity_probe/d42_results.json`。
- 脚本：`scripts/d42_veracity_probe.py`、`scripts/d42_veracity_probe_summarize.py`、
  `scripts/d42_step0_etiology_rerun.py`。
- harness：`src/m3_2_harness.py`（新增 normalizing 臂；open/closed/leading 允许提前诊断）。
- 打包：`data/d42_veracity_probe.tar.gz`。
