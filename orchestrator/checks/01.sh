#!/usr/bin/env bash
# Section 1 (data prep) specific checks
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
fail=0; problem() { echo "PROBLEM: $*"; fail=1; }

for f in reservoirs blocks meters demands design_rules area_to_zone; do
  [ -s "data/jica/$f.csv" ] || problem "missing or empty data/jica/$f.csv"
done
[ -s data/jica/README.md ] || problem "missing data/jica/README.md"
grep -q 'data/jica/raw' .gitignore || problem ".gitignore does not ignore data/jica/raw/"
grep -q 'data/processed' .gitignore || problem ".gitignore does not ignore data/processed/"

.venv/bin/python - <<'EOF' || fail=1
import pandas as pd, sys
bad = []
try:
    b = pd.read_csv("data/jica/blocks.csv")
    cols = {c.lower() for c in b.columns}
    for c in ["code", "alt_min_m", "alt_max_m"]:
        if c not in cols: bad.append(f"blocks.csv missing column {c}")
    if len(b) < 20: bad.append(f"blocks.csv has {len(b)} rows; JICA lists 24+ blocks")
    if {"alt_min_m","alt_max_m"} <= cols:
        lo, hi = b["alt_min_m"].min(), b["alt_max_m"].max()
        if not (1300 <= lo and hi <= 1650): bad.append(f"block altitudes {lo}-{hi} m outside the JICA range (~1371-1570)")
    r = pd.read_csv("data/jica/reservoirs.csv")
    if len(r) < 3: bad.append("reservoirs.csv has fewer than 3 reservoirs")
    a = pd.read_csv("data/jica/area_to_zone.csv")
    if len(a) < 15: bad.append(f"area_to_zone.csv maps only {len(a)} areas")
except Exception as e:
    bad.append(f"could not read the JICA tables: {e}")
for x in bad: print("PROBLEM:", x)
sys.exit(1 if bad else 0)
EOF
exit $fail
