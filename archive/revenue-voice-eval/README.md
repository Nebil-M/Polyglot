# Multi-domain evaluation suite

Polyglot evaluates semantic fidelity: whether agents recover the intended state
of a real-world spoken task, including corrections, uncertain values and
unresolved conflicts, and select an appropriate next action.

## Dataset: v0.2-draft

| Domain | Paired scenarios | Focus |
| --- | ---: | --- |
| Revenue & sales | 16 | Lead handoff, seat counts, approved vs pending budgets, product conflicts |
| Healthcare administration | 8 | Scheduling, identity, appointment changes, availability |
| Customer support | 8 | Order identity, item changes, refund/replacement intent |
| Workplace productivity | 8 | Action items, ownership, deadlines, commitments |
| Total | 40 | 80 conversation scripts |

There are 32 distinct scenario templates across three language-pair groups
(Arabic–English, French–English and Polish–English), with the four original
revenue templates repeated across three pairs. All 40 pairs are DRAFT,
pending bilingual review, recording and reference-label adjudication.
Amharic is reserved for Nebil's native-speaker contributions. Healthcare tasks
are fictional and administrative only. No live booking, email, CRM changes,
payments or other external actions are performed. The original hospital pilot
and revenue-only runner remain runnable in their existing directories.

## Workflow (from repository root)

```bash
python3 -m unittest benchmark.test_benchmark -v
(cd revenue && python3 -m unittest -v)
python3 -m benchmark.run --list
python3 -m benchmark.run --domain revenue --export-scripts /tmp/polyglot-scripts
```

Record the English and mixed versions with the same bilingual speaker(s),
equipment, delivery and background conditions. Keep the correction/uncertainty
in both conditions. Human-review each translated turn and the reference key
before recording. Exported scripts have no answer keys or hints. Save WAVs under
`benchmark/audio/<case-id>/<english|mixed>.wav`. Use fictional, consented audio.

Set `OPENAI_API_KEY` and, for ElevenLabs paths, `ELEVENLABS_API_KEY`. Use model
and voice IDs that your accounts can access. Start with one pair:

```bash
python3 -m benchmark.run --mode native --model gpt-audio-1.5 --case revenue-pl-en-correction
python3 -m benchmark.run --mode cascade --model YOUR_TEXT_MODEL --case revenue-pl-en-correction --voice-id YOUR_ELEVENLABS_VOICE_ID
python3 -m benchmark.run --mode text --model YOUR_TEXT_MODEL --case revenue-pl-en-correction
```

Add `--domain revenue` for the dedicated Revenue slice, or select all domains
by omitting filters. `--domain`, `--language` and `--case` are repeatable.
Use `--trials 3` to measure repeatability. Start small to conserve API credits.
Native mode consumes audio directly and returns a structured handoff; cascade
uses ElevenLabs Scribe and a text LLM, with optional ElevenLabs TTS rendering.
Text mode is a diagnostic, **not** a scored voice run. TTS is a rendering of
actual predicted fields, not a measured native spoken-answer capability.
The original fixed spoken-answer pilot remains complementary.

## Scoring

Each domain has its own declared output schema and policy. Outputs are checked
against exact reference values, using case-insensitive string comparison and
strict integer/null checks. A missing/null distinction matters. A critical
wrong or omitted field zeros the gated score. A strict all-pass requires all
expected values and no unexpected fields. Report raw and gated scores separately.

The summary breaks out overall results and results by domain (including Revenue),
language pair and semantic phenomenon. Each group reports paired scores for
English vs mixed, paired gated drop, all-pass rates, mixed-only failures and
technical failure counts. Failed technical calls are excluded from paired
averages and disclosed in coverage counts. Every run retains the dataset hash,
actual provider model, raw response, parsed handoff, field checks and (where
available) input hash, ASR transcript and timing. No expected answers are sent to
the model; scoring happens locally.

This is a **prerecorded comprehension + structured action-intent evaluation**,
not a live dialogue or tool-execution benchmark. For a live extension, measure
clarification questions and final simulated tool state as a separate condition.
Compare matched pairs within each configuration; comparisons across native and
cascade configurations conflate model and architecture. Small, partly repeated
draft scenarios cannot support general population claims.

No model performance results are claimed until live inference is actually run.
