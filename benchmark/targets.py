"""Reference fields directly tested by the intervening customer turn.

These labels follow the task scripts (not model predictions). Report switch
fidelity separately from full-record exact match: unrelated shared details
and ambiguous proper-name spellings should not obscure the intervention.
"""
TARGETS = {}
for language in ("ar-en","fr-en","pl-en"):
    for name,fields in {
        "capture":("seats",), "correction":("seats",),
        "conditional":("budget_status",), "conflict":("product",),
    }.items():
        TARGETS[f"revenue-{language}-{name}"]=fields
TARGETS.update({
    "revenue-budget-correction-ar-en":("budget_usd",),
    "revenue-withdraw-approval-fr-en":("budget_status",),
    "revenue-product-correction-pl-en":("product",),
    "revenue-missing-quantity-ar-en":("seats",),
    "healthcare-patient-pl-en":("patient",),
    "healthcare-department-ar-en":("department",),
    "healthcare-tentative-fr-en":("availability",),
    "healthcare-conflict-pl-en":("department",),
    "healthcare-change-day-fr-en":("day",),
    "healthcare-cancel-ar-en":("request",),
    "healthcare-time-pl-en":("time","availability"),
    "healthcare-unsettled-day-ar-en":("day","availability"),
    "support-order-fr-en":("order_id","request","status"),
    "support-wrong-order-ar-en":("order_id",),
    "support-tentative-refund-pl-en":("status",),
    "support-conflicting-choice-fr-en":("request","status"),
    "support-change-request-ar-en":("request",),
    "support-wrong-item-pl-en":("item",),
    "support-no-order-ar-en":("order_id",),
    "support-confirmed-diagnosis-fr-en":("request",),
    "workplace-owner-pl-en":("owner","commitment"),
    "workplace-reassign-ar-en":("owner",),
    "workplace-tentative-fr-en":("deadline","commitment"),
    "workplace-conflict-pl-en":("owner","commitment"),
    "workplace-deadline-fr-en":("deadline",),
    "workplace-task-ar-en":("task",),
    "workplace-unknown-day-pl-en":("deadline","commitment"),
    "workplace-owner-unassigned-ar-en":("owner","commitment"),
})


def target_metrics(case_id, checks, targets=None):
    fields=TARGETS[case_id] if targets is None else targets
    correct=sum(checks.get(f)=="correct" for f in fields)
    return {"target_fields":list(fields),"target_score":correct/len(fields),
            "target_pass":correct==len(fields),"action_correct":checks.get("next_action")=="correct"}


def paired_target_summary(rows):
    by_case={}
    for row in rows:
        if row["status"]=="ok":
            by_case.setdefault(row["case_id"],{})[row["variant"]]=row
    pairs=[p for p in by_case.values() if set(p)=={"english","mixed"}]
    result={"complete_pairs":len(pairs),"conditions":{}}
    for variant in ("english","mixed"):
        result["conditions"][variant]={k:sum(p[variant][k] for p in pairs)/len(pairs) if pairs else None
            for k in ("target_score","target_pass","action_correct")}
    result["paired_target_drop"]=sum(p["english"]["target_score"]-p["mixed"]["target_score"] for p in pairs)/len(pairs) if pairs else None
    return result
