# ElevenLabs: end-to-end voice task evaluation

The general Polyglot benchmark covers healthcare administration, customer
support, workplace productivity, and revenue. This provider evaluates real
ElevenAgents conversations using prerecorded customer turns and an actual
client-tool handoff, not just speech synthesis or transcription.

## Run

1. Install the WebSocket dependency: `python3 -m pip install -r benchmark/requirements-eleven.txt`.
2. Set `ELEVENLABS_API_KEY` in your environment, with access to TTS, agents,
   and tools. Never put the key in the repo. On macOS, if your Python install
   has an outdated certificate bundle, set `SSL_CERT_FILE=/etc/ssl/cert.pem`
   or use a valid CA bundle; do not disable verification.
3. Run one pair:

```sh
python3 -m benchmark.eleven_voice --case healthcare-department-ar-en --synthesize --run
```

Run four representative pairs (one per domain):

```sh
python3 -m benchmark.eleven_voice --synthesize --run \
  --case healthcare-department-ar-en \
  --case support-wrong-item-pl-en \
  --case workplace-tentative-fr-en \
  --case revenue-budget-correction-ar-en
```

Omit filters for all 40 draft pairs. Each case involves two separate
conversations; API use consumes credits. `--synthesize` alone generates audio.
`--run` reuses existing audio. Agent and client-tool IDs are cached in an
ignored local JSON file; the runner creates authenticated test agents once per
domain, with a shared client tool. No external records, bookings or purchases
are made. Generated audio, IDs and raw runs are ignored by Git.

## Experimental controls

- Same task, reference and evaluation policy across both conditions.
- Same voice, model, settings and byte-identical first and final customer
  turns. Only the intervening customer turn differs. Explicit IDs are
  spoken digit-by-digit; monetary values and quantities are naturally
  verbalized. Follows the speech-normalization idea in CoSE-E.
- Live multi-turn audio is sent to ElevenAgents in PCM chunks, with no
  gold transcript included. The agent receives the domain schema, but not
  case answers; it must defer the handoff until the fixed final request.
- Task handoff is captured from the actual client tool call, not from an
  LLM judge's interpretation of prose. Premature, duplicate or missing
  submissions fail protocol gating. Each call is simulated locally.
- Store actual provider transcriptions, agent messages, audio, full tool
  events, input hashes, and per-field correctness. Technical failures
  are reported in coverage rather than silently scored as failures.

These are controlled synthetic speech experiments. They do not yet represent
human accents, spontaneous switch points, real conversation noise, or an
adaptive caller. The current set is draft and requires bilingual audio review;
do not interpret the results as an estimate of general population behavior.
Use human-recorded turns separately with the same replay protocol.

The CRM sandbox is an optional revenue-specific extension. Its scoring of
simulated state mutations is distinct from this general handoff benchmark.

## Standalone Scribe diagnostics

Inspect recognition independently of the agent's LLM and tool decisions:

```sh
python3 -m benchmark.eleven_voice --case healthcare-department-ar-en --transcribe
```

Scribe reads the exact same caller WAVs. The report includes reference and
actual transcript, surface WER per turn, and mean WER for the switched turn
specifically (so the identical setup and fixed request do not dilute it).
Number formatting or spelling can inflate surface WER; it is not the
semantic task metric.

For a disconnected or timed-out call, rerun only the missing condition with
`--variant mixed` (or `--variant english`). Keep the original successful
attempt, report technical failures separately, and combine only matching
case/configuration/audio hashes for paired analysis.

## Measured pilot and targets

[See the recorded pilot](examples/PILOT.md), [audio fixtures](examples/audio/) and raw task traces.
The 40 cases have explicit switch-target annotations in `targets.py`;
report their success separately from the strict full-record score and next-action
correctness. Names and spelling are especially important to distinguish from
task-sensitive meaning.
