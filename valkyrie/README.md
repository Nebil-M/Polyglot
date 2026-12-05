# Polyglot-Hard on Valkyrie (agent `polyglot-hard-voice`; datasets `polyglot-hard/hard-v2`, `polyglot-hard/hard-v3`, `polyglot-hard/exact`)
48 tasks = 12 cases x {english, mixed, intra, native}; task id `<case_id>__<variant>`. Each task bakes 3 caller WAVs + `task.json` (prompt, no gold) into `/task`; gold lives only in `tests/expected.json`.
Reward = `target_pass` (all scored target fields exact-match AND exactly one `submit_polyglot_handoff` call on turn 2). Extra keys: `all_pass`, `action_correct`, `target_score`, `variant/*`, `language/*`, `domain/*`, `field/*`.
1. Export (repo root): `../.polyglot-venv/bin/python -m valkyrie.export`  -> `valkyrie/datasets/hard-v2/`
2. Local check: `python3 valkyrie/agent/run_agent.py T/instruction.md ID --model gemini-live:gemini-3.8-live --task-dir T/environment --out-dir /tmp/o/artifacts && python3 T/tests/grade.py --expected T/tests/expected.json --artifacts /tmp/o/artifacts --out-dir /tmp/o/verifier` (needs GEMINI_API_KEY / DEEPGRAM_API_KEY in env)
3. Secrets (once): `printf %s "$GEMINI_API_KEY" | valk secret set polyglot-hard-gemini`; same for `polyglot-hard-deepgram`
4. Push: `valk agent push valkyrie/agent` and `valk dataset push polyglot-hard/hard-v2 valkyrie/datasets/hard-v2 --tag vN`
5. Run (judges): `valk run start --agent polyglot-hard-voice --dataset polyglot-hard/hard-v2@v1 --model gemini-live:gemini-3.8-live --provider modal --concurrency 1 --task-range 0:2 --follow`
   - Other systems: `--model gemini-live:gemini-4-live`, `--model deepgram:gpt-4.1-mini`. Drop `--task-range` for all 48 (keep concurrency low: Gemini free tier ~5 Live sockets).
6. Scores: `valk run show RUN_ID` (Final score = mean target_pass), `valk run results RUN_ID --output r.json`, then `python3 valkyrie/summarize.py r.json` for correct per-variant/language/domain/field means (Valkyrie's run-level group metrics average over all tasks, so they're diluted).
7. Per-task outputs: `valk run download RUN_ID --output .` -> `artifacts/{submissions,transcripts}.json`, `agent.wav`; verifier `details.json` has prediction vs expected and per-field checks.
Grader (`grader/grade.py`, stdlib only) is a vendored copy of the repo scoring (revenue/eval.exact, benchmark/run.score, targets, hard_run.evaluate_submissions); parity-checked 0 mismatches vs repo scorer.

## Datasets
| dataset | tasks | content |
|---|---|---|
| `polyglot-hard/hard-v2` | 48 | v2: 12 cases x 4 variants (`valkyrie/datasets/hard-v2`) |
| `polyglot-hard/hard-v3` | 48 | v3 exact values (phone/account/amount/date; `normalize` rules applied identically in `grader/grade.py` and `hard_run.evaluate_submissions`) |
| `polyglot-hard/exact` | 96 | v3 + v3b combined exact-value set (`valkyrie/datasets/exact`), tag `v1` |
`python -m valkyrie.export` writes all of them; `python -m valkyrie.check_parity` checks the vendored grader against the repo scorer on synthetic submissions for v2/v3/v3b (0 mismatches).
Push: `valk dataset push polyglot-hard/exact valkyrie/datasets/exact --tag v1`. Judge command (exact set, full):
`valk run start --agent polyglot-hard-voice --dataset polyglot-hard/exact@v1 --model gemini-live:gemini-3.8-live --provider modal --concurrency 4 --follow`
(v2: `--dataset polyglot-hard/hard-v2@v1 --model deepgram:gpt-4.1-mini` also verified hosted.)

## Hosted verification runs
| run id | dataset | model | tasks | score |
|---|---|---|---|---|
| `f6834397-da56-4282-a8cf-62cb8d80b12e` | hard-v3@1 | gemini-live:gemini-3.8-live | 2 (range 0:2) | 100% |
| `29e37555-7836-4d81-840e-538d04d87c8a` | hard-v2@2 | deepgram:gpt-4.1-mini | 1 (range 0:1) | 100% (Deepgram keep-alive fix works hosted) |
| `cb569e9b-0786-4471-a5d4-068ed0dbc975` | exact@1 | gemini-live:gemini-3.8-live | 96 (full) | 85.4% target_pass (82/96, 0 errors after retrying 1 errored task); all_pass 0.823, action_correct 0.990. Local trial 1 same model/dataset: 83/96 (86.5%); first-pass per-task agreement 88/95 (the flips are Gemini sampling variance) |
