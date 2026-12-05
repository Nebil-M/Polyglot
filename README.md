# Polyglot

**Polyglot is a benchmark for code-switching in voice agents. It checks whether a voice agent still takes the right action when the caller switches language at the moment that matters.**

Each task is a short call. The task-critical meaning (a corrected account ID, a phone number repaired in Gulf Arabic, a budget approval withdrawn in Polish) arrives under one of four matched language conditions. All shared audio is byte-identical. Only the language of the critical span changes. We grade the action the agent actually took, in code.

[Write-up](WRITEUP.md) · [Demo page](demo/index.html) · [Related work](benchmark/RELATED_WORK.md) · [Track alignment](benchmark/TRACK_ALIGNMENT.md) · [Valkyrie / Vals AI](valkyrie/README.md)

## Leaderboard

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


![Target-field pass rate per system and condition, exact-value task type](demo/figures/heatmap_target_pass.png)
![Per-condition profile with Wilson 95% CIs; dashed = text control](demo/figures/condition_profile.png)

## What fails

These are real calls. Each one links to its full record, transcript and agent audio in the run folders ([cards](demo/figures/cards.html)).

1. **A mid-sentence Arabic correction never reaches the record** (Gemini 3.8 Live, speech-to-speech, `x-phone-digit-repair-ar-gulf`, intra).
   - Caller: *"My number is zero five five, three one eight, four four seven nine. لا آسف، مو أربعة أربعة سبعة تسعة. أربعة أربعة تسعة سبعة."* ("No sorry, not 4479. It's 4497.")
   - The model's own input transcript: *"My number is 0553184479."*
   - Submitted `0553184479`; gold is `0553184497`. The same model given the same words as text gets it right.
2. **The cascade's ASR corrupts an Egyptian amount** (Deepgram Voice Agent, `x-egp-budget-discount-ar-egyptian`, intra).
   - Caller: *"The approved budget is ميتين وخمسين ألف جنيه مصري"* (250,000 EGP).
   - Nova-3's transcript: *"250 1000 جنيه"*. The LLM submits `2501000`.
3. **A Gulf repair is appended, not applied** (Deepgram, `x-phone-digit-repair-ar-gulf`, mixed).
   - The ASR transcript keeps both the old and the corrected digit groups.
   - The agent reads back and submits `0553184479449497`; gold is `0553184497`.
4. **CRM state, not words** (revenue task type, `hard-revenue-*`, intra). Three calls:
   - *Withdrawn switch:* the caller says *"switch us to Premium"*, then withdraws it in Egyptian Arabic. Gemini 3.8 Live's transcript keeps only *"Actually switch us to premium. Leave the plan open for now."* It writes `product=premium` to the CRM.
   - *Seat correction:* the caller corrects 85 to 72 seats in Gulf Arabic. Gemini 3.8 Live's transcript keeps only the English 85, so it quotes 85 seats.
   - *Namesake account:* Deepgram writes to the namesake account `OPP-102` (Birchwood Dental, not Birchwood Health) during a Polish switch.

Some failures happen in English too. *"Not seventy-eight: sixty-eight"* comes out as `0678910422` from Gemini 3.8 Live, whose transcript reads *"Sorry, not 7868."* The text control passes it.

## Design

Each call has three turns: setup → task-critical turn → "please submit". The agent hears **audio only** and must make the call's tool calls on the final turn. Every case is rendered in four conditions, and the shared turns are byte-identical audio:

| Condition | Setup | Critical turn | Finish |
|---|---|---|---|
| `english` | EN | EN | EN |
| `mixed` | EN | fully Arabic / French / Polish | EN |
| `intra` | EN | switches inside the utterance; decisive phrase in the other language | EN |
| `native` | other language | same audio as `mixed` | other language |

The contrasts:
- `english→mixed` is the code-switch penalty.
- `native→mixed` holds the critical-turn audio identical and changes only the surrounding language.
- `mixed` vs `intra` compares a switch between turns with a switch inside a sentence.

Arabic is rendered in Gulf, Egyptian, Levantine and MSA, using dialect-native ElevenLabs library voices. French and Polish use native voices.

**Task types in one benchmark.** All task types share the same conditions, call structure and grading rule:

| Task type | Cases × conditions | What the critical turn carries | Files |
|---|---|---|---|
| (a) Exact values: v3 | 12 × 4 (10 in headline) | phones, account IDs, amounts, currencies, dates; digit-level repairs, French vigesimal, Polish inflected numerals | `benchmark/hard_v3/` |
| (a) Exact values: v3b | 12 × 4 | fresh cases of the same kinds, committed before any model ran on them | `benchmark/hard_v3b/` |
| (a) Exact values: v4 | 12 × 4 | 2–4 stacked exact values per turn, multiple corrections, several language switches inside one `intra` turn (results pending) | `benchmark/hard_v4/` |
| (b) Semantic interventions: v2 | 12 × 4 | multiple self-repairs, withdrawn instructions, conditional consent, entity attribution, "half of that" | `benchmark/hard/` |
| (c) Revenue CRM actions | 6 × 4 | the v2 revenue audio with tools `update_opportunity` → `create_quote` / `create_followup`, plus a namesake distractor account | `benchmark/revenue_state.py` |

Each dataset was committed before its first model run: `dfecb5a` (v2), `129f961` (v3), `9a449e9` (v3b), `72f9be0` (v4). The earlier v1 pilot (40 × 2 ElevenAgents calls, `benchmark/full_results/REPORT.md`) is kept unchanged. It is not part of the score.

## Grading

- **Code only.** No LLM is in the scoring path. Phones are compared as digits, IDs as alphanumerics, dates as month-day (no year is ever spoken), and amounts as integers with currency.
- **Strict all-pass (headline):** every expected field is correct, the next action is correct, and there is exactly one submission, made after the caller asks.
  - Premature, duplicate or malformed calls fail.
  - CRM calls pass only if the final state equals gold, the namesake account is untouched, there are no premature writes, and there is exactly one update plus one quote or follow-up.
- **Target pass:** the fields changed by the critical turn are right, under the same protocol. This is the per-task-type diagnostic in `*_results/REPORT.md`.
- **Lenient:** the last submission's values are right, regardless of turn. This separates comprehension failures from protocol failures.
- **Text control:** the same instructions with the reference caller text instead of audio. It runs on Gemini 3.8 Live, so it splits *that model's* failures into hearing vs reasoning. For other systems it only shows how hard the words are for a text model.
- **Grader audit:** **Human agreement:** native speakers (Arabic, French, Polish) blind-labeled a stratified sample of 40 calls. Blind agreement with the grader was **92.5% (κ = 0.85)**. All 3 disagreements were grader-fail / human-pass: one human slip (OL5118 vs OL5181), one premature submission the labeler overlooked, and one signing date with the wrong *year*, which the caller never says. After adjudication we changed the grader to compare dates on month and day only, and agreement is 40/40. Both numbers and every adjudication are in [benchmark/grader_audit/REPORT.md](benchmark/grader_audit/REPORT.md). A secondary independent LLM judge agrees on 99.4% of 720 calls (κ = 0.969). The Valkyrie copy of the grader shows 0 mismatches against the repo scorer.
- WER is reported as a separate diagnostic and never replaces task correctness.

## Why existing evals miss it

ASR benchmarks score words, and exact-value benchmarks such as VoiceCodeBench are English dictation with no action. Self-repair benchmarks (Audio MultiChallenge, Full-Duplex-Bench v3) are English. τ-Voice and EVA-Bench grade end-to-end tasks, but they do not hold the audio fixed while switching the language of the critical span. RevBench grades CRM state from text only. Polyglot combines four things:
- matched language conditions;
- exact values spoken in the caller's language;
- action and CRM-state grading;
- a same-model text control.

The side-by-side comparison is in [benchmark/RELATED_WORK.md](benchmark/RELATED_WORK.md).

## Reproduce

```bash
./reproduce.sh                      # offline: rebuilds every report, the leaderboard and the figures from the tracked run JSONs (no keys, no network)
./reproduce.sh --live SYSTEM        # reruns the exact-value task type; SYSTEM = gemini-3.8-live | gemini-4-live |
                                    #   gemini-3.1-flash-live-preview | deepgram-agent | gemini-text   (needs GEMINI_API_KEY / DEEPGRAM_API_KEY)
```

To run it hosted on Vals AI Valkyrie (exact-value set, 96 tasks; see [valkyrie/README.md](valkyrie/README.md)):

```bash
valk run start --agent polyglot-hard-voice --dataset polyglot-hard/exact@v1 --model gemini-live:gemini-3.8-live --provider modal --concurrency 4 --follow
```

Every scored call keeps its expected and predicted records, field checks, the system's own transcript of each turn and its spoken reply. Unit tests: `python -m unittest discover -s benchmark -t . -q`.

## Limitations

- **Synthetic speech.** The caller audio is ElevenLabs TTS with dialect-native library voices, one voice per case. It is cleaner than real phone audio, and dialect phonology depends on the voice. Real bilingual recordings are the next step.
- **Draft scripts.** The Arabic (four dialects), French and Polish scripts were written for this benchmark. A model-based review found no gold mismatches and led to the dialect fixes in [LINGUISTIC_REVIEW.md](benchmark/LINGUISTIC_REVIEW.md). Native-speaker sign-off is pending, and every file is marked `draft`.
- **Small n per cell.** There are 6–22 calls per system × task type × condition. Intervals are wide and paired tests are descriptive. We lead with mechanisms that can be checked in the transcripts.
- **Turn-taking differs by system.** Gemini gets explicit activity markers; Deepgram runs its own voice-activity detection on streamed audio. Technical failures are reported separately and never scored as semantic failures.
- **Relative-date exclusion.** The policy fixes "today", which conflicts with the models' real clocks. The two v3 relative-date cases are therefore excluded for every system, and their raw results are kept. v4 has no relative dates.
- **Overlap between task types.** The revenue task type reuses the v2 revenue audio with different tools and a different grader, so the two task types are not independent samples.

## Team

Abdullah (Arabic/English), Nebil (French/Amharic/English) and Alex (Polish/English). Alex's live barge-in experiment is on branch `polyglot-live-eval-batch`. All tasks are fictional; no real records, messages or payments are touched.
