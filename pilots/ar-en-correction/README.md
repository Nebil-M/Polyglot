# Egyptian Arabic–English correction pilot

This pair uses the [same hospital appointment scenario and English control](../pl-en-correction/calls.md) as the Polish–English pilot. Only the correction changes. The caller briefly switches to conversational Egyptian Arabic to say “No, wait, it says neurology here.” The receptionist never repeats the department, so the correction has to come from the caller’s words.

## Run the synthetic pair

The [Arabic–English call](synthetic/mixed.wav) and [all-English call](synthetic/english.wav) were generated with Eleven v4. Both use Roger for the receptionist and Walaa Sarhan for the caller. The two generations share the script except for the correction. Speaking pace and emphasis may vary between takes.

From the repo root, run either command with the corresponding provider key. The [shared runner](../pl-en-correction/README.md) uses the original [ElevenLabs follow-up WAV](../pl-en-correction/audio/follow-up.wav) for both calls.

```sh
python3 pilots/pl-en-correction/run.py --audio-dir pilots/ar-en-correction/synthetic --output-dir pilots/ar-en-correction/results/synthetic --provider openai
python3 pilots/pl-en-correction/run.py --audio-dir pilots/ar-en-correction/synthetic --output-dir pilots/ar-en-correction/results/synthetic --provider gemini
```

## Validate the audio and record a human pair

1. Have an Egyptian Arabic–English listener hear the mixed call before reading the script. Ask what the caller first said and what department the caller ultimately meant. Confirm the correction is clear and the switch sounds natural.
2. Use the [call scripts](calls.md) to record `audio/mixed.wav` and `audio/english.wav` with the same two speakers across the pair. Export as 16 kHz mono, 16-bit PCM WAV. In the commands above, change the input folder from `synthetic` to `audio` and the output folder from `results/synthetic` to `results/human`.
3. Use the [answer key](calls.md#answer-key-for-both-calls) to grade the spoken answers. This pair checks one Egyptian Arabic correction. Report the synthetic and human results separately.
