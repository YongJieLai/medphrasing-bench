# D-109 T1 结果：P_HIDE 分离实验（闭环 review Major 2）

> 状态：**已完成**。把 M1 的动机性隐瞒成分（P_HIDE=0.37）剥离，只留结构性抑制（P_HIDE=0），重跑 open/leading 两臂，检验「M1 leading 抑制是纯结构性」这一主张。
> 关联：D-109 派单（`docs/D109_experiment_review_major2.md` T1）。

---

## 一、实验设置

- **病例**：复用 `data/p2self_d63_m1.json`（4 类 × 40 = 160 例，与 M1 主实验完全同源）。
- **改动**：`M1_P_HIDE` 从 0.37 → **0**（四类症状不再有任何「本想隐瞒」的动机成分），其余机制（DISCLOSE_TABLE、leading force_wording、response 隐瞒层）完全不变。
- **两臂**：open（无 force_wording）/ leading（`force_wording={"shame":"leading"}`），与主实验口径一致。
- **口径**：majority 二值（majority_correct），Δ=(b−c)/N，McNemar 精确检验，TOST ±3pp。
- **脚本**：`scripts/d73_m1_rerun.py`（新增 `--p-hide`/`--outdir` 参数，向后兼容）；运行 `scripts/run_d109_t1.sh`；落盘 `outputs/d109_t1_phide0/m1/`。

## 二、结果（P_HIDE=0 纯结构性 vs P_HIDE=0.37 主实验）

| 指标 | P_HIDE=0.37（主实验） | P_HIDE=0（本实验） |
|---|---|---|
| open acc / disc | 1.0000 / 1.00 | 1.0000 / 1.00 |
| leading acc / disc | 0.7125 / 0.60 | 0.9625 / 0.95 |
| **Δ open−leading** | **+0.2875（+28.75pp）** | **+0.0375（+3.75pp）** |
| McNemar b:c | 46:0 | 6:0 |
| McNemar p | 2.84e-14 | 3.12e-02 |
| TOST ±3pp CI90 | [+0.2285, +0.3465] 不等价 | [+0.0127, +0.0623] **不等价** |

**按类别 Δ（P_HIDE=0）**：

| 类别 | n | open | leading | Δ |
|---|---|---|---|---|
| atypical_acs | 40 | 1.0000 | 1.0000 | 0.0000 |
| thyrotoxicosis | 40 | 1.0000 | 1.0000 | 0.0000 |
| sle | 40 | 1.0000 | 0.8500 | **+0.1500** |
| ms | 40 | 1.0000 | 1.0000 | 0.0000 |

硬判据：leading 臂敏感事实 sens_wording 100% leading（473 条），normalizing 残留 0。✅

## 三、诚实解读（禁止只报利好）

**核心发现：M1 的 +28.75 主要是动机性成分（约 87%），结构性成分只有约 +3.75（约 13%）。**

- 剥离 37% 动机成分后，Δ 从 +28.75 跌到 +3.75（缩小 87%），且 b 格从 46 例降到 6 例。
- 纯结构性 Δ=+3.75 处于「边缘显著」（McNemar p=0.031），且 **TOST ±3pp 未通过等价**（CI90 上界 +0.0623 越出 ±3pp 边界）。
- 结构性抑制**集中在一个类别（sle，Δ=+0.15）**，其余三类（atypical_acs / thyrotoxicosis / ms）Δ=0。

**机制解释**（与披露率自洽）：response 层里 hide0 事实在 leading 问法下单轮披露率 0.60，但多轮重复追问会累积披露，实测 leading 披露率 0.95（≈1−0.40³），结构性抑制被「重复追问」部分磨穿；而 hide1（动机性）在 leading 下披露率 0.05、几乎磨不穿，故主实验 +28.75 主要由动机性成分驱动。

**结论**：论文 §4.4 现写的「M1 不是羞耻主题，所以 leading 抑制是纯结构性」**需要修正**——实测纯结构性仅 +3.75（边缘显著、未过 TOST 等价、集中在 sle 一类），+28.75 的绝大多数来自 P_HIDE=0.37 把中性病史塞进羞耻话题引入的动机性隐瞒。

**写回方式（派单二选一，由主控定）**：
- (a) §4.4 把 +28.75 拆成「动机性（≈87%）+ 结构性（≈13%，+3.75）」两部分；
- (b) 直接用 P_HIDE=0 的纯结构性 Δ（+3.75）替换，并在 Appendix K 说明 M1 现在无动机成分。

## 四、追溯脚本与重算入口

- `python3 scripts/d73_m1_rerun.py --arm {open,leading} --shard S --n-shards 4 --p-hide 0 --outdir outputs/d109_t1_phide0/m1`（重跑）
- `python3 scripts/d73_m1_rerun.py --analyze --outdir outputs/d109_t1_phide0/m1`（逐例重算 Δ/b:c/McNemar/TOST）
- 主实验基线（P_HIDE=0.37）：`outputs/d73_decisive_rerun/m1/d73_m1_rerun.json`

## 五、成本

| 阶段 | 规模 | 耗时 |
|---|---|---|
| T1 传导 | 320 对话（160 × open/leading，4 分片 × 12 并发） | ~7 分钟 |

## 六、红线自检

- 数字逐例从落盘 jsonl 重算（`--analyze`）✅
- 结论如实报告（结构性仅 +3.75，动机性为主）✅，未只报利好 ✅
- 病例、DISCLOSE_TABLE、判据标注零改动（仅 `M1_P_HIDE=0.37→0`）✅
