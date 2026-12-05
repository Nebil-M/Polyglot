import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from polyglot.asr import transcribe
from polyglot.audio import duration_seconds, load_pcm16, write_wav
from polyglot.models import VoiceModel
from polyglot.models.base import instructions_for
from polyglot.record import CallRecord
from polyglot.scoring import score

SUMMARY_KEYS = ("situation", "task_type", "variant", "correct_fraction", "labels", "needs_review", "answer_source", "asr_error", "error")


async def run_record(
    record: CallRecord,
    model: VoiceModel,
    record_dir: Path,
    judge_model: Optional[str],
    asr_model: Optional[str] = None,
    judge_runs: int = 2,
) -> dict:
    record_dir.mkdir(parents=True, exist_ok=True)
    call_pcm = load_pcm16(Path(record.call_audio))
    answer = await model.answer(call_pcm, load_pcm16(Path(record.follow_up_audio)), instructions_for(record.role), record)

    result = {
        "record_id": record.id,
        "situation": record.situation,
        "task": record.task,
        "task_type": record.task_type,
        "pair_id": record.pair_id,
        "variant": record.variant,
        "model": answer.model,
        "call_seconds": round(duration_seconds(call_pcm), 2),
        "model_transcript": answer.transcript,
        "meta": answer.meta,
        "error": answer.error,
    }
    answer_text = answer.transcript
    if answer.audio_pcm:
        wav_path = record_dir / "answer.wav"
        write_wav(wav_path, answer.audio_pcm)
        result["answer_seconds"] = round(duration_seconds(answer.audio_pcm), 2)
        if asr_model:
            # Grade what the model actually said, not its own transcript of it.
            try:
                answer_text = result["asr_transcript"] = await transcribe(wav_path, asr_model)
            except Exception as error:
                result["asr_error"] = f"{type(error).__name__}: {error}"[:500]

    if judge_model and answer_text and not answer.error:
        result["answer_source"] = "asr" if "asr_transcript" in result else "model_transcript"
        scores = await score(record, answer_text, judge_model, runs=judge_runs)
        result["scores"] = {k: v.model_dump() for k, v in scores.fields.items()}
        result["labels"] = scores.labels
        result["correct_fraction"] = scores.correct_fraction
        result["needs_review"] = scores.needs_review
        result["dropped_values"] = scores.dropped
        result["run_labels"] = scores.run_labels

    (record_dir / "result.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    return result


async def run(
    records: List[CallRecord],
    model: VoiceModel,
    output_dir: Path,
    run_id: Optional[str],
    judge_model: Optional[str],
    asr_model: Optional[str] = None,
    judge_runs: int = 2,
) -> Path:
    run_id = run_id or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = output_dir / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    config = {"model": model.name, "judge_model": judge_model, "asr_model": asr_model, "records": [r.id for r in records]}
    (run_dir / "config.json").write_text(json.dumps(config, indent=2))
    results = []
    for record in records:
        record_dir = run_dir / "records" / record.id
        results.append(await run_record(record, model, record_dir, judge_model, asr_model, judge_runs))
    summary = {r["record_id"]: {k: r.get(k) for k in SUMMARY_KEYS} for r in results}
    (run_dir / "summary.json").write_text(json.dumps(summary, indent=2))
    return run_dir


def run_sync(**kwargs) -> Path:
    return asyncio.run(run(**kwargs))
