# D-58 多判官复现 + 换 backbone 复核 —— 派单（执行侧）

> 一句话结论：两份独立审稿意见（v10 审稿人 A：W3/W4/W5；审稿人 B：**M3「Judge 即真理」+ M4「单 backbone」**）都要求「换 judge 复现边界与阈值曲线、换 backbone 复核主结果」。本单把之前后置的 D-50 升级为**多判官复现**，封死「+12.56pp 是单判官 artifact」与「阈值断裂是 judge 对 DSM-5 的机械执行」两个致命质疑。**复用已落盘 evidence_text，只重跑判官，不重跑对话，成本可控。**

---

## 0. 背景与升级点

- D-50 原设计：R1 换判官 / R2 换 seed / R3 加 reps / R4 换温度 / R5 G2 TOST。其中 R2/R3/R4/R5 已被 D-53 部分覆盖（TOST ±2pp 已通过、blind vs nonblind 已做）。
- **本单只聚焦 D-50 的 R1（判官模型），并新增审稿人 B 额外要的两样**：
  1. **复现阈值曲线**（审稿人 B M3 核心）：D-53 R1 的前瞻剂量曲线（保留 k=0/1/2/3/4 → 0.000/0.400/0.631/0.938/0.967）在换 judge 后是否仍在 DSM-5 阈值线处断崖——证明「阈值断裂」不是 qwen-max 特有的机械执行。
  2. **换医生 backbone 复核主结果**（审稿人 B M4）：医生侧说明模型身份 + 至少一个额外 backbone 复核 +12.56pp。

---

## 1. 复用与不重跑原则

- ✅ **复用**：D-49/D-57 落盘的 `evidence_text`（blind 证据清单已定）+ `case_id` + `diagnosis` + `category`；D-53 R1 落盘的删 fact 证据清单（k=0..4 档）。
- ✅ **重跑**：只对固定 evidence_text 换判官打分。
- ❌ **不重跑**：患者对话、披露模拟、证据清单渲染（除 Task C 换医生 backbone 需重跑对话外）。

---

## 2. 三个 Task

### Task A：换判官复现边界（主效应）

- 诊断判官 `qwen-max` → **`qwen-plus`、`glm-4-plus`**（至少 2 个额外判官，跨厂商）；判等层保持 `qwen-plus` 不变。
- 复现 G1 深度池（398）open vs leading、G2 器质对照（150）open vs leading。
- 若执行侧有可用的第三判官（如 deepseek 类），**先小样本验有效性**（历史教训 D-37/D-40：deepseek 曾在病因层系统性失效），失效则如实报、不硬凑。

### Task B：换判官复现阈值曲线

- 对 D-53 R1 的前瞻剂量曲线（删 fact 到 k=0..4 档）用 `qwen-plus`、`glm-4-plus` 各重跑一遍判官。
- 验证阈值断崖位置（SUD 计数式 1→2 断崖、贪食 AND 合取 2→3 断崖、成瘾 2→3 断崖）跨判官一致。

### Task C：换医生 backbone 复核主结果（说明 + 复核）

- **说明（必须）**：明确模板臂 clinician 的实现方式与模型身份——医生侧是「固定 system prompt 模板 + 哪个模型生成问句」，写进结果文档，供论文侧写 Methods。
- **复核（尽力）**：若成本允许，换一个医生模型（如 qwen-flash→qwen-plus 或跨厂商）重跑 G1 open/leading 两臂对话（398×2），复用原判官打分，看 +12.56pp 是否稳健。若成本不允许，至少把「医生侧是模板驱动、对 backbone 敏感度低」的理由写清，作为 limitation。

---

## 3. 判据（验收标准，写死）

| # | 判据 | 通过标准 |
|---|---|---|
| P1 | 主效应跨判官方向一致 | 每个判官下 G1 open vs leading Δ>0 且 McNemar p<0.05 |
| P2 | 主效应幅度稳定 | 跨判官 Δ 落在 8–16pp（不崩到 <5pp、不翻倍到 >25pp） |
| P3 | G2 器质型跨判官等价 | 每个判官下 open vs leading 差 <1pp 且不显著 |
| P4 | 阈值曲线跨判官形状一致 | 每个判官下剂量曲线都在 DSM-5 阈值线处非线性断崖（非连续单调） |
| P5 | 判官失效如实报 | 某判官在诊断任务上系统性失效则如实报，不调参凑 |

**铁律**：不许为「凑稳」挑判官/backbone；所有配置结果全量落盘，坏结果也要报。

---

## 4. 交付物

| 文件 | 内容 |
|---|---|
| `scripts/d58_multijudge.py` | 多判官复现 harness（读 D-49/D-57 evidence_text + D-53 R1 清单 → 换判官重打分） |
| `outputs/d58_multijudge/` | 各判官逐例落盘 + 汇总 JSON（Task A/B/C 全量） |
| `docs/d58_multijudge_results.md` | 结果文档（P1–P5 逐项 + 判官×组交叉表 + 阈值曲线跨判官对比 + 医生 backbone 说明） |
| `data/d58_multijudge.tar.gz` | 落盘打包 |

---

## 5. 成本

- Task A：G1 398 + G2 150 ≈ 548 例 × 2 判官 × 3 reps ≈ 3300 次判官调用。
- Task B：D-53 R1 抽样 ~150 例 × 5 档 × 2 判官 ≈ 1500 次。
- Task C：换医生重跑 G1 open/leading 398×2 = 796 例对话（qwen-flash 级，便宜），判官复用原模型。
- 总量约几千次调用，无大对话重跑，可控。
