#!/usr/bin/env bash
# Section 8 (Presentation pack): checks docs exist and cite files/numbers that exist. Runs in seconds.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
for f in docs/results_summary.md docs/response_to_evaluator.md docs/slides_outline.md; do
  [ -f "$f" ] || { echo "Missing $f"; exit 1; }
done
# every eval/outputs file named in the docs must exist
for n in $(grep -ohE '(fig|table)_[a-z0-9_]+\.(png|md)' docs/results_summary.md docs/response_to_evaluator.md docs/slides_outline.md | sort -u); do
  [ -f "eval/outputs/$n" ] || { echo "Missing eval/outputs/$n"; exit 1; }
done
! grep -q "TODO: add the actual run commands" README.md || { echo "README TODO still there"; exit 1; }
echo "Section 8 checks done."
