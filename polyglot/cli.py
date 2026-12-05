import argparse
import json
from datetime import datetime, timezone
import os
import re
from pathlib import Path

from polyglot.judge import DEFAULT_JUDGE
from polyglot.record import load_records

ENV_KEYS = ("OPENAI_API_KEY", "GEMINI_API_KEY", "ELEVENLABS_API_KEY", "DEEPGRAM_API_KEY", "AI_GATEWAY_API_KEY")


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


def interrupt(args) -> None:
    from polyglot.interrupt import runner, score

    audio = runner.SETS / args.set
    if args.command == "interrupt":
        provider, _, name = args.model.partition(":")
        default, key = runner.PROVIDERS[provider]
        run_dir = args.output_dir / (args.run_id or f"interrupt-{provider}-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}")
        runner.run_provider(provider, os.environ.get(key, "") if key else "mock", model=name or default, selected=args.case, out=run_dir, audio=audio)
        runs = [run_dir]
    else:
        runs = args.runs
    rows, reports = score.load_runs(audio, runs)
    rows = score.first_scored(rows)
    if getattr(args, "csv", None):
        score.write_csv(rows, args.csv)
    print(json.dumps({**score.summarize(rows, reports), "by_variant": score.by_variant(rows)}, ensure_ascii=False, indent=2))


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
    p.add_argument("--answer", choices=["form", "spoken"], default="form", help="form: the model submits the handoff form. spoken: free response, the model says the handoff out loud")
    p.add_argument("--judge-model", default=DEFAULT_JUDGE, help="LLM that reads the form off a spoken handoff (or mock)")
    p.add_argument("--no-judge", action="store_true", help="Spoken answers only: skip the LLM judge and save the answers for grading by hand")
    p = sub.add_parser("eval", help="The whole benchmark for one model: asks for a missing API key, runs on Valkyrie + Modal (or --local), prints one report")
    select(p)
    p.add_argument("--model", required=True, help="e.g. elevenlabs_agent:eleven_realtime_v1_max, gemini_live:gemini-4-live, openai_realtime:gpt-realtime-2.1, deepgram_agent")
    p.add_argument("--local", action="store_true", help="Run on this machine instead of Valkyrie; also runs interruption mode")
    p.add_argument("--skip-interrupt", action="store_true", help="--local only: leave out interruption mode")
    p.add_argument("--output-dir", type=Path, default=Path("outputs"))
    p.add_argument("--run-id")
    p.add_argument("--answer", choices=["form", "spoken"], default="form")
    p.add_argument("--judge-model", default=DEFAULT_JUDGE)
    p.add_argument("--no-judge", action="store_true")
    p = sub.add_parser("interrupt", help="Interruption mode: the caller cuts in mid-reply and a timed mock service commits the action")
    p.add_argument("--model", required=True, help="gemini, openai, elevenlabs or mock, optionally with :model-name")
    p.add_argument("--set", default="better-voices", help="Folder under interruptions/ with the caller audio and manifest")
    p.add_argument("--case", nargs="*", help="Case IDs, e.g. dispatch-bay--switch-at-cue. Default: all 32")
    p.add_argument("--output-dir", type=Path, default=Path("outputs"))
    p.add_argument("--run-id")
    p = sub.add_parser("interrupt-score", help="Re-grade saved interruption-mode runs from their service traces, with no API calls")
    p.add_argument("runs", nargs="+", type=Path, help="Run folders, each holding a summary.json")
    p.add_argument("--set", default="better-voices")
    p.add_argument("--csv", type=Path, help="Write one row per call")
    p = sub.add_parser("rescore", help="Re-grade the saved form and CRM calls in archive/ and print the leaderboard, with no API calls")
    p.add_argument("--runs", type=Path, default=Path("archive/revenue-voice-eval/runs"))
    args = parser.parse_args()

    if args.command == "rescore":
        from polyglot.archive import leaderboard

        for row in leaderboard(args.runs, args.situations):
            print(json.dumps(row))
        return
    if args.command.startswith("interrupt"):
        return interrupt(args)

    records = load_records(args.situations, args.situation, args.task)
    if args.command == "list":
        for r in records:
            print(f"{r.id}\t{r.task_type}\t{r.variant}\t{','.join(r.languages)}\t{len(r.turns)} turns")
    elif args.command == "eval":
        from polyglot import evaluate

        evaluate.main(args, records)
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
            answer=args.answer,
            judge_model=None if args.no_judge else args.judge_model,
        )
        print(json.dumps(json.loads((run_dir / "summary.json").read_text()), indent=2))
        print(f"Outputs: {run_dir}")


if __name__ == "__main__":
    main()
