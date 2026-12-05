"""Stream caller audio to OpenAI Realtime and surface completed tool calls."""

import asyncio
import base64
import json
from contextlib import asynccontextmanager
from urllib.parse import urlencode

from websockets.asyncio.client import connect as websocket_connect
from websockets.exceptions import ConnectionClosed, InvalidStatus


DEFAULT_MODEL = "gpt-realtime-2.1"
PCM_FORMAT = {"type": "audio/pcm", "rate": 24000}
VAD_SILENCE_MS = 350


class RealtimeError(RuntimeError):
    """A Realtime API or transport failure."""


def api_error(error):
    code = error.get("code") or error.get("type") or "unknown_error"
    message = error.get("message") or "No error message supplied."
    return RealtimeError(f"OpenAI Realtime {code}: {message}")


class Session:
    def __init__(self, socket):
        self.socket = socket
        self.active_responses = set()
        self.completed_calls = set()
        self.resume_pending = False

    async def send(self, event):
        await self.socket.send(json.dumps(event, ensure_ascii=False))

    async def send_audio(self, pcm24):
        if pcm24:
            await self.send({
                "type": "input_audio_buffer.append",
                "audio": base64.b64encode(pcm24).decode("ascii"),
            })

    async def finish_input(self):
        # Finish the VAD window at the normal microphone rate. An explicit
        # commit can conflict with the server's automatic commit and response.
        for _ in range(20):
            await self.send_audio(bytes(960))
            await asyncio.sleep(0.02)

    async def tool_result(self, call_id, result):
        await self.send({
            "type": "conversation.item.create",
            "item": {
                "type": "function_call_output",
                "call_id": call_id,
                "output": json.dumps(result, ensure_ascii=False),
            },
        })
        if self.active_responses:
            self.resume_pending = True
        else:
            await self.send({"type": "response.create"})

    def completed_tool_call(self, item):
        if item.get("type") != "function_call" or item.get("status") != "completed":
            return None
        call_id = item.get("call_id")
        if not call_id or call_id in self.completed_calls:
            return None
        self.completed_calls.add(call_id)
        raw_arguments = item.get("arguments", "")
        try:
            arguments = json.loads(raw_arguments)
            if not isinstance(arguments, dict):
                raise ValueError("Tool arguments are not an object")
        except (TypeError, ValueError):
            # Keep the attempted tool event in the trace without converting
            # malformed arguments into a valid empty-argument hold.
            arguments = {"invalid_arguments": raw_arguments}
        return {"type": "tool_call", "call_id": call_id, "name": item["name"], "arguments": arguments}

    async def events(self):
        async for raw in self.socket:
            event = json.loads(raw)
            kind = event["type"]
            if kind == "error":
                raise api_error(event["error"])
            if kind == "response.created":
                self.active_responses.add(event["response"]["id"])
            elif kind == "input_audio_buffer.speech_started":
                yield {"type": "speech_started"}
            elif kind == "response.output_audio.delta":
                yield {"type": "audio", "pcm": base64.b64decode(event["delta"])}
            elif kind == "response.output_audio_transcript.done" and event.get("transcript"):
                yield {"type": "transcript", "text": event["transcript"]}
            elif kind in {"response.output_item.done", "conversation.item.done"}:
                call = self.completed_tool_call(event["item"])
                if call:
                    yield call
            elif kind == "response.done":
                response = event["response"]
                self.active_responses.discard(response["id"])
                if response.get("status") == "failed":
                    details = response.get("status_details") or {}
                    raise api_error(details.get("error") or details)
                if self.resume_pending and not self.active_responses:
                    self.resume_pending = False
                    await self.send({"type": "response.create"})
                for item in response.get("output", []):
                    call = self.completed_tool_call(item)
                    if call:
                        yield call
                yield {"type": "response_done", "status": response.get("status")}


@asynccontextmanager
async def connect(api_key, model, instructions, tools):
    query = urlencode({"model": model})
    try:
        async with websocket_connect(
            f"wss://api.openai.com/v1/realtime?{query}",
            additional_headers={"Authorization": f"Bearer {api_key}"},
            open_timeout=20,
        ) as socket:
            session = Session(socket)
            await session.send({
                "type": "session.update",
                "session": {
                    "type": "realtime",
                    "instructions": instructions,
                    "output_modalities": ["audio"],
                    "audio": {
                        "input": {
                            "format": PCM_FORMAT,
                            "turn_detection": {
                                "type": "server_vad",
                                "prefix_padding_ms": 300,
                                "silence_duration_ms": VAD_SILENCE_MS,
                                "create_response": True,
                                "interrupt_response": True,
                            },
                        },
                        "output": {"format": PCM_FORMAT, "voice": "marin"},
                    },
                    "tools": [{"type": "function", **tool} for tool in tools],
                    "tool_choice": "auto",
                },
            })
            while True:
                event = json.loads(await asyncio.wait_for(socket.recv(), timeout=20))
                if event["type"] == "session.updated":
                    break
                if event["type"] == "error":
                    raise api_error(event["error"])
            yield session
    except InvalidStatus as error:
        status = error.response.status_code
        try:
            details = json.loads(error.response.body).get("error", {})
            message = f"HTTP {status}. {api_error(details)}"
        except (TypeError, ValueError, AttributeError):
            message = f"OpenAI Realtime WebSocket handshake failed with HTTP {status}."
        raise RealtimeError(message.replace(api_key, "[redacted]")) from None
    except ConnectionClosed as error:
        raise RealtimeError(f"OpenAI Realtime closed the connection: {error}".replace(api_key, "[redacted]")) from None
    except RealtimeError as error:
        raise RealtimeError(str(error).replace(api_key, "[redacted]")) from None
