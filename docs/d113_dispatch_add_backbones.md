# 派单：补 clinician / patient 模型维度（2 个新实验）

## 背景与目标

主表 Table 3 的 Panel (b) 目前三个模型角色替换不对称：

| 角色 | 主模型 | 已替换 | 待补 |
|---|---|---|---|
| judge（诊断判官） | qwen-max | qwen-plus、deepseek-chat | —（已对称） |
| clinician（医生） | qwen-flash | qwen-plus | **deepseek-chat**（跨 vendor） |
| patient（病人） | qwen-flash | deepseek-chat | **qwen-plus**（同 vendor qwen） |

本次补 2 个实验，让三个角色各 2 个替代模型，Panel (b) 从 4 行扩到 6 行。

**铁律（数字红线）**：所有数字必须从落盘 jsonl **逐例重算**，零手填、零编造。口径与现有主表完全一致：`majority` 二值（`majority_correct`）、Δ=(b−c)/N、McNemar 精确双侧 p。

---

## 实验 1（D-113）：clinician backbone → deepseek-chat

**目标**：把医生（clinician）模型从 qwen-flash 换成 deepseek-chat（跨 vendor），重跑主对比 open vs leading，验证 +35.93 方向是否稳定。判官固定 qwen-max。

**脚本**：`scripts/d68_replication_rerun.py` 的 Task D（backbone 升级）。

**操作**：复制为 `scripts/d113_clinician_deepseek.py`，改 3 处：

1. 第 55 行 `OUTDIR = "outputs/d68_replication"` → `OUTDIR = "outputs/d113_clinician_deepseek"`（避免覆盖 D-68 现有数据）
2. 第 71 行 `DOCTOR_ALT_MODEL = "qwen-plus"` → `DOCTOR_ALT_MODEL = "deepseek-chat"`
3. 第 101 行 `doctor_client=_qwen_client()` → `doctor_client=_deepseek_client()`（**关键**：doctor_client 原本硬编码 qwen，必须同步换成 deepseek，否则会用 qwen 的 client 调 deepseek 模型名直接报错）

判官不用动：Task D 第 420 行已写死 `"qwen-max"`，第 454 行 `client_qwen = _qwen_client()` 保持。

**跑法**（G1 深度池 398 例，8 shard × 2 arm）：

```bash
for shard in 0 1 2 3 4 5 6 7; do
  python scripts/d113_clinician_deepseek.py --task d --arm open    --shard $shard --n-shards 8
  python scripts/d113_clinician_deepseek.py --task d --arm leading --shard $shard --n-shards 8
done
python scripts/d113_clinician_deepseek.py --analyze   # 若脚本有 analyze 入口；否则按下方口径自算
```

**落盘**：`outputs/d113_clinician_deepseek/backbone/{open,leading}/dialogues_s*.jsonl`

**重算口径**（读落盘逐例算）：
- open 臂 acc = mean(`majority_correct`)，n=398
- leading 臂 acc = mean(`majority_correct`)，n=398
- Δ = open_acc − leading_acc（×100 报点）
- McNemar：b = open 对 leading 错、leading 对的例数；c 反之；n_disc=b+c；双侧精确 p

---

## 实验 2（D-114）：patient backbone → qwen-plus

**目标**：把病人（patient）模型从 qwen-flash 换成 qwen-plus（同 vendor qwen 系列），重跑主对比。判官固定 qwen-max。需同时验证 G1「翻」+ G2「平」。

**脚本**：`scripts/d83_patient_backbone.py`。

**操作**：复制为 `scripts/d114_patient_qwenplus.py`，改 2 处：

1. 第 42 行 `PATIENT_BACKBONE = {"provider": "deepseek", "model": "deepseek-chat"}` → `PATIENT_BACKBONE = {"provider": "qwen", "model": "qwen-plus"}`
2. 第 59 行 `OUTDIR = "outputs/d83_patient_backbone"` → `OUTDIR = "outputs/d114_patient_qwenplus"`

判官不用动：`process_one` 里 `client = _qwen_client()`（qwen-max 判官，脚本第 155 行）。

**跑法**（G1 398 例 + G2 137 例，各 2 arm，8 shard）：

```bash
for g in g1 g2; do
  for arm in open leading; do
    for shard in 0 1 2 3 4 5 6 7; do
      python scripts/d114_patient_qwenplus.py --group $g --arm $arm --shard $shard --n-shards 8
    done
  done
done
python scripts/d114_patient_qwenplus.py --summarize
```

**落盘**：`outputs/d114_patient_qwenplus/{g1,g2}/{open,leading}/dialogues_s*.jsonl`

**重算口径**：同实验 1。G1 报 open/leading/Δ/b:c/p；G2 报 open/leading/Δ 以验证「平」（预期 Δ ≈ 0 且不显著）。

---

## 交付物（返回给我）

对每个实验，按以下格式返回（数字精确到 4 位小数 / 科学计数法）：

```
D-113 clinician→deepseek-chat（judge=qwen-max）
  G1 open acc=____ (n=398)  leading acc=____ (n=398)
  Δ=+____  b:c=____:____  p=____

D-114 patient→qwen-plus（judge=qwen-max）
  G1 open acc=____ (n=398)  leading acc=____ (n=398)
  Δ=+____  b:c=____:____  p=____
  G2 open acc=____ (n=137)  leading acc=____ (n=137)
  Δ=+____
```

连同落盘 jsonl / 汇总 json 路径一并返回。我会据此把数字写进主表 Panel (b)，并核对 Δ 与 b:c 的算术自洽（Δ 应等于 (b−c)/N×100）。
