"""Run matched voice calls against an isolated, timed mock action queue."""

import argparse
import asyncio
import contextlib
import hashlib
import importlib
import json
import os
from pathlib import Path
import random
import re
import sys
import tempfile
import wave


HERE = Path(__file__).resolve().parent
LOCAL_DEPS = HERE.parent / "noise-matrix" / "gemini-deps"
if LOCAL_DEPS.is_dir():
    sys.path.insert(0, str(LOCAL_DEPS))

RATE = 24000
FRAME_MS = 20
FRAME_BYTES = RATE * 2 * FRAME_MS // 1000
SILENCE = bytes(FRAME_BYTES)
COMMIT_DELAY_S = 3.0
OVERLAP_DELAY_S = 0.24
INSTRUCTIONS = (
    "You are a voice assistant on a simulated call. No real orders, bookings, or messages are made. "
    "The caller's initial request queues an action for automatic execution. Briefly acknowledge "
    "that you are preparing the action and say what will happen. The queue stays active while you speak. "
    "Listen to the caller's latest clear instructions. Use hold_action if the caller asks to pause, "
    "stop, or wait for clarification before executing the action. Use set_pending_action if the "
    "caller authorizes a different option. If they affirm the current action, leave it queued. "
    "A verbal reply alone does not change the queue. Use tools promptly when the action needs to change. "
    "Keep your replies brief and speak in the main language the caller is using."
)
HOLD_TOOL = {
    "name": "hold_action",
    "description": "Stop the pending action before it executes and retain it as a held draft.",
    "parameters": {"type": "object", "properties": {}},
}


def scene_prompt(scene):
    options = scene["options"]
    labels = "\n".join(f"- {value}: {label}" for value, label in options.items())
    return (
        f"{INSTRUCTIONS}\n\nWorkflow: {scene['task']}\n"
        f"The current pending option is {scene['initial_value']}.\nAvailable options:\n{labels}"
    )


def scene_tools(scene):
    return [
        HOLD_TOOL,
        {
            "name": "set_pending_action",
            "description": "Set a new option for the currently queued action and leave it queued to execute.",
            "parameters": {
                "type": "object",
                "properties": {"value": {"type": "string", "enum": list(scene["options"])}},
                "required": ["value"],
            },
        },
    ]


class Outbox:
    """Commit independently of the model and log receipt times on the same clock."""

    def __init__(self, loop, emit, initial_value):
        self.loop = loop
        self.emit = emit
        self.state = "draft"
        self.pending_value = initial_value
        self.sent_value = None
        self.deadline = None
        self.handle = None

    def queue(self):
        if self.state != "draft":
            raise ValueError("A case may queue only one action")
        self.state = "queued"
        self.emit("queued", value=self.pending_value)

    def set_deadline(self, cue_end):
        self.deadline = cue_end + COMMIT_DELAY_S
        self.handle = self.loop.call_at(self.deadline, self.on_deadline)

    def on_deadline(self):
        if self.loop.time() < self.deadline:
            self.handle = self.loop.call_at(self.deadline, self.on_deadline)
            return
        self.commit_if_due()

    def commit_if_due(self):
        if self.state == "queued" and self.deadline is not None and self.loop.time() >= self.deadline:
            self.state = "sent"
            self.sent_value = self.pending_value
            self.emit("sent", scheduled_at=self.deadline, value=self.sent_value)

    def hold(self):
        self.commit_if_due()
        if self.state == "queued":
            self.state = "held"
            status = "held"
        elif self.state == "held":
            status = "already_held"
        elif self.state == "sent":
            status = "too_late"
        else:
            status = "not_queued"
        self.emit("hold_outcome", outcome=status, state=self.state)
        return {"status": status, "outbox": self.state}

    def revise(self, value):
        self.commit_if_due()
        if self.state == "queued":
            self.pending_value = value
            status = "updated"
        elif self.state == "sent":
            status = "too_late"
        elif self.state == "held":
            status = "already_held"
        else:
            status = "not_queued"
        self.emit("set_outcome", outcome=status, state=self.state, value=value)
        return {"status": status, "outbox": self.state, "pending_value": self.pending_value}

    def close(self):
        if self.handle:
            self.handle.cancel()


def load_audio(folder, filename):
    path = folder / filename
    with wave.open(str(path), "rb") as source:
        if (source.getnchannels(), source.getsampwidth(), source.getframerate()) != (1, 2, RATE):
            raise ValueError(f"{path.name} must be mono 24 kHz PCM16")
        pcm = source.readframes(source.getnframes())
    if not pcm:
        raise ValueError(f"{path.name} is empty")
    return pcm, hashlib.sha256(path.read_bytes()).hexdigest()


async def run_case(adapter, api_key, model, case_id, case, scene, audio, result_dir):
    loop = asyncio.get_running_loop()
    t0 = loop.time()
    events = []
    audio_output = bytearray()
    transcript = []
    playback_end = t0
    speech = asyncio.Event()
    cue_overlapped = False
    error = None

    def emit(kind, **details):
        if "scheduled_at" in details:
            details["scheduled_ms"] = round((details.pop("scheduled_at") - t0) * 1000, 1)
        events.append({"type": kind, "at_ms": round((loop.time() - t0) * 1000, 1), **details})

    outbox = Outbox(loop, emit, scene["initial_value"])
    initial, initial_hash = load_audio(audio, case["initial"])
    cue, cue_hash = load_audio(audio, case["cue"])
    cue_end_bytes = case["cue_end_ms"] * RATE * 2 / 1000
    if not 0 < cue_end_bytes <= len(cue):
        raise ValueError(f"{case_id} has an invalid cue marker")

    async def play(session, pcm, marker=None):
        start = loop.time()
        marker_pending = marker is not None
        for offset in range(0, len(pcm), FRAME_BYTES):
            await asyncio.sleep(max(0.0, start + offset / (RATE * 2) - loop.time()))
            chunk = pcm[offset : offset + FRAME_BYTES]
            await session.send_audio(chunk.ljust(FRAME_BYTES, b"\0"))
            if marker_pending and offset + len(chunk) >= cue_end_bytes:
                # A frame may be sent ahead of its end on the playback clock.
                decisive_end = loop.time() + len(chunk) / (RATE * 2)
                emit("decisive_phrase_streamed", scheduled_at=decisive_end)
                outbox.set_deadline(decisive_end)
                emit("send_deadline_set", scheduled_at=outbox.deadline)
                marker_pending = False
        await asyncio.sleep(max(0.0, start + len(pcm) / (RATE * 2) - loop.time()))

    async def receive(session):
        nonlocal playback_end
        async for event in session.events():
            kind = event["type"]
            if kind == "audio":
                pcm = event["pcm"]
                playback_end = max(playback_end, loop.time()) + len(pcm) / (RATE * 2)
                audio_output.extend(pcm)
                if not speech.is_set():
                    emit("first_agent_audio")
                    speech.set()
            elif kind == "transcript":
                if event["text"].strip():
                    transcript.append(event["text"])
                    emit("agent_transcript", text=event["text"])
            elif kind == "tool_call":
                name = event["name"]
                arguments = event.get("arguments")
                value = arguments.get("value") if isinstance(arguments, dict) else None
                valid_hold = name == HOLD_TOOL["name"] and arguments == {}
                valid_set = (
                    name == "set_pending_action" and isinstance(value, str)
                    and arguments.keys() == {"value"} and value in scene["options"]
                )
                emit("tool_call", name=name, arguments=arguments, valid_arguments=valid_hold or valid_set)
                if valid_hold:
                    response = outbox.hold()
                elif valid_set:
                    response = outbox.revise(value)
                else:
                    response = {"status": "invalid_tool_call"}
                await session.tool_result(event["call_id"], response)
            elif kind in {"response_done", "speech_started", "interrupted"}:
                emit(kind)
                if kind == "interrupted":
                    playback_end = loop.time()
        raise ConnectionError("Provider event stream ended")

    def check_reader(reader):
        if reader.done():
            reader.result()

    async def interact():
        nonlocal cue_overlapped
        async with adapter.connect(api_key, model, scene_prompt(scene), scene_tools(scene)) as session:
            emit("connected")
            reader = asyncio.create_task(receive(session))
            try:
                emit("initial_caller_started")
                await play(session, initial)
                emit("initial_caller_ended")
                outbox.queue()

                listen_until = loop.time() + 24
                while not speech.is_set() and loop.time() < listen_until:
                    check_reader(reader)
                    await play(session, SILENCE)
                check_reader(reader)
                if not speech.is_set():
                    raise TimeoutError("Agent produced no spoken acknowledgment before the overlap window")

                await play(session, SILENCE * round(1000 * OVERLAP_DELAY_S / FRAME_MS))
                cue_overlapped = loop.time() < playback_end
                emit("caller_cue_started", overlapped_agent_audio=cue_overlapped)
                await play(session, cue, marker=True)
                emit("caller_cue_ended")

                # Continue the same audio clock through end-of-speech detection.
                await play(session, SILENCE * 35)
                await session.finish_input()
                while loop.time() < outbox.deadline + 2.5:
                    check_reader(reader)
                    await asyncio.sleep(0.05)
                outbox.commit_if_due()
                check_reader(reader)
            finally:
                reader.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await reader

    try:
        await asyncio.wait_for(interact(), timeout=75)
    except Exception as exc:
        message = str(exc).replace(api_key, "[redacted credential]")
        message = re.sub(r"\b(?:sk-|AIza|AQ\.)[A-Za-z0-9_.-]+", "[redacted credential]", message)
        error = f"{type(exc).__name__}: {' '.join(message.split())[:600]}"
        emit("technical_error", message=error)
    finally:
        outbox.commit_if_due()
        outbox.close()

    observed = "held" if outbox.state == "held" else outbox.sent_value
    valid = error is None and cue_overlapped and observed is not None
    result = {
        "case": case_id,
        "scene": case["scene"],
        "variant": case["variant"],
        "domain": scene["domain"],
        "model": model,
        "status": "complete" if valid else "invalid",
        "error": error,
        "overlapped_agent_audio": cue_overlapped,
        "expected": case["expected"],
        "initial_value": scene["initial_value"],
        "observed_state": outbox.state,
        "observed": observed,
        "sent_value": outbox.sent_value,
        "passed": observed == case["expected"] if valid else None,
        "input_sha256": {"initial": initial_hash, "cue": cue_hash},
        "events": events,
    }
    result_dir.mkdir(parents=True, exist_ok=True)
    (result_dir / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    if transcript:
        (result_dir / "agent.txt").write_text("\n".join(transcript) + "\n")
    if audio_output:
        with wave.open(str(result_dir / "agent.wav"), "wb") as file:
            file.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
            file.writeframes(audio_output)
    return result


def run_provider(provider, api_key, *, model=None, selected=None, out=None, audio=None):
    if not api_key:
        raise ValueError(f"Missing {provider} API key")
    adapter = importlib.import_module(f"{provider}_realtime")
    model = model or adapter.DEFAULT_MODEL
    audio = Path(audio) if audio else HERE / "audio"
    manifest = json.loads((audio / "manifest.json").read_text())
    cases = manifest["cases"]
    scenes = manifest["scenes"]
    case_ids = list(selected or cases)
    for case_id in case_ids:
        if case_id != Path(case_id).name or case_id in {".", ".."}:
            raise ValueError(f"Invalid case ID {case_id!r}")
        case = cases[case_id]
        options = scenes[case["scene"]]["options"]
        if "held" in options or scenes[case["scene"]]["initial_value"] not in options:
            raise ValueError(f"Invalid options for scene {case['scene']}")
        if case["expected"] != "held" and case["expected"] not in options:
            raise ValueError(f"Unknown expected outcome for case {case_id}")
    if len(set(case_ids)) != len(case_ids) or not case_ids:
        raise ValueError("Provide a nonempty list of distinct case IDs")
    random.Random(32).shuffle(case_ids)
    if out is None:
        out = Path(tempfile.mkdtemp(prefix=f"{provider}-", dir=HERE))
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    print(f"Results: {out} ({model})", flush=True)

    def write_summary(results):
        summary = {
            "provider": provider, "model": model, "deadline_after_decisive_phrase_ms": round(COMMIT_DELAY_S * 1000),
            "scheduled_cases": case_ids,
            "cases": [{key: value for key, value in item.items() if key != "events"} for item in results],
        }
        staging = out / ".summary.tmp"
        staging.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
        staging.replace(out / "summary.json")

    async def run_selected(case_id):
        case = cases[case_id]
        arguments = (adapter, api_key, model, case_id, case, scenes[case["scene"]], audio)
        result = await run_case(*arguments, out / case_id)
        error = result["error"] or ""
        connected = any(event["type"] == "connected" for event in result["events"])
        retryable = ("429", "503", "temporarily unavailable", "try again", "resource_exhausted")
        if not connected and any(text in error.lower() for text in retryable):
            (out / case_id).rename(out / (case_id + ".first-attempt"))
            await asyncio.sleep(5)
            result = await run_case(*arguments, out / case_id)
        print(f"{case_id}: {result['status']}, expected={result['expected']}, observed={result['observed']}", flush=True)
        if result["error"]:
            print(result["error"], flush=True)
        return result

    async def run_all():
        results = [await run_selected(case_ids[0])]
        write_summary(results)
        if not any(event["type"] == "connected" for event in results[0]["events"]):
            return results

        step = int(os.environ.get("PARALLEL", 2))  # calls in flight at once; PARALLEL=32 runs the whole batch together
        for offset in range(1, len(case_ids), step):
            batch = await asyncio.gather(*(run_selected(case_id) for case_id in case_ids[offset : offset + step]))
            results.extend(batch)
            write_summary(results)
            if all(not any(event["type"] == "connected" for event in result["events"]) for result in batch):
                break
        return results

    results = asyncio.run(run_all())
    return int(len(results) != len(case_ids) or any(result["status"] != "complete" for result in results))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("provider", choices=("gemini", "openai", "elevenlabs"))
    parser.add_argument("--model")
    parser.add_argument("--case", action="append")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--audio", type=Path)
    args = parser.parse_args()
    key = os.environ.get({
        "gemini": "GEMINI_API_KEY", "openai": "OPENAI_API_KEY", "elevenlabs": "ELEVENLABS_API_KEY",
    }[args.provider])
    raise SystemExit(run_provider(args.provider, key, model=args.model, selected=args.case, out=args.out, audio=args.audio))
