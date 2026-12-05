# Polyglot Better Voices

[Demo video, matched English controls, and renderer](demo/README.md)

[Model comparison graph and matched-case data](comparison/README.md)

This rerun uses ElevenLabs caller audio for the same eight workflows and four language conditions as the [original batch](../RESULTS.md). The evaluation still checks which simulated action actually commits. Every model receives the same new caller WAVs for each case. The scripts, expected actions, switch placements, and three-second deadline are shared with the original batch.

## Caller voices

Eleven v4 produces the caller audio. Each language pair uses a single ElevenLabs voice ID for its English-only, local-only, and switched recordings. Each phrase is generated once per voice and language, then reused wherever it occurs in a matched condition.

| Pair | Voice |
| --- | --- |
| Egyptian Arabic and English | Haytham |
| Polish and English | Mikołaj |
| Spanish and English | Antonio |
| Russian and English | Arcadays |

The caller tracks are synthetic. Egyptian Arabic text uses Haytham and ElevenLabs' general Arabic language code. The output can vary in accent, delivery, and timing across languages even with a shared voice ID. The original and new batches also differ in the voice technology and voice selection.

[ElevenLabs model documentation](https://elevenlabs.io/docs/overview/models) · [Arabic voices](https://elevenlabs.io/text-to-speech/arabic) · [Polish voices](https://elevenlabs.io/text-to-speech/polish) · [Spanish voices](https://elevenlabs.io/text-to-speech/spanish) · [Russian voices](https://elevenlabs.io/text-to-speech/russian)

## Generate and verify the recordings

From this directory, install `../requirements.txt` and supply a key with ElevenLabs Text to Speech access in `ELEVENLABS_API_KEY`.

```sh
python3 -B build_audio.py --voices voices.json --plan
python3 -B build_audio.py --voices voices.json --max-characters 3000
python3 -B run_batch.py validate
```

The build assembles 32 caller cases in `audio/`. Its manifest records the synthesis requests, caller WAV hashes, and timing of the decisive phrase. The ignored local cache lets an interrupted build reuse generated phrases.

[Spanish return caller](audio/quote-only--local-only.wav) · [Matched English return caller](audio/quote-only--english-only.wav) · [English-to-Egyptian-Arabic reminder caller](audio/workshop-reminder-send--switch-at-cue.wav)

An independent audit reconstructed all 48 WAVs from the 56 ElevenLabs responses and verified their hashes. An offline Whisper Small spot check covered all 16 distinct decisive phrases. For the Egyptian Arabic workshop cue, Whisper Small and Whisper Turbo rendered the word for “reminder” differently from the script. Turbo recovered the send instruction and “now.” A separate Gemini 4 Hydrogen spot check of the full interruption recovered “send the workshop reminder now,” while its English translation interpreted the phrase for Dina as “our.” Dina is named in the preceding English request, which defines the single pending action. These checks used automated transcription.

## Replay and score

Supply `GEMINI_API_KEY`, `OPENAI_API_KEY`, and `ELEVENLABS_AGENTS_API_KEY` for the live runs. The ElevenLabs adapter also accepts `ELEVENLABS_API_KEY` if that key has ElevenAgents access.

```sh
python3 -B run_batch.py run
python3 -B run_batch.py report
```

Select a provider with `--provider gemini`, `--provider openai`, or `--provider elevenlabs`. The runner saves each attempt, including the response audio and mock-service trace, under `results/`. It skips cases already scored on the new fixtures. Use `--retry-technical` to retry unscored attempts, such as a missing interruption overlap. The report preserves the first valid score and counts pending calls separately.
