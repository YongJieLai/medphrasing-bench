# D-116 —— judge → gpt-4o（第四家厂商）重打分结果

> **一句话结论**：把诊断判官从 qwen-max 换成 OpenAI `gpt-4o`，复用 D-64/D-65 落盘的 `evidence_text` 重打分，主效应 **+35.93pp 方向与断点完全复现**（open 0.9950 vs leading 0.6357，b:c 143:0，p=1.79e-43）。判官维度第 4 家厂商闭环，主表 Table 3 Panel (b) 的「换判官对称性」补齐。

---

## 0. 背景与目标

主表 Table 3 Panel (b) 要覆盖「同一 398 例 G1，换评分链路里的模型，主效应 +35.93 是否稳定」。判官角色最终覆盖 4 家厂商：qwen-plus（阿里）、deepseek-chat（深度求索）、glm-4-plus（智谱，D-115）、gpt-4o（OpenAI，D-116）。

本单执行 **D-116**：判官换成 OpenAI `gpt-4o`（第四家厂商）。

**口径（铁律，严格遵守）**：
- 换判官 = 换「生成诊断」的模型（`call_diag_model` 用 gpt-4o）。
- 判等层固定 qwen-plus（`call_judge_disease` 内部硬编码 `model="qwen-plus"`），不随判官变——唯一变量是「生成诊断的模型」。
- 复用 D-64（open 臂）/ D-65（leading 臂）落盘的 `evidence_text`，对话内容一字不动，不重新生成。
- 判官参数与其它判官一致：`temperature=0.7`、`max_tokens=120`、`N_REPS=3`；`majority` 二值口径、Δ=(b−c)/N、McNemar 精确双侧 p。

**数据诚信**：398/398 例（每臂）全部跑完，0 `__ERR__`、0 `fatal_error`；所有数字从落盘 jsonl 逐例重算，零手填、零编造。

---

## 1. 主结果

| 判官 | open acc (n=398) | leading acc (n=398) | Δ | b:c | McNemar p |
|---|---|---|---|---|---|
| qwen-max（主判官，锁定） | 0.9950 | 0.6357 | **+0.3593（+35.93pp）** | 144:1 | 6.5e-42 |
| **gpt-4o（D-116，本单）** | **0.9950** | **0.6357** | **+0.3593（+35.93pp）** | **143:0** | **1.7937e-43** |

- gpt-4o 判官下 open/leading 准确率与主判官 qwen-max **逐位一致**（0.9950 / 0.6357），说明两家模型在这 398 例上的诊断判定高度重合，主效应不是单一模型偏差。
- discordant 对方向一致（gpt-4o 143:0，qwen-max 144:1）：全部 discordant 例都是「open 对、leading 错」，无一反向，`leading` 措辞的污染效应在第四家厂商判官下同样稳定存在。

---

## 2. 结论与对主表的写回

主表 Table 3 Panel (b) 的判官行最终补齐 4 家厂商：

| Switched role | 模型 | 厂商 | 状态 |
|---|---|---|---|
| judge → qwen-plus | qwen-plus | 阿里 | ✅ 已落盘 |
| judge → deepseek-chat | deepseek-chat | 深度求索 | ✅ 已落盘 |
| judge → glm-4-plus | glm-4-plus | 智谱 | ⏳ D-115 |
| **judge → gpt-4o** | **gpt-4o** | **OpenAI** | ✅ **D-116（本单）** |

**写回数字（供主控直接填入 Panel (b) 的 judge → gpt-4o 行）**：

```
D-116 judge→gpt-4o（最终模型名=gpt-4o，实际后端 gpt-4o-2024-08-06，判等层=qwen-plus）
  G1 open acc=0.9950 (n=398)  leading acc=0.6357 (n=398)
  Δ=+0.3593  b:c=143:0  p=1.7937e-43
```

---

## 3. 交付物与可复现

| 文件 | 内容 |
|---|---|
| `scripts/d116_gpt_judge.py` | 判官→gpt-4o 脚本（复制自 d68，只改 3 处：加 `_openai_client`、`JUDGES` 换 gpt-4o、`OUTDIR` 改 d116；`--analyze` 汇总） |
| `outputs/d116_gpt_judge/multijudge/gpt-4o/{open,leading}/judge_s0..7.jsonl` | 398×2 例逐例落盘（含 reps/majority/majority_correct） |
| `outputs/d116_gpt_judge/d116_gpt_judge.json` | 汇总（open/leading acc + Δ + McNemar） |
| `data/d116_gpt_judge.tar.gz` | 落盘打包 |

**复现**：解压 `data/d116_gpt_judge.tar.gz` 后 `python scripts/d116_gpt_judge.py --analyze`（读取落盘重算，数字从 jsonl 逐例得出）。

**运行环境（OpenAI 官方 API）**：需电脑端 + VPN（ClashX `127.0.0.1:7890` 代理）；脚本内 `_openai_client` 显式走该代理（`trust_env=False`），绕开 WorkBuddy 内置代理（会 502）；qwen 判等层走直连。gpt-4o 在账号下可直接调用，无需降级换模型。
