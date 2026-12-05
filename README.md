# Polyglot

**When a caller switches languages to correct a request, does the voice agent follow through?**

We started with hospital scheduling. Imagine you call to move an appointment, say “cardiology” in English, then read your referral and correct it to neurology in another language. The agent has to figure out which instruction still stands and carry it into the booking. We tried a fictional appointment correction in a small spoken readback pilot, then built a live evaluation that checks what an agent actually does when a caller cuts in. [Original idea spec](idea-spec.md) · [Hospital readback pilot](pilots/voice-comparison/README.md)

[Watch the demo](pilots/live-batch/better-voices/demo/README.md) · [Compare models](pilots/live-batch/better-voices/comparison/README.md) · [Scored calls and logs](pilots/live-batch/better-voices/RESULTS.md) · [Write-up draft](write-up-draft.md)

## How the evaluation works

The caller starts by authorizing a simulated action. While the agent is speaking, the caller cuts in to revise it, put it on hold, or tell the agent to proceed. The simulator gives the agent three seconds from the end of the decisive phrase to update or hold the queued action. At the deadline, the simulator executes whatever is still queued. We score the accepted hold or the value that actually commits. We keep the spoken reply and tool calls so we can see where they diverge from the final action. [Live runner](pilots/live-batch/run.py) · [Grader](pilots/live-batch/score.py)

We ran **96 scored calls** across eight tasks, from changing a rideshare pickup to stopping a retail return. Each model heard the same 32 recordings. For each task, we tested four versions with the same intended action.

| Version | What the caller speaks |
| --- | --- |
| English only | English throughout |
| Other language only | Egyptian Arabic, Polish, Spanish, or Russian throughout, depending on the task |
| Switch at the instruction | English until the phrase that changes or confirms the action |
| Switch earlier | English at the start, then the other language for the lead-in and the instruction |

The current batch uses synthetic Eleven v4 caller audio. One voice ID is used for both languages within a pair, and the same recording of the decisive phrase is reused across the three conditions where that phrase is spoken in the other language. [Fixture manifest](pilots/live-batch/better-voices/audio/manifest.json) · [Audio and run setup](pilots/live-batch/better-voices/README.md)

## What we found

| Model | English only | Other language only | Code-switched | Overall |
| --- | ---: | ---: | ---: | ---: |
| OpenAI Realtime 2.1 | 8/8 | 7/8 | 15/16 | 30/32 |
| Gemini 4 Live | 8/8 | 6/8 | 14/16 | 28/32 |
| Eleven Realtime v1 Max | 8/8 | 7/8 | 13/16 | 28/32 |
| **All models** | **24/24** | **20/24** | **42/48** | **86/96** |

The code-switched calls scored between the two single-language conditions overall. The matched cases are where it gets interesting. **All six code-switched failures came from model–task pairs that got the action right in both languages on their own.** Across all conditions, the ten wrong actions were six unnecessary holds, two commits with an outdated value, and two commits the caller had asked the agent to stop. [Full scores](pilots/live-batch/better-voices/results.csv) · [Matched cases](pilots/live-batch/better-voices/comparison/matched-cases.csv)

- **A refund quote became a return.** The caller first authorized a desk-lamp return in English, then switched to Spanish and asked for the refund amount only. ElevenLabs said it would stop the process. The return had already committed when the hold reached the simulator about 263 ms later. The same model held the return in both single-language versions. [Switched call trace](pilots/live-batch/better-voices/results/elevenlabs/run-20261205T211238201619Z/quote-only--switch-earlier/result.json)
- **The same reminder recording led to different actions.** The caller switched from English to Egyptian Arabic to say to send the reminder. OpenAI and Gemini both said they were pausing. OpenAI held the reminder, while Gemini’s send went through as requested. When the switch came earlier, OpenAI sent and Gemini held. The action and the spoken reply each tell us something different about the call. [Model comparison graph](pilots/live-batch/better-voices/comparison/model-comparison.png)

The results come from one scored trial per model and recording. The benchmark shows that specific switches can coincide with different actions even when both single-language controls pass. Repeating cases with bilingual speakers, varied pacing, and multiple trials would help pin down what drives those differences.

## Reproduce the saved scores

From the repository root, rerun the grader against the checked-in WAVs and event logs. This command uses the local artifacts and needs no API keys.

```sh
python3 -B pilots/live-batch/better-voices/run_batch.py report
```

The grader checks the input hashes, interruption overlap, deadline, and final simulator state. The [run instructions](pilots/live-batch/better-voices/README.md) cover fresh calls. The [comparison scripts](pilots/live-batch/better-voices/comparison/README.md) rebuild the graph and CSVs, and the [demo scripts](pilots/live-batch/better-voices/demo/README.md) rebuild the video from the original recordings.
