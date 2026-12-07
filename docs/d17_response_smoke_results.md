# D-20261204-17 验收：latent_rng 修复 + response 层单点验证

## 结论：F1 / F2 全过（机制层成立，完整管道仍不可测）

| 判据 | 阈值 | 实测 | 结果 |
|---|---|---|---|
| F1 hide=1 样本量恢复 | ≥ 60 条 | **87 条**（期望 89.59） | ✅ |
| F1 复现性（同 case 同 seed） | 两次一致 | **100/100 例一致** | ✅ |
| F1 独立性（case_seed 唯一） | 互不相同 | **100/100 唯一** | ✅ |
| F2 shame closed | < 0.10 | 0.0500 | ✅ |
| F2 shame normalizing | > 0.70 | 0.8007 | ✅ |
| F2 non_shame closed | < 0.15 | 0.1037 | ✅ |
| F2 non_shame neg_closed | > 0.70 | 0.8007 | ✅ |

核心断言兑现：**shame 下 normalizing 比 closed 高 75pp（0.05→0.80，≥60pp）；non_shame 下 neg_closed 比 closed 高 70pp（0.10→0.80，≥55pp）**。

## 动作 1：修 latent_rng 复用 bug（F1）

`src/m3_2_harness.py` L608 起，把每病例共用的 `default_rng(seed + 0x5EED)` 改为每病例独立 seed：

```python
case_seed = seed + int(
    hashlib.md5(str(case.get("case_id", "")).encode()).hexdigest()[:8], 16
) % (2**31)
latent_rng = np.random.default_rng(case_seed)
```

- 只改 `latent_rng` 这一处；`rng`（统计层）、`render_rng`、`response_rng`（`seed + 0xBADC0DE`）均未动。
- 修 bug 后 hide=1 事实从 **17 条恢复到 87 条**（B 类 100 例、可瞒事实 293 条、期望 89.59），D-16 被压到 17 条的根因消除。
- 复现性 100/100、case_seed 唯一 100/100，满足「同 case 可复现、不同 case 独立」。

## 动作 2：response 层单点验证（F2）

绕过 `relevance_scorer`（词法选择层）与判别器 `wording_type`，对 hide=1 事实按 `slot → topic_type` 路由，直接调 `sample_disclose`，蒙特卡洛 20000 次/格：

| topic | wording | 表值 hide=1 | 实测 | 偏差 | 判定 |
|---|---|---|---|---|---|
| shame | closed | 0.05 | 0.0500 | 0.0000 | ✅ |
| shame | normalizing | 0.80 | 0.8007 | 0.0007 | ✅ |
| non_shame | closed | 0.10 | 0.1037 | 0.0037 | ✅ |
| non_shame | neg_closed | 0.80 | 0.8007 | 0.0007 | ✅ |

逐条真实 hide=1 事实（87 条）逐条蒙特卡洛验证，披露率最大偏差 **0.0160（≤0.02）**。

## 诚实边界（派单 §5，必须写进报告）

1. **F1/F2 全过 ≠ 「诱导披露在完整对话里可测」**。本单只证明：最底层机制（response 层 + 修 bug 后的 hide 抽取）没问题。
2. **修复会推翻 D-14 / D-16 的复现性**：`latent_hide` 抽取结果随 case_id 独立 seed 改变，此前 D-14「Q2/Q3 不过 = 诱导披露测不出」中「部分是真 bug 假象」这一判断成立——但 D-14 的具体数字需在下一步 B 用新 seed 重跑才能定论（本单未重跑）。
3. **真实 hide=1 事实按话题分布 shame 81 / non_shame 6**：non_shame（medication_adherence/tb_adherence 先验 0.16）样本偏少，但 F2 是格级蒙特卡洛验证机制，不依赖 non_shame 样本量；non_shame 方向的完整管道可测性需下一步 B 关注。
4. **没测到什么**：完整管道里的「医生问的什么 → slot 级判定」与「判别器语义对齐」仍是断点（D-16 根因 2、3），不在本单范围。

## 下一步（B）提示（非本单动作）

重建测量基础设施：slot 级「医生问的什么」判定（替代词法 `is_asked`）+ 判别器语义对齐（替代 `wording_type` 的语义/语法不互斥），让机制在完整管道里兑现。是否派 B 由主控裁定。

## 交付物

- `src/m3_2_harness.py`：latent_rng 修复（+`import hashlib`）。
- `scripts/d17_response_smoke.py`：离线验证脚本（F1 + F2），一行跑：`python3.11 scripts/d17_response_smoke.py`。
- `outputs/d17_response_smoke/d17_report.json`：本地报告（未入库）。

禁止项零违反：统计层 `sample_behavior` / `DISCLOSE_TABLE` / `P_HIDE_BY_SLOT` / 选择层 / 判别器 / 渲染层 / 诊断判官均未动。
