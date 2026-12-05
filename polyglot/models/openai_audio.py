import base64
import io
import json
import time
import wave
from typing import List, Optional

from polyglot.audio import SAMPLE_RATE, resample, wav_bytes
from polyglot.client import async_client, model_id
from polyglot.models.base import TOOL_RESULT, CallResult, VoiceModel, tool_list
from polyglot.record import CallRecord


def _audio_part(pcm: bytes) -> dict:
    return {"type": "input_audio", "input_audio": {"data": base64.b64encode(wav_bytes(pcm)).decode(), "format": "wav"}}


class OpenAIAudioModel(VoiceModel):
    """gpt-audio over Chat Completions: one request per caller turn. Earlier model replies are carried forward as their transcripts."""

    def __init__(self, model: str = "gpt-audio-1.5", voice: str = "alloy"):
        self.model = model
        self.voice = voice
        self.name = f"openai_audio:{model}"

    async def take_call(
        self, turns: List[bytes], instructions: str, tool: dict, record: Optional[CallRecord] = None
    ) -> CallResult:
        client = async_client()
        messages = [{"role": "system", "content": instructions}]
        audio, replies, submissions = bytearray(), [], []
        started = time.monotonic()
        for index, pcm in enumerate(turns):
            messages.append({"role": "user", "content": [_audio_part(pcm)]})
            response = await client.chat.completions.create(
                model=model_id(self.model),
                store=False,
                modalities=["text", "audio"],
                audio={"voice": self.voice, "format": "wav"},
                **({"tools": [{"type": "function", "function": spec} for spec in tool_list(tool)]} if tool_list(tool) else {}),
                messages=messages,
            )
            message = response.choices[0].message
            said = (message.audio.transcript if message.audio else message.content) or ""
            replies.append(said)
            if message.audio:
                with wave.open(io.BytesIO(base64.b64decode(message.audio.data)), "rb") as f:
                    audio.extend(resample(f.readframes(f.getnframes()), f.getframerate(), SAMPLE_RATE))
            calls = message.tool_calls or []
            reply = {"role": "assistant", "content": said}
            if calls:
                reply["tool_calls"] = [c.model_dump() for c in calls]
            messages.append(reply)
            for call in calls:
                submissions.append({"turn": index, "name": call.function.name, "fields": json.loads(call.function.arguments or "{}")})
                messages.append({"role": "tool", "tool_call_id": call.id, "content": TOOL_RESULT})
        meta = {"latency_s": round(time.monotonic() - started, 2)}
        return CallResult(submissions, replies, bytes(audio), self.name, meta)
