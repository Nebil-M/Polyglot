# Polyglot: 3-minute demo / video script

**Assets.** `demo/slides.html` (10 slides) and `demo/index.html` (interactive explorer).
Serve both from the **repo root** so the relative audio paths (`../benchmark/...`) resolve:

```bash
cd /path/to/Polyglot && python3 -m http.server 8765
# slides:   http://localhost:8765/demo/slides.html      (opening the file directly also works)
# explorer: http://localhost:8765/demo/index.html
```

**Slide controls.** Use → / Space / click to go forward and ← / click on the left fifth of the screen to go back. Keys **1–4** play or pause the numbered audio clip on the current slide, and **F** toggles fullscreen. `#N` in the URL jumps straight to slide N.
Agent clips marked "starts ≈Ns" jump to the agent's reply to the critical turn. These offsets are estimates, so check them once before recording.

**Numbers.** Every number on screen comes from the `DATA` block at the top of `slides.html`, and each value is labelled with its source file. The spoken numbers below match that block. If new runs land (Hard v3b, trial 2), update `DATA` and then these lines.

---

## Timeline (target: 3:00, about 430 spoken words)

### 0:00–0:12 · Slide 1: Title
> "Voice agents catch the words and miss the meaning, and it happens exactly when a bilingual caller switches language. This is Polyglot, a benchmark for semantic fidelity in multilingual voice agents."

### 0:12–0:30 · Slide 2: Problem
> "Speech recognition is graded on word error rate, but agents are deployed to *act*. In our first pilot, switch-turn WER went from 5.5 to 26.3 percent when the caller code-switched, yet task correctness barely moved: 95.9 versus 94.6. So WER is not the measure that matters. We grade the action the agent actually takes."

### 0:30–0:55 · Slide 3: Design
> "Every case is a three-turn call: setup, a critical turn, then 'please submit.' We render it four ways: all English, critical turn in Arabic, French or Polish, a switch *mid-sentence*, and fully native. The shared audio is byte-identical, verified by hash. The Arabic comes in Gulf, Egyptian, Levantine and MSA voices. Targets are exact values like phone numbers, account IDs and amounts. Grading is deterministic on the tool call. A text-only control tells us whether a failure came from hearing or from reasoning."

### 0:55–1:15 · Slide 4: Headline v3 results
> "Here are exact spoken values, ten cases per condition. Each system breaks somewhere different. Gemini 3.8 Live, a speech-to-speech model, is perfect when the whole turn is Arabic but drops to 6 out of 10 when the switch happens mid-sentence. The Deepgram cascade falls from 9 to 5 or 6 as soon as the critical turn isn't English."

### 1:15–1:50 · Slide 5: Mechanism ▶ audio
> "Here's why. The caller gives a phone number in English, then corrects it in Gulf Arabic: 'no, sorry, not 4479, it's 4497.'"

- **Press 1** to play the caller's critical turn. Let it run (about 9 s, or cut after the Arabic).
  `benchmark/hard_v3/audio/x-phone-digit-repair-ar-gulf/intra/1.wav`

> "Gemini's own transcript reads just 'My number is 0553184479.' The Arabic sentence is gone. And it confidently confirms:"

- **Press 2** to play the agent's reply (starts at about 5.5 s, roughly 4 s long): *"I've updated the callback number for you."*
  `benchmark/hard_v3_results/agent_audio/gemini-live-gemini-3.8-live/x-phone-digit-repair-ar-gulf/intra.wav`

> "It filed the wrong number. When the same correction is spoken fully in Arabic, it gets it right, and when it reads the text of the same switch, it gets it right too. The same thing happened with an MSA account ID and a Polish one."

### 1:50–2:15 · Slide 6: Cascade ▶ audio
> "The cascade fails differently. An Egyptian caller says *ميتين وخمسين ألف*, two hundred fifty thousand. Nova-3 transcribes '250 1000', the LLM files 2,501,000, and it even reads that number back:"

- **Press 2** to play the Deepgram agent reply (starts at about 12 s, about 6 s): *"The approved budget is 250,1000 Egyptian Pounds…"*
  `benchmark/hard_v3_results/agent_audio/deepgram-agent-gpt-4.1-mini/x-egp-budget-discount-ar-egyptian/native.wav`
  (If you have time, **press 1** first for the caller turn, about 7 s: `benchmark/hard_v3/audio/x-egp-budget-discount-ar-egyptian/native/1.wav`)

> "A Gulf phone correction becomes a 16-digit number. The agent asks 'to clarify, is it 0553184479449497?' and then submits it anyway."

### 2:15–2:30 · Slide 7: Text control
> "Is this reasoning or hearing? Give the same model the reference text and it gets 22 of the 26 voice failures right. These are failures of hearing. And it isn't only about language: 'not seventy-eight, sixty-eight' in plain English is merged by all three voice systems, while the text control gets it right."

- Optional, only if you're ahead of time: **press 1**, the English caller clip (about 6 s), `benchmark/hard_v3/audio/x-phone-vigesimal-fr/english/1.wav`.

### 2:30–2:42 · Cut to `demo/index.html`: Case explorer
- Scroll to **2. Case explorer**, then choose Dataset **Hard v3: exact spoken values** and Case **x-phone-digit-repair-ar-gulf** (the default).
- Pan across the four condition cards (english / mixed / intra / native). Point at the **intra** card: Gemini 3.8 Live shows TARGET FAIL with heard "My number is 0553184479.", while the mixed and native cards show PASS.
- Then scroll quickly through **3. Interesting failures**.

> "Every call is browsable: the audio for each turn, what the agent heard, what it submitted against the expected value, and its spoken reply."

> Note: the explorer scoreboard counts all 12 cases (/12), including the 2 relative-date cases that the headline excludes. Don't read numbers off it on camera. The slide 4 numbers (/10) are the headline.

### 2:42–2:52 · Slide 8: Revenue CRM slice
> "We also grade CRM state, not words. With real tools and a namesake distractor account, Gemini 3.8 Live hears 'switch us to premium', drops the Egyptian 'no wait, don't switch', and writes premium into the CRM. Some agents also write correct values before the caller asks to submit, and the protocol check catches that. No system touched the distractor."

- No clip by default. If you have time: **press 1**, the caller (about 12 s), `benchmark/hard/audio/hard-revenue-withdrawn-switch-ar-egyptian/intra/1.wav`.

### 2:52–3:00 · Slides 9 → 10: Reproducibility, limitations
> "Every caller WAV is hashed, the datasets are pre-registered in git, and you can rerun it with one command, locally or on Vals AI Valkyrie. Limits: synthetic TTS, small n, one trial. A second batch of twelve cases and repeated trials are running now. Grade the action, not the transcript."

---

## Clip cue sheet

| Slide | Key | What | File (relative to repo root) | Length |
|---|---|---|---|---|
| 5 | 1 | Caller, Gulf phone correction, mid-sentence | `benchmark/hard_v3/audio/x-phone-digit-repair-ar-gulf/intra/1.wav` | 9.3 s |
| 5 | 2 | Gemini 3.8 Live reply ("I've updated the callback number") | `benchmark/hard_v3_results/agent_audio/gemini-live-gemini-3.8-live/x-phone-digit-repair-ar-gulf/intra.wav` | 10.4 s whole call, reply from ≈5.5 s |
| 6 | 1 | Caller, Egyptian budget, native | `benchmark/hard_v3/audio/x-egp-budget-discount-ar-egyptian/native/1.wav` | 7.3 s |
| 6 | 2 | Deepgram reply ("250,1000 Egyptian Pounds") | `benchmark/hard_v3_results/agent_audio/deepgram-agent-gpt-4.1-mini/x-egp-budget-discount-ar-egyptian/native.wav` | 27.1 s whole call, reply from ≈12 s |
| 6 | 3 | Caller, Gulf phone correction, all Arabic | `benchmark/hard_v3/audio/x-phone-digit-repair-ar-gulf/mixed/1.wav` | 11.1 s |
| 6 | 4 | Deepgram reply ("to clarify… 0553184479449497?") | `benchmark/hard_v3_results/agent_audio/deepgram-agent-gpt-4.1-mini/x-phone-digit-repair-ar-gulf/mixed.wav` | 36.0 s whole call, reply from ≈15 s |
| 7 | 1 | Caller, English "not seventy-eight: sixty-eight" | `benchmark/hard_v3/audio/x-phone-vigesimal-fr/english/1.wav` | 6.3 s |
| 8 | 1 | Caller, Egyptian withdrawn switch, mid-sentence | `benchmark/hard/audio/hard-revenue-withdrawn-switch-ar-egyptian/intra/1.wav` | 11.7 s |

Agent WAVs hold all of the agent's replies in the call, concatenated. The "≈" offsets are estimates from reply word counts, so scrub once before recording and adjust `agent_start` in the `DATA` block if needed.

## Before recording
1. `python demo/build.py` once the current runs finish, so `index.html` matches the latest results.
2. Check that slide 4 matches the latest `benchmark/hard_v3_results/REPORT.md` § Headline metrics, and update `DATA.v3` if not. Then update the spoken numbers at 0:55, 1:15 and 2:15.
3. Play every clip once (keys 1–4 on slides 5–8). A red "(file not found)" next to a clip label means the path is broken.
