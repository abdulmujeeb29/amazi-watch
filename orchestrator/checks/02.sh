#!/usr/bin/env bash
# Section 2 (Kigali network) specific checks
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
fail=0; problem() { echo "PROBLEM: $*"; fail=1; }

for f in sim/kigali_network.inp sim/kigali_zones.csv sim/kigali_sensors.csv docs/kigali_network.md; do
  [ -s "$f" ] || problem "missing $f"
done
[ $fail -eq 0 ] || exit 1

.venv/bin/python - <<'EOF' || fail=1
import sys, wntr
bad = []
try:
    wn = wntr.network.WaterNetworkModel("sim/kigali_network.inp")
    wn.options.time.duration = 24 * 3600
    res = wntr.sim.WNTRSimulator(wn).run_sim()
    p = res.node["pressure"][wn.junction_name_list]
    if p.min().min() < -1: bad.append(f"negative pressure at a junction ({p.min().min():.1f} m)")
    if p.max().max() > 120: bad.append(f"pressure above 120 m ({p.max().max():.1f} m); JICA max is 100 m static")
    elev = [wn.get_node(j).elevation for j in wn.junction_name_list]
    if min(elev) < 1300 or max(elev) > 1650: bad.append(f"junction elevations {min(elev):.0f}-{max(elev):.0f} m look wrong for North-Central Kigali")
    if len(wn.reservoir_name_list) + len(wn.tank_name_list) < 3: bad.append("fewer than 3 reservoirs/tanks")
except Exception as e:
    bad.append(f"network did not load or simulate: {e}")
for x in bad: print("PROBLEM:", x)
sys.exit(1 if bad else 0)
EOF
exit $fail
