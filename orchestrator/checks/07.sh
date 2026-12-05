#!/usr/bin/env bash
# Section 7 (demo): the app must import cleanly and start headless for a few seconds.
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
app="$(ls demo/app.py demo/*.py 2>/dev/null | head -1)"
[ -n "$app" ] || { echo "PROBLEM: no demo app found (expected demo/app.py)"; exit 1; }
.venv/bin/streamlit run "$app" --server.headless true --server.port 8599 >.orchestrator/logs/07-demo-smoke.log 2>&1 &
pid=$!; sleep 12
code="$(curl -s -o /dev/null -w '%{http_code}' http://localhost:8599/ || true)"
kill $pid 2>/dev/null; wait $pid 2>/dev/null
grep -qiE 'Traceback|Error' .orchestrator/logs/07-demo-smoke.log && { echo "PROBLEM: demo printed an error on start:"; tail -10 .orchestrator/logs/07-demo-smoke.log; exit 1; }
[ "$code" = "200" ] || { echo "PROBLEM: demo did not respond on start (HTTP $code)"; exit 1; }
