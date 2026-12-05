# Polyglot

**A benchmark for semantic fidelity in multilingual voice agents performing real-world tasks.**

Fluent speech is not evidence that an agent understood the speaker. Polyglot
measures whether an agent preserves the intended facts, corrections, uncertainty,
and conflicts across language switches and converts them into the correct
real-world task outcome.

[Track alignment and judging criteria](benchmark/TRACK_ALIGNMENT.md) · [Full experiment protocol](benchmark/FULL_EXPERIMENT.md)

## Benchmark

The same task is presented as matched English and multilingual conversations.
The agent must preserve meaning, normalize relevant entities and choose the
correct next action, rather than simply produce fluent speech.

| Domain | Draft pairs | Task |
|---|---:|---|
| Healthcare administration | 8 | Appointment scheduling, patient identity, routing |
| Customer support | 8 | Order corrections, refunds, replacement requests |
| Workplace productivity | 8 | Ownership, deadlines, meeting actions |
| Revenue & sales | 16 | Sales handoffs, licensing, budget and product decisions |
| **Total** | **40** | **80 matched conversations** |

Language pairs: Arabic–English, French–English, Polish–English. The four
semantic phenomena are capture, correction, uncertainty and conflict
(with missing/unknown information as a related grounding challenge).
The dataset is a draft; bilingual review and real-speaker recordings are
needed before generalizable conclusions. Amharic is planned.

## Run the voice benchmark

[**ElevenLabs end-to-end integration**](benchmark/ELEVENLABS.md):
render matched audio, replay a real conversation through ElevenAgents,
capture spoken responses and client-tool submissions, verify the task
handoff with a deterministic judge.

```sh
python3 -m pip install -r benchmark/requirements-eleven.txt
export ELEVENLABS_API_KEY=...   # never commit keys
python3 -m benchmark.eleven_voice --case healthcare-department-ar-en --synthesize --run
```

[Multi-model harness](benchmark/README.md): native audio, ElevenLabs
Scribe + text LLM, and gold-text controls. [Original Polish–English
pilot](pilots/pl-en-correction/README.md): fixed spoken follow-up
and spoken-answer replay with OpenAI and Gemini Live.

## Initial measured pilot

[**Four-domain ElevenLabs pilot**](benchmark/examples/PILOT.md) —
eight completed conversations, reusable audio and real tool-call traces.
Switch-target fidelity was 4/4 English versus 3/4 mixed in this small
exploratory sample. The Arabic healthcare failure is documented alongside
standalone Scribe results; the dataset still needs human language review.

## How we score

- **Switch-target fidelity:** specific fields affected by the language-switch turn.
- **Task success:** all required fields and the action are correct.
- **Semantic fidelity:** exact field-level correctness with critical-error gating.
- **Code-switch penalty:** paired change in score from English to multilingual.
- **Diagnostic controls:** surface transcription errors, gold-text performance,
  spoken responses, and technical-failure coverage reported separately.

Inspired by [CoSE-E](https://arxiv.org/abs/2609.35645), which distinguishes
literal transcription from meaning preservation. Polyglot extends this
direction to multi-turn voice agents completing tasks.

## Revenue extension (one domain, not the whole project)

The [stateful CRM sandbox](benchmark/actions/README.md) additionally tests
actual simulated record updates, quotes and follow-ups under inter-turn and
intra-turn switches. It is a dedicated revenue-track extension, not a
requirement for the general benchmark. The [outreach simulator](benchmark/actions/outreach.py)
extends the RevBench outreach example: it executes a buyer's multilingual
opt-out or date correction, advances a fictional calendar, and audits the
resulting email ledger and untouched namesake account.

See [original idea specification](idea-spec.md) for the motivation.

All tasks are fictional. Model scores must come from actual provider runs;
unit tests and grader audits are not model performance results.
