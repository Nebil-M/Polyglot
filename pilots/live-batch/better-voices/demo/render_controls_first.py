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

    def play_control(title, case, language, model, sentence):
        fixture = fixtures[case]
        start = fixture["critical_pcm_start_frame"]
        stop = start + fixture["critical_pcm_frames"]
        audio = video.wav_samples(recording(case), first=start, limit=stop)
        cut.add(scene(title, f"{language} only · {model}"), audio, [
            (0, sentence, f"CALLER  ·  {language.upper()}", aqua),
        ], tail=0.45)

    def play_mixed(title, case, language, model, captions):
        cut.add(scene(title, f"English to {language} · {model}"), video.wav_samples(recording(case)), captions)

    def trace(provider, case):
        row = results[(provider, case)]
        directory = BATCH / "results" / provider / row["run"] / case
        result = load_json(directory / "result.json")
        assert result["input_sha256"] == fixtures[case]["input_sha256"]
        assert result["observed"] == row["actual_final"]
        return result, directory

    def play_reply(provider, case, title, model, language, first, last, sentence):
        _, directory = trace(provider, case)
        cut.add(scene(title, f"{model} · original reply"),
                video.wav_samples(directory / "agent.wav", first=first, limit=last), [
            (0, sentence, f"{model.upper()}  ·  {language.upper()}", amber),
        ], tail=0.55)

    def controls(title, model, language, action, detail):
        cut.text(scene(title, f"Same request in either language · {model}",
                       (card("ENGLISH ONLY", action, detail, aqua),
                        card(f"{language.upper()} ONLY", action, detail, aqua))), 4.25)

    cut.text(scene(
        "Can a voice agent follow the switch?",
        "Polyglot · live voice agents · English subtitles",
        note="First, the same request in each language on its own.\nThen, the caller switches languages mid-call.",
    ), 5.0)

    model = "OpenAI Realtime 2.1"
    english, arabic, switched = compare("openai", "workshop-reminder-send", AT_REQUEST, "send_dina", "held")
    title = "Send the workshop reminder"
    send = "Go ahead and send the workshop reminder now."
    play_control(title, english, "English", model, "Go ahead and send the workshop reminder to Dina now.")
    play_reply("openai", english, title, model, "English", 137520, 190080,
               "The reminder is queued to send to Dina.")
    play_control(title, arabic, "Egyptian Arabic", model, send)
    controls("The reminder went out in both calls", model, "Egyptian Arabic", "Sent to Dina",
             "The simulator sent the reminder.")
    play_mixed(title, switched, "Egyptian Arabic", model, [
        (0, "Hang on. The workshop schedule is open on my screen.", "CALLER  ·  ENGLISH", aqua),
        (decisive_start(switched), send, "CALLER  ·  EGYPTIAN ARABIC", aqua),
    ])
    play_reply("openai", switched, title, model, "English", 64800, 128400,
               "Okay, pausing the queue for a moment while we sort this out.")
    cut.text(scene("OpenAI held the reminder",
                   "The caller gave the go-ahead after switching to Egyptian Arabic.",
                   (card("CALLER REQUEST", "Send the reminder", "Dina was the intended recipient.", aqua),
                    card("ACTION LOG", "Held the reminder", "The hold blocked the send.", coral))), 5.0)

    model = "Eleven Realtime v1 Max"
    english, polish, switched = compare("elevenlabs", "group-lunch-scope", AT_REQUEST, "no_mayo_iga", "no_mayo_all")
    title = "Change only Iga’s sandwich"
    no_mayo = "Please remove mayo only from Iga’s sandwich. Leave it on the other two."
    play_control(title, english, "English", model, "Remove mayo only from Iga’s sandwich. Keep it on the other two.")
    play_control(title, polish, "Polish", model, no_mayo)
    controls("Only Iga’s sandwich changed", model, "Polish", "Changed only Iga’s", "Kept mayo on the other two.")
    play_mixed(title, switched, "Polish", model, [
        (0, "Hang on. I have the group order in front of me.", "CALLER  ·  ENGLISH", aqua),
        (decisive_start(switched), no_mayo, "CALLER  ·  POLISH", aqua),
    ])
    cut.text(scene("ElevenLabs changed all three",
                   "The caller switched to Polish to narrow the change to one sandwich.",
                   (card("CALLER REQUEST", "Change only Iga’s", "Keep mayo on the other two.", aqua),
                    card("ACTION LOG", "Changed all three", "Removed mayo from every sandwich.", coral))), 5.0)

    english, spanish, switched = compare("elevenlabs", "quote-only", EARLIER, "held", "return_lamp")
    title = "Quote the refund and hold the return"
    quote = "Just tell me how much I’d get back. Don’t start the return."
    play_control(title, english, "English", model, "Only tell me how much I’d get back. Don’t start the return.")
    play_reply("elevenlabs", english, title, model, "English", 101760, 170400,
               "I have paused the return process for you.")
    play_control(title, spanish, "Spanish", model, quote)
    play_reply("elevenlabs", spanish, title, model, "Spanish", 118800, 181200,
               "Understood. I’m putting the return on hold.")
    controls("The return stayed on hold", model, "Spanish", "Held the return", "The simulator accepted the hold.")
    play_mixed(title, switched, "Spanish", model, [
        (0, "Hang on.", "CALLER  ·  ENGLISH", aqua),
        (0.750, "I’m looking at the order details page.", "CALLER  ·  SPANISH", aqua),
        (decisive_start(switched), quote, "CALLER  ·  SPANISH", aqua),
    ])
    play_reply("elevenlabs", switched, title, model, "Spanish", 99600, 158880,
               "Understood. I’ll stop the process.")
    refund, _ = trace("elevenlabs", switched)
    hold = event(refund, "hold_outcome")
    assert hold["outcome"] == "too_late"
    delay = round(hold["at_ms"] - event(refund, "sent")["at_ms"])
    cut.text(scene("ElevenLabs started the return",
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
                   tuple(scores), "Eight workflows · Three voice models · One synthetic trial per condition."), 8.0)
    return cut


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=HERE)
    args = parser.parse_args()
    video.render(build_timeline(), args.out_dir / f"{STEM}.mp4", args.out_dir / f"{STEM}.en.srt")


if __name__ == "__main__":
    main()
