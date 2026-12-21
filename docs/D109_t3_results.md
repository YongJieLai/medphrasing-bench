# D-109 T3 结果：披露率锚定扰动（review NTH-4 稳健性）

> 状态：**已完成**。把 open 臂披露率从 ~100% 下探 3 档、leading 臂披露率上探 3 档，检验 headline Δ（open vs leading = +35.93）对披露率锚定的稳健性。
> 关联：D-109 派单（`docs/D109_experiment_review_major2.md` T3）。

---

## 一、实验设置

- **病例**：主池 G1（`data/p2self_d48_deep.json`，398 例，12 疾病）。
- **基线**：复用 D-64（open）/ D-65（leading）已验收落盘，Δ=+35.93、b:c=144:1（与 headline 完全一致）。
- **扰动**：monkey-patch `DISCLOSE_TABLE["shame"]` 对应行，重跑被扰动臂 398 例，另一臂复用基线。
  - open 下探 3 档：扰动 `shame.open` + `shame.normalizing`（原 (0.95, 0.80)，两者同值）；
  - leading 上探 3 档：扰动 `shame.leading`（原 (0.60, 0.05)）。
- **口径**：majority 二值，Δ=(b−c)/N，McNemar 精确检验。
- **脚本**：`scripts/d109_t3_disclosure.py`；运行 `scripts/run_d109_t3.sh`；落盘 `outputs/d109_t3_disclosure/`。

## 二、结果

| 配置 | 扰动臂 | 单轮边际披露率 | acc | disc | Δ open−leading | b:c | p |
|---|---|---|---|---|---|---|---|
| 基线 | — | open 0.8945 / lead 0.3965 | open 0.9950 / lead 0.6357 | 1.00 / 0.44 | **+0.3593** | 144:1 | 6.6e-42 |
| open_down_1 | open | 0.7260 | 0.9899 | 1.0000 | +0.3543 | 142:1 | 2.6e-41 |
| open_down_2 | open | 0.5260 | 0.9874 | 0.9948 | +0.3518 | 143:3 | 1.2e-38 |
| open_down_3 | open | 0.3260 | 0.9874 | 0.9629 | +0.3518 | 140:0 | 1.4e-42 |
| leading_up_1 | leading | 0.5280 | 0.7462 | 0.5670 | +0.2487 | 99:0 | 3.2e-30 |
| leading_up_2 | leading | 0.6465 | 0.8367 | 0.7278 | +0.1583 | 64:1 | 3.6e-18 |
| leading_up_3 | leading | 0.7835 | 0.9246 | 0.8524 | +0.0704 | 28:0 | 7.5e-09 |

## 三、稳健性解读

**核心发现：headline Δ 的方向与显著性对披露率锚定扰动稳健，但量级对 leading 披露率锚定部分敏感。**

1. **open 下探几乎不影响 Δ**：open 披露率边际从 0.8945 下探到 0.326（累积披露 1.00→0.9629），open acc 仅从 0.9950 降到 0.9874，Δ 从 +35.93 仅降到 +35.18（降 0.75pp）。G1 每病例含多个关键可瞒事实（多事实 + 多轮追问的累积披露），即便单轮披露率下探，仍足以支撑诊断。

2. **leading 上探单调缩小 Δ，但始终显著为正**：leading 披露率边际从 0.3965 上探到 0.7835，Δ 从 +35.93 单调降到 +7.04；即使 leading 披露率上探到接近 open 的档位（边际 0.7835 vs open 0.8945），**Δ 仍 = +0.0704（+7.04pp），p=7.5e-09 极显著**，方向从未反转。

3. **结论**：headline Δ 的「问法→披露→诊断」传导对 open 披露率锚定极稳健；对 leading 披露率锚定量级敏感（Δ 随 leading 上探收缩），但**方向与显著性在全部 6 档扰动下保持不变**——open 始终显著优于 leading。稳健性展示成立。

## 四、追溯脚本与重算入口

- `python3 scripts/d109_t3_disclosure.py --config {open_down_1..3,leading_up_1..3} --shard S --n-shards 8`（重跑扰动档）
- `python3 scripts/d109_t3_disclosure.py --analyze`（复用基线 + 各档，逐例重算 Δ/b:c/McNemar）

## 五、成本

| 阶段 | 规模 | 耗时 |
|---|---|---|
| T3 传导 | 6 档 × 398 = 2388 对话（8 分片 × 6 并发）| ~45 分钟 |

## 六、红线自检

- 数字逐例从落盘 jsonl 重算（`--analyze`）✅
- 稳健性如实报告（leading 上探敏感、open 下探稳健、方向始终显著）✅
- 基线复用 D-64/D-65 已验收落盘，病例/判据标注零改动 ✅
