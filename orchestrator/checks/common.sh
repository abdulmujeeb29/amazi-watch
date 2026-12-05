#!/usr/bin/env bash
# Checks run after EVERY section. Usage: common.sh NN   (prints problems, exits 1 if any)
NN="$1"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
PY="$ROOT/.venv/bin/python"
fail=0
problem() { echo "PROBLEM: $*"; fail=1; }

# 1. Privacy: no WASAC data, Excel files or processed data may be tracked or committable by git
leaks="$( { git ls-files; git ls-files --others --exclude-standard; } | sort -u | \
  grep -E '^data/wasac/|\.xlsx?$|^data/processed/|^data/jica/raw/' | grep -v '^data/wasac/README.md$')"
[ -z "$leaks" ] || problem "private/raw data is visible to git (add to .gitignore or move): $(echo "$leaks" | tr '\n' ' ')"

# 2. Required orchestrator files
[ -s "orchestrator/steps/$NN.sh" ]   || problem "missing orchestrator/steps/$NN.sh (rerun script)"
[ -s "orchestrator/outputs/$NN.txt" ] || problem "missing orchestrator/outputs/$NN.txt (list of outputs)"
[ -s ".orchestrator/reports/$NN.md" ] || problem "missing .orchestrator/reports/$NN.md (worker report)"

# 3. The rerun script must work from scratch
if [ -s "orchestrator/steps/$NN.sh" ]; then
  if ! bash "orchestrator/steps/$NN.sh" >".orchestrator/logs/$NN-step.log" 2>&1; then
    problem "orchestrator/steps/$NN.sh failed. Last lines:"; tail -15 ".orchestrator/logs/$NN-step.log" | sed 's/^/    /'
  fi
fi

# 4. Every listed output exists after the rerun
if [ -s "orchestrator/outputs/$NN.txt" ]; then
  while IFS= read -r p; do
    p="${p%%#*}"; p="$(echo "$p" | xargs)"; [ -z "$p" ] && continue
    [ -e "$p" ] || problem "listed output does not exist: $p"
  done <"orchestrator/outputs/$NN.txt"
fi

# 5. All Python in the repo compiles
"$PY" -m compileall -q -x '(\.venv|\.orchestrator)' . >/dev/null 2>&1 || problem "some Python files have syntax errors (python -m compileall)"

exit $fail
