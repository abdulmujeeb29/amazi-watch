#!/usr/bin/env bash
# Section 7 (Demo): checks the Streamlit app headless. Never starts a server. Reads data/simulated/, models/, eval/outputs/.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
PY="$ROOT/.venv/bin/python"
for f in data/simulated/days.csv data/simulated/A_rationing/observations.csv.gz data/simulated/A_rationing/events.csv \
         models/rf_burst_zone.joblib eval/outputs/table_main.csv; do
  [ -f "$f" ] || { echo "Missing $f: run steps 03 and 04 first"; exit 1; }
done
rm -rf demo/outputs
"$PY" -m py_compile demo/app.py
"$PY" demo/check_demo.py
echo "Section 7 checks done. Start the demo with: .venv/bin/streamlit run demo/app.py"
