"""Valkyrie verifier: judge one task's saved answer and write `reward.json` and `details.json`."""

import argparse
import asyncio
import json
import os
from pathlib import Path
from typing import Awaitable, Callable, Optional

from polyglot.judge import TRANSCRIBE_MODEL, JudgeResult, judge, transcribe
from polyglot.record import FIELDS, CallRecord

Judge = Callable[[CallRecord, str], Awaitable[JudgeResult]]
Transcriber = Callable[[Path], Awaitable[str]]


def mock_judge_result(answer: str) -> JudgeResult:
    label = "correct" if answer.strip() else "missed"
    return JudgeResult.model_validate({"fields": {f: {"label": label, "reason": "mock judge"} for f in FIELDS}})


async def grade(record: CallRecord, artifacts: Path, judge_fn: Judge, transcribe_fn: Optional[Transcriber]) -> tuple:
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
    result = await judge_fn(record, text)
    reward = result.correct_fraction
    rewards = {"reward": reward, f"variant/{record.variant}": reward}
    rewards.update({f"field/{f}": float(result.fields[f].label == "correct") for f in FIELDS})
    details = {
        "status": "success",
        "scores": {"accuracy": {"value": reward * 100}},
        "metadata": {
            **metadata,
            "answer_text": text,
            "answer_source": source,
            "fields": {f: s.model_dump() for f, s in result.fields.items()},
        },
    }
    return rewards, details


def error_output(record: CallRecord, reason: str) -> tuple:
    rewards = {"reward": 0.0, f"variant/{record.variant}": 0.0, **{f"field/{f}": 0.0 for f in FIELDS}}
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
    parser.add_argument(
        "--transcribe-model", default=os.environ.get("TRANSCRIBE_MODEL", TRANSCRIBE_MODEL)
    )
    args = parser.parse_args()
    record = CallRecord.model_validate_json(args.record.read_text(encoding="utf-8"))

    async def judge_fn(r: CallRecord, text: str) -> JudgeResult:
        return mock_judge_result(text) if args.judge_model == "mock" else await judge(r, text, args.judge_model)

    async def transcribe_fn(wav: Path) -> str:
        return await transcribe(wav, args.transcribe_model)

    use_asr = args.judge_model != "mock" and args.transcribe_model != "none"
    rewards, details = asyncio.run(grade(record, args.artifacts, judge_fn, transcribe_fn if use_asr else None))
    write_outputs(args.out_dir, rewards, details)
    print(json.dumps(rewards))


if __name__ == "__main__":
    main()
