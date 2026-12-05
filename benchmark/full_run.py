"""Resumable, bounded full Polyglot experiment with real ElevenLabs calls."""
import argparse
import asyncio
import concurrent.futures as futures
import hashlib
import json
import random
import time
from pathlib import Path
from urllib.error import HTTPError, URLError

from benchmark import eleven_voice as ev
from benchmark.run import dataset, summarize
from benchmark.targets import TARGETS, paired_target_summary
from benchmark.actions.audio import render, verify, wav
from benchmark.actions.run import wer
from benchmark.revenue import eval as api

ROOT=Path(__file__).resolve().parent


def dump(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(path.suffix+".tmp")
    tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n")
    tmp.replace(path)


def retry(fn,attempts=4):
    for n in range(attempts):
        try: return fn()
        except HTTPError as e:
            if e.code not in (429,500,502,503,504) or n+1==attempts: raise
        except (OSError,URLError,TimeoutError):
            if n+1==attempts: raise
        time.sleep(2**n*2)


def credits():
    d=retry(lambda:ev.get_json("/v1/user/subscription"))
    return d["character_limit"]-d["character_count"]


def audit(cases):
    ids={c["id"] for c in cases}
    assert len(ids)==len(cases)
    for c in cases:
        a,b=(ev.caller_turns(c,v) for v in ev.VARIANTS)
        assert a[0]==b[0] and a[2]==b[2] and a[1]!=b[1],c["id"]
        assert set(TARGETS[c["id"]])<=set(c["expected"]),c["id"]
    return {"pairs":len(cases),"dialogues":2*len(cases),
            "unique_customer_utterances":len({t for c in cases for v in ev.VARIANTS for t in ev.caller_turns(c,v)})}


def warm_audio(cases,audio,voice,model,workers=4):
    cache=audio/".cache"; cache.mkdir(parents=True,exist_ok=True)
    texts=sorted({t for c in cases for v in ev.VARIANTS for t in ev.caller_turns(c,v)})
    def render_one(ref):
        params={"text":ref,"voice":voice,"model":model,"format":"pcm_16000","stability":0.65,"similarity_boost":0.75}
        key=hashlib.sha256(json.dumps(params,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
        path=cache/(key+".wav")
        if path.exists():
            verify(path.read_bytes()); return False
        data=retry(lambda:render(ref,voice,model)); verify(data)
        temp=path.with_suffix(".tmp"); temp.write_bytes(data); temp.replace(path)
        return True
    with futures.ThreadPoolExecutor(max_workers=workers) as pool:
        tasks=[pool.submit(render_one,t) for t in texts]
        for i,t in enumerate(futures.as_completed(tasks),1):
            t.result()
            if i%10==0 or i==len(tasks): print(f"TTS {i}/{len(tasks)} unique utterances ready",flush=True)
    manifest=ev.synthesize(cases,audio,voice,model)
    ev.preflight(cases,audio)
    return manifest


def config_snapshot(config,domains):
    out={}
    for domain in domains:
        a=retry(lambda:ev.get_json("/v1/convai/agents/"+config["agents"][domain]))
        d=a["conversation_config"]
        # Full effective model settings and prompt hash; IDs omitted from published results.
        out[domain]={"asr":d["asr"],"llm":d["agent"]["prompt"].get("llm"),
            "agent_prompt_sha256":api.sha(d["agent"]["prompt"]["prompt"].encode()),
            "voice_id":d["tts"].get("voice_id"),"agent_tts_model":d["tts"].get("model_id"),
            "language_presets":sorted(d.get("language_presets",{})),
            "input_format":d["asr"].get("user_input_audio_format"),
            "output_format":d["tts"].get("agent_output_audio_format")}
    return out


def execute(case,variant,agent,spec,audio,out,attempts):
    folder=out/"calls"/case["id"]/variant
    folder.mkdir(parents=True,exist_ok=True)
    result_path=folder/"score.json"
    if result_path.exists():
        prior=json.loads(result_path.read_text())
        if prior["status"]=="ok": return prior
    paths=[audio/case["id"]/variant/f"{i}.wav" for i in range(3)]
    row={"case_id":case["id"],"variant":variant,"domain":case["domain"],"language_pair":case["language_pair"],
         "phenomenon":case["phenomenon"],"audio_hashes":[api.sha(f.read_bytes()) for f in paths]}
    errors=[]
    if result_path.exists(): errors=json.loads(result_path.read_text()).get("technical_attempts",[])
    for attempt in range(attempts):
        start=time.monotonic()
        attempt_folder=folder/f"attempt-{len(errors)+1}"; attempt_folder.mkdir(exist_ok=True)
        try:
            meta,events,calls,output_audio=asyncio.run(ev.replay(agent,paths,debug_path=attempt_folder/"events.json"))
            pred,metrics=ev.evaluate_submissions(calls,case,spec)
            row.update(status="ok",**metrics,prediction=pred,expected=case["expected"],
                duration_s=round(time.monotonic()-start,2),asr_diagnostics=ev.transcription_diagnostics(events,case,variant),
                technical_attempts=errors,trace_file=str((attempt_folder/"events.json").relative_to(out)))
            dump(attempt_folder/"submissions.json",calls)
            if output_audio and meta.get("agent_output_audio_format")=="pcm_16000":
                (attempt_folder/"agent.wav").write_bytes(wav(output_audio))
            dump(result_path,row)
            return row
        except Exception as e:
            errors.append({"type":type(e).__name__,"message":str(e).split("wss://")[0][:500],"duration_s":round(time.monotonic()-start,2)})
            row.update(status="technical_failure",technical_attempts=errors)
            dump(result_path,row)
            if attempt+1<attempts: time.sleep(3*2**attempt)
    return row


def collect(out):
    return sorted([json.loads(p.read_text()) for p in (out/"calls").glob("*/*/score.json")],key=lambda r:(r["case_id"],r["variant"]))


def report(rows):
    s=summarize(rows)
    s["switch_targets"]=paired_target_summary(rows)
    s["technical_attempts"]=sum(len(r.get("technical_attempts",[])) for r in rows)
    for group in ("domain","language_pair","phenomenon"):
        s["switch_targets_by_"+group]={k:paired_target_summary([r for r in rows if r[group]==k]) for k in sorted({r[group] for r in rows})}
    s["live_asr_switch_turn"]={}
    for v in ev.VARIANTS:
        vals=[d["surface_wer"] for r in rows if r["variant"]==v and r["status"]=="ok" for d in r.get("asr_diagnostics",[]) if d["turn"]==1]
        s["live_asr_switch_turn"][v]={"n":len(vals),"mean_surface_wer":sum(vals)/len(vals) if vals else None}
    return s


def checkpoint(out):
    rows=collect(out)
    dump(out/"runs.json",rows); dump(out/"summary.json",report(rows))
    return rows


def offline_asr(cases,audio,out,workers=4):
    """Run Scribe on exact switch-turn fixtures, excluding shared-turn dilution."""
    cache=out/"scribe_cache"; cache.mkdir(parents=True,exist_ok=True)
    jobs=[]
    for c in cases:
        for v in ev.VARIANTS:
            p=audio/c["id"]/v/"1.wav"
            jobs.append((c,v,p))
    unique={api.sha(p.read_bytes()):p for c,v,p in jobs}
    def one(h,p):
        dest=cache/(h+".json")
        if dest.exists(): return
        start=time.monotonic(); hyp=retry(lambda:api.scribe(p.read_bytes(),"scribe_v2"))
        dump(dest,{"hypothesis":hyp,"seconds":round(time.monotonic()-start,3)})
    with futures.ThreadPoolExecutor(max_workers=workers) as pool:
        jobs_f=[pool.submit(one,h,p) for h,p in unique.items()]
        for i,t in enumerate(futures.as_completed(jobs_f),1):
            t.result()
            if i%10==0 or i==len(jobs_f): print(f"Scribe {i}/{len(jobs_f)} unique switch clips",flush=True)
    rows=[]
    for c,v,p in jobs:
        h=api.sha(p.read_bytes()); d=json.loads((cache/(h+".json")).read_text())
        ref=ev.caller_turns(c,v)[1]
        rows.append(dict(case_id=c["id"],variant=v,domain=c["domain"],language_pair=c["language_pair"],
                         audio_sha256=h,reference=ref,surface_wer=wer(ref,d["hypothesis"]),**d))
    means={}
    for v in ev.VARIANTS:
        vals=[r["surface_wer"] for r in rows if r["variant"]==v]
        means[v]=sum(vals)/len(vals)
    dump(out/"scribe.json",{"model":"scribe_v2","scope":"switch turn only","mean_surface_wer":means,"runs":rows})


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--audio-dir",type=Path,default=ROOT/"eleven_audio")
    p.add_argument("--out",type=Path,default=ROOT/"full_experiment")
    p.add_argument("--agents",type=Path,default=ROOT/"eleven_agents.local.json")
    p.add_argument("--workers",type=int,default=8)
    p.add_argument("--attempts",type=int,default=3)
    p.add_argument("--min-credits",type=int,default=12000)
    p.add_argument("--seed",type=int,default=20261205)
    p.add_argument("--skip-asr",action="store_true")
    p.add_argument("--max-pairs",type=int)
    args=p.parse_args()
    if not 1<=args.workers<=8: p.error("Use 1–8 workers; do not exceed subscribed concurrency")
    d=dataset()
    cases=d["cases"][:args.max_pairs] if args.max_pairs else d["cases"]
    args.out.mkdir(parents=True,exist_ok=True)
    print("Dataset audit:",audit(cases),flush=True)
    print("Remaining credits before run:",credits(),flush=True)
    manifest=warm_audio(cases,args.audio_dir,ev.DEFAULT_VOICE,"eleven_multilingual_v2")
    config=ev.provision(args.agents,d["domains"],ev.DEFAULT_VOICE)
    snapshot=config_snapshot(config,d["domains"])
    frozen={"seed":args.seed,"cases":[c["id"] for c in cases],"dataset_sha256":api.sha((ROOT/"dataset.json").read_bytes()),
        "target_sha256":api.sha((ROOT/"targets.py").read_bytes()),
        "runner_sha256":api.sha((ROOT/"eleven_voice.py").read_bytes()),
        "audio_manifest_sha256":api.sha((args.audio_dir/"manifest.json").read_bytes()),
        "provider":snapshot,"audit":audit(cases)}
    mf=args.out/"manifest.json"
    if mf.exists() and json.loads(mf.read_text())!=frozen:
        raise RuntimeError("Experiment manifest changed. Use a new output directory.")
    dump(mf,frozen)
    order=list(cases); random.Random(args.seed).shuffle(order)
    completed=collect(args.out)
    done={(r["case_id"],r["variant"]) for r in completed if r["status"]=="ok"}
    # One pair per worker; alternate which condition goes first, preserving pairing.
    pending=[(c,ev.VARIANTS if i%2==0 else ev.VARIANTS[::-1]) for i,c in enumerate(order) if any((c["id"],v) not in done for v in ev.VARIANTS)]
    def pair(item):
        c,variants=item
        for v in variants:
            if (c["id"],v) in done: continue
            r=execute(c,v,config["agents"][c["domain"]],d["domains"][c["domain"]],args.audio_dir,args.out,args.attempts)
            print(c["id"],v,r["status"],"target",r.get("target_pass"),flush=True)
    # Run in bounded waves, check credit guard between waves; every call is checkpointed.
    for i in range(0,len(pending),args.workers):
        remaining=credits()
        if remaining<args.min_credits:
            print("Credit reserve reached:",remaining,flush=True); break
        with futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
            list(pool.map(pair,pending[i:i+args.workers]))
        rows=checkpoint(args.out)
        print(f"Progress: {sum(r['status']=='ok' for r in rows)}/{2*len(cases)} live calls; credits {credits()}",flush=True)
    rows=checkpoint(args.out)
    if not args.skip_asr and credits()>args.min_credits:
        offline_asr(cases,args.audio_dir,args.out)
    print("Finished:",args.out,"coverage",sum(r["status"]=="ok" for r in rows),"/",2*len(cases),flush=True)
    return int(sum(r["status"]=="ok" for r in rows)!=2*len(cases))


if __name__=="__main__": raise SystemExit(main())
