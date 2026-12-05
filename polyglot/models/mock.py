from typing import Optional

from polyglot.models.base import ModelAnswer, VoiceModel
from polyglot.record import FIELDS, CallRecord

CANNED = "Anna Kowalska called for herself to move an appointment. Mock answer with no real model behind it."


class MockModel(VoiceModel):
    """Answers with the expected details when given the record, for checking the harness offline."""

    name = "mock"

    async def answer(
        self, call_pcm: bytes, follow_up_pcm: bytes, record: Optional[CallRecord] = None
    ) -> ModelAnswer:
        text = " ".join(getattr(record.expected, f) for f in FIELDS) if record else CANNED
        return ModelAnswer(audio_pcm=b"", transcript=text, model=self.name)
