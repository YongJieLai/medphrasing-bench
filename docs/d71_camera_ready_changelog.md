# D-71 论文 camera-ready 收尾 —— 落地 changelog

> 落地时间：2026-12-13
> 类型：纯文档 / 格式收尾（禁改代码、禁重跑实验、禁改数字）
> 对应派单：`docs/d71_camera_ready_dispatch.md`（commit 12fbfc5）
> 落地范围：论文英/中 markdown、latex/main.tex、latex/main.pdf、README.md

## 改动清单

| # | 文件 | 改动 |
|---|---|---|
| 1 | `docs/paper/paper_en_v14_numerical_ledger.md` | 标题定稿为候选 2；删「Title candidates」候选块；版本注记追加 D-71 行并把 TODO 标完成；补 Competing Interests 声明 |
| 2 | `docs/paper/paper_zh_v14_numerical_ledger.md` | 标题定稿为候选 2；删「标题候选」候选块；版本注记追加 D-71 行并把 TODO 标完成；补利益冲突声明 |
| 3 | `latex/main.tex` | `\icmltitle` 与 `\icmltitlerunning` 改为候选 2；Impact Statement 后新增 Competing Interests 节 |
| 4 | `latex/main.pdf` | 重编译（标题/COI 落地） |
| 5 | `README.md` | L72 残句「OR 11.5–17（p=6.4e-23，见 d19）」改为指向论文 v14 主结果（leading 披露 0.4426 vs open 0.9950 → +35.93pp） |

## 验收判据 A–G 自检

| 判据 | 通过标准 | 结果 |
|---|---|---|
| A | 英/中/latex 三处标题均为候选 2；候选块已删 | ✅ 三处均为 `When Phrasing Flips the Diagnosis: A Disease-Ontology Boundary`；候选块已删 |
| B | running title = When Phrasing Flips the Diagnosis | ✅ `\icmltitlerunning{When Phrasing Flips the Diagnosis}` |
| C | COI：latex + 英文 markdown 出现 `The authors declare no competing interests.`，中文有对应翻译 | ✅ 三处均就位 |
| D | 匿名化：bib 无自引、sections 无作者/机构/链接/致谢 | ✅ 无泄漏（`\bLai\b`/`\bYongjie\b` 整词匹配为空；"hospital" 仅来自外部论文 Agent Hospital） |
| E | README L72 不再出现「OR 11.5–17 / 6.4e-23」 | ✅ 已改为 +35.93 主结果 |
| F | 版本注记：D-71 行已追加、TODO 已标完成 | ✅ 英中均追加，`TODO for camera-ready` → `camera-ready: …applied` |
| G | `git diff --stat` 仅含论文英/中 markdown、latex/main.tex、latex/main.pdf、README.md | ✅ 5 文件，无代码/数据改动 |

## 禁动区遵守

- 未改任何数字（+35.93 / +1.46 / +39.00 / +47.24 等一律未动）。
- 未重跑实验、未改 `src/ scripts/ data/`。
- 未改 `Ethics Statement` 与 `Impact Statement` 正文（COI 是新增一节，未触碰这两节）。
- 匿名化核对未发现问题，无需回报主控裁决。

## 锁死标题（写死原文）

- 标题：**When Phrasing Flips the Diagnosis: A Disease-Ontology Boundary**
- 中文标题：**当措辞翻转诊断：疾病本体论边界**
- running title：**When Phrasing Flips the Diagnosis**
