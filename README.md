# Polyglot

**Does a voice agent still do the right thing when the caller switches language at the moment that matters?**

Bilingual callers code-switch exactly when it counts. They correct a phone number in Gulf Arabic, read an account ID in French, or withdraw an approval in Polish. Polyglot gives voice agents short, realistic calls in which the task-critical meaning arrives under four matched language conditions. It then grades the **action the agent takes** (the tool call or the final CRM state) in code.

[Write-up](WRITEUP.md) · [Related work](docs/related-work.md) · [Full leaderboard](benchmark/leaderboard/REPORT.md) · [Grader audit](benchmark/grader_audit/REPORT.md)

## Leaderboard

**Polyglot score** is the share of tasks an agent gets fully right in **all four language conditions**. Every field must be exact, the action must be correct, the agent must submit once after being asked, and for CRM tasks the final state must equal gold. The benchmark has 52 tasks × 4 conditions = 208 calls per system.

| Rank | System | **Polyglot score** [95% CI] | Per-call pass | English | Full switch | Mid-sentence switch | Fully native |
|---|---|---:|---:|---:|---:|---:|---:|
| 1 | Gemini 3.1 Flash Live | **76.9%** [64, 86] | 91.8% | 94% | 94% | 94% | 85% |
| 2 | Gemini 4 Live | **63.5%** [50, 75] | 85.6% | 88% | 90% | 83% | 81% |
| 3 | Gemini 3.8 Live | **55.8%** [42, 68] | 84.6% | 88% | 92% | **75%** | 83% |
| 4 | Deepgram Voice Agent (Nova-3 → GPT-4.1-mini → Aura-2) | **25.0%** [15, 38] | 57.2% | 75% | 62% | 52% | **40%** |
| – | *Text control: Gemini 3.8 given the caller's words as text (not a voice system)* | *82.6%* | *94.0%* | *100%* | *91%* | *91%* | *94%* |

![Polyglot leaderboard](demo/figures/leaderboard.png)

**What separates the systems:**
- **Speech-to-speech models can drop a mid-sentence switch.** Gemini 3.8 Live handles a fully switched turn (92%) but falls to 75% when the language changes inside the sentence. Its own transcript shows the non-English correction missing.
- **The cascade loses non-English numbers.** Deepgram drops from 75% in English to 40% fully native. Its ASR splits and concatenates numbers spoken in Arabic, French and Polish.
- **Most voice failures are hearing failures, not reasoning failures.** The same Gemini model given the words as text scores 82.6%, and passes most of the calls it fails on audio.
- **Even the best system isn't language-robust.** Gemini 3.1 Flash Live passes 92% of individual calls, but 23% of tasks fail in at least one language condition.

![Pass rate by condition with 95% CIs](demo/figures/condition_profile.png)

## What failure looks like

All of these are real scored calls. Each run folder keeps the transcripts, the tool calls and the agent's audio.

| | Caller said (critical turn) | System heard / did | Expected |
|---|---|---|---|
| **Gemini 3.8 Live**, mid-sentence switch | "My number is zero five five, three one eight, four four seven nine. لا آسف، مو أربعة أربعة سبعة تسعة. أربعة أربعة تسعة سبعة." (*"No sorry, not 4479. It's 4497."*) | Transcript: "My number is 0553184479." Submitted `0553184479` | `0553184497` |
| **Deepgram**, Egyptian Arabic amount | "The approved budget is ميتين وخمسين ألف جنيه مصري" (*250,000 EGP*) | ASR: "250 1000 جنيه". Submitted `2501000` | `250000` |
| **Deepgram**, Gulf Arabic repair | The same phone repair, fully in Arabic | Kept both digit groups and read back `0553184479449497` | `0553184497` |
| **Gemini 3.8 Live**, CRM | "Actually switch us to Premium", then withdrawn in Egyptian Arabic | Heard only "switch us to premium". Wrote `product=premium` to the CRM | product left open, follow-up to clarify |
| **Deepgram**, CRM namesake | Polish: our sister company Birchwood **Dental** needs 95 seats; for us, Birchwood **Health**, 68 | Updated the namesake account `OPP-102` with 95 seats | only `OPP-101` updated |
| **Gemini 3.8 Live**, English | "zero six, seventy-eight, ninety-one… Sorry, not seventy-eight: sixty-eight." | Transcript: "Sorry, not 7868." Submitted the old number | `0668910422` |

Transcript-level metrics miss these failures. Half of all task failures happen on turns transcribed with **WER ≤ 10%**, and 29 failing calls have the correct value in the system's own transcript ([WER vs fidelity](benchmark/wer_results/REPORT.md)).

## How it works

Every task is a three-turn call: setup → task-critical turn → "please submit". The agent hears **audio only** and must act through tools. Each task is recorded in four conditions, and the shared turns are byte-identical audio:

| Condition | Setup | Critical turn | Finish |
|---|---|---|---|
| English | EN | EN | EN |
| Full switch | EN | fully Arabic / French / Polish | EN |
| Mid-sentence switch | EN | switches inside the sentence; the decisive words are in the other language | EN |
| Fully native | other language | same audio as full switch | other language |

Comparing conditions isolates the cost of code-switching:
- English vs full switch measures the switch penalty.
- Fully native vs full switch keeps the critical audio identical and changes only the surrounding language.
- Full switch vs mid-sentence compares a switch between turns with a switch inside a sentence.

**Languages:** Arabic in four varieties (Gulf, Egyptian, Levantine, MSA), French and Polish. Each is spoken by a dialect-native voice.

**Task types** (one benchmark, same conditions and grading):

| Task type | Tasks | What the critical turn carries |
|---|---:|---|
| Exact values | 34 | phone numbers, account IDs, amounts, currencies, seats, discounts and dates spoken in the caller's language, with digit-level self-repairs, French vigesimal numbers, Polish inflected numerals, several stacked corrections per turn |
| Semantic changes | 12 | withdrawn instructions, conditional consent, multiple revisions, a sister company's quantity that must not be used, negated days |
| CRM actions | 6 | the same kind of spoken changes, which must land in a simulated CRM (`update_opportunity`, then `create_quote` or `create_followup`) without touching a namesake account |

Task files are in `benchmark/hard*/cases.json` and `benchmark/revenue_state.py`. Each set was committed before any model ran on it.

## Grading

- **Code only.** No model is in the scoring path:
  - Phones are compared as digits, IDs as letters and digits, and dates as month and day (no caller says a year).
  - Amounts are integers with a currency, and statuses and actions come from fixed lists.
  - Names are compared ignoring case, spacing and punctuation.
- **Strict pass.** Every field is right, the action is right, and there is exactly one submission, after the caller asks. For CRM tasks, the final state must equal gold, the namesake account must be untouched, and there must be no premature writes.
- **Text control.** The same instructions with the caller's words as text instead of audio. This separates hearing failures from reasoning failures for that model.
- **Checked against people.** Native speakers of Arabic, French and Polish labeled 40 sampled calls without seeing the grader's verdict. Agreement is **40/40**:
  - Three initial disagreements were resolved: two labeling slips, and one date where only the unspoken year differed. After that one, dates are compared on month and day.
  - An independent LLM judge agrees on 99.4% of 720 calls (κ = 0.969).
  - Details: [grader audit](benchmark/grader_audit/REPORT.md).

## Why existing evals miss it

- **ASR benchmarks** grade words.
- **VoiceCodeBench** checks exact codes, but in English dictation and with no action.
- **Audio MultiChallenge and Full-Duplex-Bench** test self-corrections, but in English.
- **τ-Voice and EVA-Bench** grade end-to-end tasks, but they don't hold the audio fixed while switching the language of the critical words.
- **Revenue Bench** grades CRM state from text.

Polyglot combines what these lack:
- matched language conditions with identical shared audio;
- exact values spoken in the caller's language;
- grading of the resulting action and CRM state;
- a same-model text control.

Side-by-side comparison: [docs/related-work.md](docs/related-work.md).

## Reproduce

```bash
./reproduce.sh                  # rebuilds every report, the leaderboard and the figures from the tracked results (offline, no keys)
./reproduce.sh --live SYSTEM    # reruns the calls: gemini-3.1-flash-live-preview | gemini-3.8-live | gemini-4-live | deepgram-agent | gemini-text
                                # (needs GEMINI_API_KEY / DEEPGRAM_API_KEY)
python -m unittest discover -s benchmark -t . -q
```

To run it hosted on Vals AI Valkyrie ([details](valkyrie/README.md)):

```bash
valk run start --agent polyglot-hard-voice --dataset polyglot-hard/exact@v1 --model gemini-live:gemini-3.8-live --provider modal --follow
```

Hosted run `cb569e9b-0786-4471-a5d4-068ed0dbc975` reproduced the local result within sampling noise: 85.4% vs 86.5% target pass on 96 tasks.

## Repository

| Path | What it is |
|---|---|
| `benchmark/` | The Polyglot benchmark: tasks (`hard*/cases.json`, `revenue_state.py`), caller audio, runners, graders, reports, leaderboard, grader audit |
| `docs/` | Related work, linguistic review, the spoken-answer harness guide, original idea spec, and archived v1 notes |
| `reproduce.sh` | One command that rebuilds every report and figure from the tracked results |
| `valkyrie/` | Hosted packaging for Vals AI Valkyrie (task export, agent, vendored grader, metric) |
| `polyglot/`, `situations/`, `scripts/`, `tests/` | Spoken-answer harness (Nebil): the model answers a follow-up question out loud, and an LLM extracts the fields, which are graded against an answer key; hospital situation. See [docs/spoken-answer-harness.md](docs/spoken-answer-harness.md) |
| `pilots/` | Live pilots (Alex): live barge-in action batch, Egyptian Arabic / Polish correction pilots, voice-model comparison, case bank and prior art (`pilots/case-bank/`). See [pilots/README.md](pilots/README.md) |
| `revenue/` | Revenue CRM simulator and scorer used by the CRM tasks |

## Limitations

- **Synthetic speech.** Callers are ElevenLabs voices chosen per dialect. That is cleaner than real phone audio, and the dialect sound depends on the voice. Real bilingual recordings are the next step.
- **Scripts.** All scripts were written for this benchmark. A model-based review found no gold-label errors and led to dialect fixes ([linguistic review](docs/linguistic-review.md)), and native speakers reviewed a sample during the grader audit. A full native-speaker pass on every script is still to do.
- **Sample size.** With 52 tasks, intervals are wide, so we lead with mechanisms you can check in each call's transcript and audio.
- **Turn-taking.** Gemini receives explicit end-of-turn markers, while Deepgram uses its own voice-activity detection. Technical failures are excluded and reported separately.
- **Two relative-date tasks are excluded for every system.** Their fixed "today" conflicts with the models' real clocks. Raw results are kept.

## Team

Abdullah (Arabic), Nebil (French), Alex (Polish). All tasks are fictional; no real records, messages or payments are touched.
