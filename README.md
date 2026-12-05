# Polyglot
Eval framework for voice-first models under code-switching, mixed grammar and noisy speech.

A voice model takes a phone call as the receptionist: it hears each caller turn, replies out loud, and at the end submits a handoff form through a tool call. The form is compared field by field with an answer key. Every task has a code-switched call and a single-language control, so the score gap shows what code-switching costs.

## One command

```bash
.venv/bin/polyglot eval --model elevenlabs_agent:eleven_realtime_v1_max           # Valkyrie + Modal
.venv/bin/polyglot eval --model gemini_live:gemini-4-live --local                 # this machine, all modes
```

- It works out which API key the model needs, asks for it if it is missing, and saves it to `.env`.
- Default: builds the dataset, pushes dataset and agent to Valkyrie, stores the key as a Valkyrie secret, and runs on Modal (form and CRM tasks). Run `valk login` once first.
- `--local`: runs form and CRM tasks, then interruption mode if the model supports it, and writes `report.json`.
- `--situation` / `--task` pick a subset. `--answer spoken` switches to free response.

## Modes

| Mode | What the model does | Grading | Command |
| --- | --- | --- | --- |
| Form | Takes the call turn by turn, submits one handoff form | Exact match, critical-field gate | `polyglot run` |
| CRM (`situations/crm`) | Same call, but writes to a simulated CRM with three tools | Final CRM state must equal the expected state | `polyglot run --situation crm` |
| Free response | Says the handoff out loud instead of submitting a form | An LLM judge reads the form off the answer, then exact match. `--no-judge` saves answers for hand grading | `polyglot run --answer spoken` |
| Interruption | The caller cuts in while the model is speaking; the action commits 3 s later unless held or changed | The mock service's log | `polyglot interrupt --model gemini` |

Tasks have two variants (`control`, `code_switched`) or four (plus `intra`, a switch inside one sentence, and `native`, the whole call in the other language). The Polyglot score is the share of tasks right in every variant.

## Reproduce the saved results (no API calls)

```bash
.venv/bin/polyglot rescore                                                        # Abdullah's leaderboard (form + CRM)
.venv/bin/polyglot interrupt-score archive/live-batch/better-voices/results/*/* --set better-voices   # Alex's interruption batch
```

The saved calls, reports and write-ups are in `archive/`. Caller audio is theirs, unchanged. A fresh live run lands near these numbers, not on them, because the models vary run to run.

## Layout

```
situations/
  task_types.yaml              slip-up types, shared by all situations
  hospital/                    one folder per situation (also revenue/, support/, workplace/)
    situation.yaml             model role and policy, caller voice, the handoff form's fields, critical fields
    tasks/correction-01.yaml   one file per task: task type, answer key, the caller's lines for code_switched and control
    audio/<task>/<variant>/    caller audio, one file per turn: 0.wav, 1.wav, ... (the last is the "please submit" line)
polyglot/
  record.py                    loads situations and tasks into one CallRecord per variant
  models/                      voice models under test (adapters)
  tts/                         voice providers that turn the caller's lines into audio
  scoring.py                   exact-match grading of the submitted form
  runner.py, cli.py            local runs
  valkyrie_agent.py, valkyrie_grader.py   the same pipeline as a Valkyrie agent and verifier
scripts/build_valkyrie.py      writes the Valkyrie dataset and agent
valkyrie/metric.py             Valkyrie metric: accuracy per variant, situation, task type and field, plus code_switch_gap
```

## Add things

| To add | Do this |
| --- | --- |
| A task in an existing situation | Copy `situations/hospital/tasks/correction-01.yaml` to a new name, edit it, run `polyglot audio --task <name>` |
| A new slip-up type | Add a line to `situations/task_types.yaml`, then use it as `task_type` in a task |
| A new situation | Make `situations/<name>/` with a `situation.yaml` (copy hospital's) and a `tasks/` folder |
| A form field | Add it to the situation's `fields`. Its type is `text`, `integer` or a list of allowed values |
| A critical field | Add its name to the situation's `critical` list |
| A voice model | Add an adapter in `polyglot/models/` and a branch in `get_model` |
| Real recordings | Put one WAV per caller turn at `audio/<task>/<variant>/<turn>.wav`, or set `audio:` on the variant to another folder |

- Each task scores only the fields listed in its `expected`. Use `null` for a value the caller never settled; the model must leave that field empty.
- Every task needs a `control` variant. The other variant is `code_switched`.
- The situation's `finish` line is the caller's last turn in every call.

## Grading

1. The model submits the form by calling `submit_handoff` once, after the caller's last turn.
2. Code compares each field with the answer key: exact for numbers and allowed values, case-insensitive for text. A field's `normalize` rule (`digits`, `alnum`, `date`, `name`) strips formatting first, and a task's `accept` lists other spellings that count. No LLM is involved in form mode.
3. Each field is labelled `correct`, `wrong` or `missed`.
4. The task score is the share of correct fields. It is zero if a critical field is not correct, or if the form was submitted early, more than once or not at all.

The 40 tasks ported from Abdullah's dataset are drafts: their non-English lines still need bilingual review. `hospital/correction-01` uses robotic espeak audio.

## First run

```bash
python -m venv .venv && .venv/bin/pip install -e '.[dev]'
cp .env.example .env                       # paste your keys
.venv/bin/polyglot list
.venv/bin/polyglot audio                   # ElevenLabs audio for any missing caller turns; --tts espeak for offline robotic audio
.venv/bin/polyglot run --model mock        # offline check: submits the answer key
.venv/bin/polyglot run --model elevenlabs_agent:eleven_realtime_v1_max --situation revenue
.venv/bin/polyglot run --model gemini_live:gemini-4-live --task correction-01
```

| Model spec | What the model hears |
| --- | --- |
| `openai_realtime:<model>`, `openai_audio:<model>`, `gemini_live:<model>` | Raw caller audio, end to end |
| `elevenlabs_agent:eleven_realtime_v1_max` / `_mini` | Raw audio into ElevenLabs' Realtime model (ASR, LLM and TTS tuned as one system) |
| `elevenlabs_agent:<llm>` | A pipeline: Scribe transcript, then the LLM, then TTS |
| `deepgram_agent:<llm>` | Deepgram Voice Agent: nova-3 listening, an OpenAI text model, Aura voice |
| `text_control:<gemini live model>` | Not voice: the caller's scripted words as text, to separate audio errors from task errors |
| `mock` | Nothing. It submits the answer key, for offline checks |

## Run on Valkyrie

```bash
.venv/bin/python scripts/build_valkyrie.py --situation hospital
valk dataset push polyglot/hospital build/valkyrie/dataset
valk agent push build/valkyrie/agent
valk run start --agent polyglot-voice --dataset polyglot/hospital --provider modal \
  --model elevenlabs_agent:eleven_realtime_v1_mini -s ELEVENLABS_API_KEY elevenlabs --follow
```

- The verifier needs no keys or models: it compares the submitted form with the answer key.
- On Valkyrie the `mock` model has no answer key, so it submits an empty form and scores zero.
