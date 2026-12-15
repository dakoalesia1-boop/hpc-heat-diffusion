#!/usr/bin/env bash
# Build the submitted PDFs from the LaTeX sources (canonical) with XeLaTeX.
#   docs/submission/sources/report/final_report.tex -> docs/submission/Group05_Part2_Final_Report.pdf
#   docs/submission/sources/slides/slides.tex       -> docs/submission/Group05_Final_Slides.pdf
# Usage (repo root): bash scripts/build_report_latex.sh
# Needs a TeX distribution with xelatex (TeX Live / MacTeX), or upload the
# .tex files to Overleaf with Compiler = XeLaTeX and the results/plots folder.
set -euo pipefail
cd "$(dirname "$0")/.."
command -v xelatex >/dev/null || { echo "ERROR: xelatex not found"; exit 1; }

build() {  # dir file output
    (cd "$1" && for i in 1 2; do xelatex -interaction=nonstopmode -halt-on-error "$2.tex" >/dev/null \
        || { echo "ERROR building $1/$2.tex, see $1/$2.log"; exit 1; }; done)
    cp "$1/$2.pdf" "$3"
    rm -f "$1/$2".{aux,log,out,toc,nav,snm,vrb,pdf}
    echo "built $3 ($(pdfinfo "$3" 2>/dev/null | awk '/Pages/{print $2}') pages)"
}
build docs/submission/sources/report final_report docs/submission/Group05_Part2_Final_Report.pdf
build docs/submission/sources/slides slides docs/submission/Group05_Final_Slides.pdf
