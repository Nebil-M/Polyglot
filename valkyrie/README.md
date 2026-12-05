# Polyglot-Hard v2 on Valkyrie (dataset `polyglot-hard/hard-v2`, agent `polyglot-hard-voice`)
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
