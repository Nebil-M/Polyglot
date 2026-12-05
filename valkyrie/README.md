# Polyglot on Valkyrie (agent `polyglot-bench-agent`)

Two task sets are exported as Valkyrie task folders: **semantic** (12 cases x 4 conditions = 48 tasks) and **exact** (36 cases x 4 conditions = 144 tasks). Task id = `<case_id>__<condition>`. Each task bakes 3 caller WAVs + `task.json` (prompt, no gold) into `/task`; gold lives only in `tests/expected.json`.

Reward = `target_pass` (all scored target fields exact-match AND exactly one `submit_polyglot_handoff` call on turn 2). Extra keys: `all_pass`, `action_correct`, `target_score`, `variant/*`, `language/*`, `domain/*`, `field/*`. Exact-set `normalize` rules (digits / alnum / month-day date) are applied identically in `grader/grade.py` and `benchmark.voice_run.evaluate_submissions`; `python -m valkyrie.check_parity` checks the vendored grader against the repo scorer on synthetic submissions (0 mismatches).

1. Export (repo root): `../.polyglot-venv/bin/python -m valkyrie.export` -> `valkyrie/datasets/semantic/` and `valkyrie/datasets/exact/` (gitignored).
2. Local check: `python3 valkyrie/agent/run_agent.py T/instruction.md ID --model gemini-live:gemini-3.8-live --task-dir T/environment --out-dir /tmp/o/artifacts && python3 T/tests/grade.py --expected T/tests/expected.json --artifacts /tmp/o/artifacts --out-dir /tmp/o/verifier` (needs GEMINI_API_KEY / DEEPGRAM_API_KEY in env).
3. Secrets (once): `printf %s "$GEMINI_API_KEY" | valk secret set polyglot-bench-gemini`; same for `polyglot-bench-deepgram` (names referenced by `agent/contract.yaml`).
4. Push: `valk agent push valkyrie/agent`, then `valk dataset push <benchmark>/<dataset> valkyrie/datasets/<set> --tag <tag>`.
5. Run (judges): `valk run start --agent polyglot-bench-agent --dataset <benchmark>/<dataset>@<tag> --model gemini-live:gemini-3.8-live --provider modal --concurrency 4 --follow`
   - Other systems: `--model gemini-live:gemini-4-live`, `--model deepgram:gpt-4.1-mini`. Keep concurrency low (Gemini free tier ~5 Live sockets per key). Use `--task-range 0:2` for a smoke test.
6. Scores: `valk run show RUN_ID` (final score = mean target_pass), `valk run results RUN_ID --output r.json`, then `python3 valkyrie/summarize.py r.json` for per-condition/language/domain/field means (the run-level group metrics average over all tasks, so they are diluted).
7. Per-task outputs: `valk run download RUN_ID --output .` -> `artifacts/{submissions,transcripts}.json`, `agent.wav`; verifier `details.json` has prediction vs expected and per-field checks.

## Hosted verification runs
| run id | set | model | tasks | score |
|---|---|---|---|---|
| `f6834397-da56-4282-a8cf-62cb8d80b12e` | exact (earlier subset) | gemini-live:gemini-3.8-live | 2 (range 0:2) | 100% |
| `29e37555-7836-4d81-840e-538d04d87c8a` | semantic | deepgram:gpt-4.1-mini | 1 (range 0:1) | 100% (Deepgram keep-alive fix works hosted) |
| `cb569e9b-0786-4471-a5d4-068ed0dbc975` | exact (earlier 96-task subset) | gemini-live:gemini-3.8-live | 96 (full) | 85.4% target_pass (82/96, 0 errors after retrying 1 errored task); all_pass 0.823, action_correct 0.990. Local trial 1 same model and tasks: 83/96 (86.5%); first-pass per-task agreement 88/95 (the flips are Gemini sampling variance) |

These runs were scored before the month-day date rule and use datasets and an agent name published earlier; re-push under the current names to reproduce them.
