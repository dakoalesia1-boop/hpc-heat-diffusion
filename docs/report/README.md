# Final report: sources

| File | Role |
| --- | --- |
| `../submission/sources/report/final_report.tex` | **Canonical source** of the submitted PDF `docs/submission/Group05_Part2_Final_Report.pdf` (build: `bash scripts/build_report_latex.sh`, XeLaTeX). |
| `final_report.md` | Same text in Markdown, for reading on GitHub (alternative build: `bash scripts/build_report.sh`). Keep it in sync with the `.tex`. |
| `report_metadata.yaml` | Title and layout for the Markdown build. |
| `sections_*.md` | Each member's original section drafts, kept as provenance; the final wording is in `final_report.tex`. |

Rules used for the final text: every measured number is followed by its Slurm job ID; every final number comes from the frozen solver code (`src/` and `Makefile` identical at 3e68b90, 867d3a3 and 6d2c5d8); speedups use the serial run from the same job. `python3 scripts/verify_report_numbers.py` recomputes the quoted numbers from `results/logs/`.
