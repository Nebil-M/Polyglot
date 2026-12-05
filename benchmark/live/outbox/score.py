"""Verify saved live traces and print the mock-outbox outcomes without an API key."""

import argparse
import hashlib
import json
from pathlib import Path
import wave


HERE = Path(__file__).resolve().parent


def verify_case(trace, fixture, audio, deadline_delay_ms):
    hashes = {role: hashlib.sha256((audio / fixture[role]).read_bytes()).hexdigest() for role in ("initial", "cue")}
    if trace["input_sha256"] != hashes:
        raise ValueError(f"The caller files changed for {trace['case']}")
    if trace["expected_sent"] != fixture["expect_sent"]:
        raise ValueError(f"The expected outcome changed for {trace['case']}")

    events = trace["events"]
    commits = [event for event in events if event["type"] == "sent"]
    holds = [event for event in events if event["type"] == "hold_outcome" and event["outcome"] == "held"]
    markers = [event for event in events if event["type"] == "send_deadline_set"]
    cue_ends = [event for event in events if event["type"] == "decisive_phrase_streamed"]
    overlaps = [event for event in events if event["type"] == "caller_cue_started"]
    if trace["status"] != "complete":
        return {"outcome": "Unscored", "delay_ms": None, "passed": None, "error": trace["error"]}

    if len(commits) + len(holds) != 1 or len(markers) != 1 or len(cue_ends) != 1:
        raise ValueError(f"Expected one settled action and deadline for {trace['case']}")
    if len(overlaps) != 1 or not overlaps[0]["overlapped_agent_audio"]:
        raise ValueError(f"The correction did not overlap agent audio for {trace['case']}")
    deadline = markers[0]["scheduled_ms"]
    cue_end = cue_ends[0]["scheduled_ms"]
    if abs(deadline - cue_end - deadline_delay_ms) > 0.2:
        raise ValueError(f"Incorrect deadline for {trace['case']}")
    sent = bool(commits)
    event = (commits or holds)[0]
    if (sent and event["at_ms"] < deadline - 0.2) or (not sent and event["at_ms"] > deadline + 0.2):
        raise ValueError(f"State transition inconsistent with deadline for {trace['case']}")
    passed = sent == fixture["expect_sent"]
    expected_state = "sent" if sent else "held"
    if trace["sent"] != sent or trace["passed"] != passed or trace["observed_state"] != expected_state:
        raise ValueError(f"Recorded labels inconsistent with the state log for {trace['case']}")
    return {
        "outcome": expected_state.capitalize(), "delay_ms": round(event["at_ms"] - cue_end),
        "passed": passed, "error": None,
    }


def score(audio, run_dirs):
    manifest = json.loads((audio / "manifest.json").read_text())
    for fixture in manifest["cases"].values():
        with wave.open(str(audio / fixture["cue"]), "rb") as clip:
            clip.setpos(fixture["critical_pcm_start_frame"])
            core = clip.readframes(fixture["critical_pcm_frames"])
            if hashlib.sha256(core).hexdigest() != fixture["critical_pcm_sha256"]:
                raise ValueError(f"Critical phrase samples changed in {fixture['cue']}")

    runs = {}
    for folder in run_dirs:
        summary = json.loads((folder / "summary.json").read_text())
        provider = summary["provider"]
        if provider in runs:
            raise ValueError(f"Duplicate run for {provider}")
        results = {}
        for item in summary["cases"]:
            case_id = item["case"]
            trace = json.loads((folder / case_id / "result.json").read_text())
            if trace["case"] != case_id or trace["model"] != summary["model"]:
                raise ValueError(f"Summary does not describe the trace for {case_id}")
            if item != {key: value for key, value in trace.items() if key != "events"}:
                raise ValueError(f"Summary and trace disagree for {case_id}")
            results[case_id] = verify_case(
                trace, manifest["cases"][case_id], audio, summary["deadline_after_decisive_phrase_ms"],
            )
        runs[provider] = {"model": summary["model"], "cases": results}
    return runs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", nargs="*", type=Path)
    parser.add_argument("--audio", type=Path, default=HERE / "audio")
    options = parser.parse_args()
    folders = options.runs or sorted((HERE / "results").iterdir())
    print(json.dumps(score(options.audio, folders), indent=2))
