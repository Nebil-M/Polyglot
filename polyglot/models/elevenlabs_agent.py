import asyncio
import base64
import json
import os
import time
from typing import List, Optional

import httpx
import websockets

from polyglot.audio import SAMPLE_RATE, resample
from polyglot.models.base import TOOL_RESULT, CallResult, VoiceModel, tool_list
from polyglot.record import CallRecord

API = "https://api.elevenlabs.io/v1"
RATE = 16000
CHUNK_S = 0.1
TRAILING_SILENCE_S = 2.0
# Languages the agent may hear besides English, enabled as ElevenLabs language presets.
# The list is the same for every call, so the control and code-switched calls run on an identical agent.
LANGUAGES = ("ar", "fr", "pl")
EVENTS = [
    "conversation_initiation_metadata", "audio", "agent_response", "agent_response_complete",
    "user_transcript", "client_tool_call", "interruption", "ping",
]


class ElevenLabsAgentModel(VoiceModel):
    """ElevenLabs Agents: a custom pipeline (Scribe ASR -> LLM -> ElevenLabs TTS), or an Eleven Realtime model
    (`eleven_realtime_v1_mini` / `_max`, which ElevenLabs tunes as one system). Each caller turn is streamed in real time over
    the conversation WebSocket, and the agent submits the form through a client tool."""

    def __init__(self, llm: str = "gemini-3.8-flash", timeout_s: float = 35):
        self.llm = llm
        self.timeout_s = timeout_s
        self.name = f"elevenlabs_agent:{llm}"

    async def take_call(
        self, turns: List[bytes], instructions: str, tool: dict, record: Optional[CallRecord] = None
    ) -> CallResult:
        headers = {"xi-api-key": os.environ["ELEVENLABS_API_KEY"]}
        realtime = self.llm.startswith("eleven_realtime")
        async with httpx.AsyncClient(base_url=API, headers=headers, timeout=60) as http:
            tool_ids = []
            for spec in tool_list(tool):
                response = await http.post("/convai/tools", json={"tool_config": {"type": "client", "expects_response": True, **spec}})
                response.raise_for_status()
                tool_ids.append(response.json()["id"])
            agent_id = None
            try:
                prompt = {"prompt": instructions, "tool_ids": tool_ids} | ({} if realtime else {"llm": self.llm})
                config = {
                    "agent": {"first_message": "", "language": "en", "prompt": prompt},
                    "asr": {"user_input_audio_format": f"pcm_{RATE}"},
                    "tts": {"agent_output_audio_format": f"pcm_{RATE}"},
                    "conversation": {"client_events": EVENTS},
                    "language_presets": {language: {"overrides": {}} for language in LANGUAGES},
                } | ({"realtime_model": self.llm} if realtime else {})
                response = await http.post("/convai/agents/create", json={"name": "polyglot-eval", "conversation_config": config})
                response.raise_for_status()
                agent_id = response.json()["agent_id"]
                response = await http.get("/convai/conversation/get-signed-url", params={"agent_id": agent_id})
                response.raise_for_status()
                return await self._converse(response.json()["signed_url"], turns)
            finally:
                if agent_id:
                    await http.delete(f"/convai/agents/{agent_id}")
                for tool_id in tool_ids:
                    await http.delete(f"/convai/tools/{tool_id}")

    async def _converse(self, url: str, turns: List[bytes]) -> CallResult:
        chunk = int(RATE * CHUNK_S) * 2
        state = {"turn": -1, "last_audio": None, "audio_bytes": 0, "conversation_id": None}
        audio, submissions, events = bytearray(), [], []
        replies = [[] for _ in turns]
        responded, initialized = asyncio.Event(), asyncio.Event()
        started = time.monotonic()

        async with websockets.connect(url, max_size=None) as ws:

            async def receive() -> None:
                async for raw in ws:
                    message = json.loads(raw)
                    kind = message.get("type")
                    if kind == "ping":
                        await ws.send(json.dumps({"type": "pong", "event_id": message["ping_event"]["event_id"]}))
                    elif kind == "conversation_initiation_metadata":
                        state["conversation_id"] = message["conversation_initiation_metadata_event"].get("conversation_id")
                        initialized.set()
                    elif kind == "audio":
                        pcm = base64.b64decode(message["audio_event"]["audio_base_64"])
                        audio.extend(pcm)
                        state["last_audio"] = time.monotonic()
                        state["audio_bytes"] += len(pcm)
                    elif kind == "agent_response":
                        if state["turn"] >= 0:
                            replies[state["turn"]].append(message["agent_response_event"]["agent_response"])
                        responded.set()
                    elif kind == "client_tool_call":
                        call = message["client_tool_call"]
                        submissions.append({"turn": state["turn"], "name": call.get("tool_name"), "fields": call.get("parameters") or {}})
                        await ws.send(json.dumps({"type": "client_tool_result", "tool_call_id": call["tool_call_id"], "result": TOOL_RESULT, "is_error": False}))
                        responded.set()
                    elif kind == "user_transcript":
                        events.append({"turn": state["turn"], "heard": message["user_transcription_event"]["user_transcript"]})

            async def drive() -> Optional[str]:
                await ws.send(json.dumps({"type": "conversation_initiation_client_data"}))
                await asyncio.wait_for(initialized.wait(), self.timeout_s)
                for index, turn in enumerate(turns):
                    state.update(turn=index, last_audio=None, audio_bytes=0)
                    responded.clear()
                    pcm = resample(turn, SAMPLE_RATE, RATE) + bytes(int(RATE * TRAILING_SILENCE_S) * 2)
                    for offset in range(0, len(pcm), chunk):
                        await ws.send(json.dumps({"user_audio_chunk": base64.b64encode(pcm[offset : offset + chunk]).decode()}))
                        await asyncio.sleep(CHUNK_S)
                    try:
                        await asyncio.wait_for(responded.wait(), self.timeout_s)
                    except asyncio.TimeoutError:
                        return f"no agent response to turn {index}"
                    # Let the agent finish speaking: wait until its audio has had time to play and has gone quiet.
                    last = index == len(turns) - 1
                    deadline = time.monotonic() + self.timeout_s
                    while time.monotonic() < deadline:
                        quiet = state["last_audio"] is None or time.monotonic() - state["last_audio"] >= 1.0 + state["audio_bytes"] / (2 * RATE)
                        if quiet and (not last or submissions or time.monotonic() > deadline - self.timeout_s + 10):
                            break
                        await asyncio.sleep(0.2)
                return None

            receiver = asyncio.create_task(receive())
            try:
                error = await drive()
            except asyncio.TimeoutError:
                error = "timed out starting the conversation"
            finally:
                receiver.cancel()

        meta = {"latency_s": round(time.monotonic() - started, 2), "conversation_id": state["conversation_id"], "asr_heard": events}
        return CallResult(submissions, [" ".join(r) for r in replies], resample(bytes(audio), RATE, SAMPLE_RATE), self.name, meta, error=error)
