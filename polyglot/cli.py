import argparse
import asyncio
import json
import os
import re
from pathlib import Path

import yaml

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


def check_grader(args) -> dict:
    """Score each situation's hand-labelled answers and report how often the grader agrees with the human labels."""
    from polyglot.scoring import score

    records = {r.id: r for r in load_records(args.situations, args.situation)}
    report = {"agree": 0, "total": 0, "cases": []}
    for name in sorted({r.situation for r in records.values()}):
        path = args.situations / name / "grader_cases.yaml"
        for case in yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else []:
            record = records[f"{name}-{case['task']}-{case.get('variant', 'control')}"]
            result = asyncio.run(score(record, case["answer"], args.judge_model, runs=args.judge_runs))
            for field, want in case["labels"].items():
                got = result.labels[field]
                report["total"] += 1
                report["agree"] += got == want
                if got != want:
                    report["cases"].append({"case": case["name"], "field": field, "want": want, "got": got})
    return report


def main() -> None:
    load_env()
    parser = argparse.ArgumentParser(prog="polyglot")
    parser.add_argument("--situations", type=Path, default=Path(__file__).resolve().parent / "situations", help="Folder of situation folders")
    sub = parser.add_subparsers(dest="command", required=True)

    def select(p):
        p.add_argument("--situation", nargs="*", help="Situation folder names, e.g. hospital. Default: all")
        p.add_argument("--task", nargs="*", help="Task file names without .yaml, e.g. correction-01. Default: all")

    p = sub.add_parser("list", help="List every call (task variant)")
    select(p)
    p = sub.add_parser("audio", help="Generate call audio from the task scripts")
    select(p)
    p.add_argument("--tts", default="elevenlabs", help="elevenlabs[:model] or espeak")
    p.add_argument("--overwrite", action="store_true")
    p = sub.add_parser("run", help="Play each call plus the follow-up to a model and score its spoken answer")
    select(p)
    p.add_argument("--model", default="openai_realtime:openai/gpt-realtime-2")
    p.add_argument("--judge-model", default="openai/gpt-5-mini", help="Text LLM for extraction and matching. 'none' skips")
    p.add_argument("--judge-runs", type=int, default=2)
    p.add_argument("--asr-model", default="elevenlabs/scribe_v2", help="Transcribes the spoken answer. 'none' skips")
    p.add_argument("--output-dir", type=Path, default=Path("outputs"))
    p.add_argument("--run-id")
    p = sub.add_parser("check-grader", help="Check the grader against hand-labelled answers")
    p.add_argument("--situation", nargs="*")
    p.add_argument("--judge-model", default="openai/gpt-5-mini")
    p.add_argument("--judge-runs", type=int, default=1)
    args = parser.parse_args()

    if args.command == "check-grader":
        print(json.dumps(check_grader(args), indent=2))
        return
    records = load_records(args.situations, args.situation, args.task)
    if args.command == "list":
        for r in records:
            print(f"{r.id}\t{r.task_type}\t{r.variant}\t{','.join(r.languages)}\tfields={','.join(r.fields)}")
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
            judge_model=None if args.judge_model == "none" else args.judge_model,
            asr_model=None if args.asr_model == "none" else args.asr_model,
            judge_runs=args.judge_runs,
        )
        print(json.dumps(json.loads((run_dir / "summary.json").read_text()), indent=2))
        print(f"Outputs: {run_dir}")


if __name__ == "__main__":
    main()
