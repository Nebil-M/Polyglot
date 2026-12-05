import base64
import json
import time
from typing import List, Optional

from polyglot.audio import SAMPLE_RATE
from polyglot.client import async_client, model_id
from polyglot.models.base import TOOL_RESULT, CallResult, VoiceModel, tool_list
from polyglot.record import CallRecord

PCM_FORMAT = {"type": "audio/pcm", "rate": SAMPLE_RATE}


def _audio_item(pcm: bytes) -> dict:
    return {
        "type": "message",
        "role": "user",
        "content": [{"type": "input_audio", "audio": base64.b64encode(pcm).decode()}],
    }


class OpenAIRealtimeModel(VoiceModel):
    """OpenAI Realtime: each caller turn is added as one audio item, then the model is asked to respond."""

    def __init__(self, model: str = "openai/gpt-realtime-2", voice: str = "marin"):
        self.model = model
        self.voice = voice
        self.name = f"openai_realtime:{model}"

    async def take_call(
        self, turns: List[bytes], instructions: str, tool: dict, record: Optional[CallRecord] = None
    ) -> CallResult:
        audio, replies, submissions = bytearray(), [], []
        meta = {"turn_seconds": []}
        async with async_client().realtime.connect(model=model_id(self.model)) as conn:
            await conn.session.update(
                session={
                    "type": "realtime",
                    "instructions": instructions,
                    "output_modalities": ["audio"],
                    "tools": [{"type": "function", **spec} for spec in tool_list(tool)],
                    "tool_choice": "auto",
                    "audio": {
                        "input": {"format": PCM_FORMAT, "turn_detection": None},
                        "output": {"format": PCM_FORMAT, "voice": self.voice},
                    },
                }
            )
            for index, pcm in enumerate(turns):
                await conn.conversation.item.create(item=_audio_item(pcm))
                started = time.monotonic()
                await conn.response.create()
                said, rounds = [], 0
                while True:
                    event = await conn.recv()
                    if event.type == "response.output_audio.delta":
                        audio.extend(base64.b64decode(event.delta))
                    elif event.type == "response.output_audio_transcript.delta":
                        said.append(event.delta)
                    elif event.type == "error":
                        return CallResult(submissions, replies + ["".join(said)], bytes(audio), self.name, meta, error=str(event.error))
                    elif event.type == "response.done":
                        called = False
                        for item in event.response.output or []:
                            if item.type == "function_call":
                                called = True
                                submissions.append({"turn": index, "name": item.name, "fields": json.loads(item.arguments or "{}")})
                                await conn.conversation.item.create(
                                    item={"type": "function_call_output", "call_id": item.call_id, "output": TOOL_RESULT}
                                )
                        # With several tools (CRM mode) the model may need another response to make its next call.
                        if called and len(tool_list(tool)) > 1 and rounds < 3:
                            rounds += 1
                            await conn.response.create()
                            continue
                        break
                replies.append("".join(said))
                meta["turn_seconds"].append(round(time.monotonic() - started, 2))
        return CallResult(submissions, replies, bytes(audio), self.name, meta)
