#!/usr/bin/env bash
# ACL 2027 版编译脚本（pdfLaTeX + BibTeX，两遍 pdflatex 收尾）
# 依赖：pdflatex、bibtex（TeX Live）；acl.sty / acl_natbib.bst 需与本脚本同目录。
set -euo pipefail
cd "$(dirname "$0")"
pdflatex -interaction=nonstopmode main.tex > /dev/null
bibtex main > /dev/null
pdflatex -interaction=nonstopmode main.tex > /dev/null
pdflatex -interaction=nonstopmode main.tex > /dev/null
echo "OK: latex_acl/main.pdf"
