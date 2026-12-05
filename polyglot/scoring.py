"""Grade a submitted handoff form against the answer key by exact match. No LLM is involved."""

import re
from typing import Any, Dict, List, Optional

from pydantic import BaseModel

from polyglot.record import CallRecord

Label = str  # "correct", "wrong" or "missed"


class ScoreResult(BaseModel):
    labels: Dict[str, Label]
    submitted: Dict[str, Any]
    critical_failures: List[str]
    protocol_error: Optional[str] = None
    targets: List[str] = []

    @property
    def correct_fraction(self) -> float:
        return sum(label == "correct" for label in self.labels.values()) / len(self.labels)

    @property
    def score(self) -> float:
        """The share of correct fields, or zero if a critical field is not correct or the form was not submitted properly."""
        return 0.0 if self.critical_failures or self.protocol_error else self.correct_fraction


    @property
    def all_pass(self) -> bool:
        """Every expected field is correct and the form was submitted properly."""
        return not self.protocol_error and all(label == "correct" for label in self.labels.values())

    @property
    def target_pass(self) -> bool:
        """The fields the decisive turn changes are correct and the form was submitted properly."""
        return not self.protocol_error and all(self.labels[f] == "correct" for f in self.targets or self.labels)


def clean(rule: Optional[str], value: Any) -> Any:
    """Apply a field's `normalize` rule, so "HL-7204" equals "HL7204" and "055 318 4497" equals "0553184497"."""
    if value is None or rule is None or isinstance(value, bool):
        return value
    text = str(value)
    if rule == "digits":
        return re.sub(r"[^0-9]", "", text)
    if rule == "name":
        return re.sub(r"[\W_]+", "", text.casefold())
    if rule == "alnum":
        return re.sub(r"[^A-Za-z0-9]", "", text).upper()
    found = re.search(r"\d{4}-\d{2}-\d{2}", text)
    return found[0] if found else text.strip()


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().casefold()


def matches(got: Any, expected: Any) -> bool:
    if expected is None:
        return got is None
    if type(expected) is int:
        return type(got) in (int, float) and got == expected
    return isinstance(got, str) and normalize(got) == normalize(expected)


def protocol_error(submissions: List[dict], last_turn: int) -> Optional[str]:
    """The form must be submitted exactly once, after the caller's last turn."""
    if not submissions:
        return "no handoff submitted"
    if len(submissions) > 1:
        return f"handoff submitted {len(submissions)} times"
    if submissions[0].get("turn") != last_turn:
        return "handoff submitted before the caller asked for it"
    return None


def score(record: CallRecord, submissions: List[dict]) -> ScoreResult:
    if record.mode == "crm":
        from polyglot import crm

        return crm.score(record, submissions)
    """`submissions` are the model's form submissions in order, each `{"turn": index, "fields": {...}}`."""
    fields = submissions[-1].get("fields") if submissions else None
    submitted = fields if isinstance(fields, dict) else {}
    labels = {}
    for name, expected in record.expected.items():
        rule = record.fields[name].normalize
        got = submitted.get(name)
        if any(matches(clean(rule, got), clean(rule, answer)) for answer in [expected, *record.accept.get(name, [])]):
            labels[name] = "correct"
        else:
            labels[name] = "missed" if got is None else "wrong"
    return ScoreResult(
        labels=labels,
        submitted=submitted,
        critical_failures=[f for f in record.critical if labels[f] != "correct"],
        protocol_error=protocol_error(submissions, len(record.turns) - 1),
        targets=record.targets,
    )
