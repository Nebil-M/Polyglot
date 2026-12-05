import asyncio
import base64
import json
import os
import time
from typing import Optional

import httpx
import websockets

from polyglot.audio import SAMPLE_RATE, resample
from polyglot.models.base import ModelAnswer, VoiceModel
from polyglot.record import CallRecord

API = "https://api.elevenlabs.io/v1"
RATE = 16000
CHUNK_S = 0.1
QUIET_S = 4.0
LIVE_NOTE = (
    " The recording is streamed to you live, so you may hear pauses between its turns."
    " Until you hear the questions about the call, do not speak: reply with an empty response or just 'Okay.'"
    " When you hear the questions, answer all of them in one reply."
)
EVENTS = ["conversation_initiation_metadata", "audio", "agent_response", "user_transcript", "interruption", "ping"]


def trim_trailing_silence(pcm: bytes, threshold: int = 500) -> bytes:
    samples = memoryview(pcm).cast("h")
    end = len(samples)
    while end and abs(samples[end - 1]) < threshold:
        end -= 1
    return pcm[: end * 2] if end else pcm


def shorten_pauses(pcm: bytes, rate: int, max_gap_s: float = 0.25, threshold: int = 500, frame_s: float = 0.02) -> bytes:
    """Cap every quiet stretch at `max_gap_s`, so a multi-part question reaches the agent as one turn."""
    frame = int(rate * frame_s) * 2
    keep = int(max_gap_s / frame_s)
    out, quiet = bytearray(), 0
    for i in range(0, len(pcm), frame):
        chunk = pcm[i : i + frame]
        samples = memoryview(chunk[: len(chunk) // 2 * 2]).cast("h")
        quiet = quiet + 1 if max((abs(x) for x in samples), default=0) < threshold else 0
        if quiet <= keep:
            out += chunk
    return bytes(out)


class ElevenLabsAgentModel(VoiceModel):
    """ElevenLabs Agents: a custom pipeline (Scribe ASR -> LLM -> ElevenLabs TTS), or an Eleven Realtime model
    (`eleven_realtime_v1_mini` / `_max`, which ElevenLabs tunes as one system). The call and follow-up are streamed in real time over the
    conversation WebSocket; agent audio after the follow-up ends is the answer, and anything said earlier is kept in meta."""

    def __init__(self, llm: str = "gemini-3.8-flash", timeout_s: float = 90):
        self.llm = llm
        self.timeout_s = timeout_s
        self.name = f"elevenlabs_agent:{llm}"

    async def answer(
        self, call_pcm: bytes, follow_up_pcm: bytes, instructions: str, record: Optional[CallRecord] = None
    ) -> ModelAnswer:
        headers = {"xi-api-key": os.environ["ELEVENLABS_API_KEY"]}
        realtime = self.llm.startswith("eleven_realtime")
        prompt = {"prompt": instructions + LIVE_NOTE} | ({} if realtime else {"llm": self.llm})
        config = {
            "agent": {"first_message": "", "language": "en", "prompt": prompt},
            "asr": {"user_input_audio_format": f"pcm_{RATE}"},
            "tts": {"agent_output_audio_format": f"pcm_{RATE}"},
            "turn": {"turn_eagerness": "patient", "turn_timeout": 30},
            "conversation": {"client_events": EVENTS},
        } | ({"realtime_model": self.llm} if realtime else {})
        async with httpx.AsyncClient(base_url=API, headers=headers, timeout=60) as http:
            response = await http.post("/convai/agents/create", json={"name": "polyglot-eval", "conversation_config": config})
            response.raise_for_status()
            agent_id = response.json()["agent_id"]
            try:
                response = await http.get("/convai/conversation/get-signed-url", params={"agent_id": agent_id})
                response.raise_for_status()
                return await self._converse(response.json()["signed_url"], call_pcm, follow_up_pcm)
            finally:
                await http.delete(f"/convai/agents/{agent_id}")

    async def _converse(self, url: str, call_pcm: bytes, follow_up_pcm: bytes) -> ModelAnswer:
        call = resample(call_pcm, SAMPLE_RATE, RATE)
        follow_up = trim_trailing_silence(shorten_pauses(resample(follow_up_pcm, SAMPLE_RATE, RATE), RATE))
        chunk = int(RATE * CHUNK_S) * 2
        state = {"phase": "call", "last_audio": None}
        answer_audio, events = bytearray(), []
        started = time.monotonic()
        conversation_id = None

        def log(kind: str, text: str) -> None:
            events.append({"t": round(time.monotonic() - started, 2), "phase": state["phase"], "type": kind, "text": text})

        async with websockets.connect(url, max_size=None) as ws:
            await ws.send(json.dumps({"type": "conversation_initiation_client_data"}))

            async def receive() -> None:
                nonlocal conversation_id
                async for raw in ws:
                    message = json.loads(raw)
                    kind = message.get("type")
                    if kind == "ping":
                        await ws.send(json.dumps({"type": "pong", "event_id": message["ping_event"]["event_id"]}))
                    elif kind == "conversation_initiation_metadata":
                        conversation_id = message["conversation_initiation_metadata_event"].get("conversation_id")
                    elif kind == "audio":
                        if state["phase"] == "answer":
                            answer_audio.extend(base64.b64decode(message["audio_event"]["audio_base_64"]))
                            state["last_audio"] = time.monotonic()
                        else:
                            log("agent_audio", "")
                    elif kind == "agent_response":
                        log("agent_response", message["agent_response_event"]["agent_response"])
                    elif kind == "user_transcript":
                        log("user_transcript", message["user_transcription_event"]["user_transcript"])
                    elif kind == "interruption":
                        log("interruption", message.get("interruption_event", {}).get("reason", ""))

            async def send(pcm: bytes) -> None:
                for offset in range(0, len(pcm), chunk):
                    await ws.send(json.dumps({"user_audio_chunk": base64.b64encode(pcm[offset : offset + chunk]).decode()}))
                    await asyncio.sleep(CHUNK_S)

            async def drive() -> None:
                await send(call)
                await send(bytes(RATE))
                state["phase"] = "follow_up"
                await send(follow_up)
                state["phase"] = "answer"
                silence = bytes(chunk)
                while state["last_audio"] is None or time.monotonic() - state["last_audio"] < QUIET_S:
                    await ws.send(json.dumps({"user_audio_chunk": base64.b64encode(silence).decode()}))
                    await asyncio.sleep(CHUNK_S)

            receiver = asyncio.create_task(receive())
            error = None
            try:
                await asyncio.wait_for(drive(), self.timeout_s + len(call + follow_up) / (2 * RATE))
            except asyncio.TimeoutError:
                error = "timed out waiting for the answer" if not answer_audio else None
            finally:
                receiver.cancel()

        answer_text = " ".join(e["text"] for e in events if e["phase"] == "answer" and e["type"] == "agent_response")
        meta = {
            "latency_s": round(time.monotonic() - started, 2),
            "conversation_id": conversation_id,
            "spoke_before_answer": [e["text"] for e in events if e["phase"] != "answer" and e["type"] == "agent_response"],
            "asr_heard": [e["text"] for e in events if e["type"] == "user_transcript"],
            "events": events,
        }
        if not answer_audio and error is None:
            error = "no answer audio"
        return ModelAnswer(resample(bytes(answer_audio), RATE, SAMPLE_RATE), answer_text.strip(), self.name, meta, error=error)
