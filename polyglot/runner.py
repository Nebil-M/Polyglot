import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from polyglot.audio import duration_seconds, load_pcm16, write_wav
from polyglot.models import VoiceModel
from polyglot.judge import read_form
from polyglot.models.base import CallResult, setup_for
from polyglot.record import CallRecord
from polyglot.scoring import score

SUMMARY_KEYS = ("situation", "task_type", "variant", "score", "all_pass", "target_pass", "correct_fraction", "labels", "critical_failures", "protocol_error", "needs_hand_grading", "judge_error", "error")


async def run_record(record: CallRecord, model: VoiceModel, record_dir: Path, answer: str = "form", judge_model: Optional[str] = None) -> dict:
    record_dir.mkdir(parents=True, exist_ok=True)
    turns = [load_pcm16(Path(path)) for path in record.turn_audio]
    try:
        call = await model.take_call(turns, *setup_for(record, answer), record)
    except Exception as exc:
        call = CallResult([], [], b"", model.name, {}, error=f"{type(exc).__name__}: {exc}")
    spoken = answer == "spoken" and record.mode == "form"
    judged, submissions = {}, call.submissions
    if spoken:
        # The spoken handoff is the last reply. The judge reads the form off it; with the judge off it is left for grading by hand.
        said = call.replies[-1] if len(call.replies) == len(turns) else ""
        judged = {"spoken_handoff": said, "judge_model": judge_model, "needs_hand_grading": not judge_model}
        submissions = []
        if judge_model and said.strip():
            try:
                form, judged["dropped_values"] = await read_form(record, said, judge_model)
                submissions = [{"turn": len(turns) - 1, "name": "judge", "fields": form}]
            except Exception as exc:
                judged["judge_error"] = f"{type(exc).__name__}: {exc}"[:500]
    scores = score(record, submissions)
    result = {
        "record_id": record.id,
        "situation": record.situation,
        "task": record.task,
        "task_type": record.task_type,
        "pair_id": record.pair_id,
        "variant": record.variant,
        "model": call.model,
        "call_seconds": round(sum(duration_seconds(t) for t in turns), 2),
        "replies": call.replies,
        "submissions": submissions,
        **judged,
        "expected": record.expected,
        "labels": scores.labels,
        "score": scores.score,
        "all_pass": scores.all_pass,
        "target_pass": scores.target_pass,
        "correct_fraction": scores.correct_fraction,
        "critical_failures": scores.critical_failures,
        "protocol_error": scores.protocol_error,
        "meta": call.meta,
        "error": call.error,
    }
    if call.audio_pcm:
        write_wav(record_dir / "replies.wav", call.audio_pcm)
    (record_dir / "result.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    return result


async def run(
    records: List[CallRecord], model: VoiceModel, output_dir: Path, run_id: Optional[str] = None,
    answer: str = "form", judge_model: Optional[str] = None,
) -> Path:
    run_id = run_id or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = output_dir / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "config.json").write_text(json.dumps({"model": model.name, "answer": answer, "judge_model": judge_model if answer == "spoken" else None, "records": [r.id for r in records]}, indent=2))
    results = [await run_record(record, model, run_dir / "records" / record.id, answer, judge_model) for record in records]
    summary = {r["record_id"]: {k: r.get(k) for k in SUMMARY_KEYS} for r in results}
    (run_dir / "summary.json").write_text(json.dumps(summary, indent=2))
    return run_dir


def run_sync(**kwargs) -> Path:
    return asyncio.run(run(**kwargs))
