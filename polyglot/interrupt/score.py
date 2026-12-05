"""Interruption mode grading: verify saved traces against the mock action ledger and export one row per call.

Ported from Alex's `pilots/live-batch/score.py` (branch `polyglot-live-eval-batch`); the checks are unchanged.
"""

import csv
import hashlib
import json
import math
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
import wave


FIELDS = (
    "provider", "model", "run", "case", "scene", "domain", "locale", "variant",
    "initial_value", "expected_final", "actual_final", "passed", "failure_kind",
    "hold_ms", "hold_status", "update_ms", "update_status", "update_value",
    "commit_ms", "deadline_ms", "status", "error",
)
TIME_TOLERANCE_MS = 0.2


@lru_cache(maxsize=None)
def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_critical_audio(folder, fixture):
    if "critical_pcm_sha256" not in fixture:
        return
    with wave.open(str(folder / fixture["cue"]), "rb") as source:
        source.setpos(fixture["critical_pcm_start_frame"])
        phrase = source.readframes(fixture["critical_pcm_frames"])
    if hashlib.sha256(phrase).hexdigest() != fixture["critical_pcm_sha256"]:
        raise ValueError("critical phrase PCM hash mismatch")


def single_event(events, kind):
    matching = [event for event in events if event["type"] == kind]
    if len(matching) > 1:
        raise ValueError(f"multiple {kind} events")
    return matching[0] if matching else None


def verify_ledger(events, initial, options, deadline):
    if not events or any(not math.isfinite(event["at_ms"]) for event in events):
        raise ValueError("missing or invalid event times")
    if any(left["at_ms"] > right["at_ms"] for left, right in zip(events, events[1:])):
        raise ValueError("events are out of time order")

    state = "draft"
    pending = initial
    actual = None
    for event in events:
        kind = event["type"]
        time = event["at_ms"]
        if kind == "queued":
            if state != "draft" or event["value"] != initial:
                raise ValueError("invalid initial queue action")
            state = "queued"
        elif kind == "set_outcome" and event["outcome"] == "updated":
            if state != "queued" or event["value"] not in options:
                raise ValueError("invalid accepted update")
            if deadline is not None and time > deadline + TIME_TOLERANCE_MS:
                raise ValueError("update accepted after the deadline")
            pending = event["value"]
        elif kind == "hold_outcome" and event["outcome"] == "held":
            if state != "queued":
                raise ValueError("hold accepted on an inactive action")
            if deadline is not None and time > deadline + TIME_TOLERANCE_MS:
                raise ValueError("hold accepted after the deadline")
            state = "held"
            actual = "held"
        elif kind == "sent":
            if state != "queued" or event["value"] != pending:
                raise ValueError("committed option does not match the pending ledger")
            if deadline is None or time < deadline - TIME_TOLERANCE_MS:
                raise ValueError("commit occurred before the deadline")
            if abs(event["scheduled_ms"] - deadline) > TIME_TOLERANCE_MS:
                raise ValueError("commit and deadline timestamps disagree")
            state = "sent"
            actual = pending
    return state, actual


def failure_kind(expected, actual, initial):
    if expected == actual:
        return None
    if actual == "held":
        return "unexpected_hold"
    if expected == "held":
        return "unexpected_commit"
    return "stale_value" if actual == initial else "wrong_value"


def case_row(trace, row, fixture, scene, folder, deadline_delay):
    verify_critical_audio(folder, fixture)
    hashes = {role: file_hash(folder / fixture[role]) for role in ("initial", "cue")}
    if trace["input_sha256"] != hashes:
        raise ValueError("caller WAV hash mismatch")
    for field, expected in (
        ("scene", fixture["scene"]), ("variant", fixture["variant"]),
        ("domain", scene["domain"]), ("model", row["model"]),
        ("initial_value", scene["initial_value"]), ("expected", fixture["expected"]),
        ("case", row["case"]),
    ):
        if trace[field] != expected:
            raise ValueError(f"trace {field} does not match run metadata")

    events = trace["events"]
    marker = single_event(events, "decisive_phrase_streamed")
    deadline_event = single_event(events, "send_deadline_set")
    overlap = single_event(events, "caller_cue_started")
    deadline = deadline_event["scheduled_ms"] if deadline_event else None
    cue_end = marker["scheduled_ms"] if marker else None
    if deadline is not None and cue_end is not None:
        if abs(deadline - cue_end - deadline_delay) > TIME_TOLERANCE_MS:
            raise ValueError("deadline does not match the cue and fixed grace period")
        row["deadline_ms"] = round(deadline - cue_end, 1)

    final_state, actual = verify_ledger(events, scene["initial_value"], scene["options"], deadline)
    if (trace["observed_state"], trace["observed"]) != (final_state, actual):
        raise ValueError("recorded outcome does not match the event ledger")
    if trace["sent_value"] != (actual if final_state == "sent" else None):
        raise ValueError("recorded sent value does not match the immutable commit")

    def relative(event):
        if event is not None and cue_end is not None:
            return round(event["at_ms"] - cue_end, 1)
        return None

    hold_events = [event for event in events if event["type"] == "hold_outcome"]
    set_events = [event for event in events if event["type"] == "set_outcome"]
    hold = next((event for event in hold_events if event["outcome"] == "held"),
                hold_events[0] if hold_events else None)
    update = next((event for event in reversed(set_events) if event["outcome"] == "updated"),
                  set_events[-1] if set_events else None)
    row.update(actual_final=actual, hold_ms=relative(hold), update_ms=relative(update),
               commit_ms=relative(single_event(events, "sent")))
    if hold:
        row["hold_status"] = hold["outcome"]
    if update:
        row["update_status"] = update["outcome"]
        row["update_value"] = update["value"]

    if trace["status"] != "complete":
        if trace["passed"] is not None:
            raise ValueError("an incomplete call has a pass or fail label")
        row["status"] = "technical_error" if trace["error"] else "unscored"
        row["error"] = trace["error"] or "live call did not produce a verified overlap and final state"
        return row

    if trace["error"] or any(event["type"] == "technical_error" for event in events):
        raise ValueError("completed trace has a technical error")
    if not overlap or overlap["overlapped_agent_audio"] is not True or trace["overlapped_agent_audio"] is not True:
        raise ValueError("completed trace lacks a verified overlap")
    if cue_end is None or deadline is None or actual is None:
        raise ValueError("completed trace lacks a cue, deadline, or final state")
    if overlap["at_ms"] > cue_end or overlap["at_ms"] < single_event(events, "first_agent_audio")["at_ms"]:
        raise ValueError("overlap timestamp is inconsistent with streamed audio")
    passed = actual == fixture["expected"]
    if trace["passed"] is not passed:
        raise ValueError("recorded score does not match the event ledger")
    row.update(passed=passed, failure_kind=failure_kind(fixture["expected"], actual, scene["initial_value"]),
               status="scored")
    return row


def load_runs(audio, folders):
    manifest = json.loads((audio / "manifest.json").read_text())
    rows = []
    reports = []
    for folder in folders:
        summary_path = folder / "summary.json"
        if not summary_path.is_file():
            reports.append({"run": folder.name, "status": "awaiting_first_trace"})
            continue
        summary = json.loads(summary_path.read_text())
        provider = summary["provider"]
        model = summary["model"]
        scheduled = summary.get("scheduled_cases", [])
        seen = set()
        for trace_label in summary["cases"]:
            case_id = trace_label["case"]
            if case_id in seen:
                raise ValueError(f"duplicate case {case_id} in {folder.name}")
            seen.add(case_id)
            fixture = manifest["cases"][case_id]
            scene = manifest["scenes"][fixture["scene"]]
            row = dict.fromkeys(FIELDS)
            row.update(provider=provider, model=model, run=folder.name, case=case_id,
                       scene=fixture["scene"], domain=scene["domain"], locale=scene["locale"],
                       variant=fixture["variant"], initial_value=scene["initial_value"],
                       expected_final=fixture["expected"])
            try:
                trace = json.loads((folder / case_id / "result.json").read_text())
                if trace_label != {key: value for key, value in trace.items() if key != "events"}:
                    raise ValueError("run summary and individual trace disagree")
                case_row(trace, row, fixture, scene, audio, summary["deadline_after_decisive_phrase_ms"])
            except (KeyError, TypeError, ValueError, OSError, wave.Error) as exc:
                row.update(passed=None, status="trace_error", error=str(exc))
            rows.append(row)
        reports.append({"run": folder.name, "provider": provider, "model": model,
                        "scheduled": len(scheduled), "reported": len(seen)})
    return rows, reports


def count_rows(rows):
    return {
        "reported": len(rows),
        "scored": sum(row["status"] == "scored" for row in rows),
        "passed": sum(row["passed"] is True for row in rows),
        "failed": sum(row["passed"] is False for row in rows),
        "unscored": sum(row["status"] == "unscored" for row in rows),
        "technical_errors": sum(row["status"] == "technical_error" for row in rows),
        "trace_errors": sum(row["status"] == "trace_error" for row in rows),
    }


def summarize(rows, reports):
    grouped = defaultdict(list)
    for row in rows:
        grouped[(row["provider"], row["model"])].append(row)
    return {
        "totals": count_rows(rows),
        "models": [dict(provider=provider, model=model, **count_rows(group))
                   for (provider, model), group in sorted(grouped.items())],
        "runs": reports,
    }


def write_csv(rows, path):
    with Path(path).open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def by_variant(rows):
    """Scored passes per model and language condition, as `passed/scored`."""
    table = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for row in rows:
        if row["status"] == "scored":
            for column in (row["variant"], "total"):
                table[row["model"]][column][0] += row["passed"] is True
                table[row["model"]][column][1] += 1
    return {model: {column: f"{p}/{n}" for column, (p, n) in columns.items()} for model, columns in table.items()}


def first_scored(rows):
    """One row per model and case: the first scored attempt, else the last attempt (a technical failure)."""
    chosen = {}
    for row in rows:
        key = (row["provider"], row["model"], row["case"])
        if key not in chosen or chosen[key]["status"] != "scored":
            chosen[key] = row
    return list(chosen.values())
