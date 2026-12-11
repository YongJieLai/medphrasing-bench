# D-62 数字底账清账 + 零成本写作返修（v13 两份审稿意见交叉验证后的必修项）

> 一句话结论：第四轮两份意见（A=Weak Reject 3/10 严厉版 M1–M8，B=Weak Accept 6/10 数字审计版 W1–W7）交叉验证后，主控裁定本轮只做**零/低实验成本**的必修项——数字底账统一口径（headline 会微调）+ 术语改名 + 伦理声明 + 补引三篇文献 + 弱化贡献声明 + 若干写作收尾。**不碰新实验**（新实验归 D-63，等主控拍板）。本单的核心价值：v13 上一版就是 fact-fix 版，审稿人 B 已明确「同类错误复发会加权扣分」，数字底账不清，headline 公信力归零。

## 一、最重要的：数字底账清账（headline 会变，方向不变）

### 根因

论文全文存在**两个口径系统性混用**：Δ（准确率差）用「3-reps p_correct 连续均值」，McNemar 的 b:c（不一致对计数）用「majority 二值标签」。审稿人 B 用恒等式 Δ=(b−c)/N 抓到四处不闭合，但根因不是「笔误」而是**口径混用**。主控逐例重算（D-49 / D-58 落盘 jsonl）后确认：

- 主结果 +12.56 是 **p_correct 均值口径**，而 McNemar 52:3 是 **majority 二值口径**，两者本不该并排。
- **统一方案：全文统一到 majority 二值口径**。理由：McNemar、cluster bootstrap、G3 广度池、负对照本来就都是二值口径，只有 Δ 一处用了 p_correct 均值——把 Δ 改到 majority 即可让全文自洽，且 McNemar 的 p 值、CI、TOST 全部在同一标签体系下。

### 重算后的锚点数字（主控已逐例重算，执行侧以此对齐验收）

| 对比 | 旧（论文 v13） | 新（majority 口径，主控重算） | 变化 |
|---|---|---|---|
| G1 主效应（n=398） | +12.56，52:3 | **+12.31**，open 0.9874 / leading 0.8643，52:3，p=1.54e-12 | Δ −0.25pp，方向/显著性不变 |
| G2 器质对照（n=149） | −0.62，2:1 | **+0.67**，open 0.9463 / leading 0.9396，2:1，p=1.0 | **方向翻转**（−→+），等价结论不变 |
| G3 广度池（n=1000） | +13.50，144:9 | +13.50，144:9，p=1.86e-32 | 不变（本来自洽） |
| qwen-plus 复现 | +10.55，43:3 | **+10.05**，43:3，p=4.62e-10 | Δ −0.50pp |
| deepseek-chat 复现 | +10.64，47:5 | **+10.55**，47:5，p=1.28e-09 | Δ −0.09pp |
| 换医生 backbone | +14.07，55:3 | **+13.07**，55:3，p=2.26e-13 | Δ −1.00pp |

> 审稿人 B 抓到「qwen-plus 行的 +10.55 恰是 deepseek 47:5 的重算值」——**主控证实属实**：deepseek 的 majority 口径 Δ 就是 +10.55，被错安到了 qwen-plus 头上（qwen-plus 真实是 +10.05）。这是「行间错位」的直接证据。

### 主控额外发现（两份审稿人都没抓到的第五处）

**G2 器质对照在 majority 口径下方向翻转**：p_correct 均值口径是 −0.62，majority 二值口径是 **+0.67**（2:1）。两份意见都只抓了 G1/qwen-plus/deepseek/backbone 四处，没人抓 G2。虽然 p=1.0、TOST 等价结论不变（−0.62 和 +0.67 都在 ±2pp 等价界内），但「−0.62」这个具体数字在统一口径后**站不住**，必须改成 +0.67 并**重算对应 TOST 的 CI**。

### 执行要求

1. 全文（markdown + latex）所有 Δ 与 b:c 统一到 majority 二值口径；headline 从 +12.56 改为 **+12.31**，器质侧从 −0.62 改为 **+0.67**。
2. §4.4 逐臂写明实际 N（G1=398、G2=149（若清洗 X-MCI-0052 后为 148，须写清清洗口径）、G3=1000），并解释 G2 的 N 与清洗关系。
3. G2 的 TOST 90% CI 用 majority 口径**重算**（不是沿用旧 CI [−0.0189, +0.0055]）。
4. §4.5 剂量加权和 0.125628 的明细表补全（每模板 drop×cases 的计数），使「Σ(drop×cases)/N」可逐项复核——审稿人 B 明确要求 camera-ready 前给可复核计数。
5. 所有 McNemar p 值、cluster bootstrap CI、permutation p 同步用 majority 口径重算一遍并替换。

## 二、术语改名（零成本）

| # | 问题 | 改动 |
|---|---|---|
| T1 | §5.2/§5.4「class-A rate 98.8%」与 §3.3 自身定义冲突（class-A=客观检查可完全恢复的负对照类；此处实为「反事实筛选通过率」） | 改名为「counterfactual-filter pass rate」或「class-B 负对照筛选中保留准确率的比例」，并加注与 §3.3 class-A 的区分 |

## 三、伦理声明（零成本，投稿硬要求）

| # | 问题 | 改动 |
|---|---|---|
| E1 | 模拟污名化措辞（leading/shaming）+ 自动产出 DSM-5 诊断标签，全文无伦理/安全声明 | 补 Ethics Statement：① 全部为合成病例、无真实患者数据，无 PII/PHI；② 污名化措辞的模拟目的仅限「量化其诊断信息学后果」、作为临床警示，不作为任何临床决策依据；③ 明确「引导式提问套取敏感史」不被本文支持，负向提问 3.8× 锚点须在「警示医生问法规范」框架下解读（呼应 D-61 次要4）；④ 数据治理：合成病例生成与诊断标签的存储/发布边界 |

## 四、补引三篇文献 + 弱化贡献声明（零成本，M8 硬伤）

| # | 问题 | 改动 |
|---|---|---|
| R1 | DIPSY / ClinVerse / US Triage Bench 三篇 2026 下半年最接近工作未引用 | 补引：DIPSY arXiv:2611.38986、ClinVerse arXiv:2610.34878、US Triage Bench arXiv:2612.04587（主控已核实三篇真实存在）；在 Related Work 定位表补三行，说明本文真实 delta |
| R2 | 「first to make phrasing a continuous calibrated variable」与「continuous, calibrated」与实际不符（只有 4–6 个离散模板 arm、8 维中 3 维纯观察） | 「continuous, calibrated」→「multi-dimensional, discretely manipulated」；novelty 精确锚定为「盲判协议 + 判据结构的调节作用」+「措辞作为可操纵维度」，删去对 first/continuous 的强声明 |
| R3 | 「literature-anchored parametric model」有过度包装之嫌（锚点含商业调查、HIV 小样本音频、6/11 槽无锚统一 0.37） | 可保留但补一句「literature-pinned hand-parameterized model」式的诚实定位，与 §4.1 已有的诚实定位（Literature-Anchored, Not Learned）一致，避免「连续校准变量」的暗示 |

## 五、写作收尾（零成本）

| # | 问题 | 出处 | 改动 |
|---|---|---|---|
| W1 | §4.6 breadth 池是否过筛未说明，筛选偏置（W3）本可一句话拆掉 | 审稿 B Q2 | 若 5,049 例 breadth 池**未经过**与 398 池相同的反事实筛选且 +13.50 仍成立，在 §4.6 明示「breadth pool was not subject to the counterfactual filter」——直接化解「池 A 是被裁判挑选出 headline 所需属性的池」的攻击 |
| W2 | 「closing the number exactly」恒等式修辞过载 | 审稿 A M5 | 删除/降级为描述性：「the dose-weighted sum reproduces the observed Δ as an arithmetic identity」；「near-linear dilution」同样降级（50% 点 +6.17 vs 加权 +5.97 是混合池构造的算术近线性，非独立发现） |
| W3 | 多重比较未处理 | 审稿 A M5 | 预注册 1–2 个主对比（G1 open-vs-leading 主效应 + G2 器质等价），其余全部标注为探索性；completeness 的 0.9002 vs 0.9214（p<10⁻²⁰ 的 2.1pp）降级为「statistically significant but negligible effect size」 |
| W4 | CoBench −17.33 与主线 +12.56 口径并置易误读 | 审稿 A M6 | §3.3/§4.2 明确「−17.33 是移除全部 oral keys 的全体口径，+12.31 是 arm 间差异口径，两者不可直接比较」，并指明 CoBench 的 AOE/FOE 框架是未来「病史依赖但非行为定义」对照的现成工具（指向 D-63） |
| W5 | §3.1 的 3.8×（non-shame 负向框架封闭问题优势）出处待核 | 审稿 B Q5 | 核实 Callon AIDS & Behavior [16] 的具体表号/页码，确认其覆盖 medication adherence 主题；若不能确认覆盖，改引或删该锚点（SMILE 性史 0.24 悬案一并跟进） |
| W6 | 披露函数「查表」机制未写清，导致「评分器与 judge 同源」误解合理 | 审稿 A M2 | 正文写清：披露函数**只以 arm（模板）为键**、8 维评分仅用于**事后归因**而非采样输入；「查表」是受控实验的优势（保证 open-vs-leading 披露差完全由文献锚定参数决定、不被 LLM 患者随机语义漂移污染），不是缺陷 |

## 六、明确不做（进 D-63，等主控拍板；本单禁止去碰）

以下均为**新实验**，不在 D-62 范围，执行侧**禁止**在 D-62 里擅自补做：

1. M1「病史依赖但非行为定义」疾病对照（不典型冠脉/甲状腺毒症/狼疮/MS）——决定性检验，但属新实验。
2. M2「对话层增量」实验（相同披露数量下自然问诊 vs 模板问诊）——新实验。
3. M3「规则化 DSM 计数器复现 headline」——新实验（低成本但需新写判定器）。
4. M4「披露率参数敏感性（closed 拉到 0.58）」——新实验。
5. M7/W2「医生重判子样本 n≥50」——需真实医生，future work。
6. W4「非 qwen 生成端单臂」——新实验。

## 判据

1. 全文 grep 旧 headline 数字「12.56」= 0（除必要的「旧口径说明」外）；headline 统一为 **+12.31**、器质侧统一为 **+0.67**。
2. 四处不闭合（G1/qwen-plus/deepseek/backbone）+ G2 方向翻转，共**五处**全部在 majority 口径下 Δ=(b−c)/N 精确闭合（主控已给锚点数字，执行侧重算须逐位对齐）。
3. §4.4 每臂实际 N 写清；G2 的 TOST CI 用 majority 口径重算。
4. §4.5 剂量加权和 0.125628 明细表可逐项复核。
5. "class-A rate 98.8%" = 0 命中，改为反事实筛选通过率。
6. Ethics Statement 存在且覆盖「无真实患者数据 + 污名化措辞仅作临床警示 + 不支持引导式套取 + 数据治理」四点。
7. DIPSY/ClinVerse/US Triage Bench 三篇进入参考文献与定位表；"continuous, calibrated" = 0 命中；"first to make phrasing" 弱化。
8. §4.6 breadth 池筛选状态一句话写清。
9. "closing the number exactly" = 0 命中；多重比较声明 + 预注册主对比就位。
10. 禁止项（第六节六项新实验）**不得**出现在 v14 论文里。

## 交付物

- `docs/paper/paper_en_v14_numerical_ledger.md` / `paper_zh_v14_numerical_ledger.md`（v13 基础上改，产出 v14）
- `latex/sections/04_experiments.tex`（数字底账、TOST 重算、剂量明细）
- `latex/sections/05_discussion.tex`（伦理、CoBench 口径、多重比较）
- `latex/sections/02_related.tex`（补引三篇 + 定位表）
- `latex/ethics.tex`（或主文件 Ethics Statement 段）
- `docs/d62_numerical_ledger_changelog.md`（五处数字清账明细 + 全部改动的 before/after）
- `latex/main.pdf`（编译通过）

## 一句话交付目标

把「数字底账」彻底清干净（headline +12.31、器质 +0.67、五处 Δ=(b−c)/N 全部闭合），并补齐术语/伦理/文献/贡献声明的写作硬伤——让第四轮那两份意见里所有「零成本可修」的项全部清零，为 D-63 的实验决策（做不做 M1 对照、M4 敏感性）扫清地基。
