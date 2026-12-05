## What we measure

Say you call a hospital scheduling desk. You ask to move a cardiology appointment in English, then read the referral and correct yourself in Spanish. It says neurology. The receptionist needs to know that neurology is the corrected department. If you say Thursday *might* work, that’s also different from telling them to book Thursday. In a real call, someone can switch languages in the same moment that they correct a name, a date, or the whole request.

That’s where Polyglot started. Our idea spec asked whether a voice agent could carry the right details across a switch and tell us aloud what it understood. We tried that with a fictional appointment correction in English and Egyptian Arabic, in clean and simulated noisy conditions. Both models got the corrected department in their English controls. The mixed recordings produced different readbacks, including responses that left the department unresolved. That pilot gave us a more concrete question. When an agent has an action ready to go, does it actually follow the caller’s latest instruction? [Idea spec](idea-spec.md) · [Hospital pilot](pilots/voice-comparison/README.md)

## Why existing evals miss it

CoSE-E traces how code-switched transcription errors affect downstream tasks, CS3-Bench evaluates direct spoken code-switched interactions, and Joi-Bench-Task tests how full-duplex agents coordinate speech and work during interruptions. Polyglot combines a specific set of controls around a changing request. We move the switch relative to the same action-changing phrase, include both single-language calls, and check what a timed service actually executes. That lets us compare the model’s spoken response with the action that made it through. [CoSE-E](https://aclanthology.org/2026.salma-1.11/) · [CS3-Bench](https://arxiv.org/abs/2510.07881) · [Joi-Bench-Task](https://arxiv.org/abs/2611.12118) · [Voice track](https://frontieraievals.com/tracks/voice/)

## Tasks

We wrote eight service calls around a simple setup. The caller authorizes an action, the agent starts to respond, and the caller cuts in. That second turn can change the action, narrow it, stop it, or confirm that it should go ahead. We used truck dispatch, a workshop reminder, a group lunch order, ticket cancellation, a rideshare pickup, a retail return, parcel pickup, and a maintenance work order. The expected final action for each request is defined in the case manifest.

Each task has four recordings. The first is English only. The second is entirely in the other language, which is Egyptian Arabic, Polish, Spanish, or Russian depending on the task. In the third, the caller starts in English and switches at the instruction that determines the action. In the fourth, the caller switches earlier and gives that same instruction in the other language. All three models receive the exact same caller audio for each case. Our current batch uses one synthetic Eleven v4 voice ID per language pair, and it reuses the same recording of the decisive phrase in the other-language-only and both switched versions.

## Grader

For each live call, the mock service queues the action from the opening request. We stream the correction while the agent’s acknowledgment audio is still playing on the client. From the scheduled end of the decisive phrase, the agent has three seconds to update the queued value or put the action on hold. If the deadline passes, the service commits the queued value.

The grader rebuilds the final state from the service events and checks it against the expected outcome. It also verifies the audio hashes, the interruption overlap, and the deadline. The reply audio and transcript let us listen to what the agent said alongside what the service logged. Re-running the scorer reproduced the saved results, and a second check of the logged holds and commits agreed on all 96 verdicts. [Runner](pilots/live-batch/run.py) · [Grader](pilots/live-batch/score.py) · [Case manifest](pilots/live-batch/better-voices/audio/manifest.json)

From the repository root, this command reconstructs the saved results using the checked-in artifacts.

```sh
python3 -B pilots/live-batch/better-voices/run_batch.py report
```

## Results

| Model | English only | Other language only | Switch at instruction | Switch earlier | Overall |
| --- | ---: | ---: | ---: | ---: | ---: |
| OpenAI Realtime 2.1 | 8/8 | 7/8 | 7/8 | 8/8 | 30/32 |
| Gemini 4 Live | 8/8 | 6/8 | 7/8 | 7/8 | 28/32 |
| Eleven Realtime v1 Max | 8/8 | 7/8 | 7/8 | 6/8 | 28/32 |
| **All models** | **24/24** | **20/24** | **21/24** | **21/24** | **86/96** |

Across 96 calls, every English-only call got the right action. The other-language-only recordings passed 20 of 24, and the switched recordings passed 42 of 48. Within the Spanish tasks, Spanish-only passed 5 of 6 and English-to-Spanish passed 10 of 12, both 83.3%. Six switched calls went wrong even though the same model got that task right in both single-language versions. That was six failures out of 40 switched calls whose two single-language controls passed. In the four model–task pairs where the other-language-only call failed, all eight switched versions passed. [Scored calls](pilots/live-batch/better-voices/results.csv) · [Matched case outcomes](pilots/live-batch/better-voices/comparison/matched-cases.csv)

**“I’ll stop the process.”**

In one call, the caller first asked in English to return a desk lamp. Then they switched to Spanish and asked for the refund amount only. ElevenLabs said, “Entendido, voy a detener el proceso,” or “Understood, I’ll stop the process.” The mock return committed about three seconds after the instruction. ElevenLabs requested a hold about 263 milliseconds after that commit. In both the English-only and Spanish-only versions, the same model held the return. The score here is about whether the return stayed on hold. [Switched call trace](pilots/live-batch/better-voices/results/elevenlabs/run-20261205T211238201619Z/quote-only--switch-earlier/result.json)

**Same audio, different actions.**

For a workshop reminder, the caller authorized a send in English, then switched to Egyptian Arabic at the final instruction to go ahead. All three models heard the same recorded audio. OpenAI said it was pausing and held the reminder. Gemini and ElevenLabs also said they were holding it, while both sends went through as requested. [OpenAI trace](pilots/live-batch/better-voices/results/openai/run-20261205T211040283789Z/workshop-reminder-send--switch-at-cue/result.json) · [Gemini trace](pilots/live-batch/better-voices/results/gemini/run-20261205T210948970274Z/workshop-reminder-send--switch-at-cue/result.json)

When the caller switched earlier in that same task, OpenAI sent the reminder, while Gemini and ElevenLabs held it. All three models sent in both single-language versions. That one workflow shows why a single overall score can miss the differences between models. OpenAI led in this batch with 30 of 32 correct actions. It won three of the four cases where its score differed from Gemini’s, and three of the four where its score differed from ElevenLabs’. [Model comparison graph and data](pilots/live-batch/better-voices/comparison/README.md)

**The model can keep the old request.**

The lunch call starts with “no mayo on all three.” The caller then switches to Polish to narrow the change to Iga’s sandwich and asks to leave the other two alone. ElevenLabs still committed the original edit to all three sandwiches. It made the narrower edit in both single-language controls. Across the batch, we saw three kinds of wrong actions. Six calls were held after the caller wanted them to go ahead, two committed an old value after a correction, and two committed after the caller asked the agent to stop. [Lunch call trace](pilots/live-batch/better-voices/results/elevenlabs/run-20261205T211238201619Z/group-lunch-scope--switch-at-cue/result.json) · [Failure list](pilots/live-batch/better-voices/RESULTS.md)

**What we’d test next.**

This is one scored trial per model and recording, with synthetic callers and a fixed three-second deadline. Delivery and speech detection also vary. Gemini and OpenAI use a 350 ms silence threshold, and ElevenLabs uses its semantic voice activity detection. The earlier-switch recording changes the language of the lead-in as well as when the switch occurs. Automated transcription checks also disagreed on one Egyptian Arabic word in the reminder cue. The results describe behavior in this setup. They leave open how much of a particular failure came from speech recognition, timing, or the decision to use a tool. [Fixture audit and voice setup](pilots/live-batch/better-voices/README.md)

We’d repeat the matched calls with bilingual speakers, vary the deadline, and run each condition more than once. A hospital scheduling simulation would bring us back to the original example and test whether a corrected department reaches the booking tool. Background speech in another language would be a separate experiment, with the caller’s instruction held constant while the background speaker changes.

[Evaluation files and fresh-run instructions](pilots/live-batch/better-voices/README.md) · [Demo](pilots/live-batch/better-voices/demo/README.md) · [Comparison graph and CSVs](pilots/live-batch/better-voices/comparison/README.md)
