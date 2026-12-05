"""Valkyrie agent entry point: play one task's call and follow-up to a voice model and save its answer."""

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

from polyglot.audio import duration_seconds, load_pcm16, write_wav
from polyglot.models import get_model


async def run(model_spec: str, audio_dir: Path, out_dir: Path) -> dict:
    model = get_model(model_spec)
    instructions = (audio_dir / "instructions.txt").read_text(encoding="utf-8")
    answer = await model.answer(load_pcm16(audio_dir / "call.wav"), load_pcm16(audio_dir / "follow_up.wav"), instructions)
    out_dir.mkdir(parents=True, exist_ok=True)
    result = {"model": answer.model, "transcript": answer.transcript, "meta": answer.meta, "error": answer.error}
    if answer.audio_pcm:
        write_wav(out_dir / "answer.wav", answer.audio_pcm)
        result["answer_seconds"] = round(duration_seconds(answer.audio_pcm), 2)
    (out_dir / "answer.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    return result


def report_error(message: str) -> None:
    path = os.environ.get("VALKYRIE_ERROR_PATH")
    if path:
        Path(path).write_text(f"AgentError: {message[:500]}\n")
    print(message, file=sys.stderr)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("problem_statement_path", type=Path)
    parser.add_argument("task_id")
    parser.add_argument("--model", required=True, help="Model spec such as elevenlabs_agent:eleven_realtime_v1_max, openai_realtime:gpt-realtime-2, or mock")
    parser.add_argument("--audio-dir", type=Path, default=Path("/task/audio"))
    parser.add_argument("--out-dir", type=Path, default=Path("/logs/artifacts"))
    args = parser.parse_args()
    try:
        result = asyncio.run(run(args.model, args.audio_dir, args.out_dir))
    except Exception as error:
        report_error(f"{type(error).__name__}: {error}")
        sys.exit(1)
    if result["error"] or not result["transcript"]:
        report_error(result["error"] or "model returned no answer")
        sys.exit(1)
    print(json.dumps({k: result.get(k) for k in ("model", "answer_seconds")}))


if __name__ == "__main__":
    main()
