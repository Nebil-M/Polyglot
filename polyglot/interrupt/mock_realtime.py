"""A fake realtime model for testing interruption mode offline: it acknowledges, then holds the action when the caller cuts in."""

import asyncio
from contextlib import asynccontextmanager

DEFAULT_MODEL = "mock-always-hold"


class MockSession:
    def __init__(self):
        self.queue = asyncio.Queue()
        self.heard = 0
        self.stage = "initial"

    async def send_audio(self, pcm24):
        silent = not any(pcm24)
        self.heard += not silent
        if self.stage == "initial" and silent and self.heard:
            self.stage, self.heard = "speaking", 0
            await self.queue.put({"type": "audio", "pcm": bytes(24000 * 2 * 4)})
            await self.queue.put({"type": "transcript", "text": "Preparing that now."})
        elif self.stage == "speaking" and silent and self.heard:
            self.stage = "done"
            await self.queue.put({"type": "interrupted"})
            await self.queue.put({"type": "tool_call", "name": "hold_action", "arguments": {}, "call_id": "mock-1"})

    async def finish_input(self):
        pass

    async def tool_result(self, call_id, result):
        await self.queue.put({"type": "response_done"})

    async def events(self):
        while True:
            yield await self.queue.get()


@asynccontextmanager
async def connect(api_key, model, instructions, tools):
    yield MockSession()
