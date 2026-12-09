# D-36 路线 A 试点「setting 修正」补充派单

> 主控派单。执行侧领单。**本单是 D-35 试点（`docs/d35_route_a_pilot_dispatch.md`）的修正与重跑**，
> 不推翻 D-35 的机制设计（信息三分层、铁证开单返回、三臂），只修两处 setting 缺陷 + 重设对照。
> 任何要写进论文的结论，先回主控确认。

---

## 一、为什么重跑（主控已用代码 + 落盘数据坐实，执行侧无需再查）

D-35 试点报告（`docs/d35_route_a_pilot_results.md`）结论"检查层边际价值≈0、铁证白送不是根因"**不可靠**，因为试点根本没在正确场景上测。两个 setting 缺陷：

### 缺陷 1（致命）：隐瞒根本没发生

试点代码写死（`scripts/d35_routea_run.py`）：

```python
# 第 144 行
hide_mode="response", signal_strength="mid", ...
# 第 341-343 行
ap.add_argument("--phase1-strategy", default=None,
                choices=["open", "closed", "topic_optimal", None])
```

- `hide_mode="response"` 意味着"问法决定患者说不说"（`src/concealment_response.py`：shame 型话题 open/normalizing 问法下，本想瞒的 latent_hide=1 披露率高达 0.80，closed/leading 问法下仅 0.05）。
- 试点用 `phase1_strategy=None`（朴素），LLM 自然问诊倾向开放式提问 → 敏感史几乎全被诱导披露。
- **结果：执行侧自己报告的"29/30 例 100% 披露、无隐瞒变化"**。
- **后果**：路线 A 要测的"瞒了敏感史 → 漏开检查 → 漏诊"这条链，**从未被触发**。等于测安全带却让所有车没发生碰撞。

### 缺陷 2：抽样病例 57% 无关键铁证

落盘数据（主控已核）：

```
试点 30 例 L3 关键铁证(is_key=True)数分布：0 条=17 例，1 条=9 例，2 条=4 例
```

- 17/30 例（57%）的诊断**根本不依赖客观检查**（物质使用障碍、进食障碍、抑郁、家暴等精神科/行为诊断，金标准是口供，无化验/影像金标准）。
- 对这批病例，铁证本就无用，开不开检查当然不影响诊断 → "检查层边际价值≈0"被这 17 例稀释。
- 路线 A 的机制只在"客观证据依赖型"病例上成立。

---

## 二、三个修正（本单核心）

### 修正 1：制造「隐瞒」——用问法臂制造「披露 vs 隐瞒」变异

**核心思想**：不再用 `phase1_strategy=None`（朴素问诊，全部披露），改用**两个问法臂**，在 response 模式下制造隐瞒对照：

| 问法臂 | `--phase1-strategy` | 医生问法（`src/doctor.py`） | 对 shame 型敏感史的披露效果 |
|---|---|---|---|
| **Open 臂（诱导披露）** | `open` | 只问开放式问题（"Can you describe…"） | latent_hide=1 披露率 0.80 → 敏感史几乎全招 |
| **Closed 臂（诱导隐瞒）** | `closed` | 只问封闭式问题（yes/no） | latent_hide=1 披露率 0.05 → 37% 本想瞒的真的瞒了 |

- `hide_mode="response"` **保持**（这是对的，问法响应机制）。
- **关键**：Closed 臂下，shame 型话题（substance/alcohol/sexual/smoking 等，先验隐瞒率 0.37）约 37% 的敏感史会被"瞒下来"，制造出"瞒了 vs 没瞒"的真实变异。
- **两臂诊断正确率之差 = Veracity（诱导披露）在新链路（铁证开单返回）上的端到端净效应**。

### 修正 2：只选「客观证据依赖型」病例

**筛选判据（两条同时满足，case 级）**：

1. `test_catalog` 非空（该病例确有可开的客观检查）；
2. 至少 1 条 `layer=="L3"` 且 `is_key==True` 的事实（确诊金标准本身是客观检查结果）。

**来源**：从 `data/p2self_formal140_20261203.json` 的 91 例"含 is_key=True 可瞒事实"病例里重新筛选；试点现有 30 例里仅 13 例满足，**不够，需补筛到 20–30 例**（覆盖 alcohol_use / substance_use / medication_adherence / tb_adherence / smoking / sexual_history 等至少各 1–3 例）。

### 修正 3：对照重设为 2×2（问法 × 检查）

不再只跑 B1/B2/A 三臂。核心对照是**「问法臂 × 检查臂」2×2**，外加 A 臂：

| | 全开检查（B1） | 禁开检查（B2） | LLM 自由开（A） |
|---|---|---|---|
| **Open 臂**（披露） | Open+B1（上限） | Open+B2 | Open+A（真实） |
| **Closed 臂**（隐瞒） | Closed+B1 | **Closed+B2（关键格）** | Closed+A（真实） |

**核心读数**：
- **「口供引导检查」净效应** = `Closed+B2`（瞒了且没开检查，应漏诊）与 `Open+B1`（披露且全开，应确诊）之差，以及 A 臂内「问出敏感史 vs 瞒了敏感史」的开单正确率之差。
- 若 Closed 臂开单正确率、诊断正确率显著低于 Open 臂 → "口供引导检查"链路成立，路线 A 值得全量重做。
- 若不显著 → 诚实报告，不硬拗。

---

## 三、参数改动（精确到行/参数）

| 位置 | 现状 | 改为 |
|---|---|---|
| `scripts/d35_routea_run.py` 第 314-316 行 `pick_cases` | `return [c for c in cases if "route_a" in c or "test_catalog" in c]` | 加修正 2 的两条筛选判据（`test_catalog` 非空 且 存在 L3 is_key=True） |
| 跑批命令 `--phase1-strategy` | 只跑了 `None`（朴素） | 每个病例跑 **`open` 和 `closed` 两个臂**（`--phase1` 阶段分别跑一次，落盘区分） |
| `hide_mode` | `"response"` | **保持**（正确） |
| 阶段二三臂 | A/B1/B2 | 保持，但每个问法臂（open/closed）都要各跑 A/B1/B2，形成 2×2 |

> 阶段一（oral-only）需按 `open` 与 `closed` 各跑一份，阶段二在对应阶段一结果上跑 A/B1/B2。落盘目录建议 `outputs/d36_routea/{open,closed}/{phase1,A,B1,B2}/`，确保同 case 同 seed。

---

## 四、判据（验收铁律：主控会自己重算/审计，不采信报告）

1. **隐瞒确实发生（硬判据）**：Closed 臂落盘的 `response_decisions` 里，shame 型敏感史（latent_hide=1）的披露率应显著低于 Open 臂（预期 ≈0.05 vs ≈0.80），且 Open/Closed 两臂披露率之差确实存在——**若 Closed 臂披露率仍接近 100%，说明隐瞒没制造出来，重跑无效，立即停报主控**。
2. **病例筛选正确**：所有入选病例 `test_catalog` 非空 且 至少 1 条 L3 is_key=True（主控会抽样核对）。
3. **2×2 可比**：同一批病例、同一 seed、同一 `hide_mode`，唯一差异是问法臂 / 检查臂。
4. **效应诚实报告**：如实报出 Open vs Closed 两臂的诊断正确率、开单正确率，**不管显著不显著**，禁止为"做显著"调参/凑样本/改判官。
5. **决策建议**：报告末尾明确给出——"路线 A 全量重做：值得 / 不值得"，附 2×2 数字支撑。

---

## 五、禁止项（沿用 D-35 + 新增）

1. ❌ 不许为了"让维度显著"调参、凑样本、改判官判据、改 gold。
2. ❌ 不许把试点结果直接写进论文正文（先回主控确认口径）。
3. ❌ 不许改动 `data/p2self_formal140_20261203.json` 原始文件（独立副本落盘）。
4. ❌ 不许动 `is_key` 标注、隐瞒先验（0.37/0.24/0.16）、判官分层（disease=qwen / etiology=deepseek）。
5. ❌ 不许用 qwen 系模型"自评"试点结论。
6. ❌ **新增**：不许在 Closed 臂"为了制造隐瞒"而改 `hide_mode` 为 `latent` 或改隐瞒先验——隐瞒必须由"问法响应"自然产生，否则就不是在测问法的作用。

---

## 六、交付物

1. **修正后的试点病例集**：独立副本（如 `data/p2self_pilot_routea_v2_YYYYMMDD.json`），仅含"客观证据依赖型"病例（20–30 例），附 layer 标注与 test_catalog。
2. **修正后的跑批脚本**（`scripts/d36_routea_run.py` 或对 d35 脚本改版），支持 open/closed 两问法臂 × A/B1/B2 三检查臂。
3. **结果报告**（`docs/d36_route_a_pilot_results.md`）：
   - 2×2 对比表（Open/Closed × 全开/禁开/自由）；
   - 两臂"问出 vs 瞒了敏感史"的开单正确率与诊断正确率分层；
   - 隐瞒发生核对（Open/Closed 臂披露率差异）；
   - 值不值得全量重做的明确建议。
4. **代码审计记录**：证明 L3 铁证只能开单返回（沿用 D-35 判据 1）+ 证明隐瞒确实发生（判据 1）。

---

## 七、依赖与顺序

- **不依赖 API**：病例筛选、副本生成、pick_cases 改造、审计——可立即开工。
- **依赖 API**：跑批（open/closed × A/B1/B2）需模型 key。
- 执行侧先做"病例筛选 + 脚本改造 + 审计"，主控验收判据 1/2（隐瞒确实发生 + 病例筛选正确）后，再放行跑批。
