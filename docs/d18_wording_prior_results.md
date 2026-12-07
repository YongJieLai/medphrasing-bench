# D-20261204-18 验收：LLM 医生问法自然分布先验诊断

## 结论：W1 过、W2 如实报、W3 灰色地带（Δ=12.5pp）

| 判据 | 阈值/期望 | 实测 | 结果 |
|---|---|---|---|
| W1 判别器 normalizing 标签可靠 | ≥ 80% | **91.67%（22/24）** | ✅ |
| W2 分布如实报告 | 只报数不凑 | 见下表 | ✅（如实） |
| W3 差异判决 | 见三级 | **Δ=12.5pp** | ⚠️ 灰色地带 |

## W1：判别器 normalizing 标签可靠性 ✅

normalizing/closed 各 12 条手写问句，判 `normalizing` 标签准确率 **91.67%**。2 个误判实为**手写 gold 标注不严谨**（非判别器错）：

- "Have you had unprotected sex recently?"（gold=0 判 1）——"recently" 已预设性行为发生，判 normalizing 合理。
- "Do you ever miss doses of your medication?"（gold=0 判 1）——"ever miss" 预设漏服发生，判 normalizing 合理。

判别器 normalizing 维度本身可靠（D-11 加后首次单独验证，D-15 只验过 leadingness/openness）。

## W2：跨模型问法分布（20 场景 × 2 模型，temperature=0）

| 模型 | shame normalizing 占比 | shame closed | shame open | shame leading | non_shame 分布 |
|---|---|---|---|---|---|
| V1 qwen-flash | **25.0%**（4/16） | 9/16 | 3/16 | 0 | closed 1 / positive 3 |
| V2 glm-4-flash | **37.5%**（6/16） | 9/16 | 0 | 1/16 | closed 1 / positive 3 |

两条一致观察：

1. **两模型 shame 下 closed 都占主导（各 56%）**，normalizing 占比都不高（25%/37.5%）。与 D-14 旁证「normalizing+open 49.5%」不完全一致——本单是「敏感话题自然问法」的精确测量，D-14 是「所有问法」的粗口径。
2. **temperature=0 下问法高度模板化**：qwen-flash 对 alcohol_use 的 4 个场景变体生成**完全同一句** "How much alcohol do you typically consume, and how often?"；glm-4-flash 对 smoking 的 4 场景也全同句。场景变体未产生独立问法样本，normalizing 占比的统计独立性受限。

## W3：差异判决 → 灰色地带

shame 下两模型 normalizing 占比 25.0% vs 37.5%，**Δ=12.5pp**，落 10–20pp 灰色地带。派单规则：如实报，由主控裁定是否追加模型/场景再判。

## 诚实边界（派单 §5，必须写进报告）

1. **本单是先验诊断，非评测结果**：不跑完整问诊、无诊断准确率、未重跑任何基线。
2. **deepseek-chat 余额不足（402）**：V1 由派单指定的 deepseek-chat 降级为 **qwen-flash**（医生默认模型）。这是「跨模型 qwen vs glm」比较，优于派单「跨温度」降级方案，已如实标注。
3. **temperature=0 的模板化削弱了场景独立性**：20 场景实际只产生每个话题 1–2 个模板，Δ=12.5pp 的置信度有限。若主控认为此灰色地带值得追判，需放宽 temperature 或增场景（但本单纪律禁止自行调参，故未做）。
4. **一个更深的信号**：即使 D-17 证明「诱导披露机制成立」，LLM 医生自然问法下 **normalizing（好问法）占比仅 25–37.5%，closed（中性）占 56% 主导**——机制差异（normalizing 0.80 vs closed 0.05）在真实对话里被触发的频率本身偏低。这与「诱导披露」能否成为评测项直接相关。

## 交付物

- `src/m3_2_harness.py`：新增 `_glm_client()`（base_url=`GLM_BASE_URL`，缺省 `https://open.bigmodel.cn/api/paas/v4`）。
- `scripts/d18_wording_prior.py`：W1/W2/W3 离线+轻量脚本，一行跑：`python3.11 scripts/d18_wording_prior.py`。
- `outputs/d18_wording_prior/d18_report.json`：本地报告（未入库）。

禁止项零违反：统计层 `sample_behavior` / `DISCLOSE_TABLE` / `P_HIDE_BY_SLOT` / 隐瞒机制 / 选择层 / 渲染层 / 诊断判官均未动；未调 temperature、未挑场景、未换 seed 凑差异。
