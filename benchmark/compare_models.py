"""Stratified, paired second-LLM comparison using the frozen Polyglot audio."""
import argparse
import concurrent.futures as futures
import hashlib
import json
from pathlib import Path
from benchmark import eleven_voice as ev
from benchmark import full_run as fr
from benchmark.run import dataset

ROOT=Path(__file__).resolve().parent

def select(cases, seed=20261205):
    groups={}
    for c in cases:
        groups.setdefault((c["domain"],c["language_pair"]), []).append(c)
    return [min(group,key=lambda c:hashlib.sha256(f"{seed}:{c['id']}".encode()).hexdigest())
            for _,group in sorted(groups.items())]

def paired_comparison(primary, secondary):
    a={(r["case_id"],r["variant"]):r for r in primary if r["status"]=="ok"}
    b={(r["case_id"],r["variant"]):r for r in secondary if r["status"]=="ok"}
    ids=sorted({i for i,v in b if all((i,w) in a and (i,w) in b for w in ev.VARIANTS)})
    result={"matched_complete_pairs":len(ids),"case_ids":ids,"models":{},"discordant_calls":{}}
    for label,rows in (("primary",a),("comparison",b)):
        result["models"][label]={v:{"target_pass":sum(rows[i,v]["target_pass"] for i in ids),
            "strict_pass":sum(rows[i,v]["all_pass"] for i in ids),"n":len(ids)} for v in ev.VARIANTS}
    for v in ev.VARIANTS:
        result["discordant_calls"][v]={"primary_only":sum(a[i,v]["target_pass"] and not b[i,v]["target_pass"] for i in ids),
            "comparison_only":sum(b[i,v]["target_pass"] and not a[i,v]["target_pass"] for i in ids)}
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--llm",default="gpt-4.1-mini")
    p.add_argument("--primary",type=Path,default=ROOT/"full_experiment")
    p.add_argument("--audio",type=Path,default=ROOT/"eleven_audio")
    p.add_argument("--out",type=Path,default=ROOT/"model_comparison")
    p.add_argument("--workers",type=int,default=8)
    p.add_argument("--min-credits",type=int,default=15000)
    args=p.parse_args()
    if not 1<=args.workers<=8:p.error("workers must be 1–8")
    data=dataset(); cases=select(data["cases"])
    if fr.credits()<args.min_credits: raise RuntimeError("Reserve reached")
    ev.preflight(cases,args.audio)
    original=json.loads((ROOT/"eleven_agents.local.json").read_text())
    args.out.mkdir(parents=True,exist_ok=True)
    config_path=args.out/"agents.local.json"
    config=json.loads(config_path.read_text()) if config_path.exists() else {"agents":{}}
    primary_snapshot=json.loads((args.primary/"manifest.json").read_text())["provider"]
    for domain,spec in data["domains"].items():
        if domain not in config["agents"]:
            cfg=ev.agent_config(domain,spec,original["tool_id"],ev.DEFAULT_VOICE)
            cfg["name"]="Polyglot comparison - "+args.llm+" - "+domain
            cfg["conversation_config"]["agent"]["prompt"]["llm"]=args.llm
            config["agents"][domain]=ev.get_json("/v1/convai/agents/create",cfg)["agent_id"]
            fr.dump(config_path,config)
    snapshot=fr.config_snapshot(config,data["domains"])
    for domain,s in snapshot.items():
        if s["llm"]!=args.llm: raise RuntimeError("Unexpected selected LLM")
        for k in s:
            if k!="llm" and s[k]!=primary_snapshot[domain][k]:raise RuntimeError(f"Configuration mismatch: {domain}/{k}")
    frozen={"selection":"one deterministic SHA256-ranked case per domain/language-pair",
        "seed":20261205,"cases":[c["id"] for c in cases],"provider":snapshot,
        "primary_provider":primary_snapshot,"primary_manifest_sha256":hashlib.sha256((args.primary/"manifest.json").read_bytes()).hexdigest(),
        "audio_manifest_sha256":hashlib.sha256((args.audio/"manifest.json").read_bytes()).hexdigest()}
    mf=args.out/"manifest.json"
    if mf.exists() and json.loads(mf.read_text())!=frozen:raise RuntimeError("Manifest mismatch")
    fr.dump(mf,frozen)
    def pair(item):
        i,c=item
        for v in ev.VARIANTS if i%2==0 else ev.VARIANTS[::-1]:
            r=fr.execute(c,v,config["agents"][c["domain"]],data["domains"][c["domain"]],args.audio,args.out,2)
            print(c["id"],v,r["status"],r.get("target_pass"),flush=True)
    for i in range(0,len(cases),args.workers):
        if fr.credits()<args.min_credits:break
        with futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
            list(pool.map(pair,enumerate(cases[i:i+args.workers],start=i)))
        rows=fr.checkpoint(args.out)
        fr.dump(args.out/"comparison.json",paired_comparison(fr.collect(args.primary),rows))
    print("Comparison:",json.dumps(paired_comparison(fr.collect(args.primary),fr.collect(args.out))),flush=True)

if __name__=="__main__": main()
