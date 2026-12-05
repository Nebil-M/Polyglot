# Polyglot
Eval framework for voice-first models under code-switching, mixed grammar and noisy speech, across sales, support, negotiation and meeting tasks.

## First run

```bash
python -m venv .venv && .venv/bin/pip install -e '.[dev]'
.venv/bin/python scripts/espeak_placeholder_audio.py   # robotic placeholder audio, needs espeak-ng + ffmpeg
export AI_GATEWAY_API_KEY=...                            # Vercel AI Gateway key
.venv/bin/polyglot run --model openai_realtime:openai/gpt-realtime-2
```

## Run on Valkyrie

Each call record becomes one Valkyrie task. The `polyglot-voice` agent plays the call and the follow-up question to a realtime model and saves its spoken answer. The task's verifier transcribes the answer, has an LLM judge label the five fields, and writes `reward.json`. `metric.py` reports accuracy per variant and `code_switch_gap` (English-only minus code-switched).

```bash
.venv/bin/python scripts/build_valkyrie.py               # --judge-via valkyrie uses Valkyrie's Model Gateway for grading
valk secret set vercel-ai-gateway                       # value: your Vercel AI Gateway key
valk dataset push polyglot/hospital-smoke build/valkyrie/dataset
valk agent push build/valkyrie/agent
valk run start --agent polyglot-voice --dataset polyglot/hospital-smoke \
  --model openai/gpt-realtime-2 --provider modal \
  -s AI_GATEWAY_API_KEY vercel-ai-gateway --follow
```
