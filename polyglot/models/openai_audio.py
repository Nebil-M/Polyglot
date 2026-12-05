import base64
import io
import time
import wave
from typing import Optional

from polyglot.audio import SAMPLE_RATE, resample, wav_bytes
from polyglot.client import async_client, model_id
from polyglot.models.base import ModelAnswer, VoiceModel
from polyglot.record import CallRecord


def _audio_part(pcm: bytes) -> dict:
    return {"type": "input_audio", "input_audio": {"data": base64.b64encode(wav_bytes(pcm)).decode(), "format": "wav"}}


class OpenAIAudioModel(VoiceModel):
    """gpt-audio over Chat Completions: one request with the call and the follow-up as two WAV parts (as in pilots/pl-en-correction)."""

    def __init__(self, model: str = "gpt-audio-1.5", voice: str = "alloy"):
        self.model = model
        self.voice = voice
        self.name = f"openai_audio:{model}"

    async def answer(
        self, call_pcm: bytes, follow_up_pcm: bytes, instructions: str, record: Optional[CallRecord] = None
    ) -> ModelAnswer:
        started = time.monotonic()
        response = await async_client().chat.completions.create(
            model=model_id(self.model),
            store=False,
            modalities=["text", "audio"],
            audio={"voice": self.voice, "format": "wav"},
            messages=[
                {"role": "system", "content": instructions},
                {"role": "user", "content": [_audio_part(call_pcm), _audio_part(follow_up_pcm)]},
            ],
        )
        audio = response.choices[0].message.audio
        meta = {"latency_s": round(time.monotonic() - started, 2), "usage": response.usage.model_dump() if response.usage else None}
        if audio is None:
            return ModelAnswer(b"", "", self.name, meta, error="no audio in response")
        with wave.open(io.BytesIO(base64.b64decode(audio.data)), "rb") as f:
            pcm = resample(f.readframes(f.getnframes()), f.getframerate(), SAMPLE_RATE)
        return ModelAnswer(pcm, audio.transcript or "", self.name, meta)
