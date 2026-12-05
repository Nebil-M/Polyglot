from typing import Optional

from polyglot.models.base import ModelAnswer, VoiceModel
from polyglot.record import CallRecord

CANNED = "Mock answer with no real model behind it."


def spoken(value) -> str:
    return ", ".join(value) if isinstance(value, list) else str(value)


class MockModel(VoiceModel):
    """Reads out the expected answer when given the record, for checking the harness offline."""

    name = "mock"

    async def answer(
        self, call_pcm: bytes, follow_up_pcm: bytes, instructions: str, record: Optional[CallRecord] = None
    ) -> ModelAnswer:
        if record is None:
            return ModelAnswer(audio_pcm=b"", transcript=CANNED, model=self.name)
        text = " ".join(
            f"{field} {part}: {spoken(v)}." for field, parts in record.expected.items() for part, v in parts.items() if v
        )
        return ModelAnswer(audio_pcm=b"", transcript=text, model=self.name)
