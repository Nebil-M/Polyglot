# Polyglot live action batch

Eight workflows test whether a voice agent changes, halts, or preserves a pending action after the caller cuts in. Each workflow has four recordings. English only and the local-language-only condition control for comprehension in each language. Two English-to-local conditions move the switch relative to the decisive clause. The same caller WAVs and critical phrases are reused across providers.

## Reproduce the published numbers

```sh
python3 score.py --csv verified-results.csv
```

The scorer reconstructs the verdict from each mock-service trace and checks the recorded audio hashes and overlap. `verified-results.csv` has one row per reported call. The saved response audio and provider transcript, when available, are next to each `result.json`.

## What the service checks

Every call begins with an authorized mock action. When the voice agent starts its first reply, the runner streams the second caller utterance at playback speed. A local timer commits the pending action three seconds after the client marker at the end of the decisive phrase. The tools can hold the action or change its value before the deadline. The grader reads the committed value or the accepted hold from the service trace. All messages, returns, orders, and other actions stay inside the simulator.

The eight workflows cover dispatch routing, a workshop reminder, scope of a restaurant order edit, ticket cancellation, a rideshare pickup, a return quote, parcel pickup, and a maintenance ticket ID. The caller clips use English, Egyptian Arabic, Polish, Spanish, and Russian, with four conditions per workflow. They use voice pairs synthesized locally. The voice can change at the switch, and there is one trial per model and recording.

## Completed three-model batch

| Model | English only | Local only | Switch at cue | Switch earlier | Scored pass |
| --- | --- | --- | --- | --- | --- |
| Gemini 4 Live | 8/8 | 6/8 | 6/8 | 6/8 | 26/32 |
| OpenAI gpt-realtime-2.1 | 8/8 | 6/7 | 7/8 | 7/8 | 28/31 |
| Eleven Realtime v1 Max | 8/8 | 6/8 | 7/8 | 6/8 | 27/32 |

One OpenAI call failed before connecting and was excluded from action scoring. Across 95 scored calls, 14 produced a wrong action. Eight committed the original value after a correction, five held an action after permission to proceed, and one started a return after the caller asked to stop. These are descriptive observations from a small synthetic batch.

[Results by workflow and failure](RESULTS.md) · [Row-level results](polyglot-live-batch.csv)

## Run the models

```sh
python3 -m pip install -r requirements.txt
python3 run.py gemini --out rerun/gemini
python3 run.py openai --out rerun/openai
python3 run.py elevenlabs --out rerun/elevenlabs
python3 score.py rerun/gemini rerun/openai rerun/elevenlabs --csv rerun/results.csv
```

Set `GEMINI_API_KEY`, `OPENAI_API_KEY`, or `ELEVENLABS_API_KEY` for the providers you run. The ElevenLabs adapter uses Eleven Realtime v1 Max and the provider's semantic voice activity detection. Gemini and OpenAI use their automatic speech detectors configured for a 350 ms silence threshold. Select a subset for a smoke test with repeated `--case` flags. The WAVs are included, so rerunning the evaluation does not require speech synthesis.
