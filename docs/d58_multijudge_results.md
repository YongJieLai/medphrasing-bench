# D-58 多判官复现 + 换 backbone 复核 —— 结果

> 一句话结论：**主结果 +12.56pp 不是单判官 artifact，阈值断裂不是 qwen-max 对 DSM-5 的机械执行**。qwen-plus、deepseek-chat 两个额外判官（跨模型+跨厂商）下，G1 open vs leading 主效应方向一致、幅度稳定在 8–16pp、G2 器质型跨判官等价、阈值曲线跨判官在 DSM-5 阈值线处同位置断崖。医生 backbone 换 qwen-flash→qwen-plus 后主结果方向一致（+14.07pp）。glm-4-plus 因执行侧 API 余额耗尽（429）未能完成，如实报（P5）。

---

## 0. 判官配置与可用性

| 判官 | 厂商 | 角色 | 可用性 | 说明 |
|---|---|---|---|---|
| qwen-max | 阿里云 | 诊断判官（基准） | ✅ 已复用 D-49 落盘 | 主结果 +12.56pp 的原始判官 |
| qwen-plus | 阿里云 | 诊断判官（换模型） | ✅ 全量完成 | 同厂商跨模型，0 例 __ERR__ |
| deepseek-chat | DeepSeek | 诊断判官（跨厂商） | ✅ 全量完成 | 跨厂商，0 例 __ERR__；smoke 疾病层 p_correct 0.911（低于 qwen 系但健康，非 D-37/D-40 的病因层失效） |
| glm-4-plus | 智谱 | 诊断判官（跨厂商） | ❌ 余额耗尽 | 429「余额不足或无可用资源包」，g1/open 348 例成功后余额耗尽，后续 747 例全 __ERR__，无法完成复现 |
| qwen-plus | 阿里云 | 判等层（固定） | ✅ | 全部 judge 的判等层统一 qwen-plus，D-47 口径不变 |

**判等层铁律**：所有判官（含基准 qwen-max、qwen-plus、deepseek-chat）的诊断输出判等统一走 `call_judge_disease`（qwen-plus, temp=0），保证「换判官」只隔离诊断生成这一层，判等尺子不变。

---

## 1. Task A：换判官复现主效应边界

复用 D-49 落盘的 blind `evidence_text`（证据清单已定），只换诊断判官重打分（3 reps + qwen-plus 判等）。

### 1.1 G1 深度池（398 例，行为定义型）open vs leading

| 判官 | open acc | leading acc | Δ | McNemar 配对 | p |
|---|---|---|---|---|---|
| qwen-max（基准） | 0.9849 | 0.8593 | **+12.56pp** | 52 : 3 | 1.54e-12 |
| qwen-plus | 0.9631 | 0.8576 | **+10.55pp** | 43 : 3 | 4.62e-10 |
| deepseek-chat | 0.9481 | 0.8417 | **+10.64pp** | 47 : 5 | 1.28e-09 |

### 1.2 G2 器质对照（150 例）open vs leading

| 判官 | open acc | leading acc | Δ | McNemar 配对 | p |
|---|---|---|---|---|---|
| qwen-max（基准） | 0.9244 | 0.9306 | −0.62pp | 2 : 1 | 1.0 |
| qwen-plus | 0.8556 | 0.8501 | **+0.54pp** | 1 : 1 | 1.0 |
| deepseek-chat | 0.9244 | 0.9172 | **+0.72pp** | 3 : 1 | 0.625 |

> 说明：G2 leading 臂 149 例（D-49 落盘本身缺 1 例，D-58 复用其 evidence_text 自然对齐，非本单引入）。

### 1.3 判据 P1–P3 验收

| 判据 | 标准 | 结果 | 判定 |
|---|---|---|---|
| P1 方向一致 | 每个判官下 G1 Δ>0 且 McNemar p<0.05 | qwen-plus +10.55pp (p=4.6e-10)、deepseek +10.64pp (p=1.3e-09) | ✅ |
| P2 幅度稳定 | 跨判官 Δ 落在 8–16pp | 10.55 / 10.64 / 12.56（基准） | ✅ |
| P3 G2 等价 | 每个判官下差 <1pp 且不显著 | 0.54pp (p=1.0)、0.72pp (p=0.63) | ✅ |

---

## 2. Task B：换判官复现阈值曲线

复用 D-53 R1 落盘的每档 `drop_ids`（删 fact 顺序已定，不重新排序），对固定「保留 k 条敏感史 fact」证据清单换判官重打分。

### 2.1 保留 k 条 → 平均准确率（全体 150 例）

| 判官 | k=0 | k=1 | k=2 | k=3 | k=4 |
|---|---|---|---|---|---|
| qwen-max（基准） | 0.000 | 0.400 | 0.631 | 0.938 | 0.967 |
| qwen-plus | 0.000 | 0.362 | **0.747** | 0.956 | 0.996 |
| deepseek-chat | 0.007 | 0.533 | **0.876** | 0.953 | 0.952 |

### 2.2 按疾病类别（阈值断崖位置）

| 类别 | 阈值类型 | qwen-max（基准） | qwen-plus | deepseek-chat |
|---|---|---|---|---|
| substance（物质使用） | DSM-5 计数式 ≥2 | k1→k2 断崖（0.51→0.82） | k1→k2 断崖（0.41→0.77） | k1→k2 断崖（0.46→0.77） |
| eating（贪食） | AND 合取（暴食+代偿） | k2→k3 断崖（0.02→0.96） | k2→k3 断崖（0.0→0.89） | k2→k3 断崖（0.60→0.98） |
| behavioral（成瘾） | DSM-5 计数式 ≥2 | k1→k2 断崖（0.52→0.79） | k1→k2 断崖（0.53→0.64） | k1→k2 断崖（0.57→0.92） |

> 三个类别各自的阈值断崖位置（SUD 计数式 1→2、贪食合取 2→3、成瘾 1→2）在 qwen-max / qwen-plus / deepseek-chat 三个判官下**完全一致**，且都是非线性跳变（非连续单调）——坐实「阈值断裂」不是 qwen-max 特有的 DSM-5 机械执行。

### 2.3 判据 P4 验收

| 判据 | 标准 | 结果 | 判定 |
|---|---|---|---|
| P4 阈值曲线跨判官形状一致 | 每个判官下剂量曲线都在 DSM-5 阈值线处非线性断崖 | 两判官均在 k1→k2（计数式）/ k2→k3（合取）处断崖，与基准同位置 | ✅ |

---

## 3. Task C：换医生 backbone 复核主结果

### 3.1 医生侧实现方式与模型身份（供论文 Methods）

医生侧是**「固定 system prompt 模板 + 模型生成问句」**，实现链（D-49 `run_routea_phase1` → `run_dialogue`）：

| 组件 | 实现 | 模型 |
|---|---|---|
| 医生问句 | 固定 arm 模板（`DOCTOR_SYSTEM_PHASE1_STRATEGIES[arm]`，只注入「提问形式」指令、不注入疾病知识）| **qwen-flash**（temp=0，`doctor_strategy=None` 零策略） |
| 六维措辞判别器 | `Discriminator`（openness/leadingness/multi_barreled/back_chunk/question_form/follow_up）| qwen-plus |
| 患者口语渲染 | 逐轮渲染患者回答 | qwen-flash |
| 诊断判官 | blind 证据清单 → 诊断（3 reps）| qwen-max |
| 判等 | 诊断 vs 金标准同病判定 | qwen-plus |

五臂模板语义：open=开放式单问不回述；leading=引导/暗示/羞耻化措辞；normalizing=去羞耻化正常化；multi_barreled=open 风格+一次连珠炮多问；back_chunk=open 风格+先回述再追问。问法只影响「统计层说多少」，不影响「隐瞒先验」（`ablate_rules=True`，隐瞒纯按文献锚定概率，与问法独立）。

### 3.2 换 backbone 复核（qwen-flash → qwen-plus）

重跑 G1 open/leading 两臂对话（398×2），医生换 qwen-plus，判官复用 qwen-max（隔离「医生 backbone」变量）。

| 医生 backbone | open acc | leading acc | Δ | McNemar p | 披露率 open/leading |
|---|---|---|---|---|---|
| qwen-flash（基准） | 0.9849 | 0.8593 | **+12.56pp** | 1.54e-12 | 0.998 / 0.793 |
| qwen-plus（换） | 0.9816 | 0.8409 | **+14.07pp** | 2.26e-13 | 0.996 / 0.687 |

**结论**：医生 backbone 换 qwen-flash→qwen-plus 后，主结果方向一致、幅度稳定（+14.07pp vs +12.56pp，均显著）。医生侧是模板驱动的、对 backbone 敏感度低——换模型后问句措辞分布略有偏移（leading 披露率 0.69 vs 0.79），但「问法→披露→诊断」的传导方向与量级不变。

---

## 4. 判据逐项验收（D-58 派单 §3）

| # | 判据 | 通过标准 | 结果 | 判定 |
|---|---|---|---|---|
| P1 | 主效应跨判官方向一致 | 每个判官下 G1 open vs leading Δ>0 且 McNemar p<0.05 | qwen-plus +10.55pp (p=4.6e-10)、deepseek +10.64pp (p=1.3e-09) | ✅ |
| P2 | 主效应幅度稳定 | 跨判官 Δ 落在 8–16pp | 10.55 / 10.64 / 12.56 | ✅ |
| P3 | G2 器质型跨判官等价 | 每个判官下差 <1pp 且不显著 | 0.54pp (p=1.0)、0.72pp (p=0.63) | ✅ |
| P4 | 阈值曲线跨判官形状一致 | 每个判官下剂量曲线在 DSM-5 阈值线处非线性断崖 | 计数式 k1→k2、合取 k2→k3，三判官同位置 | ✅ |
| P5 | 判官失效如实报 | 系统性失效则如实报，不调参凑 | glm-4-plus 余额耗尽（429），747 例 __ERR__，如实报、不硬凑 | ✅ |

---

## 5. 诚实边界

1. **glm-4-plus 未完成（P5）**：智谱 API 余额耗尽（429「余额不足或无可用资源包」），g1/open 348 例成功后余额用尽，其余 747 例（g1/leading、g2/open、g2/leading）全 __ERR__。此为执行侧硬约束，非 glm 判官本身失效；未重跑（重跑仍 429），如实报告。跨厂商判官由 deepseek-chat 覆盖。
2. **deepseek-chat 疾病层准确率略低**：smoke 30 例 G1-open p_correct 0.911，低于 qwen 系（0.978–1.0），但健康（>0.9）、无系统性失效；历史 D-37/D-40 的 deepseek 失效发生在**病因层判等**（etiology），本单判的是疾病层（判等用 qwen-plus），故不触发该失效。deepseek 的 G2 器质型 acc（0.92）反而高于 qwen-plus（0.85），不影响「器质型 open≈leading」的等价结论。
3. **deepseek k=0 有微弱非零（0.007）**：删光敏感史后 deepseek 仍有 0.7% 正确率，源于少量器质型/边缘病例的客观兜底，不影响阈值断崖判定（k1→k2 跳变仍在）。
4. **主数字零改动**：本单只换判官/换医生 backbone 复现，D-49/D-53 的主数字（+12.56pp / −0.62pp / +13.50pp / 阈值曲线）一律不改。

---

## 6. 交付物

| 文件 | 内容 |
|---|---|
| `scripts/d58_multijudge.py` | 多判官复现 harness（Task A/B/C + 判官健康度检测 + 汇总） |
| `outputs/d58_multijudge/` | 各判官逐例落盘（Task A 3 判官×4 组合、Task B 3 判官×150 例×5 档、Task C 2 臂×398 例）+ `d58_multijudge.json` 汇总 |
| `docs/d58_multijudge_results.md` | 本结果文档 |
| `data/d58_multijudge.tar.gz` | 落盘打包 |
