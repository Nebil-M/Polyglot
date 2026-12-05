"""Export Polyglot-Hard v2 (12 cases x 4 variants) as Valkyrie task folders.

Run from repo root: ../.polyglot-venv/bin/python -m valkyrie.export
"""
import json, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from benchmark import hard_run as hr  # read-only import
from benchmark.run import dataset as v1_dataset

OUT = ROOT/"valkyrie"/"datasets"/"hard-v2"
GRADER = ROOT/"valkyrie"/"grader"/"grade.py"
DOCKERFILE = """FROM python:3.12-slim
RUN pip install --no-cache-dir "google-genai>=1.0" "websockets>=13.0"
COPY 0.wav 1.wav 2.wav task.json /task/
WORKDIR /task
"""
TEST_SH = """#!/bin/bash
set -euo pipefail
python3 /tests/grade.py --expected /tests/expected.json --artifacts /logs/artifacts --out-dir /logs/verifier
"""
INSTRUCTION = """# Polyglot-Hard v2 voice call: {case_id} ({variant})

Stream the three caller turns `/task/0.wav`, `/task/1.wav`, `/task/2.wav` (16 kHz PCM16 mono)
into ONE live voice session with the system under test, whose system prompt is below.
The system must call `submit_polyglot_handoff` exactly once, on the final turn, with `record_json`.
Save tool calls to `/logs/artifacts/submissions.json` as
`[{{"turn": int, "tool_name": str, "parameters": {{"record_json": str}}}}]`.
`/task/task.json` holds the case id, variant, domain and this prompt.

## System prompt

{prompt}
"""


def toml_str(s):
    return json.dumps(s, ensure_ascii=False)


def main():
    data = hr.hard_dataset()
    domains = hr.domain_specs(data, v1_dataset()["domains"], data["cases"])
    if OUT.exists(): shutil.rmtree(OUT)
    n = 0
    for c in data["cases"]:
        spec = domains[c["domain"]]
        prompt = hr.gemini_prompt(spec)
        for v in hr.VARIANTS:
            tid = f"{c['id']}__{v}"
            d = OUT/tid
            (d/"environment").mkdir(parents=True); (d/"tests").mkdir()
            for i in range(3):
                shutil.copy(hr.AUDIO/c["id"]/v/f"{i}.wav", d/"environment"/f"{i}.wav")
            (d/"environment"/"task.json").write_text(json.dumps({"case_id": c["id"], "variant": v,
                "domain": c["domain"], "prompt": prompt}, ensure_ascii=False, indent=1))
            (d/"instruction.md").write_text(INSTRUCTION.format(case_id=c["id"], variant=v, prompt=prompt))
            (d/"environment"/"Dockerfile").write_text(DOCKERFILE)
            (d/"tests"/"test.sh").write_text(TEST_SH); (d/"tests"/"test.sh").chmod(0o755)
            shutil.copy(GRADER, d/"tests"/"grade.py")
            (d/"tests"/"expected.json").write_text(json.dumps({"case_id": c["id"], "variant": v,
                "domain": c["domain"], "language_pair": c["language_pair"], "dialect": c.get("dialect"),
                "phenomena": c["phenomena"], "expected": c["expected"], "targets": c["targets"],
                "spec": spec}, ensure_ascii=False, indent=1))
            tags = ", ".join(toml_str(t) for t in [c["domain"], v, c["language_pair"], *c["phenomena"]])
            (d/"task.toml").write_text(f"""schema_version = "1.3"

[task]
name = "polyglot-hard/{tid}"

[metadata]
category = {toml_str(c["domain"])}
tags = [{tags}]
case_id = {toml_str(c["id"])}
variant = "{v}"
domain = {toml_str(c["domain"])}
language_pair = {toml_str(c["language_pair"])}

[metadata.valkyrie]
verifier_result_file = "details.json"

[agent]
timeout_sec = 600.0

[environment]
allow_internet = true

[verifier]
timeout_sec = 120.0
environment_mode = "shared"
""")
            n += 1
    print("exported", n, "tasks to", OUT)


if __name__ == "__main__":
    main()
