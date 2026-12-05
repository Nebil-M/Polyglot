## Interpretation (hand-written; the numbers in this report are auto-computed and move as runs land)

1. **The failure exists and WER misses it.** About half of all task failures happen on a critical turn
   the system transcribed with WER ≤ 10%, and roughly a quarter to a third at WER = 0. A WER-based
   evaluation would call these calls perfect. A VoiceCodeBench-style "is the critical value in the
   transcript?" check is fooled by nearly the same calls (the **heard ✓ / action ✗** column, §4).
2. **Clearest in the cascade, where the transcript is the model's real input.** For
   `deepgram-agent-gpt-4.1-mini` the Nova-3 text *is* what the LLM reads, so a WER-0 failure is a
   reasoning/state failure after correct hearing: it ignores a repair ("Not seventy eight. Sixty
   eight." → submits 0678910422), concatenates the original and the repaired digits
   (0553184479449497), or mis-composes Polish hundreds read correctly by the ASR (612345076 for
   *sześćset dwanaście, trzysta czterdzieści, … pięćset siedemdziesiąt sześć*).
3. **WER is not useless, and for Gemini Live it tells a partly different story.** WER is weakly
   predictive overall (AUROC ≈ 0.67; within-case lower, see §2). It is most predictive for
   gemini-4-live, but that system's within-case AUROC is ≈ 0.5, so its signal mostly marks *which*
   cases and variants are hard (intra turns), not which individual call failed. The reason is not
   hearing errors in the usual sense: on *intra* turns the Live API's
   input transcript often drops the code-switched part or the repair, and in many failing calls the
   submission carries the same pre-repair value the transcript shows (OL5118, GR4096, 0553184479,
   April 24). There, high WER and failure are two symptoms of one miss. But it is noisy in both
   directions: dozens of truncated or paraphrased Gemini transcripts still pass, and some contain only
   the already-resolved final value ("612340576" for a turn that spoke three groups plus a
   correction). So the transcriber is not verbatim.
4. **Caveat: Gemini Live's input transcription is a side channel.** It is produced by a separate
   transcription feature, not by the model that acts. It is not necessarily what the model
   "understood". Gemini "low-WER failures" show that the transcript was right while the action was
   wrong; they do not prove the model heard correctly. The cascade rows carry no such caveat.
5. **Method caveats.** Numbers are split into per-digit tokens, so grouping is never charged. Rarely
   this hides a real loss of structure: "Sorry, not 7868" for "not seventy-eight: sixty-eight" scores
   WER 0. Arabic dialect spelling is not standardized (e.g. تلاتة/ثلاثة, Persian ی/ک in Nova-3
   output), which inflates cascade WER on Arabic even after letter normalization. The ITN is
   rule-based and was spot-checked on all 108 turn-1 reference scripts. Audio is synthetic TTS. This
   is trial 1 only. Per-system failure counts are small (10–30), so treat per-system AUROCs as
   descriptive (see the bootstrap CIs).
6. **Takeaway.** Transcript fidelity is necessary but far from sufficient. The errors that matter here
   are about which of several correctly heard values is the caller's *final* one, and only an
   action-level check catches them.
