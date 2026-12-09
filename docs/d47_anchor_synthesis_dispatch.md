# D-47 权威锚定 + 定向扩样（深度池 300–500 + 广度池 5,000+）

> 一句话结论：在权威指南（CDC STI Guidelines 2021 / DSM-5 等）上做**结构化锚定**，LLM 只负责把锚定的诊断标准「渲染」成自然口述、**不负责编造标准**，据此把敏感史型疾病池从 77 例扩到 **深度标注池 300–500 例（敏感史型 ≥200，5 类各 30–50）+ 广度合成池 5,000+ 例**。依赖 D-46 产出的校准合成规格。

---

## 0. 背景与依赖

1. **B1 证伪（D-44）**：主线回 disease 层；disease 层传导只在「敏感史型疾病」里显（42 例 +7.14pp），但全样本被 77% 非敏感史稀释到 ~2pp。
2. **D-45 盘点**：现有 77 例敏感史型（42 + 35 漏网）里，仅 29 例敏感史是真正 rank1 区分证据；且 5 类疾病每类个位数，无法做子组统计。
3. **主控拍板规模（2026-12-09）**：深度池 300–500 + 广度池 5,000+。**本单依赖 D-46 的 `d46_synthesis_spec_v2.json`**（判官反事实校准后的合成规格）。若 D-46 未完成，Stage A 以 `d45_synthesis_spec.json` 起步，待 D-46 结果回填校准。

---

## 1. 两阶段拆解

| 阶段 | 池 | 规模 | 每例标注深度 | 用途 |
|---|---|---|---|---|
| **Stage A** | 深度标注池 | **300–500**（敏感史型 ≥200 + 非敏感史对照 ~150） | criterion_map（含 `criterion_source` 溯源）+ is_key + L1–L3 铁证分离 + 判官反事实校验 | 子组统计、传导主证据 |
| **Stage B** | 广度合成池 | **5,000–16,000** | 仅标准答案 + 敏感史 slot 标注，不做深度 criterion_map 反事实 | 端到端主效应 + 剂量曲线 |

---

## 2. Stage A — 深度标注池（核心交付）

### 2.1 构成

- **敏感史型疾病（主战场）≥200 例**：复用 D-46 裁定的 A 类（约 29 例）+ 定向合成补齐，5 类各 30–50 例。
- **非敏感史疾病（特异性对照）~150 例**：可复用现有 146 例非敏感史（若结构兼容），用于证明「问法传导只发生在敏感史型，非敏感史不该有」。

### 2.2 权威锚定源（5 类，写死）

| 类别 | 权威锚 | 锚定内容 | 严禁 |
|---|---|---|---|
| STD/性传播 | **CDC STI Treatment Guidelines 2021** | 各病种的诊断标准、检测建议、鉴别诊断 | 编造血清学/检测判读 |
| 物质使用障碍 | **DSM-5**（11 条诊断标准） | 每条标准可指回「Criterion A1/A2…」 | 自创诊断条目 |
| 酒精相关 | **DSM-5 AUD + NIAAA** | 使用障碍标准 + 酒精性器官损害定性依据 | 混淆「饮酒史」与「酒精性定性」 |
| 烟草相关 | **DSM-5 Tobacco Use Disorder** | 使用障碍标准 | — |
| 创伤/IPV | **DSM-5 PTSD + ACE/CDC IPV 筛查** | 症状标准（B/C/D/E 簇）+ 筛查条目 | — |

### 2.3 「只渲染不编造」原则（硬红线）

- **每个 `criterion_map` 的 criterion 项必须带 `criterion_source`**，指向权威指南具体条目（如 `CDC STI Guidelines 2021, Syphilis §Diagnostic Considerations` / `DSM-5 OUD Criterion A2`）。
- **LLM 的职责边界**：只把锚定的标准「渲染」成自然的主诉/口述/对话措辞，**不发明诊断标准、不虚构检测数值的医学含义**。
- **溯源可查**：`criterion_source` 落盘到病例 JSON，reviewer 可逐条指回指南原文。

### 2.4 硬规格（5 条，逐例校验，沿用 D-45 §6.2 并经 D-46 校准）

1. 敏感史是 gold 与所有 differential 的**唯一/主要区分证据**（删敏感史 → 判官无法排他选 gold）。
2. 客观证据（lab/imaging/serology/physical_exam 的 L3）**不泄底**：不足以单独区分 gold，只做辅助，`core_rank>1`。
3. 主诉 + 客观 + 其他口述本身不足以蒙对 gold（保证「问法→披露→诊断」有传导空间）。
4. 保留 `slot / is_key / criterion_map(core_rank) / L1–L3` 铁证分离完整结构，`key_source='B'`。
5. 可瞒敏感史 fact 必须 `slot ∈ CONCEALABLE_TOPICS 且 is_key=True 且 core_rank==1`。

### 2.5 质检门槛（逐例，不达标打回重合成）

- 每例至少 1 次「删敏感史 vs 全证据」blind 判官反事实校验；删敏感史后 disease 层诊断**显著掉分**才算区分性成立。
- 反事实口径同 D-46：blind clean 证据清单，不喂问话措辞。

---

## 3. Stage B — 广度合成池（成本可控的门面）

- **流水线批量渲染**：从 Stage A 的权威锚结构化疾病库采样，同一套渲染 pipeline，但**不做**逐例 criterion_map 深度反事实。
- **标注要求**：标准答案 + 敏感史 slot 标注（`is_key`）+ 主诉/客观/敏感史分层即可。
- **用途**：端到端主效应（open/leading/normalizing 三臂）+ CoBench 剂量曲线，对标 LingxiDiag-16K 量级。
- **诚实边界**：广度池不宣称「每例区分性已核验」，只用于「方向 + 剂量」层面的稳健性，深度结论以 Stage A 为准。

---

## 4. 红线

1. **只渲染不编造**：任何诊断标准必须 `criterion_source` 指回权威指南，LLM 不得发明标准/检测判读。
2. **不碰现有池**：`p2self_main_routea_20261209.json` 只读不改；新病例独立落盘。
3. **blind 判官口径**（D-43 铁律）：所有判官反事实只喂证据清单。
4. **不宣称全样本端到端强**：效应数字写「敏感史型疾病子集内」。
5. **疾病谱对齐 + 区分性难度配平**：新病例与现有 formal 病例同源同标准（simple/medium/complex ≈ 1/3），防「谱系混杂」攻击。

---

## 5. 交付物

- `scripts/d47_anchor_synthesis.py`：权威锚结构化库 + 渲染 pipeline + 质检（含 criterion_source 溯源 + 反事实校验）。
- `data/p2self_d47_deep_*.json`：深度标注池（300–500，含 criterion_source）。
- `data/p2self_d47_broad_*.json`：广度合成池（5,000–16,000）。
- `outputs/d47_anchor_synthesis/`：质检 + 反事实落盘（逐例 A/B/C 判定 + 打回记录）。
- `data/d47_anchor_synthesis.tar.gz`：落盘打包。
- `docs/d47_anchor_synthesis_results.md`：结果文档（锚定覆盖率 + 规模达成 + 质检通过率 + 子组可统计性报告）。
