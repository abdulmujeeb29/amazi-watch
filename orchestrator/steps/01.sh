#!/usr/bin/env bash
# Section 1 (data prep): rebuild every output of this section from scratch.
# Needs the private WASAC files in data/wasac/ (see data/wasac/README.md).
# The JICA tables are typed in from the report, so the PDF is not needed to rerun.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
PY="$ROOT/.venv/bin/python"

# Start clean: remove this section's generated files.
# Never touches data/wasac/, the READMEs, or data/jica/area_to_zone_review.csv (the team's hand-filled review).
rm -f data/jica/reservoirs.csv data/jica/blocks.csv data/jica/meters.csv \
      data/jica/demands.csv data/jica/design_rules.csv data/jica/area_to_zone.csv
rm -f data/processed/rationing_long.csv data/processed/rationing_area_by_date.csv \
      data/processed/rationing_sheet_audit.csv data/processed/leak_stats.csv

cd data_prep
"$PY" jica_tables.py        # data/jica/{reservoirs,blocks,meters,demands,design_rules}.csv
"$PY" clean_rationing.py    # data/processed/rationing_*.csv
"$PY" area_to_zone.py       # data/jica/area_to_zone.csv + review sheet (needs rationing_long.csv)
"$PY" leak_stats.py         # data/processed/leak_stats.csv (needs area_to_zone.csv)
echo "Section 1 outputs rebuilt."
