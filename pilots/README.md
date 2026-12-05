# Pilots

Small experiments that sit next to the main Polyglot benchmark in `benchmark/`. Most of them are Alex's live-call tests. Each one uses one trial per model and condition with synthetic or unrecorded audio, so treat the results as observations, not rankings.

The main benchmark replays complete push-to-talk turns and grades the final submitted task state. The live pilots stream the caller over the agent's reply (barge-in) and grade a mock service trace against a 3 s commit deadline. The two kinds of results can't be compared directly.

| Folder | What it tests | Status / result | Relation to `benchmark/` |
| --- | --- | --- | --- |
| `live-batch/` | Caller cuts in to change, hold or reaffirm a pending action. 8 workflows × 4 conditions (English only, local only, switch at cue, switch earlier). Uses Egyptian Arabic, Polish, Spanish and Russian. | Done. Gemini 4 Live passed 26/32. OpenAI gpt-realtime-2.1 passed 28/31 (one call failed to connect). | Live barge-in protocol. Its audio is replayed under our grader in `benchmark/live_batch/`. There, Deepgram gpt-4.1-mini got 25/32, Gemini 3.8 Live 28/32 and Gemini 4 Live 20/32 (strict scoring). The two sets of numbers are not comparable. |
| `live-outbox/` | Caller cuts in to stop a queued mock message, or to confirm it in Arabic. 5 cases. | Done. Both models held the message on all 4 "don't send" cases. On the "go ahead" control, Gemini sent it (correct) and OpenAI held it by mistake. | Same live protocol as live-batch, but a single workflow. Not replayed in `benchmark/`. |
| `pl-en-correction/` | Caller switches to Polish mid-sentence to correct cardiology to neurology in a hospital call. A matched English call is the control. | Scripts, runner and the shared follow-up audio only. The two calls aren't recorded yet and no results are saved. | Offline audio question, not live. Close to the correction cases in the healthcare domain. Its `run.py` is also used by ar-en-correction. |
| `ar-en-correction/` | Same hospital call, but the correction is in Egyptian Arabic. | Synthetic Eleven v4 pair is in `synthetic/`. No saved results here. A human recording and listener check are still to do. | Same as pl-en-correction. voice-comparison holds the runs for this scenario. |
| `voice-comparison/` | Egyptian Arabic–English hospital call vs. an English control, clean and noisy (8 kHz phone channel + noise), on Gemini 4 Live and OpenAI gpt-audio-1.5. | Done. Both models settled on neurology in both English calls. Gemini settled on it in 3 of 4 calls and OpenAI in 2 of 4. All the misses were in the Arabic–English calls. | Single-scenario precursor to the paired english/mixed design in `benchmark/`. Graded by hand against an answer key, not by our grader. |
| `case-bank/` | Draft scenario bank: 40 scenarios, 200 scripts in English-only, in-call-switch and other-language-only versions. | Scripts only, nothing recorded yet. | Source of scenario ideas and the three-version design. Not part of the current benchmark data. |

See each folder's README (and `live-outbox/RESULTS.md`, `benchmark/live_batch/REPORT.md`) for the details and the commands to reproduce the results.
