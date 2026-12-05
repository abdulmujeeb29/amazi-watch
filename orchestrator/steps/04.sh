#!/usr/bin/env bash
# Section 4 (ML + metrics): features, splits, models, evaluation. Reads data/simulated/ and never re-simulates.
# Fast (about a minute). Fixed seeds. Exits non-zero on failure (including any leakage found by check_splits).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
PY="$ROOT/.venv/bin/python"

for f in data/simulated/days.csv data/simulated/A_steady/observations.csv.gz data/simulated/A_rationing/observations.csv.gz \
         data/simulated/B_steady/observations.csv.gz data/simulated/B_rationing/observations.csv.gz; do
  [ -f "$f" ] || { echo "Missing $f: run orchestrator/steps/03.sh first"; exit 1; }
done
# start clean: only this section's generated files
rm -rf eval/outputs data/features models/rf_burst_zone.joblib
mkdir -p eval/outputs data/features models
"$PY" ml/run_ml.py
"$PY" features/check_splits.py
echo "Section 4 outputs rebuilt."
