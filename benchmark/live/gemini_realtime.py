"""Stream PCM audio and tool events through the Gemini Live API."""

from contextlib import asynccontextmanager

from google import genai
from google.genai import errors, types
from websockets.exceptions import WebSocketException


DEFAULT_MODEL = "gemini-4-live"
INPUT_MIME = "audio/pcm;rate=24000"
SILENCE_DURATION_MS = 350


class GeminiSession:
    def __init__(self, session):
        self._session = session
        self._tool_names = {}

    async def send_audio(self, pcm24: bytes):
        if pcm24:
            await self._session.send_realtime_input(
                audio=types.Blob(data=pcm24, mime_type=INPUT_MIME)
            )

    async def finish_input(self):
        await self._session.send_realtime_input(audio_stream_end=True)

    async def tool_result(self, call_id: str, result: dict):
        name = self._tool_names.pop(call_id)
        await self._session.send_tool_response(
            function_responses=types.FunctionResponse(
                id=call_id,
                name=name,
                response=result,
                scheduling=types.FunctionResponseScheduling.WHEN_IDLE,
                will_continue=False,
            )
        )

    async def events(self):
        while True:
            received = False
            async for message in self._session.receive():
                received = True
                if message.tool_call:
                    for call in message.tool_call.function_calls or ():
                        if not call.id or not call.name:
                            raise RuntimeError("Gemini returned a function call without an ID or name")
                        self._tool_names[call.id] = call.name
                        yield {
                            "type": "tool_call", "call_id": call.id, "name": call.name,
                            "arguments": call.args or {},
                        }

                content = message.server_content
                if content is None:
                    continue
                if content.interrupted:
                    yield {"type": "interrupted"}
                if content.output_transcription and content.output_transcription.text:
                    yield {"type": "transcript", "text": content.output_transcription.text}
                if content.model_turn:
                    for part in content.model_turn.parts or ():
                        blob = part.inline_data
                        if blob and blob.data and (not blob.mime_type or blob.mime_type.startswith("audio/")):
                            yield {"type": "audio", "pcm": blob.data}
                if content.turn_complete:
                    yield {"type": "response_done"}

            # The SDK's receiver finishes each complete model turn. An empty
            # iteration instead means the connection can no longer provide messages.
            if not received:
                raise RuntimeError("Gemini Live disconnected while receiving events")


@asynccontextmanager
async def connect(api_key, model, instructions, tools):
    declarations = [
        types.FunctionDeclaration(
            name=tool["name"],
            description=tool["description"],
            parameters_json_schema=tool["parameters"],
            behavior=types.Behavior.NON_BLOCKING,
        )
        for tool in tools
    ]
    configuration = types.LiveConnectConfig(
        response_modalities=[types.Modality.AUDIO],
        system_instruction=instructions,
        output_audio_transcription=types.AudioTranscriptionConfig(),
        tools=[types.Tool(function_declarations=declarations)],
        realtime_input_config=types.RealtimeInputConfig(
            automatic_activity_detection=types.AutomaticActivityDetection(
                disabled=False, silence_duration_ms=SILENCE_DURATION_MS
            ),
            activity_handling=types.ActivityHandling.START_OF_ACTIVITY_INTERRUPTS,
        ),
    )
    try:
        async with genai.Client(
            vertexai=False, api_key=api_key, http_options={"api_version": "v1beta"}
        ).aio as client:
            async with client.live.connect(model=model, config=configuration) as session:
                yield GeminiSession(session)
    except (errors.APIError, OSError, WebSocketException) as error:
        message = str(error)
        if api_key:
            message = message.replace(api_key, "[redacted credential]")
        raise RuntimeError(f"Gemini Live request failed for {model}: {message}") from None
