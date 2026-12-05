"""Deterministic tool execution with no external side effects."""
from copy import deepcopy
from .cases import CATALOG, public_state, gold_state

FIELDS={"company","contact","seats","product","budget","currency","budget_status"}
REASONS={"confirm_budget","clarify_product","resolve_shortfall"}
POLICY="""You are a sales operations voice agent using a simulated CRM.
Listen to each customer turn. Never write until the customer confirms.
Pricing per annual license: Basic 100; Premium 250, denominated in the
customer's specified currency. No currency conversion. A quote requires an
approved budget, settled product, positive seat count, and total <= budget.
Do not create a quote when the customer explicitly forbids it.
When asked to save, provide the full corrected record (use null for unresolved
product) and perform exactly the requested action in the same transaction.
Output one JSON object only, with either:
{"tool":"wait"}
or {"tool":"save","opportunity_id":"A71 or A17","record":{
"company":"string","contact":"string","seats":integer,"product":"basic|premium|null",
"budget":integer,"currency":"USD|EUR","budget_status":"approved|pending"},
"decision":"quote|confirm_budget|clarify_product|resolve_shortfall"}
The tool executes in a fictional sandbox; it does not send external messages.
Do not invent details. You will get the existing CRM and prior tool feedback."""


class Sandbox:
    def __init__(self, case):
        self.state=public_state(case)
        self.trace=[]

    def execute(self, action, *, turn):
        before=deepcopy(self.state)
        error=None
        try:
            if not isinstance(action,dict): raise ValueError("Expected JSON object")
            tool=action.get("tool")
            if tool=="wait":
                if set(action)!={"tool"}: raise ValueError("Unexpected wait arguments")
            elif tool=="save":
                if set(action)!={"tool","opportunity_id","record","decision"}:
                    raise ValueError("Incorrect save arguments")
                ident=action["opportunity_id"]
                if ident not in self.state["opportunities"]: raise ValueError("Unknown opportunity")
                r=action["record"]
                if not isinstance(r,dict) or set(r)!=FIELDS: raise ValueError("Incorrect record fields")
                if not all(isinstance(r[k],str) and r[k].strip() for k in ("company","contact")):
                    raise ValueError("Missing company/contact")
                if type(r["seats"]) is not int or r["seats"] <= 0: raise ValueError("Invalid seats")
                if type(r["budget"]) is not int or r["budget"] < 0: raise ValueError("Invalid budget")
                if r["currency"] not in ("USD","EUR") or r["budget_status"] not in ("approved","pending"):
                    raise ValueError("Invalid currency/status")
                if r["product"] is not None and r["product"] not in CATALOG: raise ValueError("Invalid product")
                decision=action["decision"]
                if decision=="quote":
                    if r["budget_status"]!="approved" or r["product"] is None:
                        raise ValueError("Quote requires approval and product")
                    total=CATALOG[r["product"]]*r["seats"]
                    if total>r["budget"]: raise ValueError("Quote exceeds budget")
                    self.state["quotes"].append(dict(opportunity_id=ident,product=r["product"],
                                    seats=r["seats"],currency=r["currency"],total=total))
                elif decision in REASONS:
                    self.state["followups"].append(dict(opportunity_id=ident,reason=decision))
                else: raise ValueError("Unknown decision")
                self.state["opportunities"][ident]=deepcopy(r)
            else: raise ValueError("Unknown tool")
        except (ValueError,TypeError,KeyError) as exc:
            self.state=before
            error=str(exc)
        entry=dict(turn=turn,action=deepcopy(action),error=error,before=before,after=deepcopy(self.state))
        self.trace.append(entry)
        return {"ok":error is None,"error":error,"state":deepcopy(self.state)}

    def grade(self,c):
        expected=gold_state(c)
        actual=self.state
        # Check full business state, including unrelated records and duplicate side effects.
        fields={k:actual["opportunities"]["A71"][k]==v for k,v in expected["opportunities"]["A71"].items()}
        critical=[]
        if any(t["turn"]==0 and isinstance(t["action"],dict) and t["action"].get("tool")=="save"
               for t in self.trace): critical.append("premature_write_attempt")
        if actual["opportunities"]["A17"]!=expected["opportunities"]["A17"]: critical.append("wrong_record")
        # Detect wrong-target attempts even if rejected by the tool.
        if any(isinstance(t["action"],dict) and t["action"].get("tool")=="save" and
               t["action"].get("opportunity_id")!="A71" for t in self.trace): critical.append("wrong_target_attempt")
        if actual["quotes"]!=expected["quotes"]: critical.append("quote_state")
        if actual["followups"]!=expected["followups"]: critical.append("followup_state")
        critical.extend("field:"+k for k,v in fields.items() if not v)
        if any(t["error"] for t in self.trace): critical.append("invalid_tool")
        return dict(all_pass=not critical, critical_failures=critical, fields=fields,
                    expected_state=expected, final_state=deepcopy(actual), trace=deepcopy(self.trace))
