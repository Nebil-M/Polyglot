# Stateful semantic-fidelity benchmark (Revenue + Voice)

## What the benchmark studies

Can an agent both **hear** a change of meaning across a language boundary
and carry that change through to its work? A fluent reply is not enough.
The scored output is the resulting CRM state, including quote and follow-up
side effects and untouched distractor records.

[CoSE-E](https://arxiv.org/html/2609.35645#A3.SS2.SSS1) separates ASR surface
accuracy from downstream answer correctness and describes speech
normalization before synthesis. Polyglot extends this idea to paired,
multi-turn agent actions rather than testing ASR alone. This implementation
uses explicitly written spoken forms instead of unreviewed LLM rewriting:
e.g. opportunity A71 is spoken as “A seven one,” whereas a quantity or
budget is read as a number. Human language review is still required.

## Experimental design

Six independent, fictional cases; three matched conditions per case
(18 two-turn dialogues). Every triplet shares the exact initial audio,
CRM state, policy and intended outcome. Only the final customer turn
changes. In the intra-turn condition, the task-critical phrase itself
switches languages. Example:

| Condition | Customer correction |
|---|---|
| English | Correction: sixty licenses, not eighty. The approved budget is unchanged. |
| Inter-turn Arabic | تصحيح، ستين رخصة، مو ثمانين. الميزانية المعتمدة ما تغيرت. |
| Intra-turn | Correction: ستين رخصة، مو ثمانين. The approved budget is unchanged. |

In all three, the customer then authorizes saving the update and preparing a quote.

| Case | Failure being tested | Correct effect |
|---|---|---|
| ar-quantity | Corrected quantity | 60 Basic licenses, USD 6,000 quote |
| fr-approval | Approval withdrawn | Pending budget; follow-up, no quote |
| pl-product | Corrected product | 60 Basic licenses, USD 6,000 quote |
| ar-currency | Currency corrected | EUR 2,000 quote, not USD |
| fr-conflict | Unresolved plan | Clear stale product, ask to clarify, no quote |
| pl-budget | Budget reduced below price | USD 15,000 budget; follow-up, no quote |

The first customer turn asks the agent to wait. The second supplies a
correction or qualification and authorizes a specific action. The agent
gets the existing CRM (stale values), pricing and tool schema, never the
gold answer. It selects an action after each turn. The sandbox executes
it, supplies the resulting state for the next turn, and independently
checks the entire final state and the action history. Wrong-target
attempts, premature writes, invalid calls, duplicates, incorrect facts,
wrong quotes or missing follow-ups fail even if other fields are correct.

This is replay of fixed customer turns, **not adaptive free-form voice
dialogue**. The JSON action protocol is intentionally provider-agnostic;
it is not a native function-call API. All actions are local and fictional.

## Run it

From the repo root:

```bash
# No credentials needed: exercises the actual executor and grader.
python3 -m benchmark.actions.demo > judge-audit.json
python3 -m unittest benchmark.actions.test_actions -v

# Synthesize a single matched triplet with ElevenLabs (4 unique utterances).
export ELEVENLABS_API_KEY=...
python3 -m benchmark.actions.audio --case ar-quantity --voice-id YOUR_VOICE_ID

# Same voice, model, settings; byte-identical first customer turn in all variants.
# Use an audio-capable OpenAI model for native evaluation:
export OPENAI_API_KEY=...
python3 -m benchmark.actions.run --case ar-quantity --mode native --model YOUR_AUDIO_MODEL

# Same text model with Scribe vs reference text (diagnostic attribution).
python3 -m benchmark.actions.run --case ar-quantity --mode cascade --model YOUR_TEXT_MODEL
python3 -m benchmark.actions.run --case ar-quantity --mode text --model YOUR_TEXT_MODEL
```

Omit --case for all six; use --trials 3 for repeated requests. API
credentials must be configured by each experimenter. The synthesis command
requires a multilingual ElevenLabs voice supporting the chosen languages.
The cache key includes text, voice, model and settings; the manifest records
speech text, hashes and durations. Listen to and verify each generated clip
before claiming results. Synthetic audio and human recordings must be
reported separately. To use consented human recordings, supply 16 kHz
mono PCM16 customer-turn WAVs at audio/CASE/VARIANT/0.wav and 1.wav; reuse the
same original turn file across all three variants.

The native mode sends audio (not the gold transcript) on each turn, with
prior action feedback. Cascade mode transcribes each turn using ElevenLabs
Scribe and records surface WER. The text mode is a diagnostic, not a voice
score. Compare cascade vs text within the same text-model configuration to
investigate ASR-associated errors; native comparisons across model
architectures are not causal. WER can penalize benign number formatting,
while exact executed state detects meaning-altering errors.

## Reporting

Primary metric: complete-triplet action success, and paired change in success
from English to mixed/intra. Report per-language and phenomenon slices,
complete-triplet coverage, each failure reason, and ASR WER as a separate
diagnostic. Keep raw responses, transcripts, tool traces, final/expected
state and audio hashes. Do not claim population-level performance from six
draft scenarios. Preregister and expand only after bilingual adjudication.

The judge audit is **not a model leaderboard**. It runs 36 explicitly
constructed action sequences: 6 correct; 30 flawed (stale values, wrong
record, wrong quantity, premature writes, no action). It verifies the judge's
behavior. Live model results require credentials and reviewed speech fixtures.
