# Polyglot — multilingual revenue fidelity

**Question:** Can a voice-first agent preserve commercial intent across a language
switch, including late corrections, uncertainty, and unresolved conflicts?

This expands the original Polish-English scheduling pilot without changing it.
It is inspired by [RevenueBench](https://revenueagentbench.com/)'s outcome grading
and critical-error gate, but uses new fictional spoken conversations rather than
its tasks. It is a proposal and runnable pilot, not a completed leaderboard.

## Cases

12 matched pairs (24 calls): Arabic-English, French-English and Polish-English,
crossed with four phenomena: detail capture, correction, conditional budget,
and conflicting product preferences. The scripts are draft translations; bilingual
team members must approve wording and reference answers before recording.
Amharic is deliberately not included until a speaker can author/review cases.
The four scenario templates repeat across language pairs; do not treat those as
12 independent business scenarios or infer population-level performance.

- `cases.json`: the paired scripts and expected sales handoffs.
- `make_cases.py`: reproducible dataset generator.
- `eval.py`: audio adapters, deterministic grading, paired analysis.
- `test_eval.py`: hermetic tests, including mocked provider calls.

```bash
# from the repo root
python3 -m unittest discover -s benchmark/revenue -t . -v
python3 -m benchmark.revenue.eval --help
```

## Record

Open `cases.json`. Each dialogue contains separate seller/buyer turns. Record
both variants with the same bilingual buyer and same seller, using the same
equipment, pace, session, and background noise. Only the fourth turn differs
between variants. Preserve its conversational meaning and the English control's
correction/hedge. Save PCM WAV files as `audio/<case-id>/english.wav` and
`audio/<case-id>/mixed.wav`. Use team-created and consented fictional calls only.
Audio is ignored by Git by default. Ask two bilingual reviewers to score the
spoken meaning independently before seeing the key; reconcile disagreements.

## Run one pair first

Set `OPENAI_API_KEY` in your environment. Set `ELEVENLABS_API_KEY` for the cascade or
spoken output. Choose models and voice from your available account; do not commit keys.

```bash
# Audio-native understanding, structured sales output (not a speech-output score)
python3 eval.py --mode native --model gpt-audio-1.5 --case pl-en-correction

# ElevenLabs Scribe -> text LLM -> deterministic sales handoff;
# use an available OpenAI text model ID for --model
python3 eval.py --mode cascade --model YOUR_TEXT_MODEL --case pl-en-correction

# Optional ElevenLabs synthesis of the predicted handoff, for listening/demo.
python3 eval.py --mode cascade --model YOUR_TEXT_MODEL --case ar-en-conditional --voice-id YOUR_VOICE_ID

# Script-text diagnostic; not an audio evaluation
python3 eval.py --mode text --model YOUR_TEXT_MODEL --case pl-en-correction
```

Repeat `--case` to select cases, omit to run all, and use `--trials 3` for repeats.
Each call runs independently; order reverses between trials. The runner never
passes the expected answer to the model. It records audio hashes, actual model
and timings, raw predictions, scores, and (cascade) the ASR transcript.
The output is an internal simulated CRM handoff, not a real account update.
No actual seller/customer communications or sales actions are performed.

## Scoring and interpretation

The six expected fields are company, seats, budget USD, budget approval status,
product, and next action. Distinguish omission from incorrect values; null is
valid for an unresolved product, not a missing key. Each correct field earns
1/6 raw score. Wrong or missing revenue-critical fields (quantity, amount,
approval, product, next action) zero the gated score. Also report all-pass rate
and mean paired English-minus-mixed gated score. Technical failures are counted
separately and their incomplete pairs excluded from paired averages; disclose
coverage so failures are not hidden. Malformed model JSON is a scored failure.

Compare conditions **within each configuration**; the cascade vs native
difference also includes different models and architectures. The text diagnostic
can help identify whether the failure originates in speech recognition or later
inference, but does not establish causation. The TTS rendering is a demonstration
of the predicted handoff, not an evaluation of the spoken output. If live
interaction is added, measure clarification choice and final tool state rather
than claiming this prerecorded pilot tests live conversation.

Relevant docs:
- [ElevenLabs Scribe](https://elevenlabs.io/docs/api-reference/speech-to-text/convert)
- [ElevenLabs TTS](https://elevenlabs.io/docs/api-reference/text-to-speech/convert)
- [OpenAI audio chat](https://developers.openai.com/api/docs/guides/audio-chat-completions)

Live provider requests require credentials and recordings; unit tests use mocks.
