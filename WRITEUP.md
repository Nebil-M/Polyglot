# Polyglot

**Project name:** Polyglot

**One-line summary:** Polyglot tests whether voice agents still take the right action when a caller switches language at the moment that matters. Across 52 tasks in 4 matched language conditions, the best system is fully right in every condition on only 77% of tasks, and a cascade on 25%.

**Tracks:** Voice, Revenue

**GitHub repository:** https://github.com/Nebil-M/Polyglot

**Demo video:** _link_

**Project site (optional):** [Leaderboard](benchmark/results/REPORT.md)

## Write-up

### What we measure

Bilingual callers switch languages at exactly the moment that matters. They correct a phone number in Gulf Arabic, read an account ID in French, or withdraw an approval in Polish. Polyglot measures whether a voice agent carries that meaning into the **correct action**.

Each task is a short phone call: setup → task-critical turn → "please submit". The agent hears audio only and must act through tools: a structured handoff record or writes to a simulated CRM. Every task is recorded in four matched language conditions, and the shared turns are byte-identical audio:

| Condition | Setup | Critical turn | Finish |
|---|---|---|---|
| English | EN | EN | EN |
| Full switch | EN | fully Arabic / French / Polish | EN |
| Mid-sentence switch | EN | switches inside the sentence; the decisive words are in the other language | EN |
| Fully native | other language | same audio as full switch | other language |

Only the language of the meaning-bearing span changes:
- English vs full switch is the cost of switching.
- Fully native vs full switch holds the critical audio fixed and changes only the surrounding language.
- Full switch vs mid-sentence compares a switch between turns with a switch inside a sentence.

The headline **Polyglot score** is the share of tasks an agent gets fully right in all four conditions. That is a direct test of whether its understanding survives code-switching.

### Why existing evals miss it

Speech recognition is graded on words, and word error rates near 2% make it look solved. A call still fails on the one value that matters. In our runs, half of all task failures happen on turns transcribed with WER ≤ 10%, and 29 failing calls contain the correct value in the system's own transcript.

| Eval | What it grades | What it misses for this problem |
|---|---|---|
| VoiceCodeBench | exact codes and identifiers in transcripts | English dictation only; no action |
| Audio MultiChallenge, Full-Duplex-Bench | self-corrections and repairs | English; not matched across languages |
| τ-Voice, EVA-Bench | end-to-end task success | audio and language are not held fixed, so a failure can't be traced to the language switch |
| Real World VoiceEQ, Speech Agent Arena | tone, preference | no controlled language manipulation |
| Revenue Bench | CRM state and deal artifacts | text input, no speech |

Polyglot adds four things:
1. Matched language conditions with identical shared audio.
2. Exact values spoken in the caller's own language, with digit-level self-repairs.
3. Grading of the resulting action and CRM state rather than the transcript.
4. A same-model text control that separates failures of hearing from failures of reasoning.

### Tasks

52 tasks × 4 conditions = 208 scored calls per system, in three task types:

| Task type | Tasks | What the critical turn carries |
|---|---:|---|
| Exact values | 34 | phone numbers, account IDs, amounts, currencies, seats, discounts and dates spoken in the caller's language: digit-level repairs ("not seventy-eight, sixty-eight"), French vigesimal numbers, Polish inflected numerals, positional corrections ("the middle part is two one three"), several stacked corrections in one turn |
| Semantic changes | 12 | withdrawn instructions, conditional consent, multiple revisions, a sister company's quantity that must not be used, negated days |
| CRM actions | 6 | the same kinds of spoken changes, which must land in a simulated CRM: update the right opportunity, then create a quote or a follow-up, without touching a namesake account (Birchwood Health vs Birchwood Dental) |

- **Languages:** Arabic in four varieties (Gulf, Egyptian, Levantine, Modern Standard), French and Polish. Each is spoken by a dialect-native voice.
- **Reference answers:** every task has a reference record and named target fields. Each answer has one correct value that a fluent speaker would agree on, such as the corrected phone number, the final seat count, or "budget pending, so confirm before quoting".
- **Why it matters:** these are the values a real agent writes into a booking, a quote or a CRM. A wrong digit sends the callback to the wrong number. A missed withdrawal sends a quote the customer never approved.
- **Excluded:** two tasks that depend on a fixed "today" are left out for every system, because the stated date conflicts with the models' real clocks. Their raw results are kept.

### Grader

The grader is code only; no model is in the scoring path.

- **Field checks:**
  - Phones are compared as digits and IDs as letters and digits.
  - Dates are compared as month and day, since no caller states a year.
  - Amounts are integers with a currency, and statuses and actions come from fixed lists.
  - Names are compared ignoring case, spacing and punctuation.
- **Strict pass:** every field is right, the action is right, and there is exactly one submission, made after the caller asks. Premature, duplicate or malformed calls fail. For CRM tasks, the final state must equal the reference, the namesake account must be untouched, and nothing may be written early.
- **Human agreement:** native speakers of Arabic, French and Polish labeled a stratified sample of 40 calls without seeing the grader's verdict. Agreement is 40/40. Three initial disagreements were resolved: two labeling slips, and one date where only the unspoken year differed, which led to the month-and-day rule.
- **Independent check:** an LLM judge that sees the reference meaning and the raw tool calls agrees with the grader on 99.4% of 720 calls (κ = 0.969).
- **Text control:** the same model and instructions, given the caller's words as text instead of audio. It shows whether a failure comes from hearing or from reasoning.

### Results

| Rank | System | Polyglot score [95% CI] | Per-call pass | English | Full switch | Mid-sentence | Native |
|---|---|---:|---:|---:|---:|---:|---:|
| 1 | Gemini 3.1 Flash Live | **76.9%** [64, 86] | 91.8% | 94% | 94% | 94% | 85% |
| 2 | Gemini 4 Live | **63.5%** [50, 75] | 85.6% | 88% | 90% | 83% | 81% |
| 3 | Gemini 3.8 Live | **55.8%** [42, 68] | 84.6% | 88% | 92% | 75% | 83% |
| 4 | Deepgram Voice Agent (Nova-3 → GPT-4.1-mini) | **25.0%** [15, 38] | 57.2% | 75% | 62% | 52% | 40% |
| – | *Text control: Gemini 3.8 given the words as text* | *82.6%* | *94.0%* | *100%* | *91%* | *91%* | *94%* |

- **Speech-to-speech models can lose a mid-sentence switch.**
  - Gemini 3.8 Live gets 92% of fully switched turns right but only 75% of mid-sentence switches.
  - Its own transcript drops the non-English correction. For *"My number is zero five five, three one eight, four four seven nine. لا آسف، مو أربعة أربعة سبعة تسعة. أربعة أربعة تسعة سبعة"* it hears *"My number is 0553184479."* and files the retracted number.
  - The same model given the words as text gets it right.
- **The cascade loses non-English numbers.**
  - Deepgram falls from 75% in English to 40% fully native.
  - Its speech recognizer turns Egyptian *"ميتين وخمسين ألف"* (250,000) into `2501000`.
  - It appends a repaired phone number onto the old one (`0553184479449497`) and reads it back to the caller.
- **Hearing, not reasoning.** The text control scores 82.6% and passes most calls the voice systems fail. What remains is mostly tracking which of several stacked corrections is final.
- **Similar per-call scores, different robustness.**
  - Gemini 3.8 and Gemini 4 each pass about 85% of calls.
  - Gemini 4 is more consistent across languages (63.5% vs 55.8% of tasks).
  - Even the best system, Gemini 3.1 Flash Live, fails 23% of tasks in at least one language condition, mostly fully native.
- **CRM actions fail as state errors.**
  - A withdrawn Egyptian product switch is written as `product=premium`.
  - A Gulf Arabic seat correction is quoted at 85 seats instead of 72.
  - Quotes are created before the caller asks.
  - One agent writes 95 seats to the namesake account.
  - Across systems, 23/24 English CRM calls pass, versus 53/72 with a language switch.
- **Reliability.** Over three repeated runs, Gemini 3.8 Live drops from 85% pass@1 to 75% pass^3.

**Limitations:**
- **Synthetic speech.** Callers are dialect-native synthetic voices, which are cleaner than real phone audio.
- **Sample size.** With 52 tasks the intervals are wide, so we lead with mechanisms that can be checked in each call's transcript and audio.
- **Turn-taking.** It differs between systems, and technical failures are excluded and reported separately.

**Reproduce:** `./reproduce.sh` rebuilds every number and figure from the tracked results. `./reproduce.sh --live SYSTEM` reruns the calls, and the benchmark also runs hosted on Vals AI Valkyrie.


**Models evaluated:** gemini-3.1-flash-live-preview, gemini-4-live, gemini-3.8-live, deepgram-voice-agent (nova-3 + gpt-4.1-mini + aura-2), gemini-3.8-live text control

**Number of tasks:** 52 tasks × 4 language conditions = 208 scored calls per system

**Grader:** Code only. Every target field is checked exactly: phones as digits, IDs as letters and digits, dates as month and day, amounts as integers with a currency, and statuses and actions from fixed lists. There must be exactly one submission, made after the caller asks. CRM tasks must end in the reference state with no write to the namesake account. The grader agrees with native-speaker labels on 40/40 calls and with an independent LLM judge on 99.4% of 720 calls.

**Valkyrie org and run ID (optional):** polyglot / cb569e9b-0786-4471-a5d4-068ed0dbc975
