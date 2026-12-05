from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from polyglot.record import CallRecord, FieldSpec

TOOL_NAME = "submit_handoff"
TOOL_RESULT = "Handoff received."


def instructions_for(role: str, policy: str = "", ending: Optional[str] = None) -> str:
    ending = ending or f"Only when the caller asks you to submit the handoff, call `{TOOL_NAME}` exactly once."
    return (
        f"{role} You are on a live phone call with the caller. After each thing the caller says, reply briefly in English. "
        "The caller may switch languages: understand every language and never ask them to translate. "
        "Later corrections replace earlier facts. Keep uncertain or conflicting details unresolved, "
        "and leave a field empty when its value is unknown. Do not invent facts or take real-world actions. "
        f"{policy} {ending}"
    ).replace("  ", " ")


def handoff_tool(fields: Dict[str, FieldSpec]) -> dict:
    """The form the model fills in, as a function tool with one optional parameter per field."""
    properties = {}
    for name, spec in fields.items():
        if isinstance(spec.type, list):
            properties[name] = {"type": "string", "enum": spec.type, "description": spec.description}
        else:
            kind = "integer" if spec.type == "integer" else "string"
            properties[name] = {"type": kind, "description": spec.description}
    return {
        "name": TOOL_NAME,
        "description": "Submit the final handoff form. Call it once, only after the caller asks you to submit. Omit a field whose value is unknown or unresolved.",
        "parameters": {"type": "object", "properties": properties, "required": []},
    }


def tool_list(tool) -> List[dict]:
    """A task gives the model one tool (the handoff form) or several (the simulated CRM)."""
    return tool if isinstance(tool, list) else [tool]


def setup_for(record: CallRecord, answer: str = "form"):
    """The instructions and tool (or tools) a model gets for this call. With `answer="spoken"` a form task gets no tool:
    the model says the handoff out loud instead."""
    if record.mode == "form" and answer == "spoken":
        from polyglot.judge import spoken_instructions

        return instructions_for(record.role, record.policy, spoken_instructions(record)), []
    if record.mode == "crm":
        from polyglot import crm

        return crm.instructions_for(record), crm.TOOLS
    return instructions_for(record.role, record.policy), handoff_tool(record.fields)


@dataclass
class CallResult:
    """What the model did on the call: every tool call it made (`{"turn": index, "name": tool, "fields": {...}}`), what it said after each caller turn, and all its speech as one PCM stream."""

    submissions: List[dict]
    replies: List[str]
    audio_pcm: bytes
    model: str
    meta: dict = field(default_factory=dict)
    error: Optional[str] = None


class VoiceModel(ABC):
    """Takes a call as the receptionist: hears each caller turn, replies aloud, and submits the handoff form at the end."""

    name: str

    @abstractmethod
    async def take_call(
        self, turns: List[bytes], instructions: str, tool: dict, record: Optional[CallRecord] = None
    ) -> CallResult: ...
