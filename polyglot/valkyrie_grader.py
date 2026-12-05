"""Valkyrie verifier: score one task's saved answer and write `reward.json` and `details.json`."""

import argparse
import asyncio
import json
import os
from pathlib import Path
from typing import Awaitable, Callable, Optional

from polyglot.asr import DEFAULT_ASR, transcribe
from polyglot.record import CallRecord
from polyglot.scoring import ScoreResult, mock_score, score

Scorer = Callable[[CallRecord, str], Awaitable[ScoreResult]]
Transcriber = Callable[[Path], Awaitable[str]]


def group_keys(record: CallRecord) -> list:
    return [
        f"variant/{record.variant}",
        f"situation/{record.situation}",
        f"task_type/{record.task_type}",
        f"situation/{record.situation}/variant/{record.variant}",
    ]


async def grade(record: CallRecord, artifacts: Path, score_fn: Scorer, transcribe_fn: Optional[Transcriber]) -> tuple:
    answer_path = artifacts / "answer.json"
    if not answer_path.exists():
        return error_output(record, "the agent saved no answer.json")
    answer = json.loads(answer_path.read_text(encoding="utf-8"))
    text, source = answer.get("transcript") or "", "model_transcript"
    metadata = {"pair_id": record.pair_id, "variant": record.variant, "model": answer.get("model")}
    wav = artifacts / "answer.wav"
    if transcribe_fn and wav.exists():
        try:
            text, source = await transcribe_fn(wav), "asr"
        except Exception as error:
            metadata["asr_error"] = f"{type(error).__name__}: {error}"[:500]
    if not text.strip():
        return error_output(record, "the answer is empty")
    result = await score_fn(record, text)
    reward = result.correct_fraction
    rewards = {"reward": reward, **{key: reward for key in group_keys(record)}}
    rewards.update({f"field/{f}": float(s.label == "correct") for f, s in result.fields.items()})
    details = {
        "status": "success",
        "scores": {"accuracy": {"value": reward * 100}},
        "metadata": {
            **metadata,
            "answer_text": text,
            "answer_source": source,
            "needs_review": result.needs_review,
            "dropped_values": result.dropped,
            "fields": {f: s.model_dump() for f, s in result.fields.items()},
        },
    }
    return rewards, details


def error_output(record: CallRecord, reason: str) -> tuple:
    rewards = {"reward": 0.0, **{key: 0.0 for key in group_keys(record)}, **{f"field/{f}": 0.0 for f in record.fields}}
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
    parser.add_argument("--judge-model", default=os.environ.get("JUDGE_MODEL", "openai/gpt-5-mini"))
    parser.add_argument("--transcribe-model", default=os.environ.get("TRANSCRIBE_MODEL", DEFAULT_ASR))
    args = parser.parse_args()
    record = CallRecord.model_validate_json(args.record.read_text(encoding="utf-8"))

    async def score_fn(r: CallRecord, text: str) -> ScoreResult:
        return mock_score(r, text) if args.judge_model == "mock" else await score(r, text, args.judge_model)

    async def transcribe_fn(wav: Path) -> str:
        return await transcribe(wav, args.transcribe_model)

    use_asr = args.judge_model != "mock" and args.transcribe_model != "none"
    rewards, details = asyncio.run(grade(record, args.artifacts, score_fn, transcribe_fn if use_asr else None))
    write_outputs(args.out_dir, rewards, details)
    print(json.dumps(rewards))


if __name__ == "__main__":
    main()
