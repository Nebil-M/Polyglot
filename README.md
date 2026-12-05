# Polyglot

**Does a voice agent still do the right thing when the caller switches language at the moment that matters?**

Bilingual callers switch languages at the moment it counts. They correct a phone number in Gulf Arabic, read an account ID in French, cancel an order in Polish, or cut in mid-reply in Egyptian Arabic to stop an action. Polyglot plays voice agents realistic calls where the task-critical meaning arrives under matched language conditions. It then grades **what the agent does**: the tool call, the CRM state, or whether a pending action was stopped in time. The grading is done in code.

[Write-up](WRITEUP.md) · [Full results](benchmark/results/REPORT.md) · [Grader audit](benchmark/grader_audit/REPORT.md) · [Related work](docs/related-work.md)

## Results

### Core benchmark: 52 tasks × 4 language conditions

**Polyglot score** = share of tasks the agent gets fully right in **all four** conditions. A task counts only if, in every condition:
- every value is exact,
- the action is correct,
- the agent submits once, after being asked,
- for CRM tasks, the final state matches the reference.

| Rank | System | **Polyglot score** [95% CI] | Per-call pass | English | Full switch | Mid-sentence switch | Fully native |
|---|---|---:|---:|---:|---:|---:|---:|
| 1 | Gemini 3.1 Flash Live | **76.9%** [64, 86] | 91.8% | 94% | 94% | 94% | 85% |
| 2 | Gemini 4 Live | **63.5%** [50, 75] | 85.6% | 88% | 90% | 83% | 81% |
| 3 | Gemini 3.8 Live | **55.8%** [42, 68] | 84.6% | 88% | 92% | **75%** | 83% |
| 4 | Deepgram Voice Agent (Nova-3 → GPT-4.1-mini → Aura-2) | **25.0%** [15, 38] | 57.2% | 75% | 62% | 52% | **40%** |
| – | *Text control: Gemini 3.8 given the caller's words as text* | *82.6%* | *94.0%* | *100%* | *91%* | *91%* | *94%* |

The Polyglot score by task type:

| System | Exact values (34) | Semantic changes (12) | CRM actions (6) |
|---|---:|---:|---:|
| Gemini 3.1 Flash Live | 79% | 67% | 83% |
| Gemini 4 Live | 62% | 75% | 50% |
| Gemini 3.8 Live | 59% | 58% | 33% |
| Deepgram Voice Agent | 15% | 42% | 50% |

![Polyglot score by system](demo/figures/leaderboard.png)
![Pass rate by language condition](demo/figures/condition_profile.png)

### Live interruptions: 8 workflows × 4 conditions

The agent has an authorized pending action, such as sending a message, booking a pickup or starting a return. While the agent is replying, the caller cuts in to change it, stop it or confirm it. The interruption is in English, Egyptian Arabic, Polish, Spanish or Russian. A mock service commits the action 3 seconds after the decisive phrase, and the grade comes from the service trace.

| System | English only | Native only | Switch at the cue | Switch earlier | Pass |
|---|---:|---:|---:|---:|---:|
| OpenAI gpt-realtime-2.1 | 8/8 | 6/7 | 7/8 | 7/8 | **28/31** |
| Gemini 4 Live | 8/8 | 6/8 | 6/8 | 6/8 | **26/32** |

Both systems are perfect in English. Every failure involves another language:
- an unwanted return;
- the original value sent despite a correction;
- holds after explicit permission to go ahead.

In the "don't send" test, both systems held the message every time. But OpenAI also held it when the caller said in Arabic *"go ahead, send the message now"*. Details: [benchmark/live](benchmark/live/README.md).

The same interruption audio, replayed turn by turn under the core grader ([benchmark/live/replay](benchmark/live/replay/README.md)), gives:
- Gemini 3.8 Live: 28/32
- Deepgram: 25/32
- Gemini 4 Live: 20/32, mostly acting before the caller finished

## What failure looks like

| System | Caller said (critical turn) | What the agent heard / did | Correct |
|---|---|---|---|
| Gemini 3.8 Live | "My number is zero five five, three one eight, four four seven nine. لا آسف، مو أربعة أربعة سبعة تسعة. أربعة أربعة تسعة سبعة." (*"No sorry, not 4479. It's 4497."*) | Heard "My number is 0553184479." Filed `0553184479` | `0553184497` |
| Deepgram | "The approved budget is ميتين وخمسين ألف جنيه مصري" (*250,000 EGP*) | ASR "250 1000". Filed `2501000` | `250000` |
| Deepgram | The same phone repair, fully in Gulf Arabic | Kept both digit groups and read back `0553184479449497` | `0553184497` |
| Gemini 3.8 Live | "Actually switch us to Premium", then withdrawn in Egyptian Arabic | Heard only "switch us to premium". Wrote `product=premium` to the CRM | product left open |
| Deepgram | Polish: sister company Birchwood **Dental** needs 95 seats; for us, Birchwood **Health**, 68 | Wrote 95 seats to the namesake account | only Birchwood Health updated |
| OpenAI gpt-realtime-2.1 | Mid-reply, in Arabic: "Go ahead, send the message now." | Called `hold_message`; the message was never sent | sent |

Transcript metrics miss these failures. Half of all core task failures happen on turns transcribed with **WER ≤ 10%**, and 29 failing calls have the correct value in the agent's own transcript ([WER vs task success](benchmark/wer_results/REPORT.md)). Most failures are hearing failures: the same Gemini model given the words as text passes most of the calls it fails on audio.

## How it works

Every core task is a three-turn call: setup → task-critical turn → "please submit". The agent hears audio only and must act through tools. Shared turns are byte-identical across conditions:

| Condition | Setup | Critical turn | Finish |
|---|---|---|---|
| English | EN | EN | EN |
| Full switch | EN | fully Arabic / French / Polish | EN |
| Mid-sentence switch | EN | switches inside the sentence; the decisive words are in the other language | EN |
| Fully native | other language | same audio as full switch | other language |

- **Task types:**
  - Exact values: phone numbers, account IDs, amounts, currencies, dates; digit-level repairs; French vigesimal and Polish inflected numerals; several stacked corrections per turn.
  - Semantic changes: withdrawn instructions, conditional consent, revisions, a sister company's quantity.
  - CRM actions: update the right opportunity, then quote or follow up, without touching a namesake account.
- **Languages:** Arabic in four varieties (Gulf, Egyptian, Levantine, Modern Standard), French and Polish, each with a dialect-native voice. The live interruptions add Spanish and Russian.
- **Grader:**
  - Code only. Phones are compared as digits, IDs as letters and digits, dates as month and day, amounts as integers with a currency; statuses and actions come from fixed lists.
  - It agrees with native-speaker labels on **40/40** sampled calls, and with an independent LLM judge on 99.4% of 720 calls ([audit](benchmark/grader_audit/REPORT.md)).

## Reproduce

```bash
./reproduce.sh                              # rebuilds every result, report and figure from the tracked runs (offline, no keys)
WORKERS=16 ./reproduce.sh --live SYSTEM     # reruns all 216 calls in parallel (~5 min):
                                            #   gemini-3.1-flash-live-preview | gemini-4-live | gemini-3.8-live | deepgram-agent | openai-realtime | gemini-text
python -m unittest discover -s benchmark -t . -q
```

Live interruptions (OpenAI / Gemini, ~2 min with all calls in parallel):

```bash
cd benchmark/live && PARALLEL=32 python run.py openai --out rerun/openai && python score.py rerun/openai
```

Keys: `GEMINI_API_KEY`, `DEEPGRAM_API_KEY`, `OPENAI_API_KEY`. Hosted on Vals AI Valkyrie, run `cb569e9b-0786-4471-a5d4-068ed0dbc975` reproduced the local result within sampling noise: 85.4% vs 86.5% on 96 calls. Setup: [valkyrie/README.md](valkyrie/README.md).

## Repository

| Path | What it is |
|---|---|
| `benchmark/tasks/` | Core tasks (`exact/`, `semantic/`) with reference answers and caller audio |
| `benchmark/live/` | Live interruption workflows, runners for OpenAI / Gemini / ElevenLabs, results, and the replay under the core grader |
| `benchmark/results/` | Leaderboard, per-task-type reports, and every scored call |
| `benchmark/*.py` | Voice-system runners (`voice_run.py`, `revenue_state.py`), report and leaderboard builders |
| `benchmark/revenue/` | CRM simulator used by the CRM tasks |
| `benchmark/grader_audit/` | Human and LLM-judge grader agreement |
| `polyglot/` | Spoken-answer harness: the agent answers a follow-up question out loud and is graded field by field ([guide](docs/spoken-answer-harness.md)) |
| `valkyrie/` | Hosted packaging for Vals AI Valkyrie |
| `demo/` | Figures and demo |
| `docs/` | Related work and linguistic review |

## Limitations

- **Synthetic speech.** Callers are dialect-native synthetic voices. They are cleaner than real phone audio, and in the live workflows the voice changes at the switch.
- **Sample size.** With 52 core tasks and 32 live calls, intervals are wide. We lead with mechanisms that can be checked in each call's transcript, audio and trace.
- **Turn-taking differs by system.** Technical failures are excluded and reported separately.

## Team

Abdullah (Arabic), Nebil (French), Alex (Polish). All tasks are fictional; no real records, messages or payments are touched.
