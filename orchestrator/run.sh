#!/usr/bin/env bash
# AmaziWatch Part 2 orchestrator.
#
# For each section in PROMPTS.md:
#   1. a WORKER agent (Claude Code, headless) does the section
#   2. automatic CHECKS run (privacy, outputs exist, the section's rerun script works, section checks)
#   3. a separate VERIFIER agent reviews the work against the section's "Done when" and says pass/fail
#   4. if anything fails, the worker gets the problems back and tries again (up to MAX_TRIES)
#   5. only when a section passes do we move on; if it still fails, the run stops and asks for a human
#
# Everything stays local. Nothing is committed (unless --commit) and nothing is ever pushed.
#
# Usage:
#   orchestrator/run.sh                 # run ALL sections start to end, no stops (unless one fails)
#   orchestrator/run.sh --only 3        # run just section 3
#   orchestrator/run.sh --from 4        # run sections 4..8
#   orchestrator/run.sh --force --only 2   # redo section 2 even if it passed before
#   orchestrator/run.sh --dry-run       # print the prompts, call no agents
#   orchestrator/run.sh --commit        # make a LOCAL git commit after each passed section (never pushes)
#   orchestrator/run.sh --pause         # stop for a human check after sections 1 and 2
#
# Settings (environment variables):
#   MAX_TRIES=3            worker/verifier rounds per section
#   CLAUDE_BIN=claude      path to the Claude Code CLI
#   CLAUDE_MODEL=          one model for everything (overrides the two below if set)
#   WORKER_MODEL=sonnet    model for the worker agents (e.g. opus for a hard section)
#   VERIFIER_MODEL=sonnet  model for the reviewer agent
#   WAIT_ON_LIMIT=1        on a usage limit, sleep until it resets and carry on (0 = stop instead)
#   CLAUDE_FLAGS=          extra flags for every claude call
#   REVIEW_AFTER="1 2"     sections after which a human must check the work before continuing
#   JICA_PDF, JICA_BRIEF   where the JICA PDFs are (default: ~/Downloads)

set -uo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

ORCH="$ROOT/orchestrator"
STATE="$ROOT/.orchestrator"
PROMPTS="$ROOT/PROMPTS.md"
SECTIONS="1 2 3 4 7 8"   # 5 and 6 are merged into 4

MAX_TRIES="${MAX_TRIES:-3}"
CLAUDE_BIN="${CLAUDE_BIN:-claude}"
CLAUDE_MODEL="${CLAUDE_MODEL:-}"
WORKER_MODEL="${WORKER_MODEL:-${CLAUDE_MODEL:-sonnet}}"      # cheaper than opus; set opus for a hard section
VERIFIER_MODEL="${VERIFIER_MODEL:-${CLAUDE_MODEL:-sonnet}}"
WAIT_ON_LIMIT="${WAIT_ON_LIMIT:-1}"                         # 1 = sleep until the usage limit resets, then continue
CLAUDE_FLAGS="${CLAUDE_FLAGS:-}"
REVIEW_AFTER="${REVIEW_AFTER:-1 2}"
JICA_PDF="${JICA_PDF:-$HOME/Downloads/Japan + WASAC (1).pdf}"
JICA_BRIEF="${JICA_BRIEF:-$HOME/Downloads/briefnote_02_en_1 (1).pdf}"

ONLY=""; FROM=1; FORCE=0; DRY=0; COMMIT=0; PAUSE=0
while [ $# -gt 0 ]; do
  case "$1" in
    --only) ONLY="$2"; shift 2 ;;
    --from) FROM="$2"; shift 2 ;;
    --force) FORCE=1; shift ;;
    --dry-run) DRY=1; shift ;;
    --commit) COMMIT=1; shift ;;
    --pause) PAUSE=1; shift ;;
    -h|--help) sed -n '2,35p' "$0"; exit 0 ;;
    *) echo "Unknown option: $1"; exit 2 ;;
  esac
done

say()  { printf '\n\033[1;34m==> %s\033[0m\n' "$*"; }
ok()   { printf '\033[1;32m  ✔ %s\033[0m\n' "$*"; }
bad()  { printf '\033[1;31m  ✘ %s\033[0m\n' "$*"; }
note() { printf '    %s\n' "$*"; }

mkdir -p "$STATE"/{logs,reports,done,feedback} "$ORCH/steps" "$ORCH/outputs"

# ---------------------------------------------------------------- prompt extraction
# Section prompt = the first ``` block under "## N. ..." in PROMPTS.md
section_title() { grep -m1 -E "^## $1\. " "$PROMPTS" | sed -E "s/^## $1\. //"; }
section_prompt() {
  awk -v n="$1" '
    $0 ~ "^## "n"\\. " {insec=1; next}
    insec && /^## / {exit}
    insec && /^```/ { if (inblock) exit; inblock=1; next }
    insec && inblock {print}
  ' "$PROMPTS"
}
shared_rules() {
  awk '/^\*\*Shared rules/ {on=1; next} on && /^## / {exit} on && /^> / {sub(/^> /,""); print}' "$PROMPTS"
}

# ---------------------------------------------------------------- setup
setup() {
  say "Setup"
  if [ "$DRY" -eq 0 ] && ! command -v "$CLAUDE_BIN" >/dev/null 2>&1; then
    bad "Claude Code CLI not found ('$CLAUDE_BIN')."
    note "Install it, log in once, then rerun:"
    note "  curl -fsSL https://claude.ai/install.sh | bash"
    note "  claude    # log in, then exit"
    exit 1
  fi

  # Login check: one tiny call so we don't burn attempts on an expired session
  if [ "$DRY" -eq 0 ]; then
    if "$CLAUDE_BIN" -p "Reply with just OK" --output-format text >"$STATE/logs/auth-check.log" 2>&1 \
       && ! grep -qiE 'authenticat|log ?in|expired|unauthori' "$STATE/logs/auth-check.log"; then
      ok "Claude CLI logged in"
    else
      if grep -qiE 'hit your .*limit|usage limit|rate limit' "$STATE/logs/auth-check.log"; then
        bad "Usage limit already hit: $(head -1 "$STATE/logs/auth-check.log")"
        note "Rerun after the reset: orchestrator/run.sh (passed sections are kept)"
      else
        bad "Claude CLI is not logged in: $(head -1 "$STATE/logs/auth-check.log")"
        note "Run 'claude' once in a terminal, log in, exit, then rerun this script."
      fi
      exit 1
    fi
  fi

  # Python env (WNTR works best on Python 3.12)
  if [ ! -x "$ROOT/.venv/bin/python" ]; then
    PY="$(command -v python3.12 || command -v python3.11 || command -v python3)"
    note "Creating .venv with $PY"
    "$PY" -m venv "$ROOT/.venv" || { bad "venv failed"; exit 1; }
  fi
  if [ "$DRY" -eq 0 ]; then
    "$ROOT/.venv/bin/pip" install -q --upgrade pip >/dev/null 2>&1
    if [ -f "$ROOT/requirements.txt" ]; then
      "$ROOT/.venv/bin/pip" install -q -r "$ROOT/requirements.txt" || bad "pip install -r requirements.txt failed"
    else
      "$ROOT/.venv/bin/pip" install -q wntr scikit-learn pandas numpy matplotlib openpyxl streamlit || bad "pip install failed"
    fi
  fi
  ok "Python: $("$ROOT/.venv/bin/python" --version 2>&1)"

  # JICA PDFs (git-ignored copies inside the repo, so agents can read them)
  mkdir -p "$ROOT/data/jica/raw"
  [ -f "$ROOT/data/jica/raw/jica_north_central_kigali_2022.pdf" ] || \
    { [ -f "$JICA_PDF" ] && cp "$JICA_PDF" "$ROOT/data/jica/raw/jica_north_central_kigali_2022.pdf"; }
  [ -f "$ROOT/data/jica/raw/jica_kaizen_briefnote_2025.pdf" ] || \
    { [ -f "$JICA_BRIEF" ] && cp "$JICA_BRIEF" "$ROOT/data/jica/raw/jica_kaizen_briefnote_2025.pdf"; }
  [ -f "$ROOT/data/jica/raw/jica_north_central_kigali_2022.pdf" ] && ok "JICA report in data/jica/raw/" \
    || { bad "JICA report not found. Set JICA_PDF=/path/to/report.pdf"; [ "$DRY" -eq 1 ] || exit 1; }
  ls "$ROOT"/data/wasac/leaks/*.xlsx >/dev/null 2>&1 && ok "WASAC data present" \
    || { bad "WASAC data missing in data/wasac/ (see data/wasac/README.md)"; [ "$DRY" -eq 1 ] || exit 1; }
}

# ---------------------------------------------------------------- agents
# Seconds to sleep until the reset time in a message like "... resets 10:30pm (...)"; 1800 if unreadable
seconds_until_reset() {
  local t now target
  t="$(grep -oiE 'resets [0-9]{1,2}(:[0-9]{2})? ?[ap]m' "$1" | head -1 | sed -E 's/resets //I; s/ //g' | tr 'APM' 'apm')"
  [ -n "$t" ] || { echo 1800; return; }
  case "$t" in *:*) ;; *) t="${t%??}:00${t: -2}" ;; esac
  now=$(date +%s)
  target=$(date -j -f "%I:%M%p" "$t" +%s 2>/dev/null || date -d "$t" +%s 2>/dev/null) || { echo 1800; return; }
  [ "$target" -le "$now" ] && target=$((target + 86400))
  echo $((target - now + 120))   # 2 minutes of margin
}

run_claude() {  # $1 = prompt, $2 = allowed tools, $3 = log file, $4 = model
  local args=(-p "$1" --permission-mode acceptEdits --allowedTools "$2" --output-format text)
  [ -n "${4:-}" ] && args+=(--model "$4")
  local waits=0 rc wait_s
  while :; do
    # shellcheck disable=SC2086
    "$CLAUDE_BIN" "${args[@]}" $CLAUDE_FLAGS >"$3" 2>&1
    rc=$?
    # Usage limit: wait for the reset and try the SAME call again (does not use up an attempt)
    if head -3 "$3" | grep -qiE 'hit your .*limit|usage limit|rate limit'; then
      if [ "$WAIT_ON_LIMIT" -eq 1 ] && [ "$waits" -lt 3 ]; then
        wait_s=$(seconds_until_reset "$3"); waits=$((waits + 1))
        bad "Usage limit hit: $(head -1 "$3")"
        note "Waiting $((wait_s / 60)) min for the reset, then continuing on its own ($(date '+%H:%M') now)"
        sleep "$wait_s"; continue
      fi
      bad "Usage limit hit: $(head -1 "$3")"
      note "Rerun after the reset: orchestrator/run.sh (passed sections are kept)"
      exit 1
    fi
    # Login/credit problems are not the worker's fault: stop instead of retrying
    if head -3 "$3" | grep -qiE 'failed to authenticate|oauth session expired|invalid api key|please run /login|credit balance'; then
      bad "Claude CLI problem: $(head -1 "$3")"
      note "Log in again (run 'claude' once), then rerun: orchestrator/run.sh"
      exit 1
    fi
    return $rc
  done
}

worker_prompt() {  # $1 = section, $2 = try, $3 = feedback file
  local n="$1" nn; nn=$(printf '%02d' "$1")
  cat <<EOF
You are a WORKER agent on the AmaziWatch project (repo: $ROOT).
You are doing Part 2, Section $n: $(section_title "$n").

SAVE USAGE (we run on a limited plan), read only what you need:
- Your task is below, so do NOT read PROMPTS.md. Read README.md Part 2 only (skip Part 1) and DATA.md only if
  your task mentions it.
- Earlier sections' results are summarised in .orchestrator/reports/*.md: read those (short) instead of
  re-reading earlier code. Use the tables in data/jica/*.csv instead of the JICA PDF. Open the PDF only for a
  specific page your task names, a few pages at a time, never the whole document.
- Don't print big files or long command output: use head, wc and short summaries.
- Reuse what already exists for this section; extend it rather than starting over.
Use the project Python: $ROOT/.venv/bin/python (add any new packages to requirements.txt and install them).

SHARED RULES:
$(shared_rules)

YOUR TASK:
$(section_prompt "$n")

ORCHESTRATOR REQUIREMENTS (the run fails without these):
1. Write orchestrator/steps/$nn.sh: a bash script that regenerates ALL of this section's outputs from
   scratch using .venv/bin/python, exits non-zero on failure, and finishes on its own
   (never start a server or wait for input). Make it executable.
2. Write orchestrator/outputs/$nn.txt: one repo-relative path per line for every output file or folder
   this section produces.
3. Write .orchestrator/reports/$nn.md: what you did, what you assumed (vs what came from WASAC/JICA),
   how you checked it, and any open questions for the team. Short and in plain English.
4. Check your own work against every task and the "Done when" line before you finish.
5. Do NOT git commit or git push. Do NOT print, log or save individual WASAC records anywhere tracked by git.
EOF
  if [ -s "$3" ]; then
    cat <<EOF

THIS IS ATTEMPT $2. THE PREVIOUS ATTEMPT FAILED REVIEW. The work is already on disk: do NOT redo it.
Read .orchestrator/reports/$(printf '%02d' "$1").md, then fix only these problems and update the report:
$(cat "$3")
EOF
  fi
}

verifier_prompt() {  # $1 = section
  local n="$1" nn; nn=$(printf '%02d' "$1")
  cat <<EOF
$(cat "$ORCH/verifier.md")

PROJECT: $ROOT  (use $ROOT/.venv/bin/python to run things)
SECTION UNDER REVIEW: $n. $(section_title "$n")

SHARED RULES:
$(shared_rules)

THE SECTION'S TASK (judge against every numbered item and the "Done when" line):
$(section_prompt "$n")

Worker's report: .orchestrator/reports/$nn.md
Worker's outputs list: orchestrator/outputs/$nn.txt
Worker's rerun script: orchestrator/steps/$nn.sh (the orchestrator already ran it successfully; its log is
.orchestrator/logs/$nn-step.log, so do NOT rerun it or any long simulation yourself)

SAVE USAGE: start from the report and the step log, then spot-check files with head, wc or a few lines of
pandas. Don't read whole large files, the JICA PDF (except one specific page to check a number) or PROMPTS.md.
EOF
}

# ---------------------------------------------------------------- automatic checks
run_checks() {  # $1 = section; prints problems; returns 0 if all pass
  local n="$1" nn fail=0; nn=$(printf '%02d' "$1")
  bash "$ORCH/checks/common.sh" "$nn" || fail=1
  if [ -f "$ORCH/checks/$nn.sh" ]; then bash "$ORCH/checks/$nn.sh" || fail=1; fi
  return $fail
}

# ---------------------------------------------------------------- one section
do_section() {
  local n="$1" nn try verdict_line pass; nn=$(printf '%02d' "$1")
  local fb="$STATE/feedback/$nn.txt"
  say "Section $n: $(section_title "$n")"

  if [ -f "$STATE/done/$nn" ] && [ "$FORCE" -eq 0 ]; then ok "already passed (use --force to redo)"; return 0; fi
  if [ -z "$(section_prompt "$n")" ]; then bad "no prompt found for section $n in PROMPTS.md"; return 1; fi

  if [ "$DRY" -eq 1 ]; then
    echo "----- WORKER PROMPT -----"; worker_prompt "$n" 1 /dev/null
    echo "----- VERIFIER PROMPT (first lines) -----"; verifier_prompt "$n" | head -15
    return 0
  fi

  : >"$fb"
  for try in $(seq 1 "$MAX_TRIES"); do
    note "attempt $try/$MAX_TRIES: worker running (log: .orchestrator/logs/$nn-worker-$try.log)"
    run_claude "$(worker_prompt "$n" "$try" "$fb")" "Read,Edit,Write,Bash,Glob,Grep" \
      "$STATE/logs/$nn-worker-$try.log" "$WORKER_MODEL" || bad "worker exited with an error (see log)"

    note "automatic checks"
    if ! run_checks "$n" >"$STATE/logs/$nn-checks-$try.log" 2>&1; then
      bad "automatic checks failed"; sed 's/^/      /' "$STATE/logs/$nn-checks-$try.log" | tail -20
      { echo "Automatic checks failed:"; cat "$STATE/logs/$nn-checks-$try.log"; } >"$fb"
      continue
    fi
    ok "automatic checks passed"

    note "verifier reviewing (log: .orchestrator/logs/$nn-verifier-$try.log)"
    run_claude "$(verifier_prompt "$n")" "Read,Glob,Grep,Bash" "$STATE/logs/$nn-verifier-$try.log" "$VERIFIER_MODEL"
    verdict_line="$(grep -E '^VERDICT_JSON:' "$STATE/logs/$nn-verifier-$try.log" | tail -1 | sed 's/^VERDICT_JSON://')"
    pass="$(printf '%s' "$verdict_line" | "$ROOT/.venv/bin/python" -c 'import sys,json
try: print("yes" if json.load(sys.stdin).get("pass") is True else "no")
except Exception: print("bad")')"

    if [ "$pass" = "yes" ]; then
      printf '%s\n' "$verdict_line" >"$STATE/reports/$nn-verdict.json"
      ok "verifier: PASS"
      date >"$STATE/done/$nn"
      if [ "$COMMIT" -eq 1 ]; then
        git add -A && git commit -q -m "Part 2 section $n: $(section_title "$n")" && ok "local commit made (not pushed)"
      fi
      return 0
    elif [ "$pass" = "bad" ]; then
      bad "verifier gave no readable verdict; retrying"
      echo "The verifier could not complete a review last time. Make sure all outputs exist and are documented." >"$fb"
    else
      bad "verifier: FAIL"
      printf '%s' "$verdict_line" | "$ROOT/.venv/bin/python" -c 'import sys,json
v=json.load(sys.stdin)
for i in v.get("issues",[]): print("      -", i)'
      printf '%s' "$verdict_line" | "$ROOT/.venv/bin/python" -c 'import sys,json
v=json.load(sys.stdin); print("Reviewer issues to fix:"); [print("-",i) for i in v.get("issues",[])]' >"$fb"
    fi
  done

  bad "Section $n did not pass after $MAX_TRIES attempts. Stopping so a human can look."
  note "Problems: .orchestrator/feedback/$nn.txt   Logs: .orchestrator/logs/"
  note "Fix or adjust, then rerun:  orchestrator/run.sh --only $n"
  return 1
}

human_review() {  # $1 = section
  local nn; nn=$(printf '%02d' "$1")
  case " $REVIEW_AFTER " in *" $1 "*) ;; *) return 0 ;; esac
  [ "$PAUSE" -eq 1 ] && [ "$DRY" -eq 0 ] || return 0
  say "Human check needed after section $1"
  note "Read .orchestrator/reports/$nn.md and the outputs in orchestrator/outputs/$nn.txt."
  [ "$1" = "1" ] && note "Most important: check data/jica/area_to_zone.csv (which WASAC area belongs to which zone)."
  [ "$1" = "2" ] && note "Most important: check docs/kigali_network.md (does the network look like the JICA maps?)."
  if [ -t 0 ]; then
    printf '    Continue to the next section? [y/N] '; read -r ans
    [ "$ans" = "y" ] || [ "$ans" = "Y" ] || { note "Stopped. Rerun with --from $(( $1 + 1 )) when ready."; exit 0; }
  else
    note "Not running in a terminal, so stopping here. Rerun with --from $(( $1 + 1 )) when ready."; exit 0
  fi
}

# ---------------------------------------------------------------- main
setup
for n in $SECTIONS; do
  if [ -n "$ONLY" ]; then [ "$n" = "$ONLY" ] || continue
  else [ "$n" -ge "$FROM" ] || continue; fi
  do_section "$n" || exit 1
  [ -n "$ONLY" ] || human_review "$n"
done
say "Finished. Nothing was pushed."
if [ "$DRY" -eq 0 ]; then
  note "Reports: .orchestrator/reports/   Done markers: .orchestrator/done/"
  say "Please check these by hand (the agents had to make judgement calls here)"
  note "1. data/jica/area_to_zone.csv: is each WASAC area in the right zone?"
  note "2. docs/kigali_network.md: does the network match the JICA maps?"
  note "3. 'Open questions' at the end of each .orchestrator/reports/NN.md"
  note "If something is wrong, fix it and rerun from that section, e.g.: orchestrator/run.sh --force --from 2"
fi
