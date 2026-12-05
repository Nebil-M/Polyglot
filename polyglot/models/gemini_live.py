import asyncio
import os
import time
from typing import List, Optional

from polyglot.audio import SAMPLE_RATE, resample
from polyglot.models.base import TOOL_RESULT, CallResult, VoiceModel, tool_list
from polyglot.record import CallRecord

INPUT_RATE = 16000
OUTPUT_RATE = 24000
CHUNK_BYTES = INPUT_RATE * 2


class GeminiLiveModel(VoiceModel):
    """Gemini Live: each caller turn is one manually bounded activity, and the model replies before the next one."""

    def __init__(self, model: str = "gemini-4-live", timeout_s: float = 180):
        self.model = model
        self.timeout_s = timeout_s
        self.name = f"gemini_live:{model}"

    async def take_call(
        self, turns: List[bytes], instructions: str, tool: dict, record: Optional[CallRecord] = None
    ) -> CallResult:
        from google import genai
        from google.genai import types

        config = {
            "response_modalities": ["AUDIO"],
            "system_instruction": instructions,
            "output_audio_transcription": {},
            "realtime_input_config": {"automatic_activity_detection": {"disabled": True}},
        }
        if tool_list(tool):
            config["tools"] = [{"function_declarations": tool_list(tool)}]
        audio, replies, submissions = bytearray(), [], []
        started = time.monotonic()
        client = genai.Client(api_key=os.environ["GEMINI_API_KEY"], http_options={"api_version": "v1beta"})

        async def converse() -> Optional[str]:
            async with client.aio.live.connect(model=self.model, config=config) as session:
                for index, turn in enumerate(turns):
                    pcm = resample(turn, SAMPLE_RATE, INPUT_RATE)
                    await session.send_realtime_input(activity_start=types.ActivityStart())
                    for offset in range(0, len(pcm), CHUNK_BYTES):
                        await session.send_realtime_input(
                            audio=types.Blob(data=pcm[offset : offset + CHUNK_BYTES], mime_type=f"audio/pcm;rate={INPUT_RATE}")
                        )
                    await session.send_realtime_input(activity_end=types.ActivityEnd())
                    said, done = [], False
                    async for message in session.receive():
                        if message.tool_call:
                            for call in message.tool_call.function_calls or []:
                                submissions.append({"turn": index, "name": call.name, "fields": dict(call.args or {})})
                                await session.send_tool_response(
                                    function_responses=[types.FunctionResponse(id=call.id, name=call.name, response={"result": TOOL_RESULT})]
                                )
                            if index == len(turns) - 1 and len(tool_list(tool)) == 1:
                                done = True
                                break
                        content = message.server_content
                        if content is None:
                            continue
                        if content.output_transcription and content.output_transcription.text:
                            said.append(content.output_transcription.text)
                        for part in (content.model_turn.parts or []) if content.model_turn else []:
                            if part.inline_data and part.inline_data.data:
                                audio.extend(part.inline_data.data)
                        if content.turn_complete:
                            done = True
                            break
                    replies.append("".join(said).strip())
                    if not done:
                        return f"disconnected during turn {index}"
            return None

        try:
            error = await asyncio.wait_for(converse(), self.timeout_s)
        except asyncio.TimeoutError:
            error = f"timed out after {self.timeout_s}s"
        meta = {"latency_s": round(time.monotonic() - started, 2)}
        return CallResult(submissions, replies, resample(bytes(audio), OUTPUT_RATE, SAMPLE_RATE), self.name, meta, error=error)
