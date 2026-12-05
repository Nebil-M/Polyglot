#!/usr/bin/env bash
# ./reproduce.sh            reruns the whole benchmark on every system that has a key in .env, then rebuilds all results.
#                           With no keys it rebuilds every result and figure from the saved runs (offline).
# ./reproduce.sh SYSTEM...  reruns only those systems.
set -euo pipefail
cd "$(dirname "$0")"
[ -f .env ] && { set -a; . ./.env; set +a; }
export SSL_CERT_FILE="${SSL_CERT_FILE:-$(python3 -c 'import certifi;print(certifi.where())' 2>/dev/null || echo /etc/ssl/cert.pem)}"
if [ -n "${PYTHON:-}" ]; then PY="$PYTHON"
elif [ -x ../.polyglot-venv/bin/python ]; then PY=../.polyglot-venv/bin/python
else
  [ -x .venv/bin/python ] || { python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt; }
  PY=.venv/bin/python
fi
case "$PY" in */*) PY="$(cd "$(dirname "$PY")" && pwd)/$(basename "$PY")" ;; esac

run_system() {  # one system: core tasks (both sets), deal tasks and live interruptions, all in parallel
  local SYS="$1" W CRM=() LIVE=
  case "$SYS" in
    deepgram-agent)  ARGS=(--system deepgram-agent); CRM=(--system deepgram); W=16 ;;
    openai-realtime) ARGS=(--system openai-realtime); CRM=(--system openai-realtime); W=16; LIVE=openai ;;
    gemini-text)     ARGS=(--system gemini-text --model gemini-3.8-live); W=8 ;;
    *)               ARGS=(--system gemini-live --model "$SYS"); CRM=(--system gemini-live --model "$SYS"); W=4
                     [ "$SYS" = gemini-4-live ] && LIVE=gemini ;;
  esac
  W="${WORKERS:-$W}"
  for task in semantic exact; do
    "$PY" -m benchmark.voice_run "${ARGS[@]}" --dataset benchmark/tasks/$task/cases.json --workers "$W" &
  done
  [ ${#CRM[@]} -gt 0 ] && REVENUE_WORKERS="$W" "$PY" -m benchmark.revenue_state "${CRM[@]}" &
  [ -n "$LIVE" ] && (cd benchmark/live && PARALLEL=32 "$PY" run.py "$LIVE" --out "rerun/$LIVE" && "$PY" score.py "rerun/$LIVE" --csv "rerun/$LIVE.csv") &
  wait
}

SYSTEMS=("$@")
if [ ${#SYSTEMS[@]} -eq 0 ]; then
  [ -n "${OPENAI_API_KEY:-}" ] && SYSTEMS+=(openai-realtime)
  [ -n "${DEEPGRAM_API_KEY:-}" ] && SYSTEMS+=(deepgram-agent)
  [ -n "${GEMINI_API_KEY:-}${GEMINI_API_KEYS:-}" ] && SYSTEMS+=(gemini-3.1-flash-live-preview gemini-4-live gemini-3.8-live gemini-text)
fi
LIVE_RUN=0
if [ ${#SYSTEMS[@]} -gt 0 ]; then
  LIVE_RUN=1
  echo "rerunning: ${SYSTEMS[*]}"
  for sys in "${SYSTEMS[@]}"; do run_system "$sys" & done
  wait
else
  echo "no keys in .env: rebuilding all results from the saved runs"
fi

# Reports read the tracked slim copies (benchmark/results/runs); --live refreshes them from the full local runs.
[ "$LIVE_RUN" = 1 ] && "$PY" -m benchmark.make_slim
S=benchmark/results/runs
"$PY" -m benchmark.voice_report --runs $S/semantic --out benchmark/results/semantic
"$PY" -m benchmark.voice_report --runs $S/exact --out benchmark/results/exact
"$PY" -m benchmark.revenue_state --report --runs $S/crm > /dev/null
"$PY" -m benchmark.leaderboard --runs $S --out benchmark/results
for script in benchmark/make_figures.py benchmark/wer_vs_fidelity.py; do
  [ -f "$script" ] && "$PY" -m "benchmark.$(basename "$script" .py)"
done
[ -f demo/build.py ] && "$PY" demo/build.py || true
echo "reproduce: done"
