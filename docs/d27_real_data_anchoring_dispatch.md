# D-20261204-27 派单：论文收口 — 真实数据锚定论证写进正文 + 清理 rebuttal

> 主控 · 2026-12-08 · 给论文写作侧。**不写 rebuttal**（把关审稿是内部自检，非正式投稿），把"真实数据锚定"论证直接落进论文正文，并清理掉 rebuttal 文档外壳。

## 0. 背景与定位

内部审稿把关（v3）点出的最深缺点：**校准语料是合成对话（MTS-Dialog，专家撰写），非逐字真实对话**。应对方式不是写 rebuttal 回信，而是把"合成对话其实是被真实数据统计量校准过的"这一论证**正面写进论文正文**——这既诚实承认了局限，又把"合成"从裸奔短板升级为"统计量校准的保守估计"。

上一轮 rebuttal_v3.md 里的实质内容（M4 效度 → §4.3.4、M5 盲标 κ=0.869 → §4.5、保真度 0.46 → §5.6、两处纠正 → §4.4/§4.3.4）**在 D-26 已全部落进论文**，无需重复；rebuttal_v3.md 这个"回信外壳"由主控删除。

## 1. 动作清单（写死，禁止自由发挥）

### 动作 1：§3.1（Calibration corpus 段之后）补"真实数据锚定"段落

在 `### 3.1` 的 **Calibration corpus** 段之后、`The simulator is organized in three layers` 段之前，插入一段，核心句子如下（可润色句式，**数字与来源不许改**）：

> **Real-data anchoring.** The concealment layer is not invented: it is anchored to real-world statistics. The prior concealment rates are taken from population surveys — **Software Advice (n = 3,075)** for substance use (**0.37**) and medication non-adherence (**0.16**), and **SMILE (Abidi 2018, n = 2,349)** for sexual history (**0.24**). The *direction* of the phrasing effect — normalizing questions elicit disclosure, leading questions suppress it, with a topic-dependent reversal for non-shame topics — is anchored to **Callon et al. (2016)**, an audio-recorded study of 56 providers and 162 patients in HIV care, where open-ended/normalizing questions obtained 100% accurate disclosure versus 58% for closed-ended and 22% for leading questions. Six of the eleven concealable topic slots lack a direct literature anchor and use **0.37 as a conservative upper bound**, stated explicitly.

### 动作 2：§5.4 Limitations 补"合成校准语料"正面承认

在 `### 5.4 Limitations` 的列表里新增一条（置于现有第 3 条 sample size 之后、第 4 条 self-constructed pool 之前，或直接插在末尾附近，编号顺延）：

> **Synthetic calibration corpus.** PhrSim's conditional distributions are estimated from MTS-Dialog, a corpus of *simulated* conversations co-authored by medical annotators and clinicians — not verbatim transcripts of real encounters. Verbatim transcripts of sensitive clinician–patient dialogue are rarely public, owing to patient privacy (a constraint shared by PWP and MedConceal). We mitigate this in two ways: the prior concealment rates and the phrasing-direction effect are anchored to real-world statistics (Software Advice, SMILE, Callon 2016, §3.1), so the synthetic corpus supplies the *joint phrasing–disclosure structure* while the *marginal* rates are pinned to real data; and the fidelity discount (§5.6) shows any residual gap makes our effects conservative, not optimistic.

### 动作 3：参考文献补 3 条

在 `## References` 末尾追加：

> 15. Callon, W., Beach, M. C., Saha, S., Chander, G., Wilson, I. B., Laws, M. B., Sharp, V., Cohn, J., Moore, R., & Korthuis, P. T. (2016). Assessing problematic substance use in HIV care: which questions elicit accurate patient disclosures? *Journal of General Internal Medicine*, 31(10), 1141–1147.
> 16. Abidi, L., et al. (2018). *SMILE* (self-reported sexual behavior survey, n = 2,349). [论文侧按项目锚定记录补全确切出处]
> 17. Software Advice. *Patient honesty survey* (n = 3,075). [论文侧按项目锚定记录补全确切出处]

> 注：第 16、17 条的确切出处请按 `src/latent_hide.py` §2.2 注释与 `docs/concealment_topic_mapping_results.md` 的锚定来源补全（主控已给出可定位的关键信息：SMILE = Abidi 2018 荷兰性行为调查 n=2349；Software Advice 患者隐瞒调查 n=3075）。若无法补全精确出版信息，保留灰色文献条目并注明"survey report"，**不得杜撰卷期页码**。

### 动作 4（主控已执行）：删除 rebuttal_v3.md

`docs/rebuttal_v3.md` 已由主控删除——其内容已全部落进论文正文（D-26），决策轨迹已记于 charter v79–v82，无需保留"给审稿人回信"的外壳。

## 2. 措辞红线（违反即退回）

1. **禁止**把 MTS-Dialog 写回"真实对话 / genuine / real"——必须保持"simulated / co-authored"。
2. **禁止**把 0.37 冒充实锤——smoking 及 5 个占位话题的 0.37 必须诚实标注"conservative upper bound / 待补文献"。
3. **禁止**写"Callon 2016 给出隐瞒率数字"——Callon 2016 锚的是**问法方向**，隐瞒率数字锚的是 Software Advice / SMILE，两者不许混写。
4. **禁止**改任何已落盘数字（0.989/0.950、OR 11.5–17、1.000/0.028、−17.33pp、+7.33pp p=0.0347、κ=0.869、0.46、0.37/0.24/0.16）。

## 3. 验收判据

| # | 判据 | 通过标准 |
|---|---|---|
| A | 真实数据锚定段落 | §3.1 出现含 Software Advice/SMILE/Callon 2016 三来源 + 准确数字的段落 |
| B | 合成语料局限 | §5.4 出现正面承认"合成校准语料 + 隐私约束 + 两层缓解"的条目 |
| C | 参考文献 | References 含 Callon 2016 完整引用（卷期页 31(10):1141–1147 正确） |
| D | 措辞红线 | 四禁全守；`git diff` 仅动 `docs/paper/paper_en.md` |
| E | 无 rebuttal | 仓库中不再存在 `docs/rebuttal_v3.md` |

## 4. 交付物

- 更新后的 `docs/paper/paper_en.md`
- 简短回报：动作 1/2/3 的落点（段落位置）+ 第 16/17 条引用的补全结果（补全成功给确切出处，失败注明"survey report"）
