"""Free-response grading: the model says the handoff out loud and an LLM judge reads the form off its answer.

The judge never sees the answer key. It fills the same form the model would have submitted, quoting the words behind
every value; values whose quote is not in the answer are dropped. The filled form is then graded by the same
exact-match code as form mode, so the judge only decides what the model said, never whether it was right.
"""

import json
import re
from typing import Awaitable, Callable, Dict, Optional, Tuple

from polyglot.record import CallRecord

DEFAULT_JUDGE = "openai/gpt-5.5"
Ask = Callable[[str], Awaitable[dict]]

SPOKEN = (
    "You have no form to fill in. Only when the caller asks you to submit the handoff, say the handoff out loud in English "
    "in one reply, stating each of these details, and saying which ones are unknown or unresolved: {fields}."
)

EXTRACT_PROMPT = """A voice agent took a phone call and then said its handoff out loud. Below is a transcript of that spoken handoff.

Fill in the form using only what the handoff says. Do not guess or add anything it does not say.
- Each field is {{"value": ..., "quote": "<the exact words in the handoff that say it>"}}, or null if the handoff does not give it or says it is unknown or unresolved.
- A field with allowed values must use one of them. A whole-number field must be a number.

Fields:
{fields}

Spoken handoff:
\"\"\"{answer}\"\"\"

Return only JSON with one key per field."""


def spoken_instructions(record: CallRecord) -> str:
    return SPOKEN.format(fields="; ".join(f"{name} ({spec.description.rstrip('.')})" for name, spec in record.fields.items()))


def words(text: str) -> str:
    return " ".join(re.sub(r"[^\w\s]", " ", str(text).casefold()).split())


def extract_prompt(record: CallRecord, answer: str) -> str:
    lines = []
    for name, spec in record.fields.items():
        kind = "one of " + " | ".join(spec.type) if isinstance(spec.type, list) else "whole number" if spec.type == "integer" else "text"
        lines.append(f"- {name} ({kind}): {spec.description}")
    return EXTRACT_PROMPT.format(fields="\n".join(lines), answer=answer)


def check(record: CallRecord, answer: str, raw: dict) -> Tuple[Dict[str, object], list]:
    """Keep only values that fit their field and whose quote appears in the answer."""
    said, form, dropped = words(answer), {}, []
    for name, spec in record.fields.items():
        item = raw.get(name)
        if not isinstance(item, dict) or item.get("value") in (None, ""):
            continue
        value, quote = item["value"], words(item.get("quote") or "")
        reason = None
        if not quote or quote not in said:
            reason = "quote not in answer"
        elif isinstance(spec.type, list) and value not in spec.type:
            reason = "not an allowed value"
        elif spec.type == "integer" and type(value) not in (int, float):
            reason = "not a number"
        if reason:
            dropped.append({"field": name, **item, "reason": reason})
        else:
            form[name] = value
    return form, dropped


def llm_ask(model: str) -> Ask:
    async def ask(prompt: str) -> dict:
        from polyglot.client import async_client, model_id

        response = await async_client().chat.completions.create(
            model=model_id(model), messages=[{"role": "user", "content": prompt}], response_format={"type": "json_object"}
        )
        return json.loads(response.choices[0].message.content)

    return ask


async def mock_ask(prompt: str) -> dict:
    """Reads the `name: value` pairs the mock model says, so the pipeline runs without an API key."""
    answer = prompt.split('"""')[1]
    pairs = dict(part.split(": ", 1) for part in answer.split("; ") if ": " in part)
    return {k: {"value": int(v) if v.isdigit() and not v.startswith("0") else v, "quote": f"{k}: {v}"} for k, v in pairs.items()}


async def read_form(record: CallRecord, answer: str, model: str, ask: Optional[Ask] = None) -> Tuple[Dict[str, object], list]:
    ask = ask or (mock_ask if model == "mock" else llm_ask(model))
    return check(record, answer, await ask(extract_prompt(record, answer)))
