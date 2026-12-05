## C. Interpretation (hand-written; numbers above are auto-computed and may move as runs land)

**What is and is not established.**
- **Human agreement: not yet measured.** The 40-item blind sheet is built (stratified system × variant ×
  pass/fail, seed 0, 20 pass / 20 fail by the hidden grader). The deterministic verdict appears nowhere in
  `sheet.csv`/`sheet.html`/`sample.json`; `agreement.py` looks it up from the runs at scoring time.
  Until someone labels it, do not claim a human κ.
- **LLM-judge agreement is near-perfect, and that is expected.** The judge sees the gold values, so it
  tests the deterministic grader's *matching* (JSON parsing, normalization, exact compare, the protocol
  rule), not whether the gold labels are right. On that question the grader holds up: every
  disagreement is a call whose tool call violated the declared schema (flat arguments, no `record_json`)
  while the values were right. No real call was failed for a pure formatting reason (category `format`
  = 0), none was passed that the judge thought wrong, and the judge raised no gold disputes on any call.
- **The judge is not a rubber stamp.** In the perturbation check it rejected every semantically wrong
  single-field edit (pre-repair phone, 120000 vs 125000, USD vs SAR, tuesday vs thursday, morning vs
  afternoon, firm vs conditional, premium vs null) and accepted every format-only edit. It also failed
  the real gemini-4-live call whose `record_json` was invalid JSON (agreeing with the grader).
- **Known grader strictness, currently harmless.** `benchmark.revenue.eval.exact` requires `type(actual) is int`
  for integer gold, so `"125000"` (string) would fail although a human would accept it; no real
  submission hit this. Schema strictness is the only strictness that bites: 2 Deepgram trial-1 calls
  (1.4% of that system's 144). Decide one policy and state it: keep strict (and report them as
  schema/protocol failures, as `wer_vs_fidelity.py` does with `failure_mode = schema`), or accept
  flat arguments.
- **What only humans can check:** whether the gold value is what the audio says (TTS rendering, dialect
  numerals), and whether "final intent" is right for inferential targets (conditional / unresolved /
  withdrawn instructions). The sheet gives labelers the audio, the native script, the English meaning
  and the gold, and asks them to label against what the caller said and note gold disputes.
