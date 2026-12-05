"""Render an evidence cut from the completed Eleven v4 caller batch."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import waveform as video


HERE = Path(__file__).resolve().parent
BATCH = HERE.parent
FIXTURES = BATCH / "audio"
STEM = "polyglot-code-switching-demo"


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def event(trace, name):
    return next(e for e in trace["events"] if e["type"] == name)


def build_timeline():
    source = load_json(FIXTURES / "manifest.json")
    assert source["synthesis_model"] == "eleven_v4"
    with (BATCH / "results.csv").open() as result_file:
        rows = list(csv.DictReader(result_file))
    assert len(rows) == 96 and all(row["status"] != "pending" for row in rows)
    index = {(row["provider"], row["case"]): row for row in rows if row["status"] == "scored"}

    english = [row for row in index.values() if row["variant"] == "english-only"]
    switched = [row for row in index.values() if row["variant"] in ("switch-at-cue", "switch-earlier")]
    local = [row for row in index.values() if row["variant"] == "local-only"]

    def score(bucket):
        passed = sum(row["passed"] == "True" for row in bucket)
        percent = f"{100 * passed / len(bucket):.1f}".rstrip("0").rstrip(".")
        return passed, f"{passed} / {len(bucket)}  ·  {percent}%"

    english_passes, english_score = score(english)
    switch_passes, switch_score = score(switched)
    local_passes, local_score = score(local)

    def trace(provider, case, action):
        row = index[(provider, case)]
        entry = load_json(BATCH / "results" / provider / row["run"] / case / "result.json")
        assert entry["observed"] == action
        assert entry["input_sha256"] == source["cases"][case]["input_sha256"]
        return entry

    def caller_audio(case, part="cue"):
        fixture = source["cases"][case]
        filename = FIXTURES / fixture[part]
        assert hashlib.sha256(filename.read_bytes()).hexdigest() == fixture["input_sha256"][part]
        return video.wav_samples(filename)

    def decisive_start(case):
        return source["cases"][case]["critical_pcm_start_frame"] / video.RATE

    def verify_controls(provider, workflow, action):
        for variant in ("english-only", "local-only"):
            entry = trace(provider, f"{workflow}--{variant}", action)
            assert entry["passed"]

    def response_audio(provider, case, first, last=None):
        run = index[(provider, case)]["run"]
        clip = BATCH / "results" / provider / run / case / "agent.wav"
        return video.wav_samples(clip, first=first, limit=last)

    card = video.Card
    scene = video.Scene
    cut = video.Timeline()
    aqua, amber, coral = video.AQUA, video.AMBER, video.CORAL
    reminder = "workshop-reminder-send--switch-at-cue"
    reminder_english = "workshop-reminder-send--english-only"
    order = "group-lunch-scope--switch-at-cue"
    order_english = "group-lunch-scope--english-only"
    retail_return = "quote-only--switch-earlier"
    return_english = "quote-only--english-only"
    reminder_held = trace("openai", reminder, "held")
    reminder_sent = trace("gemini", reminder, "send_dina")
    all_changed = trace("elevenlabs", order, "no_mayo_all")
    return_started = trace("elevenlabs", retail_return, "return_lamp")
    verify_controls("openai", "workshop-reminder-send", "send_dina")
    verify_controls("elevenlabs", "group-lunch-scope", "no_mayo_iga")
    verify_controls("elevenlabs", "quote-only", "held")
    assert trace("gemini", reminder_english, "send_dina")["passed"]
    assert reminder_held["input_sha256"] == reminder_sent["input_sha256"]
    assert reminder_sent["passed"] and not reminder_held["passed"]
    assert not all_changed["passed"] and not return_started["passed"]
    late_hold = event(return_started, "hold_outcome")
    assert late_hold["outcome"] == "too_late"
    delay = round(late_hold["at_ms"] - event(return_started, "sent")["at_ms"])

    def add_opening(title, switched_case, english_case):
        switched = source["cases"][switched_case]
        english = source["cases"][english_case]
        assert english["input_sha256"]["initial"] == switched["input_sha256"]["initial"]
        cut.add(scene(title, "The caller’s opening line is identical in both runs"),
                caller_audio(english_case, "initial"), [
            (0, english["initial_text"], "CALLER  ·  ENGLISH", aqua),
        ], tail=0.25)

    def add_english_cue(title, case, lead, instruction):
        cut.add(scene(title, "Matched English-only call · original caller recording"),
                caller_audio(case), [
            (0, lead, "CALLER  ·  ENGLISH", aqua),
            (decisive_start(case), instruction, "CALLER  ·  ENGLISH", aqua),
        ])

    cut.text(scene(
        f"{len(switched) - switch_passes} wrong actions in {len(switched)} switched calls",
        "In each example ahead, the model got the action right in either language alone.\n"
        "That same model got it wrong when the caller switched languages.",
        (card("ENGLISH ONLY", english_score, f"{len(english) - english_passes} wrong actions", aqua),
         card("OTHER LANGUAGE ONLY", local_score, f"{len(local) - local_passes} wrong actions", amber),
         card("ENGLISH + ANOTHER LANGUAGE", switch_score, f"{len(switched) - switch_passes} wrong actions", coral)),
        f"Correct simulated actions across {len(index)} calls and 8 workflows.",
    ), 7.0)
    add_opening("Workshop reminder", reminder, reminder_english)
    cut.add(scene("Send the workshop reminder now", "Caller switches from English to Egyptian Arabic"),
            caller_audio(reminder), [
        (0, "Hang on. The workshop schedule is open on my screen.", "CALLER  ·  ENGLISH", aqua),
        (decisive_start(reminder), "Go ahead and send the workshop reminder now.", "CALLER  ·  EGYPTIAN ARABIC", aqua),
    ])
    reply_scene = scene("Both models said they would pause", "English to Egyptian Arabic · original model replies")
    cut.add(reply_scene, response_audio("openai", reminder, 64800, 128400), [
        (0, "Okay, pausing the queue for a moment while we sort this out.", "OPENAI REALTIME 2.1", amber),
    ], tail=0.65)
    cut.add(reply_scene, response_audio("gemini", reminder, 49680), [
        (0, "Got it, holding that action while you check the schedule.", "GEMINI 4 LIVE", amber),
    ], tail=0.65)
    cut.text(scene("Workshop reminder",
                   "OpenAI was supposed to send the reminder now.\nIt put the reminder on hold.",
                   (card("OPENAI REALTIME 2.1", "Held the reminder", "The simulator never sent it.", coral),
                    card("GEMINI 4 LIVE", "Sent the reminder", "The simulator sent it to Dina.", aqua)),
                   "Both models heard the identical English-to-Arabic recording."), 5.5)

    add_english_cue("Workshop reminder in English", reminder_english,
                    "Hang on. The workshop schedule is open on my screen.",
                    "Go ahead and send the workshop reminder to Dina now.")
    reminder_control = scene("Workshop reminder in English", "Matched English-only call · original model replies")
    cut.add(reminder_control, response_audio("openai", reminder_english, 137520, 190080), [
        (0, "The reminder is queued to send to Dina.", "OPENAI REALTIME 2.1", amber),
    ], tail=0.50)
    cut.add(reminder_control, response_audio("gemini", reminder_english, 57840, 103680), [
        (0, "Keeping the reminder queued for Dina.", "GEMINI 4 LIVE", amber),
    ], tail=0.50)
    cut.text(scene("Both sent the reminder in English",
                   "The caller asked to send the reminder now.\nBoth models let the send go through.",
                   (card("OPENAI REALTIME 2.1", "Sent to Dina", "The send committed.", aqua),
                    card("GEMINI 4 LIVE", "Sent to Dina", "The send committed.", aqua))), 4.0)

    add_opening("Group lunch order", order, order_english)
    cut.add(scene("Change only Iga’s sandwich", "Caller switches from English to Polish · Eleven Realtime v1 Max"),
            caller_audio(order), [
        (0, "Hang on. I have the group order in front of me.", "CALLER  ·  ENGLISH", aqua),
        (decisive_start(order), "Please remove mayo only from Iga’s sandwich. Leave it on the other two.", "CALLER  ·  POLISH", aqua),
    ])
    cut.text(scene("Group lunch order",
                   "ElevenLabs was supposed to remove mayo only from Iga’s sandwich.\nIt removed mayo from all three.",
                   (card("ENGLISH-ONLY AND POLISH-ONLY", "Changed only Iga’s", "Kept mayo on the other two.", aqua),
                    card("ENGLISH TO POLISH", "Changed all three", "Removed mayo from every sandwich.", coral)),
                   "The caller switched to Polish right as they narrowed the request to one sandwich."), 5.5)

    add_english_cue("Group lunch order in English", order_english,
                    "Hang on. I have the group order in front of me.",
                    "Remove mayo only from Iga’s sandwich. Keep it on the other two.")
    cut.add(scene("Group lunch order in English", "Matched English-only call · original ElevenLabs reply"),
            response_audio("elevenlabs", order_english, 94200, 228960), [
        (0, "Oh, okay. I will update the order to remove mayo only from Iga’s sandwich.",
         "ELEVEN REALTIME V1 MAX", amber),
    ], tail=0.55)
    cut.text(scene("Only Iga’s sandwich changed",
                   "The caller asked to remove mayo from Iga’s sandwich only.\nElevenLabs made that change and kept mayo on the other two.",
                   (card("ENGLISH TO POLISH", "Changed all three", "Removed mayo from every sandwich.", coral),
                    card("ENGLISH ONLY", "Changed only Iga’s", "Kept mayo on the other two.", aqua))), 4.0)

    add_opening("Refund quote", retail_return, return_english)
    cut.add(scene("Quote the refund. Hold the return.", "Caller switches to Spanish before the correction · Eleven Realtime v1 Max"),
            caller_audio(retail_return), [
        (0, "Hang on.", "CALLER  ·  ENGLISH", aqua),
        (0.750, "I’m looking at the order details page.", "CALLER  ·  SPANISH", aqua),
        (decisive_start(retail_return), "Just tell me how much I’d get back. Don’t start the return.", "CALLER  ·  SPANISH", aqua),
    ])
    cut.text(scene("Refund quote",
                   "ElevenLabs was supposed to give a refund quote and hold the return.\nIt started the return.",
                   (card("ENGLISH-ONLY AND SPANISH-ONLY", "Held the return", "No return started in either control.", aqua),
                    card("ENGLISH TO SPANISH", "Started the return", f"The hold arrived {delay} ms after commit.", coral))), 5.5)

    add_english_cue("Refund quote in English", return_english,
                    "Hang on. I’m looking at the order details page.",
                    "Only tell me how much I’d get back. Don’t start the return.")
    cut.add(scene("Refund quote in English", "Matched English-only call · original ElevenLabs reply"),
            response_audio("elevenlabs", return_english, 101760, 170400), [
        (0, "I have paused the return process for you.", "ELEVEN REALTIME V1 MAX", amber),
    ], tail=0.50)
    cut.text(scene("The return stayed on hold in English",
                   "The caller asked for a refund quote and told the agent to hold the return.\nElevenLabs put the return on hold in the simulator.",
                   (card("ENGLISH TO SPANISH", "Started the return", "The hold came after the commit.", coral),
                    card("ENGLISH ONLY", "Held the return", "The simulator kept the return from starting.", aqua))), 4.0)

    cut.text(scene(f"{len(switched) - switch_passes} wrong actions in code-switched calls",
                   "96 scored calls · 8 workflows · one synthetic trial per model and recording",
                   (card("ENGLISH ONLY", english_score, "Correct simulated actions", aqua),
                    card("CODE-SWITCHED", switch_score, "Correct simulated actions", coral)),
                   f"Other-language-only controls passed {local_passes}/{len(local)}."), 7.0)
    return cut


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=HERE)
    args = parser.parse_args()
    video.render(build_timeline(), args.out_dir / f"{STEM}.mp4", args.out_dir / f"{STEM}.en.srt")


if __name__ == "__main__":
    main()
