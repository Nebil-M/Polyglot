"""Post-hoc measurement sensitivity analysis; never replaces the frozen grade."""
from benchmark.targets import TARGETS
from benchmark.run import dataset

LANGUAGES=("english","mixed")
# Positive, unspelled person-name targets are ambiguous in voice, unlike a
# null (no assignment). This rule applies to every case irrespective of outcome.
NAME_FIELDS={"owner","patient"}
# Category labels with potentially overlapping natural-language meanings.
STATE_FIELDS={"status","commitment","availability"}

def audit(rows):
    cases={c["id"]:c for c in dataset()["cases"]}
    pairs={}
    for r in rows:
        if r["status"]=="ok":pairs.setdefault(r["case_id"],{})[r["variant"]]=r
    pairs={k:v for k,v in pairs.items() if set(v)==set(LANGUAGES)}
    def metric(removed):
        scored=[]; excluded=[]; omitted=[]
        for ident,rs in sorted(pairs.items()):
            fields=TARGETS[ident]
            retained=[f for f in fields if not (f in removed and cases[ident]["expected"][f] is not None)]
            omitted.extend({"case_id":ident,"field":f} for f in fields if f not in retained)
            if not retained:
                excluded.append(ident); continue
            scored.append({v:(sum(rs[v]["checks"].get(f)=="correct" for f in retained)/len(retained)
                              if "submission_protocol" not in rs[v]["critical_failures"] else 0.0)
                           for v in LANGUAGES})
        means={v:sum(r[v] for r in scored)/len(scored) if scored else None for v in LANGUAGES}
        return {"n":len(scored),"means":means,"english_minus_mixed":None if not scored else means["english"]-means["mixed"],
                "excluded_pairs":excluded,"excluded_fields":omitted}
    asr={}
    for v in LANGUAGES:
        vals=[a["surface_wer"] for p in pairs.values() for a in p[v].get("asr_diagnostics",[]) if a["turn"]==1]
        asr[v]={"n":len(vals),"mean_wer":sum(vals)/len(vals) if vals else None}
    diffs=[]
    for ident,p in sorted(pairs.items()):
        if p["english"]["target_score"]!=p["mixed"]["target_score"]:
            diffs.append({"case_id":ident,"targets":list(TARGETS[ident]),
              "conditions":{v:{"target_score":p[v]["target_score"],"action_correct":p[v]["action_correct"],
                "expected":{f:cases[ident]["expected"][f] for f in TARGETS[ident]},
                "actual":{f:p[v]["prediction"].get(f) for f in TARGETS[ident]},
                "switch_transcript":next((a["hypothesis"] for a in p[v].get("asr_diagnostics",[]) if a["turn"]==1),None)}
                for v in LANGUAGES}})
    return {"scope":"Post-hoc sensitivity checks motivated by audible spelling and overlapping state labels; no frozen scores changed.",
            "strict_targets":metric(set()),"without_positive_person_names":metric(NAME_FIELDS),
            "without_positive_names_or_state_labels":metric(NAME_FIELDS|STATE_FIELDS),
            "next_action":{v:sum(p[v]["action_correct"] for p in pairs.values())/len(pairs) if pairs else None for v in LANGUAGES},
            "live_switch_wer":asr,"discordant_target_scores":diffs}

if __name__=="__main__":
    import json
    from benchmark.full_run import collect,ROOT
    print(json.dumps(audit(collect(ROOT/"full_experiment")),ensure_ascii=False,indent=2))
