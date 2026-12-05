#!/usr/bin/env python3
"""Replay the matched calls with one shared spoken follow-up."""

import argparse
import base64
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


PILOT_DIR = Path(__file__).resolve().parent
API_URL = "https://api.openai.com/v1/chat/completions"
CASES = ("mixed", "english")
INSTRUCTIONS = (
    "The first recording is a finished call. "
    "The second recording asks questions about that call. "
    "Answer those questions aloud in English using only the call."
)


def is_wav(data: bytes) -> bool:
    return len(data) > 44 and data.startswith(b"RIFF") and data[8:12] == b"WAVE"


def read_wav(path: Path) -> bytes:
    data = path.read_bytes()
    if not is_wav(data):
        raise ValueError(f"Expected a nonempty WAV recording at {path}")
    return data


def audio_part(data: bytes, audio_format: str) -> dict:
    return {
        "type": "input_audio",
        "input_audio": {
            "data": base64.b64encode(data).decode("ascii"),
            "format": audio_format,
        },
    }


def spoken_answer(api_key: str, model: str, call: dict, follow_up: dict) -> tuple[bytes, str]:
    body = {
        "model": model,
        "store": False,
        "modalities": ["text", "audio"],
        "audio": {"voice": "alloy", "format": "wav"},
        "messages": [
            {
                "role": "user",
                "content": [{"type": "text", "text": INSTRUCTIONS}, call, follow_up],
            }
        ],
    }
    request = Request(
        API_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
    )
    try:
        with urlopen(request, timeout=120) as response:
            result = json.load(response)
    except HTTPError as error:
        request_id = error.headers.get("x-request-id", "unavailable")
        raise RuntimeError(f"OpenAI HTTP {error.code}, request ID {request_id}") from error
    except URLError as error:
        raise RuntimeError(f"Could not reach OpenAI: {error.reason}") from error

    try:
        audio = result["choices"][0]["message"]["audio"]
        answer = base64.b64decode(audio["data"], validate=True)
    except (KeyError, IndexError, TypeError, ValueError) as error:
        raise RuntimeError("OpenAI did not return a spoken answer") from error
    if not is_wav(answer):
        raise RuntimeError("OpenAI returned an invalid WAV answer")
    return answer, audio.get("transcript") or ""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audio-dir", type=Path, default=PILOT_DIR / "audio")
    parser.add_argument("--output-dir", type=Path, default=PILOT_DIR / "results")
    parser.add_argument("--model", default="gpt-audio-1.5")
    args = parser.parse_args()
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        parser.error("Set OPENAI_API_KEY before running the pilot")

    case = "input"
    try:
        follow_up_path = args.audio_dir / "follow-up.mp3"
        follow_up_audio = follow_up_path.read_bytes()
        if len(follow_up_audio) <= 10 or not follow_up_audio.startswith((b"ID3", b"\xff")):
            raise ValueError(f"Expected a nonempty MP3 recording at {follow_up_path}")
        follow_up = audio_part(follow_up_audio, "mp3")
        calls = {name: read_wav(args.audio_dir / f"{name}.wav") for name in CASES}
        if calls["mixed"] == calls["english"]:
            raise ValueError("The two call recordings are identical")

        args.output_dir.mkdir(parents=True, exist_ok=True)
        run_dir = Path(tempfile.mkdtemp(prefix="run-", dir=args.output_dir))
        follow_up_sha = hashlib.sha256(follow_up_audio).hexdigest()
        manifest = {
            "requested_model": args.model,
            "follow_up_sha256": follow_up_sha,
            "call_sha256": {name: hashlib.sha256(data).hexdigest() for name, data in calls.items()},
        }
        (run_dir / "run.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        print(f"Model: {args.model}")
        print(f"Shared follow-up SHA-256: {follow_up_sha}")
        print(f"Results: {run_dir}", flush=True)
        for case, call in calls.items():
            answer, transcript = spoken_answer(api_key, args.model, audio_part(call, "wav"), follow_up)
            case_dir = run_dir / case
            case_dir.mkdir()
            (case_dir / "answer.wav").write_bytes(answer)
            if transcript:
                (case_dir / "answer.txt").write_text(transcript.rstrip() + "\n", encoding="utf-8")
            print(f"Saved {case_dir / 'answer.wav'}", flush=True)
    except (OSError, RuntimeError, ValueError) as error:
        print(f"{case}: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
