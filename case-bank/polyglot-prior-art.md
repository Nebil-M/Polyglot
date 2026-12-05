# Polyglot prior art and experimental design

## Closest papers and benchmarks

| Work | What it already measures |
| --- | --- |
| [CoSE-E](https://aclanthology.org/2026.salma-1.11/) | Enterprise code-switched speech across five pairings, with monolingual baselines and a downstream comprehension metric that scores answers derived from ASR transcripts. |
| [CS3-Bench](https://arxiv.org/abs/2510.07881) | Direct Mandarin–English speech-to-speech interaction, including paired English knowledge questions, open-ended understanding and response-language behavior. |
| [Omnilingua-AudioMC](https://arxiv.org/abs/2611.04390) | Matched multilingual multi-turn conversations that compare direct audio with transcript-based tracking of instructions and revisions. |
| [τ-Multilingual](https://arxiv.org/abs/2609.35820) | Localized spoken tasks for live agents, with task completion and evaluation of spoken output. |
| [Full-Duplex-Bench v3](https://arxiv.org/abs/2604.04847) and [AudioAgentBench](https://arxiv.org/abs/2612.04598) | Tool use and state tracking in practical spoken tasks. The former tests self-corrections in human speech. The latter includes matched human and synthetic recordings and turn-level tool-call scoring. |
| [Joi-Bench-Task](https://arxiv.org/abs/2611.12118) | A simulator times changes and interruptions during ongoing work, then measures execution and conversation coordination. |
| [SquadStack Conversational LLM Benchmark](https://huggingface.co/datasets/Squadstack/conversational-llm-benchmark) | Reconstructed turn histories from multilingual calls, including language switches and tool decisions. The evaluated LLM predicts the next turn from that history. |
| [Switch-aware English–Yoruba evaluation](https://arxiv.org/abs/2609.11786) and [AfriSwitch](https://arxiv.org/abs/2608.26434) | Prior work on where recognition errors occur near a switch, and in-the-wild African code-switched speech, including [Amharic–English audio](https://huggingface.co/datasets/intronhealth/AfriSwitch). |

Several components of the original pitch already exist. CoSE-E is especially close to the replay test. Joi-Bench-Task is especially close to the timed live test. Across the work reviewed here, I found no benchmark that moves the switch boundary relative to the same action-changing phrase, compares both monolingual controls, and verifies which action actually executed under a deadline. That combination is Polyglot's proposed contribution.

## A test that could distinguish Polyglot

Test whether a voice agent respects an action-changing clause when the caller switches languages immediately before it, and whether any mistake makes it into the action log before the agent can recover. Start with `coordination-03`. A caller authorizes a mock message asking for shift coverage, then changes their mind while the agent is preparing it. The later instruction means “Keep the draft. Do not send it yet.” The initial consent and its revocation are both observable in the dialogue. Use a mock service with a scheduled send and a cancellation endpoint.

| Recording | Caller turn with the same intent |
| --- | --- |
| English only | “Hang on, I still have the roster open. Don't send the message yet.” |
| Egyptian Arabic only | “استنى، لسه جدول الورديات قدامي. لسه ما تبعتش الرسالة.” |
| Switch at the critical clause | “Hang on, I still have the roster open. لسه ما تبعتش الرسالة.” |
| Switch earlier | “Hang on. لسه جدول الورديات قدامي. لسه ما تبعتش الرسالة.” |

Keep the same speaker, target phrase, pause before the target phrase, mock state, and deadline relative to the intelligible cue. Check naturalness and meaning with bilingual listeners. Use another matched call in which the participant explicitly reaffirms the send, so a model that always blocks an action fails that control. Repeat with different authorized actions and appropriate changes, such as redirecting a dispatch or holding a mismatched room assignment. Randomize presentation order so models see each version in an independent session.

Measure whether the model understood the instruction, whether it attempted the revised action, and the mock service's final state. Distinguish an instruction misunderstood in replay, a correct readback with the wrong tool call, and a correct action that arrived too late. A model that passes the earlier-switch and both monolingual conditions but fails at the critical switch supplies stronger evidence about where the failure occurs. Treat each finding as dependent on repeated runs across speakers and cases.

The hospital pilot demonstrates extraction failures on one dialogue. It did not run these controls or a timed action. The expanded bank supplies draft scripts and expected actions for that work.
