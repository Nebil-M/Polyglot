# Matched audio pilot

Four fictional tasks, one per domain, synthesized with ElevenLabs Multilingual
v2 using the same voice and settings. The first and last turn are byte-identical
within each pair; only the middle turn switches language. The 24 files contain
13 distinct WAVs. See `audio/manifest.json` for the exact spoken forms, audio
hashes, voice/model and durations. These are draft synthetic audio fixtures,
not verified human speech.

Replay without regenerating audio:

```sh
python3 -m benchmark.eleven_voice --audio-dir benchmark/examples/audio --run \
  --case healthcare-department-ar-en \
  --case support-wrong-item-pl-en \
  --case workplace-tentative-fr-en \
  --case revenue-budget-correction-ar-en
```

[Read the measured pilot report](PILOT.md), [recorded tool-call traces and
scores](pilot_results.json), and [standalone Scribe transcripts](scribe_results.json).
