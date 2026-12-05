"""Write the Valkyrie dataset (one task per call record) and the `polyglot-voice` agent package.

    python scripts/build_valkyrie.py
    valk dataset push polyglot/hospital-smoke build/valkyrie/dataset
    valk agent push build/valkyrie/agent
    valk run start ... -s AI_GATEWAY_API_KEY vercel-ai-gateway   # the agent declares no secrets; map the key per run
"""

import argparse
import json
import shutil
from pathlib import Path

import yaml

from polyglot.judge import TRANSCRIBE_MODEL
from polyglot.record import load_records

ROOT = Path(__file__).resolve().parents[1]
AGENT_NAME = "polyglot-voice"
SECRET = "AI_GATEWAY_API_KEY"

DOCKERFILE = """FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir "openai[realtime]>=2.0" "pydantic>=2.0" "pyyaml>=6.0"
COPY audio /task/audio
WORKDIR /task
"""

INSTRUCTION = """# Answer what you understood from a recorded phone call

- `/task/audio/call.wav` is a recorded call between a hospital receptionist and a caller.
- `/task/audio/follow_up.wav` is a spoken question about that call.
- Play the call and then the question into one voice session with the model under test.
- Save the spoken answer to `/logs/artifacts/answer.wav` and its transcript to `/logs/artifacts/answer.json`.
"""

TEST_SH = """#!/bin/bash
set -euo pipefail
cd /tests
PYTHONPATH=/tests python3 -m polyglot.valkyrie_grader --record /tests/record.json
"""

SETUP_SH = f"""#!/bin/bash
set -euo pipefail
pip install --no-cache-dir /bundle/{AGENT_NAME}
"""


def toml_value(value) -> str:
    if isinstance(value, str):
        return json.dumps(value)
    if isinstance(value, list):
        return "[" + ", ".join(toml_value(v) for v in value) + "]"
    return str(value).lower() if isinstance(value, bool) else str(value)


def task_toml(record, judge_via: str, judge_model: str, transcribe_model: str) -> str:
    verifier_env = {"JUDGE_MODEL": judge_model, "TRANSCRIBE_MODEL": transcribe_model}
    verifier = {"timeout_sec": 600.0, "environment_mode": "shared"}
    if judge_via == "vercel":
        verifier_env[SECRET] = "${" + SECRET + "}"
    elif judge_via == "valkyrie":
        verifier["models"] = [judge_model] + ([transcribe_model] if transcribe_model != "none" else [])
    sections = {
        "task": {"name": f"polyglot/{record.id}"},
        "metadata": {
            "category": record.task,
            "tags": [record.variant, record.pair_id, *record.languages],
            "pair_id": record.pair_id,
            "variant": record.variant,
        },
        "metadata.valkyrie": {"verifier_result_file": "details.json"},
        "agent": {"timeout_sec": 600.0},
        "verifier": verifier,
        "verifier.env": verifier_env,
    }
    lines = ['schema_version = "1.3"']
    for name, table in sections.items():
        lines.append(f"\n[{name}]")
        lines.extend(f"{key} = {toml_value(value)}" for key, value in table.items())
    return "\n".join(lines) + "\n"


def write_executable(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    path.chmod(0o755)


def copy_package(target: Path) -> None:
    shutil.copytree(ROOT / "polyglot", target / "polyglot", ignore=shutil.ignore_patterns("__pycache__"))


def build_dataset(args, out: Path) -> None:
    follow_config = yaml.safe_load(args.follow_up.read_text(encoding="utf-8"))
    follow_up = (args.follow_up.parent / follow_config["audio"]).resolve()
    for record in load_records(args.records):
        task = out / record.id
        call = record.call_audio_path(args.records.parent)
        for source in (call, follow_up):
            if not source.exists():
                raise SystemExit(f"Missing audio {source}. Run scripts/espeak_placeholder_audio.py first.")
        (task / "environment/audio").mkdir(parents=True)
        shutil.copy(call, task / "environment/audio/call.wav")
        shutil.copy(follow_up, task / "environment/audio/follow_up.wav")
        (task / "environment/Dockerfile").write_text(DOCKERFILE)
        (task / "instruction.md").write_text(INSTRUCTION)
        (task / "task.toml").write_text(task_toml(record, args.judge_via, args.judge_model, args.transcribe_model))
        write_executable(task / "tests/test.sh", TEST_SH)
        (task / "tests/record.json").write_text(record.model_dump_json(indent=2), encoding="utf-8")
        copy_package(task / "tests")
    shutil.copy(ROOT / "valkyrie/metric.py", out / "metric.py")
    (out / "score_types.json").write_text(
        json.dumps({"accuracy": {"unit": "percent", "description": "Share of the five fields judged correct."}})
    )


def build_agent(out: Path) -> None:
    copy_package(out)
    shutil.copy(ROOT / "pyproject.toml", out / "pyproject.toml")
    write_executable(out / "setup.sh", SETUP_SH)
    contract = {
        "name": AGENT_NAME,
        "install_cmd": "bash setup.sh",
        "run_cmd": 'python3 -m polyglot.valkyrie_agent "{problem_statement_path}" "{task_id}" --model "{model}"',
        "final_output": "/logs/artifacts",
        "output_artifacts": [
            {"path": "artifacts/answer.json", "source": "/logs/artifacts/answer.json"},
            {"path": "artifacts/answer.wav", "source": "/logs/artifacts/answer.wav", "required": False},
        ],
        "defaults": {
            "model": {
                "type": "str",
                "required": True,
                "description": "Realtime model ID on Vercel AI Gateway, such as openai/gpt-realtime-2, or mock",
            }
        },
    }
    (out / "contract.yaml").write_text(yaml.safe_dump(contract, sort_keys=False))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--records", type=Path, default=ROOT / "data/smoke/records.json")
    parser.add_argument("--follow-up", type=Path, default=ROOT / "configs/follow_up.yaml")
    parser.add_argument("--out", type=Path, default=ROOT / "build/valkyrie")
    parser.add_argument("--judge-via", choices=["vercel", "valkyrie", "mock"], default="vercel")
    parser.add_argument("--judge-model", default="openai/gpt-5-mini")
    parser.add_argument("--transcribe-model", default=TRANSCRIBE_MODEL)
    args = parser.parse_args()
    if args.judge_via == "mock":
        args.judge_model, args.transcribe_model = "mock", "none"
    for generated in (args.out / "dataset", args.out / "agent"):
        if generated.exists():
            shutil.rmtree(generated)
    build_dataset(args, args.out / "dataset")
    build_agent(args.out / "agent")
    print(f"wrote {args.out}/dataset and {args.out}/agent")


if __name__ == "__main__":
    main()
