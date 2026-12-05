# Polyglot: semantic fidelity of multilingual voice agents

**Abdullah (Arabic/English), Nebil (French/Amharic/English), Alex (Polish/English)** · Frontier AI Evals, Cornell, Dec 5 2026

## Thesis

Speech recognition is graded on words, but voice agents are deployed to act. Bilingual callers switch languages exactly when it matters — a correction, a withdrawn approval, a phone number read in their own language. **Polyglot measures whether a voice agent carries that meaning into the correct action**, holding everything else fixed.

## Design

Every case is a short phone call (setup → task-critical turn → "please submit"). The agent hears audio only and must call a tool with a structured record (handoff, quote, CRM update). Each case is rendered in **four conditions with byte-identical shared audio**:

| Condition | Setup | Critical turn | Finish |
|---|---|---|---|
| `english` | EN | EN | EN |
| `mixed` | EN | fully Arabic / French / Polish | EN |
| `intra` | EN | switches mid-utterance; decisive phrase in the other language | EN |
| `native` | other language | other language (same audio as `mixed`) | other language |

`english→mixed` is the code-switch penalty; `native→mixed` isolates the cost of *switching* with the critical-turn audio held identical; `mixed` vs `intra` contrasts inter- vs intra-utterance switching. Arabic is rendered in **Gulf, Egyptian, Levantine and MSA** with dialect-native voices; French and Polish use native voices.

Three dataset versions, each frozen before its first model run (git history is the pre-registration record):

| Set | Cases × conditions | What the critical turn tests |
|---|---|---|
| v1 (frozen, 80 calls) | 40 × 2 | Single corrections, uncertainty, conflicts across 4 domains |
| Hard v2 | 12 × 4 | Multiple self-repairs, withdrawn instructions, conditional consent, entity attribution, arithmetic references |
| Hard v3 (exact values) | 12 × 4 | Phone numbers, account IDs, amounts, currencies and relative dates read in the caller's language, with digit-level corrections |

A dedicated **revenue slice** reuses the v2 revenue audio with real CRM tools (`update_opportunity`, `create_quote`, `create_followup`) and a namesake distractor account; the grader checks the final CRM state and side effects, not the agent's words.

## Grading (deterministic)

- **Target pass** (headline): every field the critical turn changes is exactly right (normalized digits for phones, alphanumerics for IDs, ISO dates).
- **Action correct**, **strict full record**, raw field accuracy.
- **Protocol**: exactly one submission, after the caller asks; premature or duplicate tool calls fail.
- **Text control**: the same instructions with the gold caller text instead of audio attributes failures to hearing vs reasoning.
- WER is a separate diagnostic and never substitutes for task correctness.

## Systems

Complete voice systems on identical audio: Gemini 3.8 Live and Gemini 4 Live (native speech-to-speech), Deepgram Voice Agent (Nova-3 multilingual → GPT-4.1-mini → Aura-2 cascade), and the frozen v1 ElevenAgents cascade. Text control: a Gemini text model.

## Results

See [benchmark/hard_v3_results/REPORT.md](benchmark/hard_v3_results/REPORT.md), [benchmark/hard_results/REPORT.md](benchmark/hard_results/REPORT.md), [benchmark/revenue_state_results/REPORT.md](benchmark/revenue_state_results/REPORT.md) and the frozen [v1 report](benchmark/full_results/REPORT.md).

<!-- RESULTS -->

## Threats to validity

- **Synthetic speech.** All caller audio is ElevenLabs TTS (dialect-native library voices, one voice per case). It is cleaner than real calls; dialect phonology depends on the voice. Real bilingual recordings are the next step.
- **Draft translations.** Arabic (four dialects), French and Polish text was authored for this benchmark and still needs native-speaker review; each file is marked `draft`.
- **Small n.** 12 cases per hard set; paired McNemar p-values are descriptive. One run per condition per system.
- **Turn-taking differs by system.** Gemini receives explicit activity markers; ElevenAgents and Deepgram use their own voice-activity detection on streamed audio. Technical failures are reported separately, never scored as semantic failures.
- **Proper-name spelling** cannot be fully determined from speech; v1 sensitivity analyses report this, and the hard sets avoid name targets.
- **Ceiling effects.** v1 and v2 target fields are near ceiling for native speech-to-speech models; v3 was designed (before running) around exact values, where prior English-only work already shows large error rates.
