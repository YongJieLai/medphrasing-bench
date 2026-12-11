# D-65 任务二 —— 论文 v15 数字残留修复 + headline 回填 changelog

> 类型：写作（论文侧）
> 依赖：D-65 任务一 leading 臂 force_wording=leading 重跑结果（已入库）
> 状态：已落地（latex + paper_en/zh v14 markdown 统一改）

---

## 0. 为什么改

D-64 改论文时**漏改 leading 披露率**，且 headline 仍基于污染口径（leading 臂 52%
敏感事实被 normalizing 行抬高披露）。D-65 任务一用 `force_wording={"shame":
"leading"}` 重跑后：

- **leading 累积披露率**：G1 0.7360 → **0.4426**（旧值 0.7929 是 normalizing 行
  抬高的污染值）
- **headline**：G1 +16.08 → **+35.93pp（144:1, p=6.5×10⁻⁴²）**；G3 +17.60 →
  **+39.00pp（398:8, p=2.1×10⁻¹⁰⁶）**
- **G2 器质**：+0.67 → **+1.33pp（3:1, p=0.625）**，TOST ±3pp 由通过变**边际不通过**
  （CI90 [−0.86, +3.53] 上界超 0.53pp）

---

## 1. 三处 leading 披露率残留（主控 §2 红线）

| 位置 | 旧（错） | 新（重跑） |
|---|---|---|
| §4.1 校准表 leading 行 | `0.3965 \| 0.7929 \| 22%` | `0.3965 \| 0.4426 \| 22%` |
| §4.2 披露率梯度 | `0.7770 (closed) > 0.7929 (leading)` | `0.7770 (closed) > 0.4426 (leading)`（自洽） |
| §5.3 gap | `0.26 (open 1.000 vs leading 0.736)` | `0.56 (open 1.000 vs leading 0.443)` |

梯度 `open 1.0000 ≈ normalizing 0.9962 > closed 0.7770 > leading 0.4426` **数学成立**。

> 注：§4.1 首列 0.3965 是理论单轮边际（DISCLOSE_TABLE 固定值），不随重跑变；只有
> 第二列（16 轮累积实测）0.7929→0.4426 变化。

---

## 2. headline 回填（+16.08 → +35.93）+ 直接级联

### 2.1 G1 主效应（三臂梯度）

| 项 | D-64 | D-65 |
|---|---|---|
| 三臂 acc | open 0.9950 > closed 0.9271 > leading 0.8342 | **open 0.9950 > closed 0.9271 > leading 0.6357** |
| headline Δ | +16.08 (64:0, p=1.08×10⁻¹⁹) | **+35.93 (144:1, p=6.5×10⁻⁴²)** |
| cluster bootstrap CI | [+11.7, +20.6] | **[+27.8, +44.0]** |
| 亚组 substance/eating/behavioral | +14.8/+24.2/+17.6 | **+31.0/+54.5/+48.5** |
| closed vs leading | 56:19, p=2.2×10⁻⁵ | **119:3, p=1.1×10⁻³¹** |
| open vs closed | +6.78 (28:1, p=1.1×10⁻⁷) | 不变（open/closed 未重跑） |

### 2.2 G3 广度池

+17.60（185:9, p=7.4×10⁻⁴⁴）→ **+39.00（398:8, p=2.1×10⁻¹⁰⁶）**

### 2.3 剂量分解（§4.5，随 leading 臂重算）

| k concealed | D-64 cases | D-65 cases | D-65 诊断 drop 率 |
|---|---|---|---|
| 0 | 242 | **59** | 0.000 |
| 1 | 24 | **62** | 0.065 |
| 2 | 43 | **88** | 0.239 |
| 3 | 66 | **142** | 0.507 |
| 4 | 23 | **47** | 1.000 |

剂量加权和 Σ(drop×cases)/398 = 143/398 = **+35.93pp**（恒等式复现）。drop 率单调
0.000→0.065→0.239→0.507→1.000，阈值断裂比污染口径下更干净。附录逐模板净掉分
总计 **143**（Loss 144 / Gain 1），`Polysubstance` 模板出现唯一 1 例反向（Gain=1）。

### 2.4 摘要/引言/结论/讨论中的 headline 引用

`+16.08` → `+35.93`、`64:0` → `144:1`、`p=1.08×10⁻¹⁹` → `p=6.5×10⁻⁴²`、
`0.26` → `0.56`、`16.08-point` → `35.93-point` 等，全部回填。

---

## 3. ⚠ G2 器质 TOST 边际变化（需主控裁定）

| 项 | D-64 | D-65 |
|---|---|---|
| G2 Δ | +0.67 (2:1, p=1.0) | **+1.33 (3:1, p=0.625)** |
| TOST 90% CI | [−1.24, +2.57] | **[−0.86, +3.53]** |
| ±3pp 判定 | 通过 | **边际不通过**（上界 3.53 > 3.0） |

论文 v15 已按**诚实软化**处理：将"true equivalence / TOST ±3pp 通过"改写为
"small and non-significant (+1.33pp, p=0.625)，CI90 [−0.86, +3.53] 上界边际超出
±3pp"。等价界是否放宽（如 ±4pp）交主控最终裁定（详见
`docs/d65_leading_rerun_results.md` §3）。

**明确标注 pending re-computation 的段落**（依赖 leading 臂、本次未重跑）：
- §4.3 非盲判官（+28.14 / open 0.9121 / leading 0.6307 / ≈1.75× 倍数 / −12.06）——
  已加 "pre-fix non-blind values *pending re-computation*" 标注。
- §4.7 多判官（qwen-plus/deepseek）与 backbone 复现——保留原 "pending
  re-computation" 占位（+10.05/+10.55/+13.07）。

---

## 4. 红线对照（D-65 派单 §2）

| 红线 | 落实 |
|---|---|
| 三处 leading 披露率统一到重跑新值 | §1：0.7929/0.736 → 0.4426 |
| 梯度 open>closed>leading 数学成立 | 1.0000>0.7770>0.4426 ✅ |
| headline 若变以新数字为准 | §2：+16.08→+35.93、+17.60→+39.00 全量回填 |
| 不漂白、不改写机制结论 | 剂量分解如实重算（drop 率更干净，方向不变） |

---

## 5. 落地清单

- [x] `latex/main.tex`（摘要 + 附录逐模板剂量表）
- [x] `latex/sections/01_introduction.tex`
- [x] `latex/sections/04_experiments.tex`
- [x] `latex/sections/05_discussion.tex`
- [x] `latex/sections/06_conclusion.tex`
- [x] `docs/paper/paper_en_v14_numerical_ledger.md`
- [x] `docs/paper/paper_zh_v14_numerical_ledger.md`

> 注：paper_en/zh v14 markdown 通过 `scripts/d65_paper_v15_apply.py` 统一替换，
> 与 latex 侧手工替换结果一致。
