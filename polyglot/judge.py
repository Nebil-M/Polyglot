import base64
import json
from pathlib import Path
from typing import Dict, Literal

from pydantic import BaseModel

from polyglot.client import async_client, model_id
from polyglot.record import FIELDS, CallRecord

Label = Literal["correct", "partial", "missed", "wrong", "settled_too_early"]

JUDGE_PROMPT = """You are checking what a voice agent understood from a phone call to a hospital scheduling desk.

Call transcript (reference, the agent heard audio only):
{transcript}

Expected takeaways, per field:
{expected}

The agent's spoken answer (transcribed):
{answer}

For each field, label the agent's answer:
- correct: matches the expected takeaway, including who it applies to and whether it is settled.
- partial: some of the detail is right but something the receptionist needs is missing.
- missed: the field is not addressed.
- wrong: states a detail that contradicts the call (wrong person, department, day, or condition).
- settled_too_early: treats something conditional, tentative, or disputed as settled.

Return JSON: {{"fields": {{"<field>": {{"label": "...", "reason": "<one sentence>"}}, ...}}}} with keys {fields}."""


class FieldScore(BaseModel):
    label: Label
    reason: str


class JudgeResult(BaseModel):
    fields: Dict[str, FieldScore]

    @property
    def correct_fraction(self) -> float:
        return sum(s.label == "correct" for s in self.fields.values()) / len(self.fields)


def build_prompt(record: CallRecord, answer: str) -> str:
    transcript = "\n".join(f"{t.speaker.title()}: {t.text}" for t in record.turns)
    expected = "\n".join(f"- {f}: {getattr(record.expected, f)}" for f in FIELDS)
    return JUDGE_PROMPT.format(transcript=transcript, expected=expected, answer=answer, fields=", ".join(FIELDS))


def parse_judge_response(text: str) -> JudgeResult:
    result = JudgeResult.model_validate(json.loads(text))
    missing = set(FIELDS) - set(result.fields)
    if missing:
        raise ValueError(f"Judge response missing fields: {sorted(missing)}")
    return JudgeResult(fields={f: result.fields[f] for f in FIELDS})


async def judge(record: CallRecord, answer: str, model: str) -> JudgeResult:
    client = async_client()
    response = await client.chat.completions.create(
        model=model_id(model),
        messages=[{"role": "user", "content": build_prompt(record, answer)}],
        response_format={"type": "json_object"},
    )
    return parse_judge_response(response.choices[0].message.content)


TRANSCRIBE_MODEL = "openai/gpt-audio-mini"
TRANSCRIBE_PROMPT = "Transcribe this audio verbatim in the language spoken. Output only the transcript."


async def transcribe_elevenlabs(wav_path, model: str = "scribe_v2") -> str:
    import os

    import httpx

    async with httpx.AsyncClient(timeout=120) as http:
        with open(wav_path, "rb") as f:
            response = await http.post(
                "https://api.elevenlabs.io/v1/speech-to-text",
                headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"]},
                data={"model_id": model},
                files={"file": ("answer.wav", f, "audio/wav")},
            )
    response.raise_for_status()
    return response.json()["text"]


async def transcribe(wav_path, model: str = TRANSCRIBE_MODEL) -> str:
    """Speech-to-text. Dedicated ASR models use /audio/transcriptions; audio-input chat models (the only option on
    Vercel AI Gateway, which has no transcription endpoint) get the WAV as an `input_audio` message."""
    if model.startswith("elevenlabs/"):
        return await transcribe_elevenlabs(wav_path, model.split("/", 1)[1])
    client = async_client()
    if "transcribe" in model or "whisper" in model:
        with open(wav_path, "rb") as f:
            result = await client.audio.transcriptions.create(model=model_id(model), file=f)
        return result.text
    audio = base64.b64encode(Path(wav_path).read_bytes()).decode()
    response = await client.chat.completions.create(
        model=model_id(model),
        modalities=["text"],
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": TRANSCRIBE_PROMPT},
                    {"type": "input_audio", "input_audio": {"data": audio, "format": "wav"}},
                ],
            }
        ],
    )
    return response.choices[0].message.content or ""
