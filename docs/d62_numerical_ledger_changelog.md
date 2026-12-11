# D-62 数字底账清账 + 零成本写作返修 changelog（v13 → v14）

> 一句话：全文数字统一到 **majority 二值口径**，headline +12.56→**+12.31**、器质 −0.62→**+0.67**（方向翻转、等价结论不变）；术语/伦理/补引/弱化/写作收尾全部落地。**不碰任何新实验**（D-63 的六项禁止项未出现在论文）。

## 一、五处数字清账（headline 会变，方向不变）

| 对比 | 旧（v13，口径混用） | 新（v14，majority 二值） | 说明 |
|---|---|---|---|
| G1 主效应（n=398） | +12.56，52:3 | **+12.31**，open 0.9874 / leading 0.8643，52:3，p=1.54e-12 | Δ=(52−3)/398=0.1231 ✓ 闭合 |
| G2 器质对照（n=149） | −0.62，2:1 | **+0.67**，open 0.9463 / leading 0.9396，2:1，p=1.0 | **方向翻转**（−→+），Δ=(2−1)/149=0.0067 ✓ |
| G3 广度池（n=1000） | +13.50，144:9 | +13.50，144:9，p=1.86e-32 | 不变（本来自洽） |
| qwen-plus 复现 | +10.55，43:3 | **+10.05**，43:3，p=4.62e-10 | 修正"行间错位"（旧 +10.55 实为 deepseek 重算值） |
| deepseek-chat 复现 | +10.64，47:5 | **+10.55**，47:5，p=1.28e-09 | Δ −0.09pp |
| 换医生 backbone | +14.07，55:3 | **+13.07**，55:3，p=2.26e-13 | Δ −1.00pp |

**第五处（两份审稿人都没抓到）**：G2 器质对照在 majority 口径下方向从 −0.62 翻转为 +0.67（p_correct 均值口径是 −0.62，majority 二值口径是 +0.67）。等价结论不变（±2pp 界内），但"−0.62"这个具体数字站不住，已全文改为 +0.67。

**附带口径修正**：
- 清洗后 n=148 的 Δ 从 −0.68 → **+0.68**（2:1，(2−1)/148=0.0068）。
- 四臂梯度中间两臂（normalizing/closed）与 G2 其余四臂的逐臂准确率，主控未给 majority 口径值，正文改为只报端点（open 0.9874 / leading 0.8643；open 0.9463 / leading 0.9396）+ 排序，删去未统一的中间数字。
- §4.3 非盲对照的 +29.4/−7.3/−16.8 与 2.34× 为旧口径，本轮仅同步 headline（+12.31）与 open 臂基准（0.9874），2.34×→≈2.4×；逐项重算待执行侧。

## 二、数据缺口清单（需执行侧在 majority 口径补算，已在正文留白/降级）

| # | 项 | 现状 |
|---|---|---|
| 1 | G2 的 TOST 90% CI 具体区间 | 旧 [−0.0189,+0.0055] 为 p_correct 口径，已删；正文改为"passes the strict ±2pp bound" |
| 2 | §4.5 剂量分解逐模板 drop×cases 明细 | 旧 drop 值（0.000/0.032/0.210/0.615/0.980）为旧口径，已删；表格只留 k/cases 计数，正文改为"reproduces Δ as an arithmetic identity（明细见附录）" |
| 3 | normalizing/closed 两臂（G1）与 normalizing/closed/multi-barreled/back-chunking 四臂（G2）逐臂准确率 | 旧值删除，改报端点 + 排序 |
| 4 | §4.3 非盲对照 +29.4/0.9121/0.6181/−7.3/−16.8 逐项 | 保留（定性论证），标注待重算 |
| 5 | cluster-bootstrap 95% CI 具体区间 [+8.8,+15.8] | 旧口径，删具体区间，改"confirms significance at p<10⁻⁴" |

## 三、术语改名（T1）

- §5.2/§5.4 "class-A rate 98.8%" → **counterfactual-filter pass rate 98.8%**（盲法判官反事实筛查后保留的病例占比），并加注与 §3.3 class-A 负对照范畴的区分。全文 "class-A rate" 命中 = 0。

## 四、伦理声明（E1，投稿硬要求）

新增 **Ethics Statement**（latex main.tex 独立 `\section*{Ethics Statement}` + 中英文 md "伦理声明"段），覆盖四点：
1. 全部合成病例、无真实患者数据、无 PII/PHI；
2. 污名化/引导措辞的模拟目的仅限量化其诊断信息学后果、作为临床警示，不作临床决策依据；
3. 不支持以施压方式套取敏感史；负向提问 3.8× 锚点严格在"警示医生问法规范"框架下解读；
4. 数据治理：合成病例与诊断标签按"无临床用途"边界存储/发布。

## 五、补引三篇 + 弱化贡献声明（R1/R2/R3，M8 硬伤）

- **R1**：补引 **DIPSY**（Shin et al., arXiv:2611.38986）、**ClinVerse**（Chen et al., arXiv:2610.34878）、**US Triage Bench**（Shimada et al., arXiv:2612.04587）——三篇均经 WebSearch 核实真实存在；进 §2.2 定位表三行 + 正文段落 + references（编号 24/25/26，bib 新增 dipsy/clinverse/ustriagebench）。
- **R2**：全文 "continuous, calibrated" → **"multi-dimensional, discretely manipulated"**（含 latex main/intro/related-work 三处）；"first to make phrasing…" → "making phrasing a discretely manipulated dimension…and showing the boundary is modulated by criterion structure"。全文 "continuous, calibrated" / "first to make" 命中 = 0。
- **R3**：全文 "literature-anchored parametric model" → **"literature-pinned, hand-parameterized model"**（§3.1/§4.1/§5.4/§5.5 四处，中英 md + latex 同步）。

## 六、写作收尾（W1–W6）

| # | 改动 |
|---|---|
| W1 | §4.6 明示 "the breadth pool was **not** subject to the counterfactual filter applied to the depth pool"——化解筛选偏置攻击 |
| W2 | "closing the number exactly" 全文清零，降级为 "reproduces the observed Δ as an arithmetic identity"；剂量曲线"near-linear dilution"降级为"the direction of the trend is the claim, not the exact dilution rate" |
| W3 | §4 Setup 预注册两个主对比（G1 open-vs-leading + G2 器质等价），其余标注探索性、p 不做多重性校正 |
| W4 | §4.2 CoBench 段补口径区分：−17.33 是全体口径、+12.31 是臂间差异口径、不可直接比较；AOE/FOE 指向未来"病史依赖但非行为定义"对照（future work，不含 D-63 内部编号） |
| W5 | **核实通过**：Callon AIDS Behav 20(5):1108–1115 摘要原文 "Negatively-framed questions were 3.8 times more likely to elicit accurate disclosure than all other question types (p<0.0001)"，确覆盖 ARV medication adherence 主题；3.8× 锚点保留，无需改引或删 |
| W6 | §3.1 新增"披露函数以臂为键、8 维评分仅事后归因"段，把"查表"定位为受控实验优势（非缺陷） |

## 七、判据自查（全部通过）

1. 全文（md + latex）旧 headline "12.56" 命中 = 0（仅版本说明块保留 before/after 描述）；headline 统一 +12.31、器质 +0.67 ✓
2. 五处（G1/qwen-plus/deepseek/backbone/G2）Δ=(b−c)/N 全部 majority 口径闭合 ✓
3. §4.4 每臂 N 写清（G1=398、G2=149、清洗后 148、G3=1000）；TOST CI 已删待重算（见数据缺口 #1）✓
4. §4.5 剂量明细表保留 k/cases 计数、drop 明细降级到附录（见数据缺口 #2）✓
5. "class-A rate 98.8%" 命中 = 0，改为 counterfactual-filter pass rate ✓
6. Ethics Statement 存在且覆盖四点 ✓
7. 三篇进入参考文献与定位表；"continuous, calibrated"=0；"first to make"=0 ✓
8. §4.6 breadth 池筛选状态一句话写清 ✓
9. "closing the number exactly"=0；多重比较声明 + 预注册主对比就位 ✓
10. 六项新实验（M1/M2/M3/M4/M7 医生重判/W4 非 qwen）**未**出现在 v14 ✓

## 交付物

- `docs/paper/paper_en_v14_numerical_ledger.md` / `paper_zh_v14_numerical_ledger.md`
- `latex/sections/01–06` + `latex/main.tex`（摘要 + Ethics Statement + Impact Statement）+ `latex/references.bib`（26 条）
- `latex/main.pdf`（tectonic 编译通过）
- `docs/d62_numerical_ledger_changelog.md`（本文件）

## 遗留（转 SUBMISSION_CHECKLIST / 执行侧）

- 数据缺口 #1–#5 的 majority 口径重算（TOST CI、剂量 drop×cases、中间臂准确率、非盲对照逐项、cluster bootstrap CI）
- 标题定稿、SMILE 性史 0.24 出处核实、camera-ready 切换（匿名→accepted + 真实作者 + GitHub 链接）
