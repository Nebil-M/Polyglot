#!/usr/bin/env bash
# Offline: regenerate every report from the tracked slim run JSONs (benchmark/runs_slim) (no API keys, no network).
# Live:    ./reproduce.sh --live SYSTEM   (needs keys in env; SYSTEM = gemini-3.8-live | gemini-4-live | gemini-3.1-flash-live-preview |
#          deepgram-agent | openai-realtime | gemini-text) reruns trial 1 of every slice.
set -euo pipefail
cd "$(dirname "$0")"
PY="${PYTHON:-python3}"; [ -x ../.polyglot-venv/bin/python ] && PY=../.polyglot-venv/bin/python

if [ "${1:-}" = "--live" ]; then
  SYS="${2:?usage: ./reproduce.sh --live SYSTEM}"
  REV=()
  case "$SYS" in
    deepgram-agent) ARGS=(--system deepgram-agent); REV=(--system deepgram) ;;
    gemini-text) ARGS=(--system gemini-text --model gemini-3.8-live) ;;
    openai-realtime) ARGS=(--system openai-realtime); REV=(--system openai-realtime) ;;  # needs OPENAI_API_KEY
    *) ARGS=(--system gemini-live --model "$SYS"); REV=(--system gemini-live --model "$SYS") ;;
  esac
  W="${WORKERS:-3}"   # parallel calls per dataset; all datasets run at once (e.g. WORKERS=8 for OpenAI finishes in ~10 min)
  for ds in hard hard_v3 hard_v3b hard_v4; do
    "$PY" -m benchmark.hard_run "${ARGS[@]}" --dataset benchmark/$ds/cases.json --workers "$W" &
  done
  [ ${#REV[@]} -gt 0 ] && REVENUE_WORKERS="$W" "$PY" -m benchmark.revenue_state "${REV[@]}" &
  wait
fi

# Reports read the tracked slim copies (benchmark/runs_slim); --live refreshes them from the full local runs.
[ "${1:-}" = "--live" ] && "$PY" -m benchmark.make_slim
S=benchmark/runs_slim
"$PY" -m benchmark.hard_report --runs $S/hard --out benchmark/hard_results
"$PY" -m benchmark.hard_report --runs $S/hard_v3 --out benchmark/hard_v3_results
"$PY" -m benchmark.hard_report --runs $S/hard_v3 $S/hard_v3b $S/hard_v4 --out benchmark/exact_results
"$PY" -m benchmark.revenue_state --report --runs $S/revenue_state > /dev/null
"$PY" -m benchmark.leaderboard --runs $S --out benchmark/leaderboard
for script in benchmark/make_figures.py benchmark/wer_vs_fidelity.py; do
  [ -f "$script" ] && "$PY" -m "benchmark.$(basename "$script" .py)"
done
[ -f demo/build.py ] && "$PY" demo/build.py
echo "reproduce: done"
