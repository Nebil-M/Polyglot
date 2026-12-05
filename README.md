# Polyglot
Eval framework for voice-first models under code-switching, mixed grammar and noisy speech, across sales, support, negotiation and meeting tasks.

## Live action evaluation

The [three-model batch](pilots/live-batch/README.md) includes matched caller WAVs, model recordings, service traces, and [scored results](pilots/live-batch/RESULTS.md). Reproduce the saved scores from the repository root.

```sh
python3 pilots/live-batch/score.py --csv verified-results.csv
```
