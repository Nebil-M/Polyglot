import argparse
import json
import os
import re
from pathlib import Path

from polyglot.record import load_records

ENV_KEYS = ("OPENAI_API_KEY", "GEMINI_API_KEY", "ELEVENLABS_API_KEY", "AI_GATEWAY_API_KEY")


def load_env(path: Path = Path(".env")) -> None:
    """Load the API keys (only) from `.env`; URLs and other settings must come from the real environment."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        key, sep, value = line.partition("=")
        key = key.strip().removeprefix("export ").strip()
        value = re.split(r"\s#", value)[0].strip().strip("'\"")
        if sep and key in ENV_KEYS and value:
            os.environ.setdefault(key, value)


def main() -> None:
    load_env()
    parser = argparse.ArgumentParser(prog="polyglot")
    parser.add_argument("--situations", type=Path, default=Path("situations"), help="Folder of situation folders")
    sub = parser.add_subparsers(dest="command", required=True)

    def select(p):
        p.add_argument("--situation", nargs="*", help="Situation folder names, e.g. hospital. Default: all")
        p.add_argument("--task", nargs="*", help="Task file names without .yaml, e.g. correction-01. Default: all")

    p = sub.add_parser("list", help="List every call (task variant)")
    select(p)
    p = sub.add_parser("audio", help="Generate the caller's audio, one file per turn, from the task scripts")
    select(p)
    p.add_argument("--tts", default="elevenlabs", help="elevenlabs[:model] or espeak")
    p.add_argument("--overwrite", action="store_true")
    p = sub.add_parser("run", help="Have a model take each call and score the handoff form it submits")
    select(p)
    p.add_argument("--model", default="openai_realtime:openai/gpt-realtime-2")
    p.add_argument("--output-dir", type=Path, default=Path("outputs"))
    p.add_argument("--run-id")
    args = parser.parse_args()

    records = load_records(args.situations, args.situation, args.task)
    if args.command == "list":
        for r in records:
            print(f"{r.id}\t{r.task_type}\t{r.variant}\t{','.join(r.languages)}\t{len(r.turns)} turns")
    elif args.command == "audio":
        from polyglot.tts import get_tts, make_audio

        for path in make_audio(records, args.situations, get_tts(args.tts), args.overwrite):
            print(f"wrote {path}")
    else:
        from polyglot.models import get_model
        from polyglot.runner import run_sync

        run_dir = run_sync(
            records=records,
            model=get_model(args.model),
            output_dir=args.output_dir,
            run_id=args.run_id,
        )
        print(json.dumps(json.loads((run_dir / "summary.json").read_text()), indent=2))
        print(f"Outputs: {run_dir}")


if __name__ == "__main__":
    main()
