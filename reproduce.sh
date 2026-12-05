#!/usr/bin/env bash
# Offline: regenerate every report from the tracked slim run JSONs (benchmark/results/runs); no API keys, no network.
# Live:    ./reproduce.sh --live SYSTEM   (keys from .env; SYSTEM = gemini-3.8-live | gemini-4-live | gemini-3.1-flash-live-preview |
#          deepgram-agent | openai-realtime | gemini-text) reruns trial 1 of every slice into benchmark/runs/.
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

if [ "${1:-}" = "--live" ]; then
  SYS="${2:?usage: ./reproduce.sh --live SYSTEM}"
  CRM=()
  case "$SYS" in
    deepgram-agent) ARGS=(--system deepgram-agent); CRM=(--system deepgram) ;;
    gemini-text) ARGS=(--system gemini-text --model gemini-3.8-live) ;;
    openai-realtime) ARGS=(--system openai-realtime); CRM=(--system openai-realtime) ;;  # needs OPENAI_API_KEY
    *) ARGS=(--system gemini-live --model "$SYS"); CRM=(--system gemini-live --model "$SYS") ;;
  esac
  W="${WORKERS:-16}"   # calls in flight per task set; everything below runs at once (~5 min)
  for task in semantic exact; do
    "$PY" -m benchmark.voice_run "${ARGS[@]}" --dataset benchmark/tasks/$task/cases.json --workers "$W" &
  done
  [ ${#CRM[@]} -gt 0 ] && REVENUE_WORKERS="$W" "$PY" -m benchmark.revenue_state "${CRM[@]}" &
  case "$SYS" in  # live interruptions exist for the providers Alex's runner supports
    openai-realtime) LIVE=openai ;; gemini-4-live) LIVE=gemini ;; *) LIVE= ;;
  esac
  [ -n "$LIVE" ] && (cd benchmark/live && PARALLEL=32 "$PY" run.py "$LIVE" --out "rerun/$LIVE" && "$PY" score.py "rerun/$LIVE" --csv "rerun/$LIVE.csv") &
  wait
fi

# Reports read the tracked slim copies (benchmark/results/runs); --live refreshes them from the full local runs.
[ "${1:-}" = "--live" ] && "$PY" -m benchmark.make_slim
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
