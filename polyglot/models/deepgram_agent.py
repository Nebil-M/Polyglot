import asyncio
import json
import os
import time
from typing import List, Optional

from polyglot.audio import SAMPLE_RATE, resample
from polyglot.models.base import TOOL_RESULT, CallResult, VoiceModel, tool_list
from polyglot.record import CallRecord

URL = "wss://agent.deepgram.com/v1/agent/converse"
RATE = 16000
CHUNK = RATE * 2 // 10  # 100 ms
VOICE = "aura-2-thalia-en"


class DeepgramAgentModel(VoiceModel):
    """Deepgram Voice Agent: nova-3 multilingual listening, an OpenAI text model thinking, Aura speaking.
    Caller audio is streamed in real time. From Abdullah's `deepgram_replay`."""

    def __init__(self, llm: str = "gpt-4.1-mini", timeout_s: float = 45):
        self.llm = llm
        self.timeout_s = timeout_s
        self.name = f"deepgram_agent:{llm}"

    async def take_call(
        self, turns: List[bytes], instructions: str, tool: dict, record: Optional[CallRecord] = None
    ) -> CallResult:
        import websockets

        audio, submissions, said = bytearray(), [], {}
        state = {"turn": -1, "called": None}
        done = asyncio.Event()
        started = time.monotonic()
        headers = {"Authorization": "Token " + os.environ["DEEPGRAM_API_KEY"]}
        async with websockets.connect(URL, additional_headers=headers, max_size=8 * 1024 * 1024) as ws:

            async def receive():
                async for raw in ws:
                    if isinstance(raw, (bytes, bytearray)):
                        audio.extend(raw)
                        continue
                    message = json.loads(raw)
                    kind = message.get("type")
                    if kind == "Error":
                        raise RuntimeError("Deepgram error: " + json.dumps(message)[:400])
                    if kind == "ConversationText" and message.get("role") != "user" and message.get("content"):
                        said.setdefault(state["turn"], []).append(message["content"])
                    elif kind == "FunctionCallRequest":
                        for call in message.get("functions", []):
                            if not call.get("client_side"):
                                continue
                            submissions.append({"turn": state["turn"], "name": call.get("name"), "fields": json.loads(call.get("arguments") or "{}")})
                            await ws.send(json.dumps({"type": "FunctionCallResponse", "id": call.get("id"), "name": call.get("name"), "content": TOOL_RESULT}))
                            state["called"] = time.monotonic()
                    elif kind == "AgentAudioDone":
                        done.set()

            receiver = asyncio.create_task(receive())
            try:
                # defer_until_eot: one dispatch after the turn is confirmed, so a speculative call is not counted as a second submission.
                functions = [{**spec, "defer_until_eot": True} for spec in tool_list(tool)]
                await ws.send(json.dumps({
                    "type": "Settings",
                    "audio": {"input": {"encoding": "linear16", "sample_rate": RATE}, "output": {"encoding": "linear16", "sample_rate": RATE}},
                    "agent": {
                        "listen": {"provider": {"type": "deepgram", "model": "nova-3", "language": "multi"}},
                        "think": {"provider": {"type": "open_ai", "model": self.llm}, "prompt": instructions, "functions": functions},
                        "speak": {"provider": {"type": "deepgram", "model": VOICE}},
                    },
                }))
                for index, turn in enumerate(turns):
                    state.update(turn=index, called=None)
                    done.clear()
                    pcm = resample(turn, SAMPLE_RATE, RATE) + b"\0" * (RATE * 2 * 2)
                    for offset in range(0, len(pcm), CHUNK):
                        await ws.send(pcm[offset : offset + CHUNK])
                        await asyncio.sleep(0.1)
                    deadline = time.monotonic() + self.timeout_s
                    while not done.is_set():
                        if receiver.done():
                            receiver.result()
                            raise RuntimeError("Deepgram closed the connection")
                        now = time.monotonic()
                        if state["called"] is not None and index == len(turns) - 1 and now - state["called"] >= 12:
                            break
                        if now >= deadline:
                            raise RuntimeError(f"No agent turn end for turn {index}")
                        # Keep the socket fed with silence or the server closes it.
                        await ws.send(b"\0" * CHUNK)
                        await asyncio.sleep(0.1)
            finally:
                receiver.cancel()
                await asyncio.gather(receiver, return_exceptions=True)
        replies = [" ".join(said.get(i, [])) for i in range(len(turns))]
        meta = {"latency_s": round(time.monotonic() - started, 2), "listen": "deepgram/nova-3/multi", "speak": VOICE}
        return CallResult(submissions, replies, resample(bytes(audio), RATE, SAMPLE_RATE), self.name, meta)
