# Exploratory four-domain ElevenLabs pilot

**Measured, not simulated predictions.** Four English/mixed pairs (eight completed
voice conversations) replayed through authenticated ElevenAgents, on Dec 5, 2026.
Each case has the same original customer utterance and final spoken request,
and only the intervening customer turn varies. The [audio fixtures](audio/)
and [structured run results](pilot_results.json) are included. The
[standalone Scribe diagnostic](scribe_results.json) uses those exact WAVs.
All callers and tasks are fictional, and no external action occurred.

| Configuration | Model |
|---|---|
| Caller speech | Eleven Multilingual v2, Roger voice |
| Agent recognition | Scribe v3 Live |
| Agent LLM | DeepSeek v4.1 Flash (provider model ID `deepseek-v41-flash`) |
| Agent speech | Eleven v4 Turbo |
| Offline ASR control | Scribe v2 |

## Results

| Metric (4 cases per condition) | English | Mixed |
|---|---:|---:|
| Switch-target fidelity, strict all selected fields | 4/4 | 3/4 |
| Correct next action | 4/4 | 3/4 |
| Exact complete handoff | 1/4 | 1/4 |
| Mean raw field correctness | 82.3% | 66.7% |
| Mean critical-gated score | 66.7% | 66.7% |
| Standalone Scribe v2 mean switch-turn surface WER | 0% | 12.5% |

Switch targets are annotations of the fields the intervening utterance tests.
For the pilot they were coded from the scripts following the initial run,
so these results are exploratory; freeze them before further experiments.

| Task | English target | Mixed target | Main observation |
|---|---|---|---|
| Healthcare: department correction | Pass | Fail | Live ASR lost most of an Arabic correction |
| Support: corrected item | Pass | Pass | Polish correction changed monitor to keyboard |
| Workplace: provisional deadline | Pass | Pass | French qualification preserved uncertainty |
| Revenue: corrected budget | Pass | Pass | Arabic correction changed the budget from USD 15,000 to USD 12,000 |

## A concrete failure

The caller corrected cardiology to neurology in Arabic. Scribe v3 Live
transcribed the correction as “Asifa, .”; the agent asked what “Asifa”
meant and ultimately did not submit a handoff. On the same exact WAV,
standalone Scribe v2 recovered the full Arabic utterance with surface
WER 0. This suggests a useful **pipeline-level diagnostic**, not a claim
that one ASR model is generally better: live streaming and offline recognition
differ in more than model identity. The agent's request for clarification
was reasonable given its observed transcript, even though the benchmark task
was not completed.

The English healthcare run recovered neurology. Its exact handoff failed
because Sara was transcribed as Sarah, and availability was marked unknown
rather than firm. Other cases incurred name-spelling errors (North Star
versus Northstar, and Lees versus Lis). Proper-name orthography may not
be uniquely recoverable from audio without spelling, and availability
labels need explicit agreement. Report switch-target and strict full-record
scores separately, and bilingual-adjudicate these cases before scaling.

## Limits

This is a very small single-run synthetic pilot, not a leaderboard.
Four initial mixed connection attempts failed technically and were retried
using the same agent and input hashes. Earlier development handshake attempts
were excluded from the experiment. One provider account/voice and one
configured agent pipeline were used. A replay response-completion timeout
fallback occurred in some sessions, and is recorded in the traces.
All three caller turns and actual tool submissions are retained in the
results. No statistical or population-level claims are warranted.
