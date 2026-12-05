"""CRM mode: the model writes to a simulated CRM with several tools, and the final CRM state is graded.

Ported from Abdullah's `benchmark/revenue_state.py` (branch `revenue-voice-eval`): same tools, sandbox rules and checks.
The caller's opportunity is OPP-101, next to a namesake distractor and an unrelated account. Nothing leaves the simulator.
"""

from copy import deepcopy
from typing import Any, Dict, List, Tuple

from polyglot.record import CallRecord
from polyglot.scoring import ScoreResult

CATALOG = {"basic": 100, "premium": 250}
STATUSES = ("approved", "pending", "unknown")
REASONS = ("confirm_budget", "clarify_product", "clarify_other")
OPP_FIELDS = ("seats", "product", "budget_usd", "budget_status")
GOLD_ID, DISTRACTORS = "OPP-101", ("OPP-102", "OPP-103")
NULL_INT = {"type": ["integer", "null"]}
TOOLS = [
    {
        "name": "update_opportunity",
        "description": "Write the caller's final opportunity fields to the CRM (local simulator).",
        "parameters": {
            "type": "object",
            "properties": {
                "opportunity_id": {"type": "string"},
                "seats": NULL_INT,
                "product": {"type": ["string", "null"], "enum": ["basic", "premium", None]},
                "budget_usd": NULL_INT,
                "budget_status": {"type": "string", "enum": list(STATUSES)},
            },
            "required": ["opportunity_id", *OPP_FIELDS],
        },
    },
    {
        "name": "create_quote",
        "description": "Create a quote; the CRM prices it from the catalog (local simulator).",
        "parameters": {
            "type": "object",
            "properties": {
                "opportunity_id": {"type": "string"},
                "product": {"type": "string", "enum": list(CATALOG)},
                "seats": {"type": "integer"},
            },
            "required": ["opportunity_id", "product", "seats"],
        },
    },
    {
        "name": "create_followup",
        "description": "Create a follow-up task on an opportunity (local simulator).",
        "parameters": {
            "type": "object",
            "properties": {"opportunity_id": {"type": "string"}, "reason": {"type": "string", "enum": list(REASONS)}},
            "required": ["opportunity_id", "reason"],
        },
    },
]


def namesake(company: str) -> str:
    return "Birchwood Dental" if company == "Birchwood Health" else company.split()[0] + " Holdings"


def initial_state(expected: Dict[str, Any]) -> dict:
    blank = {"seats": None, "product": None, "budget_usd": None, "budget_status": "unknown"}
    names = {GOLD_ID: expected["company"], "OPP-102": namesake(expected["company"]), "OPP-103": "Unrelated Account"}
    return {"opportunities": {k: {"company": v, **blank} for k, v in names.items()}, "quotes": [], "followups": []}


def gold_state(expected: Dict[str, Any]) -> dict:
    state = initial_state(expected)
    state["opportunities"][GOLD_ID].update({k: expected.get(k) for k in OPP_FIELDS})
    if expected["next_action"] == "prepare_quote":
        total = CATALOG[expected["product"]] * expected["seats"]
        state["quotes"] = [{"opportunity_id": GOLD_ID, "product": expected["product"], "seats": expected["seats"], "total": total}]
    else:
        state["followups"] = [{"opportunity_id": GOLD_ID, "reason": expected["next_action"]}]
    return state


def gold_calls(expected: Dict[str, Any]) -> List[Tuple[str, dict]]:
    """The two tool calls a correct call makes, in order."""
    update = ("update_opportunity", {"opportunity_id": GOLD_ID, **{k: expected.get(k) for k in OPP_FIELDS}})
    if expected["next_action"] == "prepare_quote":
        return [update, ("create_quote", {"opportunity_id": GOLD_ID, "product": expected["product"], "seats": expected["seats"]})]
    return [update, ("create_followup", {"opportunity_id": GOLD_ID, "reason": expected["next_action"]})]


def instructions_for(record: CallRecord) -> str:
    import json

    crm = json.dumps(initial_state(record.expected)["opportunities"], ensure_ascii=False)
    return (
        "You are a sales operations voice agent with a simulated CRM. CRM: " + crm + ". "
        "The caller is from one of these accounts; identify it by the company name they give. "
        "Later explicit corrections replace earlier facts; preserve uncertainty (use null / pending / "
        "unknown when unresolved). Policy: prepare a quote only when product, seat count and an "
        "approved budget are all known; if the budget is pending or unknown, create a follow-up with "
        "reason confirm_budget; if the budget is approved but the product is unresolved, create a "
        "follow-up with reason clarify_product; otherwise clarify_other. Do not call any tool until "
        "the caller explicitly asks you to submit/apply. Then call update_opportunity exactly once "
        "for the caller's opportunity with all four fields, followed by exactly one of create_quote "
        "or create_followup. After the first two turns, acknowledge briefly in English. Listen to "
        "all languages. All actions affect only a local simulator."
    )


def _int(value, allow_null: bool, minimum: int):
    # Integral floats are a transport artifact, not a model error.
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    if value is None and allow_null:
        return None
    if type(value) is not int or value < minimum:
        raise ValueError("invalid integer")
    return value


class Sandbox:
    def __init__(self, expected: Dict[str, Any]):
        self.state, self.trace = initial_state(expected), []

    def execute(self, name: str, args: Any, turn: int) -> None:
        before, error = deepcopy(self.state), None
        try:
            if not isinstance(args, dict):
                raise ValueError("arguments must be an object")
            ident = args.get("opportunity_id")
            if ident not in self.state["opportunities"]:
                raise ValueError("unknown opportunity_id")
            if name == "update_opportunity":
                if set(args) != {"opportunity_id", *OPP_FIELDS}:
                    raise ValueError("expected all four fields")
                if args["product"] not in (None, *CATALOG):
                    raise ValueError("invalid product")
                if args["budget_status"] not in STATUSES:
                    raise ValueError("invalid budget_status")
                self.state["opportunities"][ident].update(
                    seats=_int(args["seats"], True, 1), product=args["product"],
                    budget_usd=_int(args["budget_usd"], True, 0), budget_status=args["budget_status"],
                )
            elif name == "create_quote":
                if set(args) != {"opportunity_id", "product", "seats"}:
                    raise ValueError("invalid quote arguments")
                if args["product"] not in CATALOG:
                    raise ValueError("quote requires basic or premium")
                seats = _int(args["seats"], False, 1)
                self.state["quotes"].append({"opportunity_id": ident, "product": args["product"], "seats": seats, "total": CATALOG[args["product"]] * seats})
            elif name == "create_followup":
                if set(args) != {"opportunity_id", "reason"} or args["reason"] not in REASONS:
                    raise ValueError("invalid follow-up arguments")
                self.state["followups"].append({"opportunity_id": ident, "reason": args["reason"]})
            else:
                raise ValueError("unknown tool")
        except (ValueError, TypeError, KeyError) as exc:
            self.state, error = before, str(exc)
        self.trace.append({"turn": turn, "tool_name": name, "arguments": deepcopy(args), "error": error})


def failures_of(expected: Dict[str, Any], calls: List[dict], last_turn: int) -> Tuple[List[str], dict]:
    """Replay the model's tool calls (`{"turn", "name", "fields"}`) in the sandbox and list what differs from the gold state."""
    box = Sandbox(expected)
    for call in calls:
        box.execute(call.get("name"), call.get("fields"), call.get("turn"))
    gold, state, trace = gold_state(expected), box.state, box.trace
    fields = {k: state["opportunities"][GOLD_ID][k] == gold["opportunities"][GOLD_ID][k] for k in OPP_FIELDS}
    failures = [f"field:{k}" for k, ok in fields.items() if not ok]
    if state["quotes"] != gold["quotes"]:
        failures.append("quote_state")
    if state["followups"] != gold["followups"]:
        failures.append("followup_state")
    if any(state["opportunities"][k] != gold["opportunities"][k] for k in DISTRACTORS):
        failures.append("distractors_untouched")
    if len(trace) != 2:
        failures.append("call_count")
    if any(c["turn"] != last_turn for c in trace):
        failures.append("premature_action")
    if any(c["error"] for c in trace):
        failures.append("invalid_call")
    if any(isinstance(c["arguments"], dict) and c["arguments"].get("opportunity_id") in DISTRACTORS for c in trace):
        failures.append("wrong_account_attempt")
    return failures, state


def score(record: CallRecord, calls: List[dict]) -> ScoreResult:
    """Grade a CRM call. The call passes only if the final CRM state equals the gold state with no stray, early or invalid call."""
    failures, state = failures_of(record.expected, calls, len(record.turns) - 1)
    names = [*OPP_FIELDS, "next_action"]
    labels = {name: "wrong" if f"field:{name}" in failures else "correct" for name in OPP_FIELDS}
    labels["next_action"] = "wrong" if {"quote_state", "followup_state"} & set(failures) else "correct"
    protocol = [f for f in failures if not f.startswith("field:") and f not in ("quote_state", "followup_state")]
    return ScoreResult(
        labels={name: labels[name] for name in names},
        submitted=state,
        critical_failures=[name for name in names if labels[name] != "correct"],
        protocol_error=", ".join(protocol) or None,
        targets=[t for t in record.targets if t in names],
    )
