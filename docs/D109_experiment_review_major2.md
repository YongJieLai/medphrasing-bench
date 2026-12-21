# D-109 派单：补实验（闭环 review Major 2）

## 一句话目标
用实验证据支撑或修正「M1 的 leading 抑制是**结构性**（非动机性）抑制」这一主张，把 review Major 2 的内部矛盾从"文字对账"升级为"实验闭环"。

## 症结（review Major 2 的精确病灶）
论文 §4.4 现在写：M1 四类疾病（atypical ACS / thyrotoxicosis / SLE / MS）"不是羞耻主题，所以 leading 抑制是封闭式诱导对 open recall 的**结构性效应**，不是动机性隐瞒"。

但代码 `scripts/d73_m1_rerun.py` 的 `patch_topics()` 实际做了：

```python
M1_P_HIDE = 0.37   # 直接沿用「物质使用」的羞耻率
for slot in M1_SLOTS.values():
    lh.SHAME_TOPICS.add(slot)
    lh.P_HIDE_BY_SLOT[slot] = M1_P_HIDE   # 37% 病例被判「本想隐瞒」
```

即：M1 把胸痛/心悸/皮疹/神经时间线这类**中性病史**塞进了 `SHAME_TOPICS`，用羞耻话题的隐瞒率 0.37 引入 **37% 的动机性隐瞒成分**（`DISCLOSE_TABLE["shame"]["leading"] = (0.60, 0.05)` 里 hide1 那 5% 披露率就是"想瞒的也瞒"）。

**文字说"纯结构性"，代码却有 37% 是动机性。** 这是 review 唯一一条实质性的真硬伤。

## 主控已拍板：三任务全做（执行顺序如下）

> 更新日期：2026-12-22。主控决定三个方案全做，按依赖顺序执行：先 T1（P_HIDE 分离，最直接闭环 Major 2），再 T2（负框架对照，回 §5(iii)），最后 T3（M4 扩展，NTH-4 稳健性）。每步跑完先验收再进下一步。

### T1｜P_HIDE 分离实验（最直接闭环 Major 2）

把动机性成分剥离，只留结构性成分，重跑 M1：

1. `M1_P_HIDE = 0.37 → 0`（四类症状不再有任何隐瞒动机）
2. 重跑 `open` 与 `leading` 两臂（复用 `data/p2self_d63_m1.json`，160 例）
3. 对比纯结构性抑制下，`open vs leading` 的诊断差距还剩多少

预期与解读：
- **若 leading 仍显著下跌**（`hide0` 的 `leading` 披露率 0.60 vs `open` 的 0.95 仍造成差距）→ 结构性抑制成立，M1 主张拿到实验支撑，可诚实写"纯结构性、无动机成分"。
- **若差距归零** → 原 +28.75 全靠动机性隐瞒，M1 结论需修正（这是必须如实写回的结果，禁止只报利好）。

写回方式（二选一，跑完由主控定）：
- (a) §4.4 把 +28.75 拆成「动机性（37%）+ 结构性（63%）」两部分；
- (b) 直接用 P_HIDE=0 的纯结构性 Δ 替换，并在 Appendix K 说明 M1 现在无动机成分。

### T2｜M1 负框架对照（回 §5(iii) 的"非羞耻方向反转"）

把 M1 症状从 `SHAME_TOPICS` 改 patch 到 `NON_SHAME_TOPICS`，新增两个臂：
- `neg_framed`：doctor prompt 注入负框架问法，`force_wording={"non_shame": "neg_closed"}`（诱导披露）
- `pos_framed`：doctor prompt 注入正框架问法，`force_wording={"non_shame": "positive"}`（诱导隐瞒）

对比披露率与诊断准确率，验证非羞耻话题方向反转。注意：负框架语义（"问漏服"）对胸痛/心悸需在 doctor prompt 层适配为"负向/问题行为式提问"，有设计成本。写回 §5(iii)，把"left to future work"改为"verified in M1 negative-framing control"。

### T3｜M4 扰动扩展到 open/leading 臂（review NTH-4 稳健性）

把 open 臂披露率从 100% 下探、leading 臂上探，各设 3 档，看 headline Δ（+35.93）对披露率锚定的稳健性。需重跑 398 例主池对话。仅作稳健性展示，不直接回 Major。

## 成本与可行性（估算，以实际 API 账单为准）
| 任务 | 代码改动 | LLM 调用 | 费用 | 时间 |
|---|---|---|---|---|
| T1 P_HIDE 分离 | ~20 行（改一个参数） | 2 臂 × 160 例 × 6 判官 ≈ 1920 次 | 约 30–50 元 | 约 10–20 分钟 |
| T2 负框架对照 | ~150 行（新脚本 + prompt 适配） | 2 臂 × 160 例 ≈ 1920 次 | 约 30–50 元 | 约 10–20 分钟 |
| T3 M4 扩展 | 中（改 DISCLOSE_TABLE + 重跑） | 多档 × 398 例 × 2 臂 | 约 200–400 元 | 约 1–2 小时 |
| **合计** | — | ≈ 6000+ 次判官调用 | **约 300–500 元** | **约 2–3 小时** |

数据复用：M1 病例 `data/p2self_d63_m1.json` 已在磁盘；旧 M1 落盘在 `data/d73_decisive_rerun.tar.gz`；主池 open/leading 修复口径在 `/tmp/d64`（open）与 `/tmp/d65_verify`（leading）。

## 验收标准（每个任务各自满足）
1. 输出 Δ、b:c、McNemar p、TOST ±3pp，逐例从落盘 jsonl 重算（铁律：不得编数字）。
2. 结果与解读如实写回对应章节（T1→§4.4/Appendix K；T2→§5(iii)；T3→Appendix E 或正文 §4.4 稳健性句），诚实报告，禁止只报利好。
3. 编译 0 undefined / 0 overfull，正文仍 8 页。
