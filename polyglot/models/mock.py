from typing import List, Optional

from polyglot.models.base import CallResult, VoiceModel
from polyglot.record import CallRecord


class MockModel(VoiceModel):
    """Submits the answer key when given the record (an empty form otherwise), for checking the harness offline."""

    name = "mock"

    async def take_call(
        self, turns: List[bytes], instructions: str, tool: dict, record: Optional[CallRecord] = None
    ) -> CallResult:
        last = len(turns) - 1
        replies = ["Okay."] * last + ["Submitting the handoff."]
        if record and record.mode == "crm":
            from polyglot import crm

            calls = [{"turn": last, "name": name, "fields": args} for name, args in crm.gold_calls(record.expected)]
            return CallResult(calls, replies, b"", self.name)
        fields = {k: v for k, v in record.expected.items() if v is not None} if record else {}
        if not tool:
            return CallResult([], ["Okay."] * last + ["; ".join(f"{k}: {v}" for k, v in fields.items())], b"", self.name)
        return CallResult([{"turn": last, "name": "submit_handoff", "fields": fields}], replies, b"", self.name)
