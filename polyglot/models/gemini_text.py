import asyncio
import os
import time
from typing import List, Optional

from polyglot.audio import SAMPLE_RATE, resample
from polyglot.models.base import TOOL_RESULT, CallResult, VoiceModel, tool_list
from polyglot.record import CallRecord

OUTPUT_RATE = 24000


class GeminiTextControl(VoiceModel):
    """Text control (not a voice system): the caller's scripted words go to the same Gemini Live model as text, with the
    same tools. It shows how much of a failure is the audio and how much is the task. From Abdullah's `text_replay`."""

    def __init__(self, model: str = "gemini-3.8-live", timeout_s: float = 45):
        self.model = model
        self.timeout_s = timeout_s
        self.name = f"text_control:{model}"

    async def take_call(
        self, turns: List[bytes], instructions: str, tool: dict, record: Optional[CallRecord] = None
    ) -> CallResult:
        from google import genai
        from google.genai import types

        if record is None:
            raise ValueError("The text control needs the call record for the caller's words")
        config = {"response_modalities": ["AUDIO"], "system_instruction": instructions, "output_audio_transcription": {}}
        if tool_list(tool):
            config["tools"] = [{"function_declarations": tool_list(tool)}]
        audio, replies, submissions = bytearray(), [], []
        started = time.monotonic()
        client = genai.Client(api_key=os.environ["GEMINI_API_KEY"], http_options={"api_version": "v1beta"})
        async with client.aio.live.connect(model=self.model, config=config) as session:
            for index, text in enumerate(record.turns):
                await session.send_client_content(turns=types.Content(role="user", parts=[types.Part(text=text)]), turn_complete=True)
                said, stream = [], session.receive()
                try:
                    while True:
                        message = await asyncio.wait_for(anext(stream), self.timeout_s)
                        content = message.server_content
                        if content:
                            if content.output_transcription and content.output_transcription.text:
                                said.append(content.output_transcription.text)
                            for part in (content.model_turn.parts or []) if content.model_turn else []:
                                if part.inline_data and part.inline_data.data:
                                    audio.extend(part.inline_data.data)
                        if message.tool_call:
                            responses = []
                            for call in message.tool_call.function_calls or []:
                                submissions.append({"turn": index, "name": call.name, "fields": dict(call.args or {})})
                                responses.append(types.FunctionResponse(id=call.id, name=call.name, response={"result": TOOL_RESULT}))
                            await session.send_tool_response(function_responses=responses)
                except StopAsyncIteration:
                    pass
                replies.append("".join(said).strip())
        meta = {"latency_s": round(time.monotonic() - started, 2), "input": "text"}
        return CallResult(submissions, replies, resample(bytes(audio), OUTPUT_RATE, SAMPLE_RATE), self.name, meta)
