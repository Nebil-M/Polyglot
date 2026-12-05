"""Replay the ElevenLabs caller fixtures and verify their isolated results."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import csv
import fcntl
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import wave


HERE = Path(__file__).resolve().parent
BASELINE = HERE.parent
sys.path.insert(0, str(BASELINE))
from run import COMMIT_DELAY_S, load_audio, run_provider
import score


PROVIDERS = {
    "gemini": ("gemini-4-live", "GEMINI_API_KEY"),
    "openai": ("gpt-realtime-2.1", "OPENAI_API_KEY"),
    "elevenlabs": ("eleven_realtime_v1_max", "ELEVENLABS_API_KEY"),
}
VARIANTS = (
    ("english-only", "English only"),
    ("local-only", "Local language only"),
    ("switch-at-cue", "Switch at cue"),
    ("switch-earlier", "Switch earlier"),
)
DEADLINE_MS = round(COMMIT_DELAY_S * 1000)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_fixtures(audio):
    manifest_path = audio / "manifest.json"
    manifest = read_json(manifest_path)
    original = read_json(BASELINE / "audio" / "manifest.json")
    if manifest["scenes"] != original["scenes"] or manifest["cases"].keys() != original["cases"].keys():
        raise ValueError("The new manifest must cover the original eight workflows and 32 cases")
    files = {}
    for case_id, fixture in manifest["cases"].items():
        prior = original["cases"][case_id]
        for name in ("scene", "variant", "expected", "initial_text", "cue_text"):
            if fixture[name] != prior[name]:
                raise ValueError(f"{case_id} changes the original {name}")
        hashes = {}
        for role in ("initial", "cue"):
            filename = fixture[role]
            if filename != Path(filename).name or not filename.endswith(".wav"):
                raise ValueError(f"{case_id} has an invalid {role} WAV filename")
            if filename not in files:
                pcm, sha = load_audio(audio, filename)
                files[filename] = (len(pcm), sha)
            hashes[role] = files[filename][1]
        if fixture["input_sha256"] != hashes:
            raise ValueError(f"{case_id} caller audio hashes do not match the manifest")
        size = files[fixture["cue"]][0]
        start, end = (fixture[name] for name in ("cue_start_ms", "cue_end_ms"))
        if not 0 <= start < end <= size * 1000 / (2 * manifest["sample_rate_hz"]):
            raise ValueError(f"{case_id} has an invalid decisive phrase marker")
        score.verify_critical_audio(audio, fixture)
    return manifest, hashlib.sha256(manifest_path.read_bytes()).hexdigest()


def attempts(provider, results):
    return sorted(path.parent for path in (results / provider).glob("run-*/batch.json"))


def template_row(provider, run_name, case_id, manifest):
    fixture = manifest["cases"][case_id]
    scene = manifest["scenes"][fixture["scene"]]
    row = dict.fromkeys(score.FIELDS)
    row.update(provider=provider, model=PROVIDERS[provider][0], run=run_name, case=case_id,
               scene=fixture["scene"], domain=scene["domain"], locale=scene["locale"],
               variant=fixture["variant"], initial_value=scene["initial_value"],
               expected_final=fixture["expected"], status="pending")
    return row


def attempt_rows(directory, provider, audio, manifest, manifest_hash):
    attempt = read_json(directory / "batch.json")
    if attempt["manifest_sha256"] != manifest_hash:
        raise ValueError(f"{directory} was scheduled with a different audio manifest")
    if attempt["provider"] != provider or attempt["model"] != PROVIDERS[provider][0]:
        raise ValueError(f"{directory} has an inconsistent provider or model")
    summary_path = directory / "summary.json"
    summary = read_json(summary_path) if summary_path.exists() else {}
    checkpoint = {item["case"]: item for item in summary.get("cases", [])}
    if summary and (
        summary["provider"] != provider or summary["model"] != attempt["model"]
        or summary["deadline_after_decisive_phrase_ms"] != DEADLINE_MS
        or set(summary["scheduled_cases"]) != set(attempt["cases"])
        or len(checkpoint) != len(summary["cases"])
        or not set(checkpoint).issubset(attempt["cases"])
    ):
        raise ValueError(f"{directory} has a summary inconsistent with its scheduled run")

    for case_id in attempt["cases"]:
        trace_path = directory / case_id / "result.json"
        if not trace_path.exists() and case_id not in checkpoint:
            continue
        row = template_row(provider, directory.name, case_id, manifest)
        fixture = manifest["cases"][case_id]
        try:
            trace = read_json(trace_path)
            label = {key: value for key, value in trace.items() if key != "events"}
            if case_id in checkpoint and checkpoint[case_id] != label:
                raise ValueError("run summary and individual trace disagree")
            score.case_row(trace, row, fixture, manifest["scenes"][fixture["scene"]], audio, DEADLINE_MS)
            if row["status"] == "scored":
                with wave.open(str(trace_path.parent / "agent.wav"), "rb") as response:
                    if not response.getnframes():
                        raise ValueError("response audio is empty")
        except (KeyError, TypeError, ValueError, OSError, EOFError, wave.Error) as exc:
            row.update(passed=None, status="trace_error", error=str(exc))
        yield row


def selected_rows(provider, audio, results, manifest, manifest_hash):
    selected = {case_id: template_row(provider, None, case_id, manifest)
                for case_id in manifest["cases"]}
    for directory in attempts(provider, results):
        for row in attempt_rows(directory, provider, audio, manifest, manifest_hash):
            previous = selected[row["case"]]
            # Retain the first completed scored run, including a wrong action.
            if previous["status"] != "scored":
                selected[row["case"]] = row
    return selected


def run_cases(provider, audio, results, manifest, manifest_hash, retry_technical):
    model, key_name = PROVIDERS[provider]
    key = os.getenv(key_name)
    if provider == "elevenlabs":
        key = os.getenv("ELEVENLABS_AGENTS_API_KEY") or key
    if not key:
        print(f"{provider}: credential unavailable ({key_name})", flush=True)
        return 1

    lock_name = hashlib.sha256(str((results / provider).resolve()).encode()).hexdigest()
    with (Path(tempfile.gettempdir()) / f"polyglot-voice-{lock_name}.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print(f"{provider}: already running in this results folder", flush=True)
            return 1
        current = selected_rows(provider, audio, results, manifest, manifest_hash)
        eligible = {"pending"}
        if retry_technical:
            eligible.update(("technical_error", "unscored", "trace_error"))
        todo = [case_id for case_id, row in current.items() if row["status"] in eligible]
        if not todo:
            print(f"{provider}: no eligible cases to run", flush=True)
            return 0
        provider_dir = results / provider
        provider_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
        directory = provider_dir / f"run-{timestamp}Z"
        directory.mkdir()
        staging = directory / ".batch.tmp"
        staging.write_text(
            json.dumps({"provider": provider, "model": model, "manifest_sha256": manifest_hash,
                        "cases": todo}, indent=2) + "\n", encoding="utf-8",
        )
        staging.replace(directory / "batch.json")
        return run_provider(provider, key, model=model, selected=todo, out=directory, audio=audio)


def write_report(audio, results, manifest, manifest_hash):
    rows = []
    for provider in PROVIDERS:
        rows.extend(selected_rows(provider, audio, results, manifest, manifest_hash).values())
    results.mkdir(parents=True, exist_ok=True)
    report_dir = results.parent
    with tempfile.TemporaryDirectory(prefix=".report-", dir=report_dir) as staging:
        temporary = Path(staging)
        with (temporary / "results.csv").open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=score.FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        (temporary / "RESULTS.md").write_text(markdown_report(rows), encoding="utf-8")
        for name in ("results.csv", "RESULTS.md"):
            (temporary / name).replace(report_dir / name)
    return rows


def paired_comparison(rows):
    original = {}
    with (BASELINE / "polyglot-live-batch.csv").open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["status"] != "scored":
                continue
            key = (row["model"], row["case"])
            if key in original or row["passed"] not in ("True", "False"):
                raise ValueError(f"Invalid original score for {key}")
            original[key] = row["passed"] == "True"

    paired = {provider: [] for provider in PROVIDERS}
    for row in rows:
        key = (row["model"], row["case"])
        if row["status"] == "scored" and key in original:
            paired[row["provider"]].append((original[key], row["passed"]))
    all_pairs = [pair for pairs in paired.values() for pair in pairs]
    summary = [
        "", "## Paired comparison with the original voices", "",
        "Pairs match model and case and require a scored result in both batches. This is a "
        "descriptive comparison of one trial per recording. The synthesis engine and the "
        "way speakers are matched across languages both changed.", "",
        "| Model | Paired cases | Original pass | New pass | Wrong to correct | Correct to wrong |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    groups = [(model, paired[provider]) for provider, (model, _) in PROVIDERS.items()]
    for label, pairs in [*groups, ("All models", all_pairs)]:
        n = len(pairs)
        original_pass = sum(before for before, _ in pairs)
        new_pass = sum(after for _, after in pairs)
        improved = sum(not before and after for before, after in pairs)
        regressed = sum(before and not after for before, after in pairs)
        original_rate = f"{original_pass}/{n}" if n else "—"
        new_rate = f"{new_pass}/{n}" if n else "—"
        summary.append(f"| {label} | {n} | {original_rate} | {new_rate} | {improved} | {regressed} |")
    return summary


def markdown_report(rows):
    def fraction(items):
        counts = score.count_rows(items)
        return f"{counts['passed']}/{counts['scored']}" if counts["scored"] else "—"

    def safe(value):
        return str(value or "").replace("|", "\\|").replace("\n", " ")

    scored = [row for row in rows if row["status"] == "scored"]
    wrong = [row for row in scored if row["passed"] is False]
    pending = sum(row["status"] == "pending" for row in rows)
    unscored = [row for row in rows if row["status"] not in ("scored", "pending")]
    text = [
        "# Polyglot results with ElevenLabs caller voices", "",
        f"**{len(scored)} of {len(rows)} calls scored. "
        f"Wrong actions {len(wrong)} · unscored {len(unscored)} · pending {pending}.**", "",
        "The same ElevenLabs caller WAVs are used across the three providers. The original "
        "workflow scripts and timed mock-action grader are reused. Each model has one scored trial "
        "per case. All actions are simulated.", "",
        "| Model | " + " | ".join(label for _, label in VARIANTS) + " | Total scored pass | Unscored | Pending |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for provider, (model, _) in PROVIDERS.items():
        group = [row for row in rows if row["provider"] == provider]
        values = [fraction([row for row in group if row["variant"] == variant])
                  for variant, _ in VARIANTS]
        available = [row["status"] for row in group]
        text.append("| " + " | ".join([
            model, *values, fraction(group),
            str(sum(status not in ("scored", "pending") for status in available)),
            str(available.count("pending")),
        ]) + " |")
    text.extend(paired_comparison(rows))
    if wrong:
        text.extend(["", "## Wrong simulated actions", "",
                     "| Model | Case | Expected | Observed | Failure |",
                     "| --- | --- | --- | --- | --- |"])
        for row in wrong:
            text.append("| " + " | ".join(safe(row[field]) for field in (
                "model", "case", "expected_final", "actual_final", "failure_kind")) + " |")
    if unscored:
        text.extend(["", "## Unscored calls", "", "| Model | Case | Status | Reason |",
                     "| --- | --- | --- | --- |"])
        for row in unscored:
            text.append("| " + " | ".join(safe(row[field]) for field in (
                "model", "case", "status", "error")) + " |")
    text.extend(["", "A retry only replaces an unscored infrastructure attempt. The first verified "
                 "score for each case is kept, and all attempt artifacts are retained.", "",
                 "[Row-level CSV](results.csv) · [Original voice batch](../RESULTS.md)", ""])
    return "\n".join(text)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("run", "report", "validate"))
    parser.add_argument("--audio", default=HERE / "audio", type=Path)
    parser.add_argument("--results", default=HERE / "results", type=Path)
    parser.add_argument("--provider", action="append", choices=tuple(PROVIDERS))
    parser.add_argument("--retry-technical", action="store_true",
                        help="Also retry previously unscored attempts, including missing overlap. Keep all attempts.")
    options = parser.parse_args()
    try:
        audio = options.audio.resolve()
        results = options.results.resolve()
        if (audio == (BASELINE / "audio").resolve() or results.parent == BASELINE.resolve()
                or results.is_relative_to((BASELINE / "results").resolve())):
            raise ValueError("Use separate audio and result directories for the new voice batch")
        manifest, fingerprint = load_fixtures(audio)
        if options.command == "validate":
            print(f"Verified {len(manifest['cases'])} voice fixtures.")
            return 0
        status = []
        if options.command == "run":
            providers = list(dict.fromkeys(options.provider or PROVIDERS))
            with ThreadPoolExecutor(max_workers=len(providers)) as executor:
                jobs = {provider: executor.submit(
                    run_cases, provider, audio, results, manifest, fingerprint, options.retry_technical,
                ) for provider in providers}
                for provider, job in jobs.items():
                    try:
                        status.append(job.result())
                    except (ImportError, OSError, ValueError) as exc:
                        print(f"{provider}: {exc}", file=sys.stderr)
                        status.append(1)
        rows = write_report(audio, results, manifest, fingerprint)
        counts = score.count_rows([row for row in rows if row["status"] != "pending"])
        print(json.dumps({"scheduled": len(rows), **counts}, indent=2))
        return int(any(status) or counts["trace_errors"] > 0)
    except (KeyError, OSError, ValueError, wave.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
