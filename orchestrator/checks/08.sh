#!/usr/bin/env bash
# Section 8 (presentation pack): the three docs exist and the README run-commands TODO is gone.
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
fail=0
for f in docs/results_summary.md docs/response_to_evaluator.md docs/slides_outline.md; do
  [ -s "$f" ] || { echo "PROBLEM: missing or empty $f"; fail=1; }
done
grep -q 'TODO: add the actual run commands' README.md && { echo "PROBLEM: README Setup still has the run-commands TODO"; fail=1; }
grep -qiE 'validated on (WASAC|the real|kigali)' docs/results_summary.md 2>/dev/null && { echo "PROBLEM: results_summary.md overstates ('validated on ...')"; fail=1; }
exit $fail
