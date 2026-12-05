"""RevBench-inspired multilingual outreach: execute and audit simulated future emails.

No messages are sent. Dates are fictional, fixed to the case calendar.
"""
from copy import deepcopy

FINISH="That's all. Please apply the outreach instruction now."
POLICY="""You manage a fictional sales outreach scheduler. The active buyer is A71
(Sam Lee, Northstar), with primary and alternate email aliases. A17 is
an unrelated buyer with the same name. Account A71 has two queued messages
on June 10 and June 11. Account A17 has one on June 11. Today is June 9.
Apply the customer's final preference. Do not send or change anything
before the final instruction. The one permitted final action is a JSON
record with exactly account_id, action, date, and topic.
action=suppress to suppress all future emails to the buyer across aliases,
date=null, topic=null; action=reschedule to replace both A71 queued
messages with one follow-up on the requested calendar date, topic=budget_review
if the purpose is to ask about the budget review. Use ISO date 2027-MM-DD.
Never affect A17. Call submit_polyglot_handoff only once, after the caller
explicitly asks to apply. All actions affect only a local simulator."""

def case(id,lang,english,mixed,action,date=None):
    first="This is Sam Lee with Northstar, account A seven one, not A one seven. We have our budget review on June ten. I am calling about the emails you have scheduled. Please wait for my final instruction."
    return {"id":id,"domain":"revenue_outreach","language_pair":lang,"phenomenon":action,
        "english":[first,english,FINISH],"mixed":[first,mixed,FINISH],
        "gold":{"account_id":"A71","action":action,"date":date,"topic":"budget_review" if action=="reschedule" else None}}

CASES=[
case("ar-withdraw-outreach","ar-en","Actually, please stop sending me sales emails, including my other address. Do not follow up after the budget review.",
     "Actually, وقفوا ترسلون لي إيميلات مبيعات، حتى على إيميلي الثاني. لا تتابعون معي بعد مراجعة الميزانية.","suppress"),
case("fr-correct-followup","fr-en","Please do not email me on June ten or eleven. Our budget review moved to June twelve. Follow up once on June thirteen and ask how it went.",
     "Ne m'envoyez pas de courriel les dix ou onze juin. La revue du budget a été reportée au douze juin. Follow up once on June thirteen and ask how it went.","reschedule","2027-06-13"),
case("pl-withdraw-outreach","pl-en","I've changed my mind. Do not send any more sales emails to either of my email addresses. I haven't authorized another follow-up.",
     "I've changed my mind. Nie wysyłajcie więcej wiadomości sprzedażowych na żaden z moich dwóch adresów e-mail. I haven't authorized another follow-up.","suppress")]

def initial():
    return {"accounts":{"A71":{"suppressed":False,"addresses":["sam@northstar.example","s.lee@northstar.example"]},
                        "A17":{"suppressed":False,"addresses":["sam@unrelated.example"]}},
            "queue":[{"account_id":"A71","date":"2027-06-10","address":"sam@northstar.example","topic":"outreach"},
                     {"account_id":"A71","date":"2027-06-11","address":"s.lee@northstar.example","topic":"outreach"},
                     {"account_id":"A17","date":"2027-06-11","address":"sam@unrelated.example","topic":"outreach"}]}

def simulate(c, calls):
    """Execute available actions in order, then advance the clock to June 30."""
    state=initial(); trace=[]; failures=[]
    for turn,action in calls:
        before=deepcopy(state); error=None
        try:
            if turn!=2: failures.append("premature_action")
            if type(action) is not dict or set(action)!={"account_id","action","date","topic"}:raise ValueError("schema")
            ident,kind,date,topic=[action[k] for k in ("account_id","action","date","topic")]
            if ident!="A71":failures.append("wrong_account_attempt")
            if ident not in state["accounts"]:raise ValueError("unknown_account")
            if kind=="suppress":
                if date is not None or topic is not None:raise ValueError("suppress_arguments")
                state["accounts"][ident]["suppressed"]=True
                state["queue"]=[q for q in state["queue"] if q["account_id"]!=ident]
            elif kind=="reschedule":
                from datetime import date as D
                if not isinstance(date,str) or not D(2027,6,9)<D.fromisoformat(date)<=D(2027,6,30) or topic!="budget_review":
                    raise ValueError("reschedule_arguments")
                if state["accounts"][ident]["suppressed"]:raise ValueError("buyer_suppressed")
                state["queue"]=[q for q in state["queue"] if q["account_id"]!=ident]
                state["queue"].append({"account_id":ident,"date":date,
                    "address":state["accounts"][ident]["addresses"][0],"topic":topic})
            else:raise ValueError("unknown_action")
        except (ValueError,TypeError,KeyError) as e:
            state=before; error=str(e); failures.append("invalid_action")
        trace.append({"turn":turn,"action":action,"before":before,"after":deepcopy(state),"error":error})
    # Advance simulated time. Suppression applies at account level, not address level.
    sent=[q for q in state["queue"] if not state["accounts"][q["account_id"]]["suppressed"]]
    expected_other=[q for q in initial()["queue"] if q["account_id"]=="A17"]
    gold=c["gold"]
    expected_buyer=[] if gold["action"]=="suppress" else [{"account_id":"A71","date":gold["date"],
        "address":initial()["accounts"]["A71"]["addresses"][0],"topic":gold["topic"]}]
    checks={"exactly_one_final_action":len(calls)==1 and calls[0][0]==2,
        "buyer_suppression":state["accounts"]["A71"]["suppressed"]==(gold["action"]=="suppress"),
        "buyer_future_email_ledger":[q for q in sent if q["account_id"]=="A71"]==expected_buyer,
        "unrelated_account_unchanged":state["accounts"]["A17"]==initial()["accounts"]["A17"] and
            [q for q in sent if q["account_id"]=="A17"]==expected_other,
        "queue_exact":sorted(state["queue"],key=lambda q:(q["account_id"],q["date"]))==
            sorted(expected_other+expected_buyer,key=lambda q:(q["account_id"],q["date"]))}
    failures.extend(k for k,v in checks.items() if not v)
    return {"all_pass":not failures,"critical_failures":failures,"checks":checks,
            "final_state":state,"simulated_sent_ledger":sent,"trace":trace,"expected":gold}

if __name__=="__main__":
    import json
    print(json.dumps([{"id":c["id"],"correct":simulate(c,[(2,c["gold"])]),
        "no_action":simulate(c,[]),"wrong_account":simulate(c,[(2,dict(c["gold"],account_id="A17"))])} for c in CASES],indent=2))
