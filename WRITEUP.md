# Polyglot: code-switching in voice agents, graded on the action

**Abdullah (Arabic), Nebil (French), Alex (Polish)** · Frontier AI Evals, Cornell, Dec 5 2026

## What we measure

Bilingual callers often switch languages at exactly the moment that matters: a correction, a withdrawn approval, a phone number read in their own language. Polyglot is one benchmark that isolates that variable. It asks whether a voice agent carries meaning delivered across a language switch into the correct action.

Every task is a three-turn call (setup → task-critical turn → "please submit"). The agent hears audio only. It must record the outcome through tool calls: a structured handoff, or CRM writes in the revenue task type. Each case has four matched conditions, and every shared turn is byte-identical audio:

| Condition | Setup | Critical turn | Finish |
|---|---|---|---|
| `english` | EN | EN | EN |
| `mixed` | EN | fully Arabic / French / Polish | EN |
| `intra` | EN | switches inside the utterance; decisive phrase in the other language | EN |
| `native` | other language | same audio as `mixed` | other language |

These conditions give three contrasts:
- `english→mixed` is the code-switch penalty.
- `native→mixed` holds the critical-turn audio fixed and changes only the surrounding language. This separates the cost of switching from the difficulty of the language.
- `mixed` vs `intra` compares a switch between turns with a switch inside a sentence.

Arabic is rendered in four named dialects (Gulf, Egyptian, Levantine and MSA) with dialect-native voices; French and Polish use native voices.

**Systems.** We evaluated complete voice systems on identical audio:
- Gemini 3.1 Flash Live, Gemini 3.8 Live and Gemini 4 Live (native speech-to-speech).
- Deepgram Voice Agent, a cascade: Nova-3 multilingual ASR → GPT-4.1-mini → Aura-2.
- A text control: Gemini 3.8 Live given the reference caller text.

## Why existing evals miss it

Prior work covers each ingredient separately. Downstream action grading from speech exists in τ-Voice, EVA-Bench and Full-Duplex-Bench v3. Exact spoken values are scored in English ASR transcripts (VoiceCodeBench). Self-repair is tested in English (Audio MultiChallenge, Full-Duplex-Bench v3). Code-switched meaning is studied at the transcript level (CoSE-E, ArzEn, Mixat). CRM state is graded from text (RevBench).

None of these holds the audio fixed while changing only the language of the critical span, so none can say whether a failure was *caused by* the switch. Standard WER also misses the failure mode. With a digit-normalized reference, "2501000" for 250,000 is a single substitution, about 6% WER on that turn. A perfect transcript whose repair the agent then ignores scores 0% WER. [benchmark/RELATED_WORK.md](benchmark/RELATED_WORK.md) has a side-by-side table showing what each existing eval would score on our failures.

## Tasks

The task families are task types of the same benchmark. They share the conditions, call structure and grading rule. Each dataset was committed before its first model run (commits `dfecb5a` v2, `129f961` v3, `9a449e9` v3b, `72f9be0` v4).

| Task type | Cases × conditions | Critical turn |
|---|---|---|
| (a) Exact values: v3 | 12 × 4 | phones, account IDs, amounts, currencies, dates; digit-level repairs ("not seventy-eight, sixty-eight"), French vigesimal, Polish inflected numerals, negated distractors |
| (a) Exact values: v3b | 12 × 4 | 12 fresh cases of the same kinds, committed before any model ran on them |
| (a) Exact values: v4 | 12 × 4 | 2–4 stacked exact values per turn, multiple corrections, several language switches inside one `intra` turn; no relative dates |
| (b) Semantic interventions: v2 | 12 × 4 | multiple self-repairs, withdrawn instructions, conditional consent, entity attribution, arithmetic reference ("half of that") |
| (c) Revenue CRM actions | 6 × 4 | the v2 revenue audio, with tools `update_opportunity` then `create_quote` or `create_followup`, in a simulated CRM with a namesake distractor (Birchwood Health vs Birchwood Dental) |

The revenue task type is the Revenue-track angle. It carries the same kinds of spoken corrections, but they must land in CRM state: the right opportunity, the right quote or follow-up, and no write to the namesake account.

Every case has a reference record and named target fields. A model-based linguistic review found no gold mismatches across the 34 v2/v3/v3b cases and led to dialect fixes; the affected audio was re-rendered and those calls rerun ([LINGUISTIC_REVIEW.md](benchmark/LINGUISTIC_REVIEW.md)). Native speakers reviewed a sample of calls during the grader audit; a full native pass on every script is still to do.

Two v3 relative-date cases are excluded from headline numbers for every system, on design grounds: the policy's fixed "today" conflicts with the models' real clocks (`benchmark/hard_v3/analysis.json`). Their raw results are kept. The exact-value task type therefore has 34 tasks × 4 conditions = 136 calls per system.

## Grader

The grader is code only; no LLM is in the scoring path.

- **Strict all-pass (headline).** Every expected field matches exactly: phones as digits, IDs as alphanumerics, dates as month-day (no year is spoken), integer amounts with currency, names ignoring case and spacing. The next action must also be correct. There must be exactly one submission, made after the caller asks; premature, duplicate or malformed calls fail.
- **Revenue all-pass.** The final CRM state must equal gold. The namesake accounts (`OPP-102/103`) must be untouched, nothing may be called before the final turn, and there must be exactly two calls (one update plus one quote or follow-up).
- **Diagnostics.**
  - *Target pass:* only the fields changed by the critical turn, under the same protocol.
  - *Lenient:* the last submission's values, regardless of turn. On the exact-value headline set, lenient and strict almost never differ.
  - *WER:* reported separately.
- **Text control.** The same instructions, with the reference caller text in place of audio. It uses Gemini 3.8 Live, so it attributes failures to hearing vs reasoning only for Gemini 3.8 Live. For the other systems it only tells us whether the words alone are hard for a text model.
- **Grader audit** ([benchmark/grader_audit/REPORT.md](benchmark/grader_audit/REPORT.md)).
  - An independent LLM judge sees the reference dialogue, the gold values and the raw tool calls, but never the grader's verdict. It is a secondary, non-human check.
  - **Human agreement:** native speakers (Arabic, French, Polish) labeled a stratified sample of 40 calls without seeing the grader's verdict. Agreement is **40/40**. 3 initial disagreements were resolved: two labeling slips, and one date where only the unspoken year differed, after which dates are compared on month and day ([benchmark/grader_audit/REPORT.md](benchmark/grader_audit/REPORT.md)).
  - The grader copy vendored into Valkyrie has 0 mismatches against the repo scorer.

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

![Leaderboard](demo/figures/leaderboard.png)


The leaderboard above gives one Polyglot score per system: the share of the 52 tasks passed under strict all-pass in all four language conditions. Full tables: [benchmark/leaderboard/REPORT.md](benchmark/leaderboard/REPORT.md).

**Strict pass by task type and condition** (calls passed):

| System | Task type | English | Full switch | Mid-sentence | Native |
|---|---|---:|---:|---:|---:|
| Gemini 3.1 Flash Live | exact values | 32/34 | 32/34 | 33/34 | 31/34 |
| | semantic | 11/12 | 11/12 | 11/12 | 8/12 |
| | CRM | 6/6 | 6/6 | 5/6 | 5/6 |
| Gemini 4 Live | exact values | 29/34 | 32/34 | 27/34 | 29/34 |
| | semantic | 12/12 | 11/12 | 11/12 | 10/12 |
| | CRM | 5/6 | 4/6 | 5/6 | 3/6 |
| Gemini 3.8 Live | exact values | 30/34 | 32/34 | **25/34** | 30/34 |
| | semantic | 10/12 | 12/12 | 10/12 | 9/12 |
| | CRM | 6/6 | 4/6 | 4/6 | 4/6 |
| Deepgram Voice Agent | exact values | 23/34 | **17/34** | **13/34** | **11/34** |
| | semantic | 10/12 | 10/12 | 10/12 | 6/12 |
| | CRM | 6/6 | 5/6 | 4/6 | 4/6 |
| *Text control (Gemini 3.8, text)* | exact values | 34/34 | 31/34 | 31/34 | 33/34 |
| | semantic | 12/12 | 11/12 | 11/12 | 10/12 |

**Findings.**
- **Speech-to-speech models can lose a mid-sentence switch.**
  - Gemini 3.8 Live passes 32/34 exact-value calls on a fully switched turn but 25/34 when the switch is inside the sentence.
  - Its own input transcript often drops the non-English clause. The Gulf phone repair *"…لا آسف، مو أربعة أربعة سبعة تسعة. أربعة أربعة تسعة سبعة."* is transcribed as *"My number is 0553184479."*, and the model submits the retracted number.
  - The pattern reproduces on cases written after the first results.
- **Hearing vs reasoning (Gemini 3.8 Live).** The same model given the caller's words as text passes 34/34, 31/34, 31/34 and 33/34 on exact values, and passes most calls it fails on audio. So for this model most failures are in the audio path. Not all of them are: on the MSA account-ID repair, the text control also fails.
- **The cascade loses non-English numbers.** Deepgram falls from 23/34 in English to 11/34 fully native on exact values. Its Nova-3 transcripts show where the value breaks:
  - Egyptian "ميتين وخمسين ألف" (250,000) is transcribed "250 1000" and submitted as `2501000`.
  - A Gulf phone repair keeps both the old and the new digit groups, giving `0553184479449497`.

  The text control is a different model from Deepgram, so we don't use it to attribute Deepgram's failures.
- **Stacked corrections are hard even as text.** On the hardest exact-value cases (several values and corrections in one turn), the text control drops to 8/12 tasks robust across conditions. Part of the remaining difficulty is tracking which of several stated values is final.
- **Similar per-call scores, different language robustness.** Gemini 3.8 and Gemini 4 pass about 85% of calls each, but 4 is more consistent across conditions (63.5% vs 55.8% of tasks robust). 3.8's failures concentrate on mid-sentence switches.
- **English failures exist.** *"Not seventy-eight: sixty-eight"* comes out as "7868" in Gemini 3.8 Live's transcript, and the old number is submitted. The text control gets it right.
- **CRM actions fail as state errors, not wording errors.**
  - An Egyptian withdrawal of a product switch is written as `product=premium`.
  - A Gulf seat correction is quoted at 85 instead of 72.
  - Quotes are created before the caller asks.
  - Deepgram writes 95 seats to the namesake account `OPP-102` during a Polish switch.
  - Across the four systems: 23/24 English calls pass, versus 53/72 switched calls.
- **Transcript metrics miss the failures.** Half of all task failures occur on critical turns transcribed with WER ≤ 10%. 29 failing calls contain the correct value in the system's own transcript ([benchmark/wer_results/REPORT.md](benchmark/wer_results/REPORT.md)).
- **Reliability.** Over repeated trials on the original exact-value cases, Gemini 3.8 Live goes from 85% pass@1 to 75% pass^3.

## Threats to validity

- **Synthetic speech.**
  - All caller audio is ElevenLabs TTS from dialect-native library voices, one voice per case. It is cleaner than real calls, and dialect phonology depends on the voice.
  - Results may not transfer to real bilingual speakers. Real recordings are the next step.
- **Draft scripts.**
  - Scripts were reviewed by a model for gold consistency and dialect, and native speakers checked a sample during the grader audit. A full native pass is still to do.
  - Unnatural code-switch points could make `intra` harder or easier than in real speech.
- **Small n per cell.**
  - Each system × task type × condition cell has 6–22 calls, one trial each for the leaderboard. Wilson intervals are wide, and McNemar p-values are descriptive.
  - We report direction and mechanism. Each claimed mechanism can be checked in the per-call transcripts and audio.
- **Text control scope.** It is one model (Gemini 3.8 Live). Hearing-vs-reasoning attribution holds only for that system. For the others, "text control also fails" means only that the words are hard for a text model.
- **Turn-taking differs by system.**
  - Gemini receives explicit activity markers. Deepgram uses its own voice-activity detection on streamed audio.
  - Technical failures are reported separately and never scored as semantic failures. Protocol failures (premature calls) are scored, and they may partly reflect endpointing rather than understanding.
- **Relative-date exclusion.** Two v3 cases are excluded symmetrically for all systems because of the fixed-date policy confound. Raw results are retained. v4 avoids relative dates.
- **Task overlap.** The revenue task type reuses the v2 revenue audio, so task types (b) and (c) are not independent samples.
- **Grader audit size.** The human audit has 40 items with one labeler per language, and the date rule was changed after reviewing the disagreements. The LLM judge is from the same model family as two evaluated systems.
- **Dataset commitment, not pre-registration.** Each dataset was committed before its first model run, which the git history shows. Analysis choices, including the relative-date exclusion, were made after v3's first run and are documented in `analysis.json`.
- **Earlier pilot.** The v1 ElevenAgents pilot (40 × 2) is kept unchanged in `benchmark/full_results/REPORT.md`. It is not part of the Polyglot score.
