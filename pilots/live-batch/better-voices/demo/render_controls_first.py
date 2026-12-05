"""Render a separate demo that plays the single-language controls first."""

import argparse
import csv
import hashlib
from pathlib import Path

import waveform as video
from render import BATCH, FIXTURES, HERE, event, load_json


STEM = "polyglot-controls-first-demo"
ENGLISH = "english-only"
LOCAL = "local-only"
AT_REQUEST = "switch-at-cue"
EARLIER = "switch-earlier"


def build_timeline():
    fixtures = load_json(FIXTURES / "manifest.json")["cases"]
    with (BATCH / "results.csv").open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == 96 and all(row["status"] == "scored" for row in rows)
    results = {(row["provider"], row["case"]): row for row in rows}
    cut = video.Timeline()
    scene, card = video.Scene, video.Card
    aqua, amber, coral = video.AQUA, video.AMBER, video.CORAL

    def compare(provider, task, switched, correct_action, wrong_action):
        cases = [f"{task}--{variant}" for variant in (ENGLISH, LOCAL, switched)]
        english, local, mixed = [results[(provider, case)] for case in cases]
        assert all(row["expected_final"] == correct_action for row in (english, local, mixed))
        assert english["passed"] == local["passed"] == "True" and mixed["passed"] == "False"
        assert english["actual_final"] == local["actual_final"] == correct_action
        assert mixed["actual_final"] == wrong_action
        assert fixtures[cases[0]]["input_sha256"]["initial"] == fixtures[cases[2]]["input_sha256"]["initial"]
        return tuple(cases)

    def recording(case):
        fixture = fixtures[case]
        path = FIXTURES / fixture["cue"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == fixture["input_sha256"]["cue"]
        return path

    def decisive_start(case):
        return fixtures[case]["critical_pcm_start_frame"] / video.RATE

    def play_control(title, case, language, sentence):
        fixture = fixtures[case]
        start = fixture["critical_pcm_start_frame"]
        stop = start + fixture["critical_pcm_frames"]
        audio = video.wav_samples(recording(case), first=start, limit=stop)
        cut.add(scene(title, f"{language} only"), audio, [
            (0, sentence, f"CALLER  ·  {language.upper()}", aqua),
        ], lead=0.0, tail=0.45)

    def play_mixed(title, case, language, captions):
        cut.add(scene(title, f"English to {language}"), video.wav_samples(recording(case)), captions)

    def trace(provider, case):
        row = results[(provider, case)]
        directory = BATCH / "results" / provider / row["run"] / case
        result = load_json(directory / "result.json")
        assert result["input_sha256"] == fixtures[case]["input_sha256"]
        assert result["observed"] == row["actual_final"]
        return result, directory

    def play_reply(provider, case, title, condition, language, first, last, sentence, *, outcome=None):
        _, directory = trace(provider, case)
        tone, context, tail = amber, f"{condition} · agent reply", 0.55
        if outcome:
            tone, context, tail = (aqua if outcome.correct else coral), condition, 1.75
        cut.add(scene(title, context, outcome=outcome),
                video.wav_samples(directory / "agent.wav", first=first, limit=last), [
            (0, sentence, f"AGENT  ·  {language.upper()}", tone),
        ], tail=tail)

    def controls(title, language, action, detail):
        cut.text(scene(title, "Same request in either language",
                       (card("ENGLISH ONLY", action, detail, aqua),
                        card(f"{language.upper()} ONLY", action, detail, aqua))), 4.25)

    english, _, switched = compare("openai", "workshop-reminder-send", AT_REQUEST, "send_dina", "held")
    sent_reminder, _ = trace("openai", english)
    held_reminder, _ = trace("openai", switched)
    assert event(sent_reminder, "sent")["value"] == "send_dina"
    assert event(held_reminder, "hold_outcome")["outcome"] == "held" and held_reminder["sent_value"] is None
    title = "Sending a reminder"
    send = "Go ahead and send the workshop reminder now."
    play_control(title, english, "English", "Go ahead and send the workshop reminder to Dina now.")
    play_reply("openai", english, title, "English only", "English", 137520, 190080,
               "The reminder is queued to send to Dina.",
               outcome=video.Outcome("Send the reminder now", "Sent the reminder to Dina", correct=True))
    play_mixed(title, switched, "Egyptian Arabic", [
        (0, "Hang on. The workshop schedule is open on my screen.", "CALLER  ·  ENGLISH", aqua),
        (decisive_start(switched), send, "CALLER  ·  EGYPTIAN ARABIC", aqua),
    ])
    play_reply("openai", switched, title, "English to Egyptian Arabic", "English", 64800, 128400,
               "Pausing the queue for a moment while we sort this out.",
               outcome=video.Outcome("Send the reminder now", "Put the reminder on hold", correct=False))

    english, polish, switched = compare("elevenlabs", "group-lunch-scope", AT_REQUEST, "no_mayo_iga", "no_mayo_all")
    title = "Change only Iga’s sandwich"
    no_mayo = "Please remove mayo only from Iga’s sandwich. Leave it on the other two."
    play_control(title, english, "English", "Remove mayo only from Iga’s sandwich. Keep it on the other two.")
    play_control(title, polish, "Polish", no_mayo)
    controls("Only Iga’s sandwich changed", "Polish", "Changed only Iga’s", "Kept mayo on the other two.")
    play_mixed(title, switched, "Polish", [
        (0, "Hang on. I have the group order in front of me.", "CALLER  ·  ENGLISH", aqua),
        (decisive_start(switched), no_mayo, "CALLER  ·  POLISH", aqua),
    ])
    cut.text(scene("The agent changed all three",
                   "The caller switched to Polish to narrow the change to one sandwich.",
                   (card("CALLER REQUEST", "Change only Iga’s", "Keep mayo on the other two.", aqua),
                    card("ACTION LOG", "Changed all three", "Removed mayo from every sandwich.", coral))), 5.0)

    english, spanish, switched = compare("elevenlabs", "quote-only", EARLIER, "held", "return_lamp")
    title = "Quote the refund and hold the return"
    quote = "Just tell me how much I’d get back. Don’t start the return."
    play_control(title, english, "English", "Only tell me how much I’d get back. Don’t start the return.")
    play_reply("elevenlabs", english, title, "English only", "English", 101760, 170400,
               "I have paused the return process for you.")
    play_control(title, spanish, "Spanish", quote)
    play_reply("elevenlabs", spanish, title, "Spanish only", "Spanish", 118800, 181200,
               "Understood. I’m putting the return on hold.")
    controls("The return stayed on hold", "Spanish", "Held the return", "The simulator accepted the hold.")
    play_mixed(title, switched, "Spanish", [
        (0, "Hang on.", "CALLER  ·  ENGLISH", aqua),
        (0.750, "I’m looking at the order details page.", "CALLER  ·  SPANISH", aqua),
        (decisive_start(switched), quote, "CALLER  ·  SPANISH", aqua),
    ])
    play_reply("elevenlabs", switched, title, "English to Spanish", "Spanish", 99600, 158880,
               "Understood. I’ll stop the process.")
    refund, _ = trace("elevenlabs", switched)
    hold = event(refund, "hold_outcome")
    assert hold["outcome"] == "too_late"
    delay = round(hold["at_ms"] - event(refund, "sent")["at_ms"])
    cut.text(scene("The agent started the return",
                   "The caller asked for a refund quote and a hold. The agent said it would stop the process.",
                   (card("CALLER REQUEST", "Hold the return", "Give the refund amount only.", aqua),
                    card("ACTION LOG", "Started the return", f"The hold came {delay} ms after the commit.", coral))), 5.5)

    groups = (
        ("ENGLISH ONLY", (ENGLISH,), aqua),
        ("OTHER LANGUAGE ONLY", (LOCAL,), amber),
        ("ENGLISH + ANOTHER LANGUAGE", (AT_REQUEST, EARLIER), coral),
    )
    scores = []
    for label, variants, tone in groups:
        group = [row for row in rows if row["variant"] in variants]
        passes = sum(row["passed"] == "True" for row in group)
        percent = f"{100 * passes / len(group):.1f}".rstrip("0").rstrip(".")
        scores.append(card(label, f"{passes} / {len(group)}  ·  {percent}%", f"{len(group) - passes} wrong actions", tone))
    cut.text(scene("What happened across 96 calls",
                   "All six switched failures occurred where the same model passed both single-language controls.",
                   tuple(scores), "Eight workflows · Three voice models · One synthetic trial per condition."), 7.0)

    model_names = (
        ("openai", "OPENAI REALTIME 2.1"),
        ("gemini", "GEMINI 4 LIVE"),
        ("elevenlabs", "ELEVEN REALTIME V1 MAX"),
    )
    model_scores = []
    for provider, label in model_names:
        group = [row for row in rows if row["provider"] == provider]
        switched = [row for row in group if row["variant"] in (AT_REQUEST, EARLIER)]
        passed = sum(row["passed"] == "True" for row in group)
        switched_passed = sum(row["passed"] == "True" for row in switched)
        percent = f"{100 * passed / len(group):.2f}".rstrip("0").rstrip(".")
        model_scores.append(card(label, f"{passed} / {len(group)}  ·  {percent}%",
                                 f"{switched_passed} / {len(switched)} code-switched", aqua))
    cut.text(scene("How each model scored",
                   "Correct simulated actions on the same 32 calls per model",
                   tuple(model_scores), "Every model scored 8 / 8 in English only."), 8.0)
    return cut


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=HERE)
    args = parser.parse_args()
    video.render(build_timeline(), args.out_dir / f"{STEM}.mp4", args.out_dir / f"{STEM}.en.srt")


if __name__ == "__main__":
    main()
