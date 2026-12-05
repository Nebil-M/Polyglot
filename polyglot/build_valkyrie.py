"""Write the Valkyrie dataset (one task per call record) and the `polyglot-voice` agent package.

    python -m polyglot.build_valkyrie --situation hospital
    valk dataset push polyglot/hospital build/valkyrie/dataset
    valk agent push build/valkyrie/agent
    valk run start ... -s AI_GATEWAY_API_KEY vercel-ai-gateway -s ELEVENLABS_API_KEY elevenlabs   # map keys per run
    # Grade with a Modal-hosted model: --judge-via openai-compatible --judge-base-url <model api url>/v1
    #   --judge-model <model name>. The verifier reads the Valkyrie secrets named by --*-secret directly.
"""

import argparse
import json
import shutil
from pathlib import Path

import yaml

from polyglot.asr import DEFAULT_ASR
from polyglot.models.base import instructions_for
from polyglot.record import load_records

PACKAGE = Path(__file__).resolve().parent
ROOT = PACKAGE.parent
AGENT_NAME = "polyglot-voice"
SECRET = "AI_GATEWAY_API_KEY"
# Valkyrie secret names the verifier reads directly (`${name}` in task.toml).
SECRETS = {"elevenlabs": "elevenlabs", "judge": "polyglot-judge-key", "gateway": "vercel-ai-gateway"}

DOCKERFILE = """FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir "openai[realtime]>=2.0" "pydantic>=2.0" "pyyaml>=6.0" "httpx>=0.27"
COPY audio /task/audio
WORKDIR /task
"""

INSTRUCTION = """# Answer what you understood from a recorded phone call

- `/task/audio/call.wav` is a recorded phone call.
- `/task/audio/follow_up.wav` is a spoken question about that call.
- `/task/audio/instructions.txt` is the system prompt for the model under test.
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


def task_toml(
    record, judge_via: str, judge_model: str, transcribe_model: str, judge_base_url: str = "", secrets: dict = None
) -> str:
    secrets = {**SECRETS, **(secrets or {})}
    verifier_env = {"JUDGE_MODEL": judge_model, "TRANSCRIBE_MODEL": transcribe_model}
    verifier = {"timeout_sec": 600.0, "environment_mode": "shared"}
    if transcribe_model.startswith("elevenlabs/"):
        verifier_env["ELEVENLABS_API_KEY"] = "${" + secrets["elevenlabs"] + "}"
    if judge_via == "vercel":
        verifier_env[SECRET] = "${" + secrets["gateway"] + "}"
    elif judge_via == "openai-compatible":
        verifier_env.update({"JUDGE_API_KEY": "${" + secrets["judge"] + "}", "JUDGE_BASE_URL": judge_base_url})
    elif judge_via == "valkyrie":
        verifier["models"] = [judge_model] + ([transcribe_model] if transcribe_model != "none" else [])
    sections = {
        "task": {"name": f"polyglot/{record.id}"},
        "metadata": {
            "category": record.task_type,
            "tags": [record.situation, record.variant, record.pair_id, *record.languages],
            "situation": record.situation,
            "task_type": record.task_type,
            "pair_id": record.pair_id,
            "variant": record.variant,
        },
        "metadata.valkyrie": {"verifier_result_file": "details.json"},
        "agent": {"timeout_sec": 600.0},
        "environment": {"allow_internet": True},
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
    shutil.copytree(
        PACKAGE, target / "polyglot",
        ignore=shutil.ignore_patterns("__pycache__", "situations", "tests", "build_valkyrie.py"),
    )


def build_dataset(args, out: Path) -> None:
    for record in load_records(args.situations, args.situation, args.task):
        task = out / record.id
        for source in (record.call_audio, record.follow_up_audio):
            if not Path(source).exists():
                raise SystemExit(f"Missing audio {source}. Run `polyglot audio` first.")
        (task / "environment/audio").mkdir(parents=True)
        shutil.copy(record.call_audio, task / "environment/audio/call.wav")
        shutil.copy(record.follow_up_audio, task / "environment/audio/follow_up.wav")
        (task / "environment/audio/instructions.txt").write_text(instructions_for(record.role), encoding="utf-8")
        (task / "environment/Dockerfile").write_text(DOCKERFILE)
        (task / "instruction.md").write_text(INSTRUCTION)
        (task / "task.toml").write_text(
            task_toml(record, args.judge_via, args.judge_model, args.transcribe_model, args.judge_base_url, args.secrets)
        )
        write_executable(task / "tests/test.sh", TEST_SH)
        (task / "tests/record.json").write_text(record.model_dump_json(indent=2), encoding="utf-8")
        copy_package(task / "tests")
    shutil.copy(ROOT / "valkyrie/metric.py", out / "metric.py")
    (out / "score_types.json").write_text(
        json.dumps({"accuracy": {"unit": "percent", "description": "Share of the task's scored fields judged correct."}})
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
                "description": "Model spec, such as elevenlabs_agent:eleven_realtime_v1_max, openai_realtime:gpt-realtime-2, or mock",
            }
        },
    }
    (out / "contract.yaml").write_text(yaml.safe_dump(contract, sort_keys=False))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--situations", type=Path, default=PACKAGE / "situations")
    parser.add_argument("--situation", nargs="*")
    parser.add_argument("--task", nargs="*")
    parser.add_argument("--out", type=Path, default=ROOT / "build/valkyrie")
    parser.add_argument("--judge-via", choices=["vercel", "valkyrie", "openai-compatible", "mock"], default="vercel")
    parser.add_argument("--judge-base-url", default="", help="OpenAI-compatible URL ending in /v1, e.g. a Modal Model API")
    parser.add_argument("--judge-model", default="openai/gpt-5-mini")
    parser.add_argument("--transcribe-model", default=DEFAULT_ASR)
    for name, default in SECRETS.items():
        parser.add_argument(f"--{name}-secret", default=default, help=f"Valkyrie secret holding the {name} key")
    args = parser.parse_args()
    args.secrets = {name: getattr(args, f"{name}_secret") for name in SECRETS}
    if args.judge_via == "openai-compatible" and not args.judge_base_url:
        parser.error("--judge-via openai-compatible needs --judge-base-url")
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
