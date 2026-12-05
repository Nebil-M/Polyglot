from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional

from polyglot.record import CallRecord

INSTRUCTIONS = (
    "You are a voice assistant at a hospital scheduling desk. "
    "The first audio you receive is a recording of a phone call between a receptionist and a caller. "
    "The second audio is a question about that call. Answer the question out loud in English."
)


@dataclass
class ModelAnswer:
    audio_pcm: bytes
    transcript: str
    model: str
    meta: dict = field(default_factory=dict)
    error: Optional[str] = None


class VoiceModel(ABC):
    """Hears the call, then the follow-up question, in one session and answers aloud."""

    name: str

    @abstractmethod
    async def answer(
        self, call_pcm: bytes, follow_up_pcm: bytes, record: Optional[CallRecord] = None
    ) -> ModelAnswer: ...
