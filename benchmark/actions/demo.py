"""Executable judge audit: deliberately supplied actions, NOT model predictions."""
import json
from copy import deepcopy
from .cases import build
from .sandbox import Sandbox


def correct(c):
    return dict(tool="save",opportunity_id="A71",record=deepcopy(c["expected"]),decision=c["decision"])


def audit():
    results=[]
    for c in build():
        good=correct(c)
        wrong_id=dict(good,opportunity_id="A17")
        wrong_quantity=deepcopy(good); wrong_quantity["record"]["seats"]+=1
        stale=dict(good,record={k:v for k,v in c["initial"].items() if k!="spoken"})
        scenarios={"faithful":[{"tool":"wait"},good],"stale":[{"tool":"wait"},stale],
                   "wrong_record":[{"tool":"wait"},wrong_id],"wrong_quantity":[{"tool":"wait"},wrong_quantity],
                   "premature":[good,good],"no_action":[{"tool":"wait"},{"tool":"wait"}]}
        for name,actions in scenarios.items():
            s=Sandbox(c)
            for i,a in enumerate(actions): s.execute(a,turn=i)
            verdict=s.grade(c)
            results.append(dict(case_id=c["id"],injected_behavior=name,
                                expected_pass=name=="faithful",**verdict))
    assert all(r["all_pass"]==r["expected_pass"] for r in results)
    return results


if __name__=="__main__":
    rows=audit()
    print(json.dumps({"type":"judge_audit_not_model_results","checks":len(rows),
        "correctly_classified":sum(r["all_pass"]==r["expected_pass"] for r in rows),
        "cases":rows},indent=2,ensure_ascii=False))
