#!/usr/bin/env python3
"""生成 D-131/D-132 写回的 Overleaf 手动更新清单（HEAD vs 工作区）。"""
import subprocess
import difflib
import html
import json
from pathlib import Path

REPO = Path("/Users/laiyongjie/WorkBuddy/2026-12-31-12-59-30/medphrasing-bench")
OUT = Path("/Users/laiyongjie/WorkBuddy/2026-12-31-12-59-30/overleaf_incremental_d131_d132.html")

TEX_FILES = [
    "latex_acl_v2/main.tex",
    "latex_acl_v2/sections/04_experiments.tex",
    "latex_acl_v2/sections/appendix_details.tex",
    "latex_acl_v2/sections/appendix_setup.tex",
]

hunks = []
for rel in TEX_FILES:
    old = subprocess.run(["git", "show", f"HEAD:{rel}"], capture_output=True, text=True, cwd=REPO).stdout
    new = (REPO / rel).read_text(encoding="utf-8")
    old_lines = old.splitlines()
    new_lines = new.splitlines()
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, old_lines, new_lines).get_opcodes():
        if tag == "equal":
            continue
        hunks.append({
            "id": f"h{len(hunks)+1:03d}",
            "file": rel.replace("latex_acl_v2/", ""),
            "tag": tag,
            "old": "\n".join(old_lines[i1:i2]),
            "new": "\n".join(new_lines[j1:j2]),
        })

payload = json.dumps(hunks, ensure_ascii=False).replace("</", "<\\/")

page = r'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Overleaf 更新清单（D-131/D-132 写回）</title>
<style>
:root{--bg:#f5f7fb;--card:#fff;--text:#182230;--muted:#667085;--line:#e4e9f0;--blue:#175cd3;--red:#b42318;--green:#067647;--amber:#b54708}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;line-height:1.55}
header{background:#153b73;color:#fff;padding:26px 34px}header h1{font-size:23px;margin:0 0 8px}header p{margin:4px 0;opacity:.9;font-size:14px}.wrap{max-width:1280px;margin:22px auto;padding:0 22px 45px}.notice{background:#eff6ff;border:1px solid #c7ddfa;border-radius:12px;padding:14px 18px;margin-bottom:18px}.notice b{color:#124b98}
.file-section{background:var(--card);border:1px solid var(--line);border-radius:12px;margin:16px 0;overflow:hidden}.file-section>summary{cursor:pointer;padding:14px 18px;font-weight:650;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;background:#fbfcfe}.file-section>summary span{color:var(--muted);font-family:inherit;font-weight:400;margin-left:8px}
.hunk{border-top:1px solid var(--line);padding:16px 18px}.meta{display:flex;gap:8px;margin-bottom:10px}.badge{display:inline-block;border-radius:999px;padding:3px 9px;font-size:12px;font-weight:600}.badge.replace{background:#fff4e5;color:var(--amber)}.badge.insert{background:#ecfdf3;color:var(--green)}.badge.delete{background:#fff1f0;color:var(--red)}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:14px}.pane{min-width:0}.pane-title{font-size:13px;font-weight:650;margin-bottom:7px}.old-title{color:var(--red)}.new-title{color:var(--green)}pre{white-space:pre-wrap;overflow-wrap:anywhere;word-break:break-word;margin:0;padding:12px;border-radius:8px;font-size:12.5px;font-family:ui-monospace,SFMono-Regular,Menlo,monospace}.old-pre{background:#fff1f0;border:1px solid #fecaca}.new-pre{background:#ecfdf3;border:1px solid #a7f3d0}
@media(max-width:900px){.grid{grid-template-columns:1fr}.wrap{padding:0 12px 35px}header{padding:20px 20px}}
</style>
</head>
<body>
<header>
  <h1>Overleaf 手动更新清单 — D-131/D-132 写回</h1>
  <p>基准：上次整合版（D-127/D-128/D-129）　→　目标：本次写回后（replication 12 格 + non-blind + gpt-4o + matched 全量 398）</p>
  <p>共 __HUNK_COUNT__ 个替换块，覆盖 4 个文件。</p>
</header>
<div class="wrap">
  <div class="notice"><b>怎么用：</b>在 Overleaf 中搜索左侧“原片段”，替换为右侧“目标文本”。红色为原内容，绿色为应写入的内容。本次改动全部是数值/措辞替换，无新增图件。</div>
  <div id="content"></div>
</div>
<script>
const HUNKS = __PAYLOAD__;
const LABELS = {replace:"替换",insert:"新增",delete:"删除"};
const content = document.getElementById("content");
const files = [...new Set(HUNKS.map(h=>h.file))];
for(const f of files){
  const items = HUNKS.filter(h=>h.file===f);
  const section = document.createElement("details");
  section.className = "file-section"; section.open = true;
  const summary = document.createElement("summary"); summary.textContent = f;
  const count = document.createElement("span"); count.textContent = items.length + " 项";
  summary.appendChild(count); section.appendChild(summary);
  for(const h of items){
    const card = document.createElement("article"); card.className = "hunk";
    const meta = document.createElement("div"); meta.className = "meta";
    const badge = document.createElement("span"); badge.className = "badge " + h.tag; badge.textContent = LABELS[h.tag];
    meta.appendChild(badge); card.appendChild(meta);
    const grid = document.createElement("div"); grid.className = "grid";
    const oldPane = document.createElement("div"); oldPane.className = "pane";
    oldPane.appendChild((()=>{const t=document.createElement("div");t.className="pane-title old-title";t.textContent="原片段";return t})());
    const oldPre = document.createElement("pre"); oldPre.className = "old-pre"; oldPre.textContent = h.old || "（无：新增）";
    oldPane.appendChild(oldPre); grid.appendChild(oldPane);
    const newPane = document.createElement("div"); newPane.className = "pane";
    newPane.appendChild((()=>{const t=document.createElement("div");t.className="pane-title new-title";t.textContent="替换后的文本";return t})());
    const newPre = document.createElement("pre"); newPre.className = "new-pre"; newPre.textContent = h.new || "（无：删除）";
    newPane.appendChild(newPre); grid.appendChild(newPane);
    card.appendChild(grid); section.appendChild(card);
  }
  content.appendChild(section);
}
</script>
</body>
</html>'''

page = page.replace("__HUNK_COUNT__", str(len(hunks))).replace("__PAYLOAD__", payload)
OUT.write_text(page, encoding="utf-8")
print(f"wrote {OUT}")
print(f"hunks={len(hunks)}")
