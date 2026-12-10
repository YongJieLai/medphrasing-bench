# D-60 论文整合 D-58 多判官复现结果 —— 变更清单

> 一句话结论：把 D-58 的多判官复现（qwen-plus +10.55pp、deepseek-chat +10.64pp、换医生 backbone +14.07pp、阈值曲线跨判官同形状、glm-4-plus 失效如实报）写进论文 Methods/Results/Robustness/Limitations，把主结果从「单判官」升级为「跨模型 + 跨厂商复现」，封死「+12.56pp 是单判官 artifact」与「阈值断裂是 qwen-max 对 DSM-5 的机械执行」两个质疑。

## 主数字零改动

+12.56 / −0.62 / +13.50 / 0.125628 / 披露率梯度 / 四点诊断梯度 **一律不改**。多判官数字（+10.55 / +10.64 / +14.07）只作 robustness，不进 headline、不进摘要。

## 逐处改动

| # | 位置 | 改动 | 依据 |
|---|---|---|---|
| 1 | §3.4（Closing the Chain） | 末尾补判官协议：疾病层判官 = 主判官 qwen-max + 两个复现判官 qwen-plus（同厂商换模型）/ deepseek-chat（跨厂商）；判等统一固定 qwen-plus（temp=0），换判官只隔离诊断生成层、尺子不变 | D-58 §0 判官配置 + 判等层铁律 |
| 2 | §4 开头 Setup 段 | 补「标题诊断由主模型 qwen-max 判定，两个复现判官重打分，判等固定 qwen-plus（§4.7）」 | D-58 §3 Task C 模型身份 |
| 3 | §4.7（新增）Multi-Judge and Cross-Backbone Robustness | 四段：①主效应跨判官 +12.56/+10.55/+10.64pp（52:3/43:3/47:5，p=1.5e-12/4.6e-10/1.3e-9），全落在 8–16pp；G2 器质型 −0.62/+0.54/+0.72pp 等价（p=1.0/1.0/0.63）②阈值曲线跨判官同形状（三判官保留 k 条曲线非线性断崖，只声称形状稳健、不声称逐类别断崖位置精确一致）③换医生 backbone qwen-flash→qwen-plus 仍 +14.07pp（55:3，p=2.3e-13），医生模板驱动、对 backbone 不敏感 ④glm-4-plus 余额耗尽 429 如实报、不列为第三成功复现 | D-58 §1/§2/§3 + §5 诚实边界 |
| 4 | §5.4 第 7 条 limitation | 「Single judge and backbone … companion experiment」→「Replication judge availability … §4.7」：跨判官/跨 backbone 复现已报告，glm-4-plus 失效、跨厂商只靠 deepseek | D-58 P5 + 禁止项③ |
| 5 | §5.5 Boundaries Not Crossed | 补一条「不声称跨厂商复现依赖多于一个额外厂商（glm-4-plus 失效，仅 deepseek 承担）」 | D-60 禁止项③ |

## 三条禁止项遵守情况

| 禁止项 | 遵守 |
|---|---|
| ① 不得写「按类别断崖位置精确一致」 | ✅ §4.7 只写「曲线*形状*跨判官稳健（非线性断崖）」，并显式声明「不声称每个逐疾病断裂在每一判官下都落在相同 fact 序号」 |
| ② 不得把 deepseek 疾病层 acc 略低写成判官失效 | ✅ 全文未提 deepseek 失效；只报其 +10.64pp 复现成功 + G2 +0.72pp 等价 |
| ③ 不得声称 glm-4-plus 是「第三判官复现成功」 | ✅ §4.7 + §5.4 + §5.5 三处均显式写「glm-4-plus 余额耗尽未贡献，跨厂商只靠 deepseek-chat」 |

## 数字口径（与 D-58 结果文档逐字对齐）

- 主效应跨判官：qwen-max +12.56（52:3，p=1.5e-12）· qwen-plus +10.55（43:3，p=4.6e-10）· deepseek-chat +10.64（47:5，p=1.3e-9）
- G2 器质等价：qwen-max −0.62（p=1.0）· qwen-plus +0.54（p=1.0）· deepseek-chat +0.72（p=0.63）
- 阈值曲线（保留 k=0–4 条 → 准确率）：qwen-max 0.000/0.400/0.631/0.938/0.967 · qwen-plus 0.000/0.362/0.747/0.956/0.996 · deepseek-chat 0.007/0.533/0.876/0.953/0.952
- 换医生 backbone：qwen-flash→qwen-plus 后 +14.07pp（55:3，p=2.3e-13），披露率 0.996/0.687
- glm-4-plus：g1/open 348 例后余额耗尽，其余 747 例 __ERR__，未贡献复现

## 交付物

- `docs/paper/paper_en_v12_multijudge.md` / `paper_zh_v12_multijudge.md`
- `latex/sections/03_methods.tex`（§3.4 判官协议）
- `latex/sections/04_experiments.tex`（§4 Setup + 新增 §4.7）
- `latex/sections/05_discussion.tex`（§5.4 第 7 条 + §5.5 补一条）
- `latex/main.pdf`（tectonic 编译通过）
- `docs/SUBMISSION_CHECKLIST.md`（#8 由「待派」改「已完成」）
