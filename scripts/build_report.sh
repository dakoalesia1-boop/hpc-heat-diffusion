#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

SOURCE="${1:-docs/report/final_report.md}"
OUTPUT="${2:-Group05_Part2_Final_Report.pdf}"

for tool in pandoc "${PDF_ENGINE:-tectonic}"; do
    if ! command -v "$tool" >/dev/null 2>&1; then
        echo "ERROR: $tool is not installed."
        exit 1
    fi
done

if [[ ! -f "$SOURCE" ]]; then
    echo "ERROR: Report source not found: $SOURCE"
    exit 1
fi

pandoc "$SOURCE" \
    --metadata-file=docs/report/report_metadata.yaml \
    --pdf-engine="${PDF_ENGINE:-tectonic}" \
    --resource-path=".:docs/report:results/plots" \
    --number-sections \
    -o "$OUTPUT"

echo "Report generated: $OUTPUT"
