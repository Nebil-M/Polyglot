import asyncio
import os
import time
from typing import Optional

from polyglot.audio import SAMPLE_RATE, resample
from polyglot.models.base import ModelAnswer, VoiceModel
from polyglot.record import CallRecord

INPUT_RATE = 16000
OUTPUT_RATE = 24000
CHUNK_BYTES = INPUT_RATE * 2


class GeminiLiveModel(VoiceModel):
    """Gemini Live: call + 0.5 s pause + follow-up in one manually bounded turn (as in pilots/pl-en-correction)."""

    def __init__(self, model: str = "gemini-4-live", timeout_s: float = 120):
        self.model = model
        self.timeout_s = timeout_s
        self.name = f"gemini_live:{model}"

    async def answer(
        self, call_pcm: bytes, follow_up_pcm: bytes, instructions: str, record: Optional[CallRecord] = None
    ) -> ModelAnswer:
        from google import genai
        from google.genai import types

        pcm = resample(call_pcm, SAMPLE_RATE, INPUT_RATE) + bytes(INPUT_RATE) + resample(follow_up_pcm, SAMPLE_RATE, INPUT_RATE)
        config = {
            "response_modalities": ["AUDIO"],
            "system_instruction": instructions,
            "output_audio_transcription": {},
            "realtime_input_config": {"automatic_activity_detection": {"disabled": True}},
        }
        audio, transcript = bytearray(), []
        started = time.monotonic()
        client = genai.Client(api_key=os.environ["GEMINI_API_KEY"], http_options={"api_version": "v1beta"})

        async def converse() -> Optional[str]:
            async with client.aio.live.connect(model=self.model, config=config) as session:
                await session.send_realtime_input(activity_start=types.ActivityStart())
                for offset in range(0, len(pcm), CHUNK_BYTES):
                    await session.send_realtime_input(
                        audio=types.Blob(data=pcm[offset : offset + CHUNK_BYTES], mime_type=f"audio/pcm;rate={INPUT_RATE}")
                    )
                await session.send_realtime_input(activity_end=types.ActivityEnd())
                async for message in session.receive():
                    content = message.server_content
                    if content is None:
                        continue
                    if content.interrupted:
                        return "interrupted"
                    if content.output_transcription and content.output_transcription.text:
                        transcript.append(content.output_transcription.text)
                    for part in (content.model_turn.parts or []) if content.model_turn else []:
                        if part.inline_data and part.inline_data.data:
                            audio.extend(part.inline_data.data)
                    if content.turn_complete:
                        return None
            return "disconnected before turn_complete"

        try:
            error = await asyncio.wait_for(converse(), self.timeout_s)
        except asyncio.TimeoutError:
            error = f"timed out after {self.timeout_s}s"
        meta = {"latency_s": round(time.monotonic() - started, 2)}
        pcm_out = resample(bytes(audio), OUTPUT_RATE, SAMPLE_RATE)
        return ModelAnswer(pcm_out, "".join(transcript).strip(), self.name, meta, error=error)
