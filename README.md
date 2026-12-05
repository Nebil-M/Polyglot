# Polyglot

**A benchmark for semantic fidelity in multilingual voice agents performing real-world tasks.**

Voice agents can sound fluent while silently changing a quantity, dropping
a correction or acting on a budget that was never approved. Polyglot measures
whether the intended meaning survives language switches all the way to the
agent's task outcome.

## Flagship: stateful Revenue + Voice

[**Run the stateful CRM benchmark**](benchmark/actions/README.md). Six
fictional business tasks (18 matched dialogues), covering Arabic–English,
French–English and Polish–English. Agent actions execute against a sandbox
with stale CRM records, a price catalog, quote creation and follow-ups.
The judge checks actual state and tool history, not prose similarity.

```sh
python3 -m benchmark.actions.demo > judge-audit.json
python3 -m unittest benchmark.actions.test_actions -v
```

| Speech condition | Input |
|---|---|
| English | Matched original and corrected English utterances |
| Inter-turn switch | Correction delivered in the other language |
| Intra-turn switch | Task-critical phrase switches within a sentence |

ElevenLabs synthesizes matched customer turns and provides an ASR cascade;
native audio-model execution and gold-text controls are separate. The
design draws on [CoSE-E](https://arxiv.org/abs/2609.35645) and extends
semantic ASR evaluation to end-to-end agent action fidelity.

## Complementary tasks

- [Polish–English correction pilot](pilots/pl-en-correction/README.md):
  fixed ElevenLabs spoken follow-up, OpenAI and Gemini Live spoken answers.
- [Multi-domain comprehension suite](benchmark/README.md):
  40 draft pairs across revenue, healthcare administration, support and workplace.
- [Original idea specification](idea-spec.md).

## Status

Draft speech-first scripts, deterministic stateful judge, tested execution
harness. Human linguistic review and live provider runs are required before
reporting model scores. Amharic is planned; not yet included. The
judge audit is an integrity check, not a model result. No external business
systems are modified.
