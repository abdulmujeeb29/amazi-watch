#!/usr/bin/env bash
# Section 2 (Kigali network in WNTR): rebuild every output of this section from scratch.
# Needs only the Section 1 tables in data/jica/*.csv (no WASAC data, no JICA PDF).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
PY="$ROOT/.venv/bin/python"

# Start clean: remove this section's generated files.
# docs/kigali_network.md is hand-written; only its validation table (between markers) is regenerated.
rm -f sim/kigali_network.inp sim/kigali_zones.csv sim/kigali_sensors.csv sim/kigali_pipes.csv \
      sim/kigali_validation.csv docs/kigali_network.png

"$PY" sim/build_kigali_network.py      # sim/kigali_network.inp, kigali_zones.csv, kigali_sensors.csv, kigali_pipes.csv
"$PY" sim/validate_kigali_network.py   # 24-h run + JICA 2030 comparison -> sim/kigali_validation.csv, doc table, sketch
echo "Section 2 outputs rebuilt."
