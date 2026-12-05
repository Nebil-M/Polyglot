from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional

from polyglot.record import CallRecord


def instructions_for(role: str) -> str:
    return (
        f"{role} The first audio you receive is a recording of a phone call. "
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
        self, call_pcm: bytes, follow_up_pcm: bytes, instructions: str, record: Optional[CallRecord] = None
    ) -> ModelAnswer: ...
