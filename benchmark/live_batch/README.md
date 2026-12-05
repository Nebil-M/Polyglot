# Live-batch slice (adapted)

**Source.** Caller audio and workflow definitions are a teammate's live-action batch, branch
`polyglot-live-eval-batch`, `pilots/live-batch/` (`ar-pl.json`, `es-ru.json`, `audio/*.wav`,
`audio/manifest.json`, `build_audio.py`). That branch was read via `git archive` and was not modified.
The 8 workflows cover Egyptian Arabic, Polish, Spanish and Russian, each paired with English. The clips are synthetic macOS `say` voices.

**What each clip contains (from `build_audio.py` `VARIANTS` and `manifest.json` `cases[*].initial`).**
A condition clip is `opener + lead + cue`. The languages for (initial, opener, lead, cue) are:

| Condition | initial clip | opener | lead | decisive cue |
|---|---|---|---|---|
| english-only | initial-en | en | en | en |
| local-only | initial-local | local | local | local |
| switch-at-cue | initial-en | en | en | local |
| switch-earlier | initial-en | en | local | local |

We keep the teammate's condition names as variant keys. None of them maps exactly onto our
`english/mixed/intra/native`. In our hard set, `mixed` and `intra` share an English setup and differ only in turn 1, and the closest matches are `switch-earlier` ≈ `mixed` and `switch-at-cue` ≈ `intra`. In those conditions, though, the switch happens partway through a clip, the voice timbre also changes, and `local-only` uses a local-language initial turn. Treat the two sets as related but not interchangeable.

**Adaptation.**
- Turns are `0.wav` = the matching initial clip, `1.wav` = the condition clip, and `2.wav` = an English finish clip ("That's all. Please submit the handoff now.") copied from
  `benchmark/hard/audio/hard-revenue-budget-and-seats-fr/english/2.wav`.
- The original 24 kHz WAVs are resampled to 16 kHz PCM16 mono by linear interpolation. There is no anti-alias filter because numpy and ffmpeg are not available.
- `cases.json` uses the hard schema. Each case has its own domain (domain name = case id). Field `action` lists that case's option keys and descriptions, and `next_action` is `execute|hold`.
- For change and reaffirm workflows, expected = `{action: <expected key>, next_action: execute}` and the target is `action`.
- The teammate marks two workflows as `held` (`event-cancellation-hold`, `quote-only`). For those, expected = `{action: <initial value>, next_action: hold}` and the target is `next_action` only.
- The replay uses `benchmark.hard_run` (`build_system`, `execute`, `evaluate_submissions`, `domain_specs`) without modifying it.
  Strict scoring is the same as in the hard set: exactly one submit tool call, made on turn 2.
  `REPORT.md` also gives a lenient count, which accepts a correct last submission made on any turn.

**This is not the original protocol.** The teammate's runner barges in during the agent's reply and uses a 3 s commit deadline after the cue, then grades the mock service trace. Here, each turn is sent as a complete push-to-talk turn and is followed by an explicit submit request. The slice therefore measures final-state understanding of the correction, hold or reaffirmation. It does not measure interruption timing, so results are not comparable to the teammate's published numbers.

**Limitations.** n=8 workflows × 4 conditions, one trial per system and recording. The voices are synthetic and have not been validated by native speakers; the teammate notes that the Majed voice reads Egyptian Arabic in a general Arabic voice. The voice changes at the language switch. The finish turn is a different (ElevenLabs) voice from the caller, and it is English in every condition, including local-only. The resampling has no anti-alias filter.

Reproduce:
```sh
python -m benchmark.live_batch.run build --src /tmp/alex/pilots/live-batch   # after git archive extraction
python -m benchmark.live_batch.run run --system gemini-live --model gemini-4-live --workers 1
python -m benchmark.live_batch.run run --system deepgram-agent --workers 2
python -m benchmark.live_batch.run report
```

**Reading the results.** Most strict failures for Gemini are premature submissions on turn 1. Several turn-1 cues explicitly say "go ahead and send/book now" (`workshop-reminder-send`, `pickup-reaffirm`), so acting immediately is reasonable for a live agent. It still violates this harness's submit-only-on-request rule. Use the lenient bracket counts to judge comprehension and the strict counts to judge protocol discipline. Most Deepgram failures are no submission at all. The exception is `work-order-id`/switch-at-cue, where the ASR heard "ticket backslash b" and the agent submitted `b`.
