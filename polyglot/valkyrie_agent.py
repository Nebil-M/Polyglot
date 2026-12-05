"""Valkyrie agent entry point: have a voice model take one task's call and save the handoff it submits."""

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

from polyglot.audio import load_pcm16, write_wav
from polyglot.models import get_model


async def run(model_spec: str, audio_dir: Path, out_dir: Path) -> dict:
    model = get_model(model_spec)
    instructions = (audio_dir / "instructions.txt").read_text(encoding="utf-8")
    tool = json.loads((audio_dir / "tool.json").read_text(encoding="utf-8"))
    paths = sorted(audio_dir.glob("turn_*.wav"), key=lambda p: int(p.stem.split("_")[1]))
    call = await model.take_call([load_pcm16(p) for p in paths], instructions, tool)
    out_dir.mkdir(parents=True, exist_ok=True)
    result = {"model": call.model, "submissions": call.submissions, "replies": call.replies, "meta": call.meta, "error": call.error}
    if call.audio_pcm:
        write_wav(out_dir / "replies.wav", call.audio_pcm)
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
    if result["error"]:
        report_error(result["error"])
        sys.exit(1)
    print(json.dumps({"model": result["model"], "submissions": len(result["submissions"])}))


if __name__ == "__main__":
    main()
