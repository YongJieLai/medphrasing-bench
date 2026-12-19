# D-88 结果：贡献 framing 重构（工具 → 洞见）

纯写作：不动实验、不改数字、不动核心主张。正文仍 ≤8 页。

## 改动 1：引言贡献列表重排（`01_introduction.tex` L36）

顺序由「工具 → 任务 → 边界机制」改为「**测量洞见 → 机制 → 工具**」。

| 位置 | 改动前 | 改动后 |
|---|---|---|
| (i) | **PhrSim** 工具当头 | **measurement finding**：endpoint-only scoring 盲区 + 边界量化（洞见当头） |
| (ii) | **IQE** 任务 | **mechanism**：boundary = threshold in sequential evidence accumulation (**ECT**)，arithmetic property of count-based criteria（vulnerability 在 decision standard 不在 model） |
| (iii) | **disease-ontology boundary + ECT** 机制 | **instrument**：PhrSim（5,325-pair corpus，rates/directions anchored）+ IQE task（QSM + CoBench + blind judge） |

PhrSim 不再排贡献第一，降为「使 (i)(ii) 可测量可复现的工具」。

## 改动 2：定位句重写（`01_introduction.tex` L38）

- 改动前：`Our goal is not to build a model that diagnoses better, but to provide an instrument that measures where questioning matters.`
- 改动后：`Our contribution is a claim about interactive LLM decision-making, not a better model: PhrSim and IQE are the instruments that make the claim measurable.`

claim 当头，instrument 降为工具从句；保留「not a better model」的诚实。

## 改动 3：ECT 表述重音

- **引言贡献 (ii)**（已落地）：用「threshold in sequential evidence accumulation」+「arithmetic property of count-based criteria」承载「计数型标准通性」，DSM-5 只是计数型标准的一个实例，这才是 ML 普适性来源。
- **摘要**：ECT 命名句后补半句 ``---a threshold in sequential evidence accumulation rather than a medical idiosyncrasy`` **未落地**——第 8 页正文已压至页底（Future work 收尾处紧贴页底），补半句会推挤正文超页；且引言 (ii) 已承载该重音，故摘要不动（符合派单「放不下则摘要不动，由论文侧判断」）。

## 重编译检查

- `undefined citation`：0
- `Overfull`：0
- 正文分界：§6 Conclusion + Future work 完整落第 8 页，附录自第 9 页起

## 红线核对

- 数字零改动（+35.93 26 处 / +1.46 9 处 / +39.00 4 处 / +28.75 1 处 / +55.78 2 处 / 0.6127 1 处 / 0.0865 1 处 / 6.5×10⁻⁴² 6 处 / 0.625 8 处 / 5,325 3 处均 grep 核对无变化）。
- 核心主张未动摇：措辞改变披露质 → 只有披露量传导 → 边界可隐瞒性 → 机制 ECT。
- 未新增虚假 ML 术语（无「emergent ability / phase transition / reward hacking」；ECT 保留「算术属性 / 计数型标准」诚实内核）。
- Discussion 的 Implication for ML evaluation practice 段**未动**；引言 (i) 与其呼应但不逐句重复。
