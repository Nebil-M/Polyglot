import base64
import time
from typing import Optional

from polyglot.audio import SAMPLE_RATE
from polyglot.client import async_client, model_id
from polyglot.models.base import ModelAnswer, VoiceModel
from polyglot.record import CallRecord

PCM_FORMAT = {"type": "audio/pcm", "rate": SAMPLE_RATE}


def _audio_item(pcm: bytes) -> dict:
    return {
        "type": "message",
        "role": "user",
        "content": [{"type": "input_audio", "audio": base64.b64encode(pcm).decode()}],
    }


class OpenAIRealtimeModel(VoiceModel):
    def __init__(self, model: str = "openai/gpt-realtime-2", voice: str = "marin"):
        self.model = model
        self.voice = voice
        self.name = f"openai_realtime:{model}"

    async def answer(
        self, call_pcm: bytes, follow_up_pcm: bytes, instructions: str, record: Optional[CallRecord] = None
    ) -> ModelAnswer:
        client = async_client()
        audio = bytearray()
        transcript = []
        meta = {}
        async with client.realtime.connect(model=model_id(self.model)) as conn:
            await conn.session.update(
                session={
                    "type": "realtime",
                    "instructions": instructions,
                    "output_modalities": ["audio"],
                    "audio": {
                        "input": {"format": PCM_FORMAT, "turn_detection": None},
                        "output": {"format": PCM_FORMAT, "voice": self.voice},
                    },
                }
            )
            await conn.conversation.item.create(item=_audio_item(call_pcm))
            await conn.conversation.item.create(item=_audio_item(follow_up_pcm))
            started = time.monotonic()
            await conn.response.create()
            async for event in conn:
                if event.type == "response.output_audio.delta":
                    if "first_audio_s" not in meta:
                        meta["first_audio_s"] = round(time.monotonic() - started, 3)
                    audio.extend(base64.b64decode(event.delta))
                elif event.type == "response.output_audio_transcript.delta":
                    transcript.append(event.delta)
                elif event.type == "error":
                    return ModelAnswer(bytes(audio), "".join(transcript), self.name, meta, error=str(event.error))
                elif event.type == "response.done":
                    meta["status"] = event.response.status
                    if event.response.usage:
                        meta["usage"] = event.response.usage.model_dump()
                    break
        return ModelAnswer(bytes(audio), "".join(transcript), self.name, meta)
