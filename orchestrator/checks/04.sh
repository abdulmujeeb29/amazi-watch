#!/usr/bin/env bash
# Section 4 (ML + metrics): leakage check passes and the metrics/tables/figures exist.
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
fail=0
f="$(ls features/check_splits.py features/*leak*check*.py 2>/dev/null | head -1)"
if [ -z "$f" ]; then echo "PROBLEM: no split-leakage check script found (expected features/check_splits.py)"; fail=1
else .venv/bin/python "$f" >/dev/null || { echo "PROBLEM: split-leakage check $f failed"; fail=1; }; fi
[ -s eval/outputs/metrics.csv ] || { echo "PROBLEM: missing or empty eval/outputs/metrics.csv"; fail=1; }
[ -s eval/outputs/README.md ] || { echo "PROBLEM: missing eval/outputs/README.md (headline numbers)"; fail=1; }
[ -n "$(find eval/outputs -name "*.png" 2>/dev/null | head -1)" ] || { echo "PROBLEM: no figures (.png) in eval/outputs/"; fail=1; }
ls models/* >/dev/null 2>&1 || { echo "PROBLEM: no saved model in models/ (needed by the demo)"; fail=1; }
[ -f ml/predict.py ] || { echo "PROBLEM: missing ml/predict.py (the demo's model interface)"; fail=1; }
exit $fail
