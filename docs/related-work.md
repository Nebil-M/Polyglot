# Related work and what Polyglot adds

Polyglot asks one question: **when the language of a task-critical turn changes, does a voice agent still carry the intended meaning into the right action?** Several strong benchmarks cover parts of this; none isolates language as a controlled variable while grading executed actions.

| Benchmark | What it measures | Language / code-switch | Matched controls | Downstream action graded | Grading |
|---|---|---|---|---|---|
| [τ-Voice](https://taubench.com/leaderboard/?benchmark=voice) (Sierra) | Real-time voice agents on τ-bench customer-service tasks | Multilingual leaderboard slice; no controlled per-turn switch | Same tasks as text τ-bench | Yes, final database state | Deterministic |
| [Audio MultiChallenge](https://labs.scale.com/leaderboard/audiomc) (Scale) | Multi-turn memory, instruction retention, mid-utterance self-repair in real human speech | English | No | No, final response | Rubric / LLM |
| [Omnilingua-AudioMC](https://arxiv.org/abs/2611.04390) (Qwen) | Strictly parallel 10-language extension of Audio MultiChallenge; transcript vs direct speech | Parallel monolingual conversations; no code-switching | Transcript vs speech, aligned across languages | No, rubric items | Rubric |
| [VoiceCodeBench](https://www.vals.ai/benchmarks/voice-code-bench) (Vals AI) | Exact recovery of identifiers, amounts, paths from dictation | English | No | No, ASR only | Deterministic entity match |
| [EVA-Bench](https://servicenow.github.io/eva/) (ServiceNow) | Enterprise voice-agent task completion and call experience | Accent/noise perturbations, not languages | No | Yes | Hybrid (incl. LLM judge) |
| [Real World VoiceEQ](https://huggingface.co/spaces/HumeAI/rw-voice-eq) (Hume) | Paralinguistic understanding and expressive speech | Some multilingual coverage | No | No | Human ratings |
| [Full-Duplex-Bench](https://github.com/DanielLin94144/Full-Duplex-Bench) | Turn-taking; v3 adds tool use under disfluency/self-correction | English | No | Yes (v3 tool calls) | Deterministic |
| [RevBench](https://github.com/snorkel-ai/RevBench) (Snorkel × Rox) | Revenue agents producing CRM updates and memos in a synthetic company | Text only | n/a | Yes, CRM values with critical gates | LLM judge + code checks |
| [CoSE-E](https://arxiv.org/html/2609.35645) | Meaning preservation in genuinely code-switched speech; Answer Error Rate instead of WER | Code-switched (no Arabic) | No | Proxy (comprehension Q&A) | LLM judge |
| [ArzEn](https://aclanthology.org/2020.lrec-1.523/), [Mixat](https://aclanthology.org/2024.sigul-1.26/), [ESCWA](https://huggingface.co/datasets/arbml/ESCWA) | Arabic–English code-switched speech corpora (Egyptian, Emirati, UN) | Code-switched, dialectal | No | No, ASR only | WER |
| [Speech-MASSIVE](https://huggingface.co/datasets/FBK-MT/Speech-MASSIVE) | Spoken intent + slot labels in 12 languages incl. Arabic, French, Polish | Multilingual, single utterance | No | Intent/slot labels only | Deterministic |
| [SpokenWOZ](https://spokenwoz.github.io/) | Human–human spoken task-oriented dialogue, dialogue-state tracking | English | No | Dialogue state | Deterministic (JGA) |

## What is new in Polyglot

Downstream action grading from speech exists (τ-Voice, EVA-Bench, Full-Duplex-Bench v3); exact spoken values are tested in English ASR (VoiceCodeBench); code-switched meaning is studied at the transcript level (CoSE-E, ArzEn, Mixat). Polyglot combines them under a controlled design:

1. **Language as the only manipulated variable.** Each case has four conditions with byte-identical shared audio: English, a fully switched critical turn, an intra-utterance switch at the decisive phrase, and a fully native call. The native→mixed contrast separates *switching* cost from *language* difficulty.
2. **Executed decisions, graded deterministically.** Agents submit a structured tool call (or execute CRM actions in the revenue slice); fields affected by corrections, negation, conditional consent, entity attribution and exact spoken values are checked by code, not a judge.
3. **Arabic dialects as named conditions** (Gulf, Egyptian, Levantine, MSA) with dialect-native voices, plus French and Polish.
4. **Attribution.** A text-transcript control with the same instructions separates failures of hearing from failures of reasoning; WER is reported separately and never substitutes for task correctness.

Other close work identified in our team's prior-art review (Alex, branch `polyglot-live-eval-batch`, `case-bank/polyglot-prior-art.md`): CS3-Bench (Mandarin–English speech-to-speech), τ-Multilingual (localized spoken tasks), AudioAgentBench (matched human/synthetic recordings with turn-level tool calls) and Joi-Bench-Task (timed interruptions). Omnilingua-AudioMC is the closest in spirit — it shows transcript performance is an unreliable proxy for multilingual speech — but it compares languages in parallel rather than switching language inside a call, and grades rubric items rather than executed actions.

Synthetic speech is a limitation shared with τ-Voice and EVA-Bench simulators; Polyglot's audio is not a substitute for native-speaker recordings.

## Side by side: what each existing eval would score on our failures

Reference failures: an MSA account-ID repair (GR4096 → GR4069, `x-account-id-repair-ar-msa`) dropped by a speech-to-speech model; a cascade's ASR turning Egyptian "ميتين وخمسين ألف جنيه" (250,000 EGP, `x-egp-budget-discount-ar-egyptian`) into "2501000"; an unapproved or withdrawn budget (Polish `y-pending-board-pl`, French `hard-revenue-conditional-approval-fr`) still producing `create_quote`; the namesake record (`OPP-102`, e.g. Birchwood Dental vs Birchwood Health) being written (`revenue_state.py`). These are illustrative failure types, not scores.

| Eval | What it grades | Catches a Polyglot failure? | Why / why not |
|---|---|---|---|
| τ-Voice (Sierra) | Final database state on airline/retail/telecom calls; τ-i18n adds es/pt/hi/zh/ko packs with a text control | Partly | Its DB check would flag a quote or wrong-record write *if* a task contained one. But it has no Arabic, French or Polish, and no scripted per-turn switch (code-switching is named as a localization concern; we could not confirm it is tested) |
| Audio MultiChallenge (Scale) | Final response vs. rubric (LLM judge); Voice Editing axis for mid-utterance repairs | English repairs only | Does test self-repair, in real human English speech. Not matched across languages, no action graded |
| VoiceCodeBench (Vals AI) | STT transcripts: all target entities exact (TSR) | The digit error, if it were English | Exact-value scoring is what we would want, but on English dictation clips, transcript only: no speech-to-speech models, no action |
| EVA-Bench (ServiceNow) | Task completion, faithfulness, speech fidelity + experience (partly LLM-judged) | Wrong action, yes; language cause, no | Grades outcomes end to end; perturbations are accent/noise, not language |
| Full-Duplex-Bench (v3) | Deterministic mock-API tool calls from real disfluent human audio | English repairs, yes | Self-correction ("New York — wait, Boston") is a graded category; English, no matched language conditions |
| Real World VoiceEQ (Hume) | TTS/STS/understanding/ASR profiles, largely human-rated | No | No task action or exact-value target graded |
| Speech Agent Arena (Artificial Analysis) | Blind human preference Elo + Task Success Rate (correct final tool calls, LLM-judged) | Only by chance | Action-graded, but scenarios are mostly private and participant-driven; no controlled language or repair manipulation (language coverage not stated; uncertain) |
| Standard ASR WER | Word edit distance to reference | No | With a digit-normalized reference, "2501000" for 250000 is one substitution (~6% WER on this 16-token intra turn); a perfect transcript whose repair the agent ignores scores 0%; speech-to-speech models produce no transcript to score |
| RevBench (Rox/Snorkel) | CRM values with critical gates, memos (LLM judge + code) | Reasoning half only | Would penalize a gated quote or wrong record, but is text-only, so it cannot tell hearing from reasoning failures; it is closest to our text control |

## What Polyglot adds

1. **Matched conditions.** English, mixed, intra and native versions of each case, with byte-identical shared audio, so language is the only variable.
2. **Exact-value targets in the caller's language**, with digit-level repairs (swapped digits, 15 vs 50, French vigesimal).
3. **Action grading.** The downstream tool call or final CRM state is graded (including untouched distractors and no premature actions), not the transcript.
4. **Text-input control.** The same instructions on the transcript attribute each failure to hearing or to reasoning.
