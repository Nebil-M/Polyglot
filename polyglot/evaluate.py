"""`polyglot eval --model <model>`: the whole benchmark for one model in one command.

It finds which API key the model needs (asking for it and saving it to `.env` if missing), then either runs everything
on Valkyrie with Modal sandboxes (default) or on this machine (`--local`), and prints one report.
"""

import getpass
import json
import os
import shutil
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

ROOT = Path(__file__).resolve().parents[1]
# Provider -> (the key it needs, its interruption-mode provider if it has one)
PROVIDERS = {
    "openai_realtime": ("OPENAI_API_KEY", "openai"),
    "openai_audio": ("OPENAI_API_KEY", None),
    "gemini_live": ("GEMINI_API_KEY", "gemini"),
    "text_control": ("GEMINI_API_KEY", None),
    "elevenlabs_agent": ("ELEVENLABS_API_KEY", "elevenlabs"),
    "deepgram_agent": ("DEEPGRAM_API_KEY", None),
    "mock": (None, "mock"),
}
DATASET = "polyglot/eval"


def provider_of(model: str) -> str:
    provider = model.partition(":")[0]
    return provider if provider in PROVIDERS else "openai_realtime"


def ensure_key(key: Optional[str], env_file: Path = Path(".env")) -> None:
    """Ask for a missing API key once and save it to `.env` (gitignored)."""
    if not key or os.environ.get(key) or (key == "OPENAI_API_KEY" and os.environ.get("AI_GATEWAY_API_KEY")):
        return
    if not sys.stdin.isatty():
        sys.exit(f"{key} is not set. Add it to .env or the environment and run again.")
    value = getpass.getpass(f"Paste your {key} (input hidden; saved to {env_file}): ").strip()
    if not value:
        sys.exit(f"{key} is required for this model.")
    with env_file.open("a", encoding="utf-8") as handle:
        handle.write(f"\n{key}={value}\n")
    os.environ[key] = value


def report(results: List[dict]) -> dict:
    """One summary of form, CRM and free-response calls. A call that failed for a technical reason (provider error,
    timeout) is counted apart from a call the model got wrong."""
    scored = [r for r in results if not r.get("error")]
    table: Dict[str, Dict[str, List[float]]] = defaultdict(lambda: defaultdict(list))
    tasks: Dict[tuple, List[bool]] = defaultdict(list)
    for r in scored:
        table[r["situation"]][r["variant"]].append(r["score"])
        tasks[(r["situation"], r["task"])].append(r["all_pass"])
    mean = lambda values: round(sum(values) / len(values), 3) if values else None
    by_variant = defaultdict(list)
    for r in scored:
        by_variant[r["variant"]].append(r["score"])
    out = {
        "calls": len(results),
        "technical_failures": len(results) - len(scored),
        "wrong_calls": sum(not r["all_pass"] for r in scored),
        "mean_score": mean([r["score"] for r in scored]),
        "polyglot_score": mean([float(all(passes)) for passes in tasks.values()]),
        "by_variant": {variant: mean(scores) for variant, scores in sorted(by_variant.items())},
        "by_situation": {s: {v: mean(scores) for v, scores in sorted(variants.items())} for s, variants in sorted(table.items())},
    }
    if by_variant.get("control") and by_variant.get("code_switched"):
        out["code_switch_gap"] = round(mean(by_variant["control"]) - mean(by_variant["code_switched"]), 3)
    return out


def run_local(args, records) -> dict:
    from polyglot.interrupt import runner as interrupt_runner, score as interrupt_score
    from polyglot.models import get_model
    from polyglot.runner import run_sync

    stamp = args.run_id or f"eval-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}"
    judge = None if args.no_judge else args.judge_model
    run_dir = run_sync(records=records, model=get_model(args.model), output_dir=args.output_dir, run_id=stamp, answer=args.answer, judge_model=judge)
    results = [json.loads(p.read_text()) for p in sorted(run_dir.glob("records/*/result.json"))]
    out = {"model": args.model, "answer": args.answer, "outputs": str(run_dir), **report(results)}

    provider, _, name = args.model.partition(":")
    interrupt_provider = PROVIDERS[provider_of(args.model)][1]
    if interrupt_provider == "elevenlabs" and not name.startswith("eleven_realtime"):
        interrupt_provider = None
    if args.skip_interrupt or args.situation or args.task:
        out["interruption"] = "skipped"
    elif not interrupt_provider:
        out["interruption"] = "not supported for this model"
    else:
        default, key = interrupt_runner.PROVIDERS[interrupt_provider]
        audio = interrupt_runner.SETS / "better-voices"
        target = run_dir / "interruption"
        interrupt_runner.run_provider(interrupt_provider, os.environ.get(key, "") if key else "mock", model=name.split("/")[-1] or default, out=target, audio=audio)
        rows, reports = interrupt_score.load_runs(audio, [target])
        rows = interrupt_score.first_scored(rows)
        out["interruption"] = {**interrupt_score.summarize(rows, reports)["totals"], "by_variant": interrupt_score.by_variant(rows)}
    (run_dir / "report.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))
    return out


def run_valkyrie(args, key: Optional[str]) -> None:
    valk = shutil.which("valk") or shutil.which("valkyrie")
    if not valk:
        sys.exit("The Valkyrie CLI is not installed. Install it (`uv tool install valkyrie-cli`) or run with --local.")
    if subprocess.run([valk, "whoami"], capture_output=True).returncode != 0:
        sys.exit("You are not logged in to Valkyrie. Run `valk login` once, or run with --local.")
    build = [sys.executable, str(ROOT / "scripts/build_valkyrie.py"), "--situations", str(args.situations)]
    for flag, values in (("--situation", args.situation), ("--task", args.task)):
        if values:
            build += [flag, *values]
    steps = [build, [valk, "dataset", "push", DATASET, str(ROOT / "build/valkyrie/dataset")], [valk, "agent", "push", str(ROOT / "build/valkyrie/agent")]]
    for step in steps:
        subprocess.run(step, check=True)
    start = [valk, "run", "start", "--agent", "polyglot-voice", "--dataset", DATASET, "--provider", "modal", "--model", args.model, "--follow"]
    if key:
        secret = key.removesuffix("_API_KEY").lower()
        subprocess.run([valk, "secret", "set", secret], input=os.environ.get(key) or os.environ["AI_GATEWAY_API_KEY"], text=True, check=True, stdout=subprocess.DEVNULL)
        start += ["-s", key, secret]
    print("Interruption mode and spoken answers run only with --local; this Valkyrie run covers form and CRM tasks.")
    subprocess.run(start, check=True)


def main(args, records) -> None:
    key = PROVIDERS[provider_of(args.model)][0]
    ensure_key(key)
    if args.local and args.answer == "spoken" and not args.no_judge and args.judge_model != "mock":
        ensure_key("OPENAI_API_KEY")
    if args.local:
        print(json.dumps(run_local(args, records), indent=2, ensure_ascii=False))
    else:
        run_valkyrie(args, key)
