"""Valkyrie verifier: score one task's submitted handoff and write `reward.json` and `details.json`."""

import argparse
import json
from pathlib import Path

from polyglot.record import CallRecord
from polyglot.scoring import score


def group_keys(record: CallRecord) -> list:
    return [
        f"variant/{record.variant}",
        f"situation/{record.situation}",
        f"task_type/{record.task_type}",
        f"situation/{record.situation}/variant/{record.variant}",
    ]


def grade(record: CallRecord, artifacts: Path) -> tuple:
    answer_path = artifacts / "answer.json"
    if not answer_path.exists():
        return error_output(record, "the agent saved no answer.json")
    answer = json.loads(answer_path.read_text(encoding="utf-8"))
    result = score(record, answer.get("submissions") or [])
    rewards = {"reward": result.score, **{key: result.score for key in group_keys(record)}}
    rewards.update({"all_pass": float(result.all_pass), "target_pass": float(result.target_pass)})
    rewards.update({f"field/{f}": float(label == "correct") for f, label in result.labels.items()})
    details = {
        "status": "success",
        "scores": {"accuracy": {"value": result.score * 100}},
        "metadata": {
            "pair_id": record.pair_id,
            "variant": record.variant,
            "model": answer.get("model"),
            "correct_fraction": result.correct_fraction,
            "all_pass": result.all_pass,
            "target_pass": result.target_pass,
            "labels": result.labels,
            "submitted": result.submitted,
            "critical_failures": result.critical_failures,
            "protocol_error": result.protocol_error,
            "replies": answer.get("replies"),
        },
    }
    return rewards, details


def error_output(record: CallRecord, reason: str) -> tuple:
    rewards = {"reward": 0.0, "all_pass": 0.0, "target_pass": 0.0, **{key: 0.0 for key in group_keys(record)}, **{f"field/{f}": 0.0 for f in record.expected}}
    details = {"status": "error", "scores": {}, "metadata": {"variant": record.variant, "error": reason}}
    return rewards, details


def write_outputs(out_dir: Path, rewards: dict, details: dict) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "details.json").write_text(json.dumps(details, ensure_ascii=False) + "\n", encoding="utf-8")
    (out_dir / "reward.json").write_text(json.dumps(rewards) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--record", type=Path, default=Path("/tests/record.json"))
    parser.add_argument("--artifacts", type=Path, default=Path("/logs/artifacts"))
    parser.add_argument("--out-dir", type=Path, default=Path("/logs/verifier"))
    args = parser.parse_args()
    record = CallRecord.model_validate_json(args.record.read_text(encoding="utf-8"))
    rewards, details = grade(record, args.artifacts)
    write_outputs(args.out_dir, rewards, details)
    print(json.dumps(rewards))


if __name__ == "__main__":
    main()
