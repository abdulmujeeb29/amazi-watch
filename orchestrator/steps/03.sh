#!/usr/bin/env bash
# Section 3 (Simulation): regenerate the simulated data, but ONLY when its inputs changed.
# The full run is slow (~45 min on 8 processes: closed rationing zones make the WNTR solver work hard), so the
# result is reused when the config, the simulator code and the network/rationing inputs are unchanged.
# Fixed seed in sim/kigali_sim_config.json: same inputs + seed -> same events, noise and files.
#   FRESH_SIM=1 orchestrator/steps/03.sh   # force a full rerun from scratch
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
PY="$ROOT/.venv/bin/python"

INPUTS="sim/kigali_sim_config.json sim/run_kigali_sim.py sim/kigali_network.inp sim/kigali_zones.csv
        sim/kigali_sensors.csv data/processed/rationing_area_by_date.csv data/jica/area_to_zone.csv"
for f in $INPUTS; do
  [ -f "$f" ] || { echo "Missing input $f (run steps 01 and 02 first)"; exit 1; }
done
# shellcheck disable=SC2086
fingerprint="$(cat $INPUTS | shasum -a 256 | cut -d' ' -f1)"
stamp="data/simulated/.inputs.sha256"

if [ "${FRESH_SIM:-0}" != "1" ] && [ -f data/simulated/summary.csv ] && [ -f "$stamp" ] \
   && [ "$(cat "$stamp")" = "$fingerprint" ]; then
  echo "Simulation inputs unchanged: reusing data/simulated/ (FRESH_SIM=1 to rerun from scratch)."
else
  # Start clean: remove only this section's generated files.
  rm -rf data/simulated/A_rationing data/simulated/A_steady data/simulated/B_rationing data/simulated/B_steady
  rm -f data/simulated/heldout_nodes.csv data/simulated/days.csv data/simulated/summary.csv \
        data/simulated/background_leakage_nodes.csv "$stamp"
  "$PY" sim/run_kigali_sim.py --config sim/kigali_sim_config.json --out data/simulated
  echo "$fingerprint" >"$stamp"
fi

"$PY" sim/check_kigali_sim.py --out data/simulated
echo "Section 3 outputs ready."
