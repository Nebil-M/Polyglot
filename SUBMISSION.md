# Submission form text

**Project name:** Polyglot

**One-line summary:** Polyglot measures whether multilingual voice agents carry a caller's task-critical meaning (a corrected account ID, a phone number repaired in Arabic, a withdrawn approval in Polish) into the right action. Holding the audio fixed, a native speech-to-speech model drops mid-sentence corrections (95% → 68%), and a cascade loses about a third of non-English turns. The same model given text scores 97%.

**Tracks:** Voice, Revenue

**GitHub repository:** https://github.com/Nebil-M/Polyglot (branch `revenue-voice-eval`; `./reproduce.sh` regenerates every report offline)

**Models evaluated:** gemini-3.1-flash-live-preview, gemini-3.8-live, gemini-4-live, deepgram-voice-agent (nova-3 + gpt-4.1-mini + aura-2), gemini-3.8-live text control; v1: elevenlabs-agents

**Number of tasks:** 88 headline exact-value tasks (22 cases × 4 language conditions) + 48 Hard v2 + 24 revenue CRM-state + 32 pending-action + 80 v1 = 272 tasks

**Grader:** Deterministic code checks. Each target field must match exactly (phones and IDs digit for digit, ISO dates, integer amounts and currency). Exactly one tool submission is allowed, after the caller asks. For revenue, the final CRM state must equal gold, the namesake account must be untouched, and there must be no premature writes. No LLM judge is in the scoring path. An independent LLM-judge audit and a blind human-label sheet check the grader.

**Valkyrie org and run ID:** polyglot / RUN_ID_TBD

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

Code only: exact field match on the target fields, one submission on the final turn, and for revenue a full CRM-state diff. We also report a lenient score (correct value on any turn) to separate comprehension failures from protocol failures; on the headline set they almost never differ. Grader checks: unit tests, a Valkyrie-vendored copy with 0 mismatches against the repo scorer, an independent LLM-judge agreement audit (GRADER_AUDIT_TBD), and a blind human-label sheet (`benchmark/grader_audit/sheet.html`).

## Results

Exact-value set, trial 1, target pass out of 22 per condition:

| System | English | Mixed | Mid-sentence | Native | Total |
|---|---:|---:|---:|---:|---:|
| Gemini 3.1 Flash Live | 21 | 21 | 22 | 22 | 86/88 |
| Gemini 3.8 Live | 20 | 21 | **15** | 21 | 77/88 |
| Gemini 4 Live | 18 | 20 | 18 | 20 | 76/88 |
| Deepgram Voice Agent (Nova-3 → GPT-4.1-mini) | 20 | **15** | **13** | **15** | 63/88 |
| *Text control (Gemini 3.8, reference text)* | 22 | 21 | 21 | 21 | 85/88 |

- **Speech-to-speech can lose the mid-sentence switch.** Gemini 3.8 Live is near perfect on fully switched or native turns but falls to 15/22 when the switch is inside the sentence (English→intra: 6 pass→fail vs 1 the other way). Its own transcript drops the non-English correction: "My number is 0553184479." for "…لا آسف، مو أربعة أربعة سبعة تسعة. أربعة أربعة تسعة سبعة". It reproduces on the 12 fresh v3b cases (9/12 intra vs 11/12 elsewhere).
- **The cascade loses non-English numbers.** Deepgram drops from 20/22 in English to 13–15/22 (English→intra p=0.016, exact McNemar). Nova-3 turns Egyptian "ميتين وخمسين ألف" into `2501000` and appends a repaired phone number onto the old one.
- **Hearing, not reasoning.** The same Gemini model given the reference text scores 85/88. Most voice failures pass under text input (`demo/figures/attribution.png`).
- **Similar totals, different failure profiles.** Gemini 3.8 and 4 total 77 vs 76, but 3.8 fails on intra-sentence switches, while 4 fails evenly, including in English. Gemini 3.1 Flash Live is near ceiling here; v2 and revenue show its limits (REVENUE_31_TBD).
- **Revenue:** all three systems are near perfect in English (17/18 combined) and drop with language switches (38/54 combined). Failures include a withdrawn Egyptian product switch written to the CRM as premium, a Gulf seat correction kept at 85 instead of 72, a premature quote, and one write to the namesake account.
- Reliability over 3 trials (pass^3): PASSK_TBD.
- n is small (22 per condition), so we report exact paired tests descriptively and lead with the mechanism, shown in transcripts and audio for every call.
