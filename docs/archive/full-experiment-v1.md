# Full benchmark protocol

The complete protocol runs all 40 paired scenarios (80 live conversations),
across four task domains and three language-pair groups. The frozen dataset
contains 105 distinct caller utterances; repeated/shared turns are reused
byte-for-byte. It evaluates captured client-tool handoffs, not prose judged
by another model.

```sh
python3 -m pip install -r benchmark/requirements-eleven.txt
export ELEVENLABS_API_KEY=...
python3 -m benchmark.full_run --workers 8 --min-credits 15000
python3 -m benchmark.analyze_full
```

The run validates the complete audio manifest, freezes dataset, target
annotation, audio and replay code hashes, and captures effective agent model
configuration. It randomizes case order with seed 20261205 and alternates
which condition goes first. Each pair runs on a single worker; up to eight
pairs run concurrently. Successful conditions are checkpointed and never
rerun on resume; technical attempts are separately recorded and retried.
The runner checks credits between waves and stops at its reserve; check
your subscription and available call concurrency before launching. Use
a different output directory if any frozen component changes.

The output is not a model leaderboard. Exact switch-target fields, full
handoff fields, action selection, critical gates, per-slice paired deltas,
discordant transitions, and ASR diagnostics are distinct metrics. The
standalone Scribe v2 baseline transcribes the same switch-turn WAVs. The
analysis clusters the intentionally repeated revenue templates by scenario,
and reports a descriptive cluster-bootstrap sensitivity interval.

The data remains draft synthetic speech. Training/test split, bilingual
adjudication, proper-name spelling, Amharic and intra-turn variants should
be addressed before making population-level claims.
