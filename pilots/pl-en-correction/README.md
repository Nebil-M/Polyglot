# Polish–English correction pilot

Can a speech model recover the corrected department when a caller switches to Polish mid-sentence? Both calls have the same expected answer. The caller corrects cardiology to neurology once, and the receptionist’s later lines leave the correction for the model to interpret.

## Run the pair

1. Record the two [call scripts](calls.md) as `audio/mixed.wav` and `audio/english.wav`. For the two-provider comparison, export both as 16 kHz mono, 16-bit PCM WAV. Both speakers should be audible on each recording. Check the Polish phrasing with a bilingual speaker.
2. Use the checked-in [`audio/follow-up.wav`](audio/follow-up.wav) for both calls and providers. It is a 16 kHz PCM copy of the [original ElevenLabs export](audio/follow-up.mp3) using Eleven v4 and the Roger voice. The [spoken questions](followup.txt) are in English. Keep this recording fixed across runs.
3. Set `OPENAI_API_KEY` and `GEMINI_API_KEY` for the providers you plan to run. Install the optional Gemini SDK with `python3 -m pip install google-genai`, then run from the repo root.

   ```sh
   python3 pilots/pl-en-correction/run.py --provider openai
   python3 pilots/pl-en-correction/run.py --provider gemini
   ```

Each provider receives the complete call followed by the same question audio, with no transcripts. OpenAI defaults to `gpt-audio-1.5` and gets two WAV parts in a fresh Chat Completions request. Gemini defaults to `gemini-4-live` and gets the PCM samples from those WAVs in one explicitly bounded Live turn with a half-second pause between clips. Compare the answers for comprehension. The adapters use different turn and transport mechanics. [OpenAI audio API guide](https://developers.openai.com/api/docs/guides/audio-chat-completions) · [Gemini Live API guide](https://aistudio.google.com/docs/live-api/capabilities)

Listen to `mixed/answer.wav` and `english/answer.wav` under each new `results/run-*` directory. Use the [answer key](calls.md#answer-key-for-both-calls) to mark the corrected department first, then the other facts. A provider transcript, when supplied, is saved alongside the audio. `run.json` records the provider, model, and SHA-256 hashes of the shared follow-up and both calls so you can check that two runs used the same fixtures. `--model`, `--audio-dir`, and `--output-dir` let you override the model and paths.

## What we borrowed from other benchmarks

- **Audio MultiChallenge** uses recorded human speech, fixed history, and separate checks on the final answer. We keep the receptionist’s lines fixed, score the final spoken answer, and mark the caller, department, task, and availability separately. [Audio MultiChallenge](https://labs.scale.com/leaderboard/audiomc)
- **CoSE-E** compares code-switched speech with matched monolingual versions and checks whether task-critical information survives. We keep the medical department and correction structure equivalent, and ask two bilingual listeners to answer independently before seeing the key. Have them hear the variants in opposite orders. [CoSE-E](https://aclanthology.org/2026.salma-1.11/)
- **Omnilingua-AudioMC** uses parallel audio and text inputs and compares changes on individual conversations. Compare whether both calls recover neurology, only one does, or neither does. If a miss needs investigation, try the same dialogue as a human-checked transcript that preserves the false start and correction. [Omnilingua-AudioMC](https://arxiv.org/abs/2611.04390)

This pair checks one English-to-Polish correction under recorded conditions. More speakers and scenarios would be needed to estimate a broader effect. A later non-cognate correction would help test whether the model understood Polish beyond recognizing a word like *neurologia*.
