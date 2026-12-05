"""Validate and aggregate the scored Better Voices calls on matched inputs."""

import csv
from collections import defaultdict
from pathlib import Path

PROVIDERS = ("gemini", "openai", "elevenlabs")
LABELS = {
    "gemini": "Gemini 4 Live",
    "openai": "OpenAI Realtime 2.1",
    "elevenlabs": "Eleven Realtime v1 Max",
}
VARIANTS = ("english-only", "local-only", "switch-at-cue", "switch-earlier")
CONDITIONS = {
    **{variant: (variant,) for variant in VARIANTS},
    "code-switched": ("switch-at-cue", "switch-earlier"),
    "overall": VARIANTS,
}
CASE_FIELDS = ("scene", "domain", "locale", "variant", "initial_value", "expected_final")
MODEL_FIELDS = ("passed", "actual_final", "failure_kind")
REQUIRED_FIELDS = {"provider", "model", "case", "status", *CASE_FIELDS, *MODEL_FIELDS}
SUMMARY_FIELDS = ("provider", "model", "condition", "passed", "failed", "total", "pass_rate")


def load_results(path):
    with Path(path).open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        fields = reader.fieldnames or []
        missing = REQUIRED_FIELDS.difference(fields)
        if missing:
            raise ValueError(f"Missing comparison fields: {', '.join(sorted(missing))}")
        if len(fields) != len(set(fields)):
            raise ValueError("Duplicate fields in results header")
        rows = list(reader)
    group_cases(rows)
    return rows


def group_cases(rows):
    """Return each case's original rows keyed by provider, after validating the match."""
    cases = defaultdict(dict)
    models = {}
    scene_variants = defaultdict(set)

    for row in rows:
        provider, model, case = (row[field] for field in ("provider", "model", "case"))
        variant = row["variant"]
        location = f"{provider}/{case}"
        if provider not in PROVIDERS or not model:
            raise ValueError(f"{location}: unknown provider or missing model")
        if model != models.setdefault(provider, model):
            raise ValueError(f"{location}: model changed within the same provider")
        if row["status"] != "scored" or row["passed"] not in ("True", "False"):
            raise ValueError(f"{location}: expected a scored row with a boolean pass")
        if variant not in VARIANTS or case != f"{row['scene']}--{variant}":
            raise ValueError(f"{location}: invalid scene or variant")
        if any(not row[field] for field in (*CASE_FIELDS, "actual_final")):
            raise ValueError(f"{location}: incomplete case metadata or action")
        passed = row["expected_final"] == row["actual_final"]
        if (row["passed"] == "True") != passed or bool(row["failure_kind"]) == passed:
            raise ValueError(f"{location}: score or failure kind conflicts with the recorded action")

        matched = cases[case]
        if provider in matched:
            raise ValueError(f"{location}: duplicate case")
        if matched:
            reference = next(iter(matched.values()))
            if any(row[field] != reference[field] for field in CASE_FIELDS):
                raise ValueError(f"{location}: metadata differs across providers")
        matched[provider] = row
        scene_variants[row["scene"]].add(variant)

    if not cases:
        raise ValueError("No scored cases")
    for case, matched in cases.items():
        if matched.keys() != set(PROVIDERS):
            raise ValueError(f"{case}: missing provider results")
    for scene, variants in scene_variants.items():
        if variants != set(VARIANTS):
            raise ValueError(f"{scene}: missing language conditions")
    return dict(cases)


def summarize(rows):
    matched_cases = group_cases(rows)
    summary = []
    for provider in PROVIDERS:
        provider_rows = [case[provider] for case in matched_cases.values()]
        for condition, variants in CONDITIONS.items():
            selected = [row for row in provider_rows if row["variant"] in variants]
            passed = sum(row["passed"] == "True" for row in selected)
            total = len(selected)
            summary.append({
                "provider": provider,
                "model": provider_rows[0]["model"],
                "condition": condition,
                "passed": passed,
                "failed": total - passed,
                "total": total,
                "pass_rate": passed / total,
            })
    return summary


def write_tables(rows, output_dir):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    matched_cases = group_cases(rows)
    matched_fields = ("case", *CASE_FIELDS, *(
        f"{provider}_{field}" for provider in PROVIDERS for field in MODEL_FIELDS
    ))
    with (output_dir / "model-comparison.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=SUMMARY_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(summarize(rows))
    with (output_dir / "matched-cases.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=matched_fields, lineterminator="\n")
        writer.writeheader()
        for case, matched in sorted(matched_cases.items()):
            writer.writerow({
                "case": case,
                **{field: matched[PROVIDERS[0]][field] for field in CASE_FIELDS},
                **{f"{provider}_{field}": matched[provider][field]
                   for provider in PROVIDERS for field in MODEL_FIELDS},
            })
