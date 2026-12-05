# Polyglot

**When a caller switches languages to correct a request, does the voice agent follow through?**

We started with hospital scheduling. A caller might ask about cardiology in English, read their referral, and correct the department to neurology in another language. The agent needs to carry that correction into the handoff or the action it takes. Polyglot tests that problem in spoken service calls. [Original idea spec](idea-spec.md)

[Watch the demo](archive/live-batch/better-voices/demo/README.md) · [Compare models](archive/live-batch/better-voices/comparison/README.md) · [Read the scored calls](archive/live-batch/better-voices/RESULTS.md)

## Evaluation modes

| Mode | What the model does | What the grader checks |
| --- | --- | --- |
| Handoff form | Takes a spoken call and submits a structured handoff at the end. | The expected fields, critical details, and when the form was submitted. |
| Simulated CRM | Uses tools to update a record during a spoken call. | The final record after replaying the model’s tool calls. |
| Live interruption | Starts responding to a request while the caller cuts in to change, hold, or confirm it. | The accepted hold or the action that actually commits after the deadline. |

The form and CRM tasks are in [situations](situations/). They cover hospital scheduling, revenue, deal desk, support, and workplace calls, along with the simulated CRM tasks. The graders use the task’s answer key, field normalization rules, and accepted spellings. The archived form and CRM leaderboard measures how often a system passes every variant of a task. [Handoff grader](polyglot/scoring.py) · [CRM grader](polyglot/crm.py) · [Archived leaderboard](archive/revenue-voice-eval/leaderboard/REPORT.md)

## What happened in the live interruption calls

We ran **96 scored calls** across eight service tasks. Each of the three models heard the same 32 recordings. For each task, the caller speaks English throughout, speaks the other language throughout, switches at the decisive instruction, or switches earlier in the call. The other languages are Egyptian Arabic, Polish, Spanish, and Russian. The current batch uses synthetic Eleven v4 caller audio with one voice ID per language pair.

The mock service queues the caller’s original request. The caller then cuts in while the agent is speaking. From the scheduled end of the decisive phrase, the agent has three seconds to update the queued action or put it on hold. At the deadline, the simulator commits the action still in the queue. The grader rebuilds the outcome from the service log and checks the audio hashes, interruption overlap, and event timing. [Caller fixtures](interruptions/better-voices/manifest.json) · [Live runner](polyglot/interrupt/runner.py) · [Interruption grader](polyglot/interrupt/score.py)

| Model | English only | Other language only | Code-switched | Overall |
| --- | ---: | ---: | ---: | ---: |
| OpenAI Realtime 2.1 | 8/8 | 7/8 | 15/16 | 30/32 |
| Gemini 4 Live | 8/8 | 6/8 | 14/16 | 28/32 |
| Eleven Realtime v1 Max | 8/8 | 7/8 | 13/16 | 28/32 |
| **All models** | **24/24** | **20/24** | **42/48** | **86/96** |

All six code-switched failures occurred in model–task pairs that got the action right in both single-language controls. In one call, the caller first authorized a desk-lamp return in English, then switched to Spanish and asked for the refund amount only. ElevenLabs said it would stop the process. The simulator had already committed the return when the hold arrived about 263 ms later. The same model held the return successfully in the English-only and Spanish-only versions. [Switched call trace](archive/live-batch/better-voices/results/elevenlabs/run-20261205T211238201619Z/quote-only--switch-earlier/result.json)

The code-switched pass rate sits between the two single-language pass rates overall. Each result comes from one scored trial with synthetic caller audio. The matched calls show where specific models got the action wrong and where what they said differed from what the simulator did. [Row-level scores](archive/live-batch/better-voices/results.csv) · [Matched cases and model graph](archive/live-batch/better-voices/comparison/README.md)

## Reproduce the saved scores

Install Polyglot from the repository root with Python 3.10 or newer.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e .
```

Re-score the saved live interruption calls using their checked-in audio and service logs. The command runs locally without API keys.

```sh
.venv/bin/polyglot interrupt-score archive/live-batch/better-voices/results/*/* --set better-voices --csv verified-results.csv
```

Rebuild the archived form and CRM leaderboard.

```sh
.venv/bin/polyglot rescore
```

## Run everything for one model

```sh
.venv/bin/polyglot eval --model elevenlabs_agent:eleven_realtime_v1_max     # Valkyrie + Modal: form and CRM tasks
.venv/bin/polyglot eval --model gemini_live:gemini-4-live --local           # this machine: form, CRM and interruption
```

The command works out which API key the model needs, asks for it if it is missing, and saves it to `.env`. By default it builds the dataset, pushes it and the agent to Valkyrie, stores the key as a Valkyrie secret, and runs on Modal; run `valk login` once first. With `--local` it also runs the interruption calls when the model supports them and writes one `report.json`. `--situation` and `--task` pick a subset. [Eval command](polyglot/evaluate.py)

Add `--answer spoken` for free response: the model says the handoff out loud, an LLM judge reads the form off the answer without seeing the answer key, and the same exact-match grader scores it. `--no-judge` saves the answers for grading by hand. [Judge](polyglot/judge.py)

## Run new calls

Copy `.env.example` to `.env` and set the keys for the providers you want to run.

```sh
.venv/bin/polyglot list
.venv/bin/polyglot run --model mock --situation hospital --task correction-01
.venv/bin/polyglot run --model gemini_live:gemini-4-live --task correction-01
.venv/bin/polyglot interrupt --model gemini --set better-voices --case workshop-reminder-send--switch-at-cue
```

The `mock` command is an offline harness check. For live interruption calls, use `gemini`, `openai`, or `elevenlabs` as the provider. For forms and CRM, use a model adapter such as `gemini_live:gemini-4-live` or `elevenlabs_agent:eleven_realtime_v1_max`. `deepgram_agent:gpt-4.1-mini` runs a Deepgram Voice Agent, and `text_control:gemini-3.8-live` sends the caller's scripted words as text to separate audio errors from task errors. [Model adapters](polyglot/models/)

## Add a task

Copy a task YAML from a [situation folder](situations/), set the expected fields, and write the caller turns. Keep a `control` variant and add matched variants for the language conditions you want to test. Put one WAV per caller turn in the corresponding audio directory, or run `.venv/bin/polyglot audio --task <name>` to generate missing turns. Live interruption cases use the [interruption fixture manifest](interruptions/better-voices/manifest.json) and store their expected action, cue timing, and audio hashes there.

## Run on Valkyrie

```sh
.venv/bin/python scripts/build_valkyrie.py --situation hospital
valk dataset push polyglot/hospital build/valkyrie/dataset
valk agent push build/valkyrie/agent
valk run start --agent polyglot-voice --dataset polyglot/hospital --provider modal \
  --model elevenlabs_agent:eleven_realtime_v1_mini -s ELEVENLABS_API_KEY elevenlabs --follow
```

The Valkyrie verifier grades the submitted output against the answer key. [Dataset and agent builder](scripts/build_valkyrie.py) · [Verifier](polyglot/valkyrie_grader.py)
