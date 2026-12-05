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
