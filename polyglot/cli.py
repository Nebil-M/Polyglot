import argparse
import json
import os
import re
from pathlib import Path

from polyglot.models import get_model
from polyglot.record import load_records
from polyglot.runner import run_sync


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
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("run", help="Play each call plus the follow-up to a model and score its spoken answer")
    p.add_argument("--records", type=Path, default=Path("data/smoke/records.json"))
    p.add_argument("--record-ids", nargs="*")
    p.add_argument("--model", default="openai_realtime:openai/gpt-realtime-2")
    p.add_argument("--judge-model", default="openai/gpt-5-mini", help="Use 'none' to skip scoring")
    p.add_argument("--asr-model", default="openai/gpt-audio-mini", help="e.g. elevenlabs/scribe_v2. Use 'none' to skip transcription")
    p.add_argument("--follow-up", type=Path, default=Path("configs/follow_up.yaml"))
    p.add_argument("--output-dir", type=Path, default=Path("outputs"))
    p.add_argument("--run-id")
    args = parser.parse_args()

    records = load_records(args.records, args.record_ids)
    run_dir = run_sync(
        records=records,
        model=get_model(args.model),
        data_dir=args.records.parent,
        follow_up_config=args.follow_up,
        output_dir=args.output_dir,
        run_id=args.run_id,
        judge_model=None if args.judge_model == "none" else args.judge_model,
        asr_model=None if args.asr_model == "none" else args.asr_model,
    )
    print(json.dumps(json.loads((run_dir / "summary.json").read_text()), indent=2))
    print(f"Outputs: {run_dir}")


if __name__ == "__main__":
    main()
