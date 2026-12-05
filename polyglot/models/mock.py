from typing import List, Optional

from polyglot.models.base import CallResult, VoiceModel
from polyglot.record import CallRecord


class MockModel(VoiceModel):
    """Submits the answer key when given the record (an empty form otherwise), for checking the harness offline."""

    name = "mock"

    async def take_call(
        self, turns: List[bytes], instructions: str, tool: dict, record: Optional[CallRecord] = None
    ) -> CallResult:
        fields = {k: v for k, v in record.expected.items() if v is not None} if record else {}
        replies = ["Okay."] * (len(turns) - 1) + ["Submitting the handoff."]
        return CallResult([{"turn": len(turns) - 1, "fields": fields}], replies, b"", self.name)
