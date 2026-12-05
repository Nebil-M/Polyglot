# Polyglot

**A benchmark for semantic fidelity in multilingual voice agents performing real-world tasks.**

Polyglot tests whether voice agents preserve facts and intent when speakers
code-switch, correct themselves, express uncertainty or give conflicting
information. It uses matched monolingual and code-switched recordings with
domain-specific task scoring.

The unified suite targets four real-world domains:

- **Revenue & sales** — 16 paired scenarios; a dedicated revenue-fidelity score.
- **Healthcare administration** — 8 paired scheduling and routing scenarios.
- **Customer support** — 8 paired ticket and resolution scenarios.
- **Workplace productivity** — 8 paired meeting and action-item scenarios.

**40 draft pairs / 80 conversation scripts** across Arabic–English,
French–English and Polish–English. Language experts must review and record the
scripts before live testing. Amharic is planned but not yet included.

## Start here

- [Unified benchmark](benchmark/README.md): methodology, dataset, recording and execution.
- [Original idea specification](idea-spec.md): the initial research question.
- [Polish–English correction pilot](pilots/pl-en-correction/README.md): fixed spoken-answer evaluation.
- [Revenue pilot](revenue/README.md): the first domain-specific implementation.

```bash
python3 -m benchmark.run --list
python3 -m unittest benchmark.test_benchmark -v
```

Built for the Frontier AI Evals Hackathon at Cornell, with a shared voice
evaluation across all domains and a dedicated revenue subset. ElevenLabs
Scribe and optional TTS are integrated into the unified harness. The project
is a draft benchmark, not a validated leaderboard.
