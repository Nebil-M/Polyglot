import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

import yaml

from polyglot.audio import duration_seconds, load_pcm16, write_wav
from polyglot.judge import judge, transcribe
from polyglot.models import VoiceModel
from polyglot.record import CallRecord


def load_follow_up(config_path: Path) -> bytes:
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    return load_pcm16(config_path.parent / config["audio"])


async def run_record(
    record: CallRecord,
    model: VoiceModel,
    follow_up_pcm: bytes,
    data_dir: Path,
    record_dir: Path,
    judge_model: Optional[str],
    asr_model: Optional[str] = None,
) -> dict:
    record_dir.mkdir(parents=True, exist_ok=True)
    call_pcm = load_pcm16(record.call_audio_path(data_dir))
    answer = await model.answer(call_pcm, follow_up_pcm, record)

    result = {
        "record_id": record.id,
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
            # Judge what the model actually said, not its own transcript of it.
            try:
                answer_text = result["asr_transcript"] = await transcribe(wav_path, asr_model)
            except Exception as error:
                result["asr_error"] = f"{type(error).__name__}: {error}"[:500]

    if judge_model and answer_text and not answer.error:
        result["answer_source"] = "asr" if "asr_transcript" in result else "model_transcript"
        scores = await judge(record, answer_text, judge_model)
        result["scores"] = {k: v.model_dump() for k, v in scores.fields.items()}
        result["correct_fraction"] = scores.correct_fraction

    (record_dir / "result.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    return result


async def run(
    records: List[CallRecord],
    model: VoiceModel,
    data_dir: Path,
    follow_up_config: Path,
    output_dir: Path,
    run_id: Optional[str],
    judge_model: Optional[str],
    asr_model: Optional[str] = None,
) -> Path:
    run_id = run_id or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = output_dir / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "config.json").write_text(
        json.dumps({"model": model.name, "judge_model": judge_model, "asr_model": asr_model, "records": [r.id for r in records]}, indent=2)
    )
    follow_up_pcm = load_follow_up(follow_up_config)
    results = []
    for record in records:
        results.append(
            await run_record(record, model, follow_up_pcm, data_dir, run_dir / "records" / record.id, judge_model, asr_model)
        )
    summary = {
        r["record_id"]: {k: r.get(k) for k in ("variant", "correct_fraction", "answer_source", "asr_error", "error")} for r in results
    }
    (run_dir / "summary.json").write_text(json.dumps(summary, indent=2))
    return run_dir


def run_sync(**kwargs) -> Path:
    return asyncio.run(run(**kwargs))
