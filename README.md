# Polyglot
Eval framework for voice-first models under code-switching, mixed grammar and noisy speech.

A voice model hears a recorded phone call and a spoken follow-up question, then answers out loud. The answer is transcribed and graded field by field against an answer key. Every task has a code-switched call and a single-language control, so the score gap shows what code-switching costs.

## Layout

```
situations/
  task_types.yaml              slip-up types, shared by all situations
  hospital/                    one folder per situation
    situation.yaml             speakers + voices, model role, follow-up question, catalog of scorable fields
    tasks/correction-01.yaml   one file per task: task type, scored fields + expected answers, code_switched and control scripts
    audio/                     call audio: <task>-<variant>.wav
    grader_cases.yaml          hand-labelled answers the grader must agree with
polyglot/
  record.py                    loads situations and tasks into one CallRecord per variant
  models/                      voice models under test (adapters)
  tts/                         voice providers that turn task scripts into call audio
  asr.py                       transcribes the model's spoken answer
  scoring.py                   structured grading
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
| A scorable field | Add it to the situation's `fields`. Parts are `text`, `list` or a list of allowed values |
| A voice model | Add an adapter in `polyglot/models/` and a branch in `get_model` |
| Real recordings | Put the WAV/MP3 at `audio/<task>-<variant>.wav`, or set `audio:` on the variant |

- Each task scores only the fields listed in its `expected`.
- `settled_value` and `tentative_of` on a field turn "committed too early" into the `settled_too_early` label.
- `allow_extra` lists list parts where extra items are fine, such as extra clarifying questions.

## Grading

1. ElevenLabs Scribe transcribes the spoken answer.
2. An LLM fills the task's fields as JSON from the transcript only, quoting the words behind every value. It never sees the answer key. Values whose quote is not in the transcript are dropped.
3. Code compares choice values exactly. An LLM only decides whether two free-text values mean the same thing.
4. Each field is labelled `correct`, `partial`, `missed`, `wrong` or `settled_too_early`. Grading runs twice, and any disagreement sets `needs_review`.

Check the grader against hand labels with `polyglot check-grader --judge-model openai/gpt-5-mini`.

## First run

```bash
python -m venv .venv && .venv/bin/pip install -e '.[dev]'
cp .env.example .env                       # paste your keys
.venv/bin/polyglot list
.venv/bin/polyglot audio --overwrite       # ElevenLabs call audio; --tts espeak for offline robotic audio
.venv/bin/polyglot run --model elevenlabs_agent:eleven_realtime_v1_max
.venv/bin/polyglot run --model gemini_live:gemini-4-live --judge-model google/gemini-3.8-flash
```

| Model spec | What the model hears |
| --- | --- |
| `openai_realtime:<model>`, `openai_audio:<model>`, `gemini_live:<model>` | Raw call audio, end to end |
| `elevenlabs_agent:eleven_realtime_v1_max` / `_mini` | Raw audio into ElevenLabs' Realtime model (ASR, LLM and TTS tuned as one system) |
| `elevenlabs_agent:<llm>` | A pipeline: Scribe transcript, then the LLM, then TTS |
| `mock` | Reads out the answer key, for offline checks |

Use `--judge-model none` to skip grading and review answers by hand.

## Run on Valkyrie

```bash
.venv/bin/python scripts/build_valkyrie.py --situation hospital --judge-via openai-compatible \
  --judge-base-url https://polyglot--ep-polyglot-kimi-server.us-west.modal.direct/v1 --judge-model moonshotai/Kimi-K3
valk dataset push polyglot/hospital build/valkyrie/dataset
valk agent push build/valkyrie/agent
valk run start --agent polyglot-voice --dataset polyglot/hospital --provider modal \
  --model elevenlabs_agent:eleven_realtime_v1_mini -s ELEVENLABS_API_KEY elevenlabs --follow
```

- The grader is Kimi K3 on a Modal shared endpoint in the `polyglot` workspace, billed per request.
- The verifier reads the Valkyrie secrets `elevenlabs` (Scribe) and `polyglot-judge-key` (Modal proxy token `id.secret`).

