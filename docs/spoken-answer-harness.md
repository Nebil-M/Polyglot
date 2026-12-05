# Spoken-answer harness (`polyglot/`, data in `polyglot/situations/`)

The main benchmark ([`../benchmark/`](../benchmark/)) grades an agent's tool calls deterministically. This harness covers the other half: the model hears a recorded call plus a spoken follow-up question, answers out loud, and the answer is graded with an LLM extractor plus code checks. It uses the same idea: every task has a code-switched call and a single-language control, and the score gap is the cost of code-switching.

## Layout

```
polyglot/situations/task_types.yaml  slip-up types shared by all situations
polyglot/situations/hospital/
  situation.yaml                  speakers, model role, follow-up question, scorable fields
  tasks/correction-01.yaml        task type, expected answers, code_switched + control scripts
  audio/<task>-<variant>.wav      call audio
  grader_cases.yaml               hand-labelled answers the grader must agree with
polyglot/
  record.py                       loads tasks into one record per variant
  models/  tts/                   voice models under test; TTS for call audio
  asr.py  scoring.py              transcribe the spoken answer; grade it
  cli.py  runner.py               local runs (`polyglot` command)
  valkyrie_agent.py  valkyrie_grader.py   same pipeline as a Valkyrie agent + verifier
polyglot/build_valkyrie.py        writes the Valkyrie dataset and agent to build/valkyrie/
valkyrie/metric.py                accuracy per variant/situation/task type/field + code_switch_gap
```

To add a task, copy [`../polyglot/situations/hospital/tasks/correction-01.yaml`](../polyglot/situations/hospital/tasks/correction-01.yaml), edit it and run `polyglot audio --task <name>`. New slip-up types go in [`../polyglot/situations/task_types.yaml`](../polyglot/situations/task_types.yaml); new voice models are adapters in `polyglot/models/` wired into `get_model`.

## Run

```bash
python -m venv .venv && .venv/bin/pip install -e '.[dev]'
cp .env.example .env                          # API keys
.venv/bin/polyglot list                       # every call (task variant)
.venv/bin/polyglot audio --overwrite          # ElevenLabs TTS; --tts espeak for offline audio
.venv/bin/polyglot run --model mock           # offline check: mock reads out the answer key
.venv/bin/polyglot run --model openai_realtime:openai/gpt-realtime-2
.venv/bin/polyglot check-grader               # grader vs grader_cases.yaml
```

Model specs: `openai_realtime:<model>`, `openai_audio:<model>`, `gemini_live:<model>` (raw audio end to end), `elevenlabs_agent:<llm>` (Scribe -> LLM -> TTS; `eleven_realtime_*` uses ElevenLabs' realtime model), `mock`. Useful flags on `run`: `--judge-model` (default `openai/gpt-5-mini`, `none` skips grading), `--judge-runs`, `--asr-model`, `--output-dir` (default `outputs/`). `list`, `audio` and `run` accept `--situation` and `--task`; `check-grader` accepts `--situation`.

## Grading

1. ElevenLabs Scribe transcribes the spoken answer.
2. An LLM fills the task's fields as JSON from the transcript only, quoting the words behind each value. It never sees the answer key; values whose quote is not in the transcript are dropped.
3. Code compares choice values exactly; an LLM only judges whether two free-text values mean the same thing.
4. Each field is `correct`, `partial`, `missed`, `wrong` or `settled_too_early`. Grading runs twice (`--judge-runs 2`) and any disagreement sets `needs_review`.

Only fields listed in a task's `expected` are scored.

## Valkyrie

```bash
.venv/bin/python -m polyglot.build_valkyrie --situation hospital
valk dataset push polyglot/hospital build/valkyrie/dataset
valk agent push build/valkyrie/agent
valk run start --agent polyglot-voice --dataset polyglot/hospital --model mock --provider modal --follow
```
