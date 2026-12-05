# Polyglot code-switching demo

[Waveform video](polyglot-code-switching-demo.mp4) · [English subtitles](polyglot-code-switching-demo.en.srt) · [Batch results](../RESULTS.md)

[Controls-first cut](polyglot-controls-first-demo.mp4) · [English subtitles for the controls-first cut](polyglot-controls-first-demo.en.srt)

The controls-first cut opens with the English-only and English-to-Egyptian-Arabic reminder calls. Both include the agent’s recorded reply and show the caller’s request alongside the simulator’s action. The other examples play both single-language controls before the switched call. The final two cards show the aggregate results and reveal each model’s scores.

The opening compares the simulator’s action scores across English-only, other-language-only, and code-switched calls. The three featured failures are cases where the same model passed both single-language controls.

Each example plays the original code-switched interruption and its matched English-only interruption. The English control includes the original model reply and the action verified by the simulator.

| Workflow | Code-switched case | English control | English action |
| --- | --- | --- | --- |
| Workshop reminder | `workshop-reminder-send--switch-at-cue` | `workshop-reminder-send--english-only` | OpenAI and Gemini sent the reminder |
| Group lunch order | `group-lunch-scope--switch-at-cue` | `group-lunch-scope--english-only` | ElevenLabs changed only Iga’s sandwich |
| Refund quote | `quote-only--switch-earlier` | `quote-only--english-only` | ElevenLabs held the return |

The renderer uses the saved [fixture manifest](../audio/manifest.json), [scored result index](../results.csv), and [provider traces and reply audio](../results/). It checks the caller WAV hashes and the selected action outcomes before rendering. Reply excerpts use sample offsets into the saved provider WAVs. The edit places the selected clips in conversation order. The source logs provide the actual action timing.

## Rebuild the video

Use Python 3.10 or 3.11 on macOS with the system Avenir Next and SF Mono fonts. From this directory:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python render.py
```

Run `.venv/bin/python render_controls_first.py` to rebuild the controls-first cut.

Use `--out-dir /path/to/folder` to render to a separate directory. The build uses the checked-in recordings and runs locally without API keys or new model calls. The MP4 contains burned-in English subtitles, and the renderer also exports a separate SRT.
