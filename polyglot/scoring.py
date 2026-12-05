"""Structured grading of a spoken answer.

1. Extract: an LLM fills the scored fields' JSON shape from the answer transcript alone (it never sees the answer key),
   quoting the words behind every value. Values whose quote is not in the transcript are dropped.
2. Compare: code compares choice values exactly; an LLM only decides whether two free-text values mean the same thing.
3. Label each field correct, partial, missed, wrong or settled_too_early. Scoring runs twice; disagreement sets
   `needs_review`.
"""

import json
import re
from typing import Any, Awaitable, Callable, Dict, List, Literal, Optional, Tuple

from pydantic import BaseModel

from polyglot.client import text_client
from polyglot.record import CallRecord, FieldSpec

Label = Literal["correct", "partial", "missed", "wrong", "settled_too_early"]
Ask = Callable[[str], Awaitable[dict]]
Key = Tuple[str, str, str]

EXTRACT_PROMPT = """A voice agent heard a phone call and then answered questions about it out loud. Below is a transcript of its spoken answer.

Fill in the JSON using only what the answer says. Do not guess or add anything the answer does not say, and do not infer the opposite of what it says ("Friday after 2 works" does not mean "Friday before 2 is ruled out").
- A text or choice part is {{"value": "...", "quote": "<the exact words in the answer that say it>"}}, or null if the answer does not say it.
- A list part is a list of such objects, one per item, or [] if the answer gives none.
- A choice part must use one of its allowed values.
- Name people when the answer makes clear who is meant: if it says "Anna called for herself", the patient is "Anna", quoting "for herself".

Fields:
{fields}

Answer transcript:
\"\"\"{answer}\"\"\"

Return only JSON with this shape:
{shape}"""

SAME_PROMPT = """For each item, decide whether the candidate means the same thing as the expected value, for the field described.
Wording, language and format may differ ("Friday after 2 p.m." = "Fridays from 14:00"). A reference to the same person counts as the same ("herself" for the caller who is the patient). More or less wording counts as the same when it names the same thing ("find a Friday slot after two" = "the exact Friday time slot"). A difference that changes what someone would do (another day, person or department, or a condition added or dropped) is not the same.

The candidates come from this answer:
\"\"\"{answer}\"\"\"

{items}

Return only JSON: {{"same": [true or false, ...]}} with one entry per item, in order."""


class FieldScore(BaseModel):
    label: Label
    parts: Dict[str, str]
    expected: Dict[str, Any]
    extracted: Dict[str, Any]


class ScoreResult(BaseModel):
    fields: Dict[str, FieldScore]
    dropped: List[dict] = []
    needs_review: bool = False
    run_labels: List[Dict[str, str]] = []

    @property
    def correct_fraction(self) -> float:
        return sum(s.label == "correct" for s in self.fields.values()) / len(self.fields)

    @property
    def labels(self) -> Dict[str, str]:
        return {f: s.label for f, s in self.fields.items()}


def normalize(text: str) -> str:
    return " ".join(re.sub(r"[^\w\s]", " ", str(text).lower()).split())


def part_hint(kind) -> str:
    if kind == "list":
        return '[{"value": "...", "quote": "..."}]'
    if isinstance(kind, list):
        return '{"value": "one of ' + " | ".join(kind) + '", "quote": "..."} or null'
    return '{"value": "...", "quote": "..."} or null'


def extract_prompt(record: CallRecord, answer: str) -> str:
    fields = "\n".join(f"- {name}: {spec.description}" for name, spec in record.fields.items())
    shape = {name: {part: part_hint(kind) for part, kind in spec.parts.items()} for name, spec in record.fields.items()}
    return EXTRACT_PROMPT.format(fields=fields, answer=answer, shape=json.dumps(shape, indent=1))


def check_extraction(record: CallRecord, answer: str, raw: dict) -> Tuple[Dict[str, Dict[str, Any]], List[dict]]:
    """Keep only values that fit their part and whose quote appears in the answer."""
    said = normalize(answer)
    extracted, dropped = {}, []

    def keep(field: str, part: str, item, kind) -> Optional[str]:
        if not isinstance(item, dict) or not isinstance(item.get("value"), str) or not item["value"].strip():
            return None
        quote = normalize(item.get("quote") or "")
        reason = None
        if not quote or quote not in said:
            reason = "quote not in answer"
        elif isinstance(kind, list) and item["value"] not in kind:
            reason = "not an allowed value"
        if reason:
            dropped.append({"field": field, "part": part, **item, "reason": reason})
            return None
        return item["value"]

    for field, spec in record.fields.items():
        given = raw.get(field) if isinstance(raw.get(field), dict) else {}
        extracted[field] = {}
        for part, kind in spec.parts.items():
            value = given.get(part)
            if kind == "list":
                items = value if isinstance(value, list) else []
                extracted[field][part] = [v for v in (keep(field, part, i, kind) for i in items) if v is not None]
            else:
                extracted[field][part] = keep(field, part, value, kind)
    return extracted, dropped


def comparisons(record: CallRecord, extracted: Dict[str, Dict[str, Any]]) -> List[Key]:
    """Free-text pairs that need an LLM to say whether they mean the same thing."""
    keys = []
    for field, spec in record.fields.items():
        expected, got = record.expected[field], extracted[field]
        pairs = []
        for part, kind in spec.parts.items():
            if kind == "text" and got[part] is not None:
                pairs.append((part, expected[part], got[part]))
            elif kind == "list":
                pairs += [(part, e, x) for e in expected[part] for x in got[part]]
        for tentative, works in spec.tentative_of.items():
            pairs += [(f"{tentative}->{works}", e, x) for e in expected[tentative] for x in got[works]]
        keys += [(f"{field}.{p}", e, x) for p, e, x in pairs if normalize(e) != normalize(x)]
    return list(dict.fromkeys(keys))


def same_prompt(record: CallRecord, keys: List[Key], answer: str = "") -> str:
    def describe(context: str) -> str:
        field = context.split(".", 1)[0]
        return f"{context} ({record.fields[field].description})"

    items = "\n".join(
        f"{i}. Field: {describe(c)}\n   Expected: {e}\n   Candidate: {x}" for i, (c, e, x) in enumerate(keys, 1)
    )
    return SAME_PROMPT.format(items=items, answer=answer)


def label_field(field: str, spec: FieldSpec, expected: dict, got: dict, same: Callable[[str, str, str], bool]) -> FieldScore:
    parts = {}
    for part, kind in spec.parts.items():
        exp, value = expected[part], got[part]
        if kind == "list":
            matched = [any(same(f"{field}.{part}", e, x) for x in value) for e in exp]
            extra = [x for x in value if not any(same(f"{field}.{part}", e, x) for e in exp)]
            if extra and part not in spec.allow_extra:
                parts[part] = "wrong"
            elif all(matched):
                parts[part] = "correct"
            else:
                parts[part] = "partial" if any(matched) else "missed"
        elif value is None:
            parts[part] = "missed"
        elif isinstance(kind, list):
            parts[part] = "correct" if value == exp else "wrong"
        else:
            parts[part] = "correct" if same(f"{field}.{part}", exp, value) else "wrong"

    settled = any(expected[p] != v and got[p] == v for p, v in spec.settled_value.items()) or any(
        same(f"{field}.{t}->{w}", e, x) for t, w in spec.tentative_of.items() for e in expected[t] for x in got[w]
    )
    informative = [p for p in spec.parts if expected[p] not in ([], None, "")]
    if settled:
        label = "settled_too_early"
    elif all(s == "correct" for s in parts.values()):
        label = "correct"
    elif "wrong" in parts.values():
        label = "wrong"
    elif informative and all(parts[p] == "missed" for p in informative):
        label = "missed"
    else:
        label = "partial"
    return FieldScore(label=label, parts=parts, expected=expected, extracted=got)


async def score_once(record: CallRecord, answer: str, ask: Ask) -> ScoreResult:
    raw = await ask(extract_prompt(record, answer))
    extracted, dropped = check_extraction(record, answer, raw)
    keys = comparisons(record, extracted)
    verdicts = {}
    if keys:
        same_list = (await ask(same_prompt(record, keys, answer))).get("same")
        if not isinstance(same_list, list) or len(same_list) != len(keys):
            raise ValueError(f"Expected {len(keys)} same/not-same verdicts, got {same_list!r}")
        verdicts = {k: v is True for k, v in zip(keys, same_list)}

    def same(context: str, expected: str, candidate: str) -> bool:
        return normalize(expected) == normalize(candidate) or verdicts.get((context, expected, candidate), False)

    fields = {f: label_field(f, s, record.expected[f], extracted[f], same) for f, s in record.fields.items()}
    return ScoreResult(fields=fields, dropped=dropped)


def llm_ask(model: str) -> Ask:
    async def ask(prompt: str) -> dict:
        client, name = text_client(model)
        response = await client.chat.completions.create(
            model=name, messages=[{"role": "user", "content": prompt}], response_format={"type": "json_object"}
        )
        return json.loads(response.choices[0].message.content)

    return ask


async def score(record: CallRecord, answer: str, model: str, runs: int = 2, ask: Optional[Ask] = None) -> ScoreResult:
    ask = ask or llm_ask(model)
    results = [await score_once(record, answer, ask) for _ in range(max(runs, 1))]
    first = results[0]
    first.run_labels = [r.labels for r in results]
    first.needs_review = any(r.labels != first.labels for r in results[1:])
    return first


def mock_score(record: CallRecord, answer: str) -> ScoreResult:
    label = "correct" if answer.strip() else "missed"
    fields = {
        f: FieldScore(label=label, parts={}, expected=record.expected[f], extracted={}) for f in record.fields
    }
    return ScoreResult(fields=fields)
