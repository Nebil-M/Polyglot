#!/usr/bin/env bash
# Offline: regenerate every report from the tracked slim run JSONs (benchmark/runs_slim) (no API keys, no network).
# Live:    ./reproduce.sh --live SYSTEM   (needs keys in env; SYSTEM = gemini-3.8-live | gemini-4-live |
#          gemini-3.1-flash-live-preview | deepgram-agent | gemini-text) reruns trial 1 of the exact-value set.
set -euo pipefail
cd "$(dirname "$0")"
PY="${PYTHON:-python3}"; [ -x ../.polyglot-venv/bin/python ] && PY=../.polyglot-venv/bin/python

if [ "${1:-}" = "--live" ]; then
  SYS="${2:?usage: ./reproduce.sh --live SYSTEM}"
  case "$SYS" in
    deepgram-agent|gemini-text) ARGS=(--system "$SYS"); [ "$SYS" = gemini-text ] && ARGS+=(--model gemini-3.8-live) ;;
    *) ARGS=(--system gemini-live --model "$SYS") ;;
  esac
  for ds in hard_v3 hard_v3b hard_v4; do
    "$PY" -m benchmark.hard_run "${ARGS[@]}" --dataset benchmark/$ds/cases.json --workers 3
  done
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
