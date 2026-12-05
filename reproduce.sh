#!/usr/bin/env bash
# Offline: regenerate every report from the tracked slim run JSONs (benchmark/results/runs); no API keys, no network.
# Live:    ./reproduce.sh --live SYSTEM   (needs keys in env; SYSTEM = gemini-3.8-live | gemini-4-live | gemini-3.1-flash-live-preview |
#          deepgram-agent | openai-realtime | gemini-text) reruns trial 1 of every slice into benchmark/runs/.
set -euo pipefail
cd "$(dirname "$0")"
PY="${PYTHON:-python3}"; [ -x ../.polyglot-venv/bin/python ] && PY=../.polyglot-venv/bin/python

if [ "${1:-}" = "--live" ]; then
  SYS="${2:?usage: ./reproduce.sh --live SYSTEM}"
  CRM=()
  case "$SYS" in
    deepgram-agent) ARGS=(--system deepgram-agent); CRM=(--system deepgram) ;;
    gemini-text) ARGS=(--system gemini-text --model gemini-3.8-live) ;;
    openai-realtime) ARGS=(--system openai-realtime); CRM=(--system openai-realtime) ;;  # needs OPENAI_API_KEY
    *) ARGS=(--system gemini-live --model "$SYS"); CRM=(--system gemini-live --model "$SYS") ;;
  esac
  for task in semantic exact; do
    "$PY" -m benchmark.voice_run "${ARGS[@]}" --dataset benchmark/tasks/$task/cases.json --workers 3
  done
  [ ${#CRM[@]} -gt 0 ] && "$PY" -m benchmark.revenue_state "${CRM[@]}"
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
