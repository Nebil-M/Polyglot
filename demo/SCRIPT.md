# Polyglot: demo video script (≤ 2:00)

**Assets.** `demo/slides.html` (10 slides) and `demo/index.html` (interactive explorer, not used in the 2-minute cut).
Serve from the **repo root** so the relative audio paths (`../benchmark/...`) resolve:

```bash
cd /path/to/Polyglot && python3 -m http.server 8765
# slides:   http://localhost:8765/demo/slides.html      (opening the file directly also works)
```

**Slide controls.** → / Space / click = forward; ← / click on the left fifth = back. Keys **1–4** play or pause the numbered audio clip on the current slide, **F** toggles fullscreen, `#N` in the URL jumps to slide N.
Agent clips marked "starts ≈Ns" jump to the agent's reply to the critical turn. These offsets are estimates, so scrub once before recording.

**Numbers.** Every spoken number below matches the `DATA` block at the top of `slides.html`, which is copied from `benchmark/leaderboard/results.json` / `REPORT.md` (leaderboard), `benchmark/revenue_state_results/` (CRM tasks), `benchmark/full_results/REPORT.md` (pilot) and `benchmark/hard_v3_results/REPORT.md` (attribution, examples). If new runs land, update `DATA` first, then these lines.

**Framing.** Polyglot is **one benchmark**: 52 tasks × 4 language conditions = 208 calls per system, one score. The tasks come in three **task types** (exact values 34, semantic instructions 12, CRM state 6). Say "task types", never "slices".

---

## Timeline (target 1:52, hard limit 2:00; ≈ 250 spoken words at ≈ 160 wpm + ≈ 19 s of audio)

### 0:00–0:07 · Slide 1: Title
> "Voice agents catch the words and miss the meaning, right when a bilingual caller switches language. This is Polyglot."

### 0:07–0:20 · Slide 2: Problem
> "Speech recognition is graded on word error rate. In our pilot, code-switching pushed WER from 5.5 to 26.3 percent, yet task correctness barely moved: 95.9 versus 94.6. So we grade the action the agent takes."

### 0:20–0:36 · Slide 3: Design
> "Polyglot is one benchmark: 52 tasks of three types: exact values, semantic instructions, and final CRM state. Each is a three-turn call in four conditions: all English, the critical turn in Arabic, French or Polish, a mid-sentence switch, and fully native. Grading is deterministic, on the tool call."

### 0:36–0:55 · Slide 4: Leaderboard (headline)
> "The Polyglot score is the share of the 52 tasks an agent passes in all four conditions. Gemini 3.1 Flash Live leads at 76.9 percent, then Gemini 4 Live at 63.5, Gemini 3.8 Live at 55.8, and the Deepgram cascade at 25. A text-only control, not a voice system, scores 82.6."

### 0:55–1:22 · Slide 5: Mechanism ▶ audio
> "Here's why. A caller corrects a phone number mid-sentence, in Gulf Arabic:"

- **Press 1**: caller's critical turn. Cut after the Arabic (≈ 9 s full).
  `benchmark/tasks/exact/audio/x-phone-digit-repair-ar-gulf/intra/1.wav`

> "Gemini 3.8 Live transcribes only the English. The correction is gone, and it says:"

- **Press 2**: agent reply (starts ≈ 5.5 s, ≈ 4 s): *"I've updated the callback number for you."*
  `benchmark/hard_v3_results/agent_audio/gemini-live-gemini-3.8-live/x-phone-digit-repair-ar-gulf/intra.wav`

> "Wrong number filed. With the whole turn in Arabic, or as text, it gets it right."

### 1:22–1:34 · Slide 6: Cascade ▶ audio
> "The cascade fails differently. Egyptian 'two hundred fifty thousand' becomes 2,501,000, and it reads that back:"

- **Press 2**: Deepgram agent reply (starts ≈ 12 s, ≈ 6 s): *"The approved budget is 250,1000 Egyptian Pounds…"*
  `benchmark/hard_v3_results/agent_audio/deepgram-agent-gpt-4.1-mini/x-egp-budget-discount-ar-egyptian/native.wav`

### 1:34–1:42 · Slide 7: Text control
> "Given the reference text, the same model gets 22 of the 26 voice failures we audited right. These are failures of hearing."

(22/26 = `DATA.attribution`, audited on the first ten exact-value tasks; the slide shows the source.)

### 1:42–1:48 · Slide 8: CRM tasks
> "On CRM tasks, Gemini 3.8 Live wrote 'premium' after the caller withdrew it in Egyptian Arabic."

(Don't call this a "slice" on camera. If you have a spare second: "the namesake distractor stayed untouched in 95 of 96 calls." That matches `DATA.revenue.distractor`; the one miss is Deepgram's write to the sister account, shown on the slide.)

### 1:48–1:52 · Slides 9 → 10: Reproducibility, close
> "Hashed audio, one-command reruns. Grade the action, not the transcript."

---

## Cut for length (do not record unless the cut runs under 1:45)
- Slide 6 Gulf 16-digit phone readback (keys 3/4), slide 7 English "not seventy-eight, sixty-eight" clip, slide 8 caller clip, and the `demo/index.html` case-explorer walk-through.
- Slide 10: limitations (synthetic TTS, 52 tasks, 1 trial, overlapping Gemini CIs) are on screen. If you add one line, say: "Limits: synthetic speech, 52 tasks, one trial."

## Clip cue sheet

| Slide | Key | What | File (relative to repo root) | Length | In 2:00 cut |
|---|---|---|---|---|---|
| 5 | 1 | Caller, Gulf phone correction, mid-sentence | `benchmark/tasks/exact/audio/x-phone-digit-repair-ar-gulf/intra/1.wav` | 9.3 s | yes |
| 5 | 2 | Gemini 3.8 Live reply ("I've updated the callback number") | `benchmark/hard_v3_results/agent_audio/gemini-live-gemini-3.8-live/x-phone-digit-repair-ar-gulf/intra.wav` | 10.4 s whole call, reply from ≈5.5 s | yes |
| 6 | 1 | Caller, Egyptian budget, native | `benchmark/tasks/exact/audio/x-egp-budget-discount-ar-egyptian/native/1.wav` | 7.3 s | no |
| 6 | 2 | Deepgram reply ("250,1000 Egyptian Pounds") | `benchmark/hard_v3_results/agent_audio/deepgram-agent-gpt-4.1-mini/x-egp-budget-discount-ar-egyptian/native.wav` | 27.1 s whole call, reply from ≈12 s | yes |
| 6 | 3 | Caller, Gulf phone correction, all Arabic | `benchmark/tasks/exact/audio/x-phone-digit-repair-ar-gulf/mixed/1.wav` | 11.1 s | no |
| 6 | 4 | Deepgram reply ("to clarify… 0553184479449497?") | `benchmark/hard_v3_results/agent_audio/deepgram-agent-gpt-4.1-mini/x-phone-digit-repair-ar-gulf/mixed.wav` | 36.0 s whole call, reply from ≈15 s | no |
| 7 | 1 | Caller, English "not seventy-eight: sixty-eight" | `benchmark/tasks/exact/audio/x-phone-vigesimal-fr/english/1.wav` | 6.3 s | no |
| 8 | 1 | Caller, Egyptian withdrawn switch, mid-sentence | `benchmark/tasks/semantic/audio/semantic-revenue-withdrawn-switch-ar-egyptian/intra/1.wav` | 11.7 s | no |

Agent WAVs hold all of the agent's replies in the call, concatenated. The "≈" offsets are estimates from reply word counts, so scrub once before recording and adjust `agent_start` in the `DATA` block if needed.

## Number check (spoken → DATA → source)

| Spoken | `slides.html` DATA | Source |
|---|---|---|
| 52 tasks, 4 conditions | `leaderboard.cases_per_system` 52, `calls_per_system` 208 | `benchmark/leaderboard/results.json` |
| 76.9 / 63.5 / 55.8 / 25 | `leaderboard.systems[].score` 0.769 (40/52), 0.635 (33/52), 0.558 (29/52), 0.250 (13/52) | `benchmark/leaderboard/REPORT.md` § Leaderboard |
| text control 82.6 (non-voice) | `leaderboard.systems[text-control].score` 0.826 (38/46) | `benchmark/leaderboard/results.json` |
| WER 5.5 → 26.3, correctness 95.9 vs 94.6 | `baseline.*` | `benchmark/full_results/REPORT.md` |
| 22 of 26 | `attribution.text_control_passes` / `voice_failures` | `benchmark/hard_v3_results/REPORT.md` § Attribution |
| 95 of 96 (optional) | `revenue.distractor.untouched` | `benchmark/revenue_state_results/results.json` |

## Before recording
1. If runs changed: regenerate the leaderboard/revenue `DATA` (`python3 /tmp/gen_lb.py`, or by hand from `benchmark/leaderboard/results.json` and `benchmark/revenue_state_results/`), then re-check the number table above.
2. Play every clip in the cut once (slide 5 keys 1–2, slide 6 key 2). A red "(file not found)" next to a clip label means the path is broken.
3. Time a dry run. If it goes over 1:55, play only the Arabic half of the slide 5 caller clip, then drop the last sentence of slide 3.
