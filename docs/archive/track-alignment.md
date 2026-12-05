# Track alignment and research positioning

**Polyglot: A benchmark for semantic fidelity in multilingual voice agents performing real-world tasks.**

## Voice (ElevenLabs)

The [official voice brief](https://frontieraievals.com/tracks/voice/) seeks
task-grounded tests beyond transcript accuracy and natural-sounding speech.
Existing baselines include τ-Voice (voice task completion), Audio
MultiChallenge (multi-turn interaction), VoiceCodeBench (exact identifiers),
and Real World VoiceEQ (vocal intent). Polyglot specifically controls the
intended outcome and alters the language of a meaning-bearing turn.
Report paired target and action correctness independently of WER.
The primary experiment uses actual ElevenAgents, ElevenLabs multilingual TTS,
and a standalone Scribe diagnostic. Synthetic speech is not a substitute for
native-speaker recordings or validation. Language switches are primarily
inter-turn; the stateful quote extension also has intra-turn variants.

## Revenue (Rox)

The [official revenue brief](https://frontieraievals.com/tracks/revenue/)
explicitly recommends extending [Revenue Bench](https://github.com/snorkel-ai/RevBench/)
with dynamic business-state changes. Polyglot extends that idea to spoken
multilingual corrections. The existing quote suite conditionally creates
quotes or follow-ups and checks stale records, price, currency, and
untouched distractors. The new outreach extension starts from the site's
outreach example: stop sales emails across address aliases or reschedule
a budget-review follow-up. Its executable local scheduler advances the
calendar, checks emitted email records and prohibits touching a namesake
account. These are original fictional tasks inspired by the published
task, not claims of running official RevBench environments.

## Judging

The [judging rubric](https://frontieraievals.com/#faq-judging) evaluates
novelty, expert-quality tasks, grader trustworthiness, model separation and
reproducibility. We address model separation with a preselected stratified
12-pair second configuration holding prompt, synthetic audio, ASR and TTS
fixed. The chosen cases are deterministic hash-ranked within each domain/language
cell rather than chosen by observed outcomes. Model results and judge
unit tests must be reported separately. Native review is not yet complete.

## Commands

```bash
python -m benchmark.actions.test_outreach
python -m benchmark.actions.outreach
python -m benchmark.compare_models --llm gpt-4.1-mini
python -m benchmark.actions.outreach_live
```
