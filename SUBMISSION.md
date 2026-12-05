# Submission form text

**Project name:** Polyglot

**One-line summary:** Polyglot tests whether voice agents still take the right action when a caller code-switches at the moment that matters (a phone number repaired in Gulf Arabic, an account ID corrected mid-sentence, a budget approval withdrawn in Polish). Across 52 tasks in 4 matched language conditions, the best system gets only 77% of tasks right in every condition and a cascade gets 25%, while the same model given text gets 83%.

**Tracks:** Voice, Revenue

**GitHub repository:** https://github.com/Nebil-M/Polyglot (branch `revenue-voice-eval`; `./reproduce.sh` regenerates every report offline)

**Models evaluated:** gemini-3.1-flash-live-preview, gemini-3.8-live, gemini-4-live, deepgram-voice-agent (nova-3 + gpt-4.1-mini + aura-2), gemini-3.8-live text control; v1: elevenlabs-agents

**Number of tasks:** 52 tasks × 4 language conditions = 208 scored calls per system (34 exact-value, 12 semantic-intervention, 6 CRM-action tasks)

**Grader:** Deterministic code checks. Each target field must match exactly (phones and IDs digit for digit, dates by month and day, integer amounts and currency). Exactly one tool submission is allowed, after the caller asks. For revenue, the final CRM state must equal gold, the namesake account must be untouched, and there must be no premature writes. No LLM judge is in the scoring path. Checked against native-speaker labels on 40 calls: 40/40 agreement, after resolving 3 disagreements (two labeling slips and the date-year rule). An independent LLM judge agrees on 99.4% of 720 calls.

**Valkyrie org and run ID:** polyglot / cb569e9b-0786-4471-a5d4-068ed0dbc975 (hosted Modal run, 96 exact-value tasks, Gemini 3.8 Live: 85.4% target pass vs 86.5% locally)

---

## What we measure

Bilingual callers switch languages at the moment that matters: a correction, a withdrawn approval, a phone number read in their own language. Polyglot asks whether a voice agent **carries that meaning into the correct action**.

Every case is a 3-turn call (setup → task-critical turn → "please submit"). It is rendered in four matched conditions: `english`, `mixed` (critical turn fully in Arabic/French/Polish), `intra` (switch mid-sentence, with the decisive clause in the other language) and `native` (fully non-English). Shared turns are **byte-identical audio**, so the only thing that changes is the language of the meaning-bearing span. Arabic covers Gulf, Egyptian, Levantine and MSA, each with dialect-native voices. We grade the **tool call the agent makes**, not its transcript or its voice.

## Why existing evals miss it

ASR is scored on words, and WER near 2% looks solved. Yet a call fails on the one value that matters. VoiceCodeBench checks exact codes, but only in English dictation transcripts and without an action. Audio MultiChallenge and Full-Duplex-Bench test self-corrections, but in English. τ-Voice and EVA-Bench grade tasks, but they don't hold audio fixed while switching the language of the critical span, so they can't say *why* a task failed. Revenue Bench grades CRM state from text. Polyglot adds four things: matched english/mixed/intra/native conditions with byte-identical shared audio; exact values spoken in the caller's language with digit-level repairs; grading of the downstream action and CRM state; and a text-input control that separates failures of **hearing** from failures of **reasoning**. See `benchmark/RELATED_WORK.md` for a side-by-side comparison.

## Tasks

- **Exact-value set (headline, 22 cases × 4 conditions):** phone numbers, account IDs, budgets, currencies, seat counts, discounts and signing dates spoken in Gulf/Egyptian/Levantine/MSA Arabic, French or Polish. They include digit-level self-repairs ("not seventy-eight, sixty-eight"), French vigesimal numerals, Polish inflected numerals, positional corrections ("the middle part is two one three") and negated distractors. v3b (12 cases) was written and committed before any model ran on it, and it reproduces the v3 pattern. Two v3 relative-date cases are excluded from the headline for every system, because the policy's fixed "today" conflicts with the models' clocks; their raw results are kept.
- **Hard v2 (12 × 4):** multiple revisions, withdrawn instructions, conditional consent, entity attribution, "half of that". Mostly near ceiling, and we report that.
- **Revenue CRM state (6 × 4):** the same spoken corrections, but the agent must `update_opportunity` and then `create_quote` or `create_followup` in a simulated CRM with a **namesake distractor account** (Birchwood Health vs Birchwood Dental). It is graded on final state, quotes, follow-ups and side effects.
- Every case has a reference record and named target fields. Scripts were reviewed for gold consistency (no mismatches) and dialect fixes were applied (`benchmark/LINGUISTIC_REVIEW.md`). Native-speaker sign-off is still pending, and we say so.

## Grader

Code only: exact field match on the target fields, one submission on the final turn, and for revenue a full CRM-state diff. We also report a lenient score (correct value on any turn) to separate comprehension failures from protocol failures; on the headline set they almost never differ. Grader checks: unit tests, a Valkyrie-vendored copy with 0 mismatches against the repo scorer, an independent LLM-judge audit (99.4% agreement, κ = 0.969 on 720 calls), and a native-speaker audit of 40 calls (40/40 after resolving 3 disagreements: two labeling slips and a date where only the unspoken year differed).

## Results

**Polyglot score** = share of tasks the agent gets fully right in **all four language conditions** (English, full switch, mid-sentence switch, fully native). Every field must be exact, the action must be correct, the protocol followed, and for CRM tasks the final state must equal gold. 52 tasks × 4 conditions = 208 calls per system, trial 1.

| Rank | System | **Polyglot score** [95% CI] | Per-call pass | English | Full switch | Mid-sentence | Native |
|---|---|---:|---:|---:|---:|---:|---:|
| 1 | Gemini 3.1 Flash Live | **76.9%** [64, 86] | 91.8% | 94% | 94% | 94% | 85% |
| 2 | Gemini 4 Live | **63.5%** [50, 75] | 85.6% | 88% | 90% | 83% | 81% |
| 3 | Gemini 3.8 Live | **55.8%** [42, 68] | 84.6% | 88% | 92% | **75%** | 83% |
| 4 | Deepgram Voice Agent (Nova-3 → GPT-4.1-mini) | **25.0%** [15, 38] | 57.2% | 75% | 62% | 52% | **40%** |
| – | *Text control: Gemini 3.8 given the reference text (not voice)* | *82.6%* | *94.0%* | *100%* | *91%* | *91%* | *94%* |

Breakdown by task type (language-robust pass): exact values (34 tasks): 3.1 Flash 79%, Gemini 4 62%, Gemini 3.8 59%, Deepgram 15%. Semantic interventions (12): 67% / 75% / 58% / 42%. CRM actions (6): 83% / 50% / 33% / 50%. Full tables: [benchmark/leaderboard/REPORT.md](benchmark/leaderboard/REPORT.md).

- **Mid-sentence switches break speech-to-speech models.** Gemini 3.8 Live gets 92% of fully switched turns right but only 75% of mid-sentence switches. Its own transcript drops the non-English correction: "My number is 0553184479." for "…لا آسف، مو أربعة أربعة سبعة تسعة. أربعة أربعة تسعة سبعة". The text control passes the same call.
- **The cascade loses non-English numbers.** Deepgram falls from 75% in English to 40% fully native. Nova-3 turns Egyptian "ميتين وخمسين ألف" into `2501000` and appends a repaired phone number onto the old one (`0553184479449497`).
- **Transcript metrics miss these failures.** Half of all task failures happen on turns transcribed with WER ≤ 10%, and 29 failing calls have the correct value in the system's own transcript (`benchmark/wer_results/REPORT.md`).
- **CRM actions:** a withdrawn Egyptian product switch is written as premium, a Gulf seat correction is quoted at 85 instead of 72, quotes go out before the caller asks, and one write goes to the namesake account (Birchwood Dental).
- **Reliability:** over 3 trials, Gemini 3.8 Live drops from 85% pass@1 to 75% pass^3 on v3.
- **Even the best model is not robust.** Gemini 3.1 Flash Live drops to 85% fully native, and 23% of tasks fail in at least one language condition. The text control's 83% shows part of the remaining difficulty is reasoning over stacked corrections, not hearing.
- Intervals are wide (52 tasks), so we lead with mechanisms that can be checked in the transcripts and audio of every call.
