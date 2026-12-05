#!/usr/bin/env python3
"""Replay the matched calls with one shared spoken follow-up."""

import argparse
import base64
import hashlib
import io
import json
import os
import sys
import tempfile
import wave
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


PILOT_DIR = Path(__file__).resolve().parent
DEFAULT_AUDIO_DIR = PILOT_DIR / "audio"
API_URL = "https://api.openai.com/v1/chat/completions"
CASES = ("mixed", "english")
INSTRUCTIONS = (
    "You will hear a finished call followed by spoken questions about it. "
    "Answer those questions aloud in English using only the call."
)


def is_wav(data: bytes) -> bool:
    return len(data) > 44 and data.startswith(b"RIFF") and data[8:12] == b"WAVE"


def read_wav(path: Path) -> bytes:
    data = path.read_bytes()
    if not is_wav(data):
        raise ValueError(f"Expected a nonempty WAV recording at {path}")
    return data


def read_follow_up(audio_dir: Path, use_gemini: bool) -> tuple[Path, bytes, str]:
    wav = audio_dir / "follow-up.wav"
    if wav.exists():
        return wav, read_wav(wav), "wav"

    mp3 = audio_dir / "follow-up.mp3"
    if not mp3.exists():
        shared_wav = DEFAULT_AUDIO_DIR / "follow-up.wav"
        return shared_wav, read_wav(shared_wav), "wav"

    if use_gemini:
        raise ValueError(f"Gemini needs a 16 kHz mono PCM16 WAV at {wav}; found only {mp3}")
    data = mp3.read_bytes()
    if len(data) <= 10 or not data.startswith((b"ID3", b"\xff")):
        raise ValueError(f"Expected a nonempty MP3 recording at {mp3}")
    return mp3, data, "mp3"


def gemini_pcm(data: bytes, path: Path) -> bytes:
    try:
        with wave.open(io.BytesIO(data), "rb") as audio:
            if (audio.getnchannels(), audio.getsampwidth(), audio.getframerate()) == (1, 2, 16000):
                frames = audio.readframes(audio.getnframes())
                if frames and len(frames) == audio.getnframes() * 2:
                    return frames
    except (wave.Error, EOFError):
        pass
    raise ValueError(f"Gemini needs a complete 16 kHz mono PCM16 WAV at {path}")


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
    parser.add_argument(
        "--audio-dir", type=Path, default=DEFAULT_AUDIO_DIR,
        help="Directory containing the call pair and any follow-up override",
    )
    parser.add_argument("--output-dir", type=Path, default=PILOT_DIR / "results")
    parser.add_argument("--provider", choices=("openai", "gemini"), default="openai")
    parser.add_argument("--model", help="Override the selected provider's default model")
    args = parser.parse_args()
    use_gemini = args.provider == "gemini"
    key_name = "GEMINI_API_KEY" if use_gemini else "OPENAI_API_KEY"
    api_key = os.environ.get(key_name, "").strip()
    if not api_key:
        parser.error(f"Set {key_name} before running the pilot")

    case = "input"
    try:
        call_paths = {name: args.audio_dir / f"{name}.wav" for name in CASES}
        calls = {name: read_wav(path) for name, path in call_paths.items()}
        if calls["mixed"] == calls["english"]:
            raise ValueError("The two call recordings are identical")

        follow_up_path, follow_up_audio, follow_up_format = read_follow_up(args.audio_dir, use_gemini)

        if use_gemini:
            import gemini_live

            model = args.model or gemini_live.DEFAULT_MODEL
            call_pcm = {name: gemini_pcm(data, call_paths[name]) for name, data in calls.items()}
            follow_up_pcm = gemini_pcm(follow_up_audio, follow_up_path)
        else:
            model = args.model or "gpt-audio-1.5"
            follow_up = audio_part(follow_up_audio, follow_up_format)

        args.output_dir.mkdir(parents=True, exist_ok=True)
        run_dir = Path(tempfile.mkdtemp(prefix="run-", dir=args.output_dir))
        follow_up_sha = hashlib.sha256(follow_up_audio).hexdigest()
        manifest = {
            "provider": args.provider,
            "requested_model": model,
            "follow_up_file": follow_up_path.name,
            "follow_up_path": os.path.relpath(follow_up_path, PILOT_DIR.parent.parent),
            "follow_up_sha256": follow_up_sha,
            "call_sha256": {name: hashlib.sha256(data).hexdigest() for name, data in calls.items()},
        }
        (run_dir / "run.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        print(f"Model: {args.provider} / {model}")
        print(f"Shared follow-up SHA-256: {follow_up_sha}")
        print(f"Results: {run_dir}", flush=True)
        for case, call in calls.items():
            if use_gemini:
                answer, transcript = gemini_live.spoken_answer(
                    api_key, model, call_pcm[case], follow_up_pcm, INSTRUCTIONS
                )
            else:
                answer, transcript = spoken_answer(api_key, model, audio_part(call, "wav"), follow_up)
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
