# Polyglot
Eval framework for voice-first models under code-switching, mixed grammar and noisy speech, across sales, support, negotiation and meeting tasks.

## First run

```bash
python -m venv .venv && .venv/bin/pip install -e '.[dev]'
cp .env.example .env                                    # paste OPENAI_API_KEY, GEMINI_API_KEY, ELEVENLABS_API_KEY
set -a && . ./.env && set +a
.venv/bin/python scripts/elevenlabs_call_audio.py --overwrite  # replace placeholder call audio
.venv/bin/polyglot run --model openai_audio:gpt-audio-1.5
.venv/bin/polyglot run --model gemini_live:gemini-4-live
.venv/bin/polyglot run --model elevenlabs_agent:gemini-3.8-flash --asr-model elevenlabs/scribe_v2 --judge-model none
```

- Model specs: `openai_audio:<model>`, `openai_realtime:<model>`, `gemini_live:<model>`, `elevenlabs_agent:<llm>`, `mock`.
- `elevenlabs_agent` creates a temporary ElevenLabs agent, streams the call live, and deletes the agent afterwards.
- The follow-up question is the ElevenLabs recording from `pilots/pl-en-correction/audio/follow-up.wav`.
- `scripts/espeak_placeholder_audio.py` writes robotic offline call audio for pipeline tests only.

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
