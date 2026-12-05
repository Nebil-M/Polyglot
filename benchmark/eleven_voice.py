"""ElevenLabs end-to-end voice-agent evaluation across Polyglot's four domains.

Audio is synthesized per caller turn with a shared cache. The agent receives
only PCM audio (not the script) and submits a structured task handoff through
a client tool. Every submission is scored locally against the frozen reference.
"""
import argparse
import asyncio
import base64
import hashlib
import io
import json
import re
import time
import uuid
import wave
from pathlib import Path
from urllib.parse import quote
from urllib.error import HTTPError

from benchmark.run import dataset, make_prompt, score, summarize
from benchmark.actions.audio import render, verify, wav
from benchmark.actions.run import wer
from benchmark.targets import target_metrics, paired_target_summary
from benchmark.revenue import eval as api

ROOT = Path(__file__).resolve().parent
VARIANTS = ("english", "mixed")
FINISH = "That's all. Please submit the handoff now."
TOOL = "submit_polyglot_handoff"
DEFAULT_VOICE = "CwhRBWXzGAHq8TQ4Fs17"
EVENTS = ["audio", "user_transcript", "agent_response", "agent_response_complete", "client_tool_call", "interruption"]

# Explicit spoken forms rather than an LLM that may change critical values.
ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "zero ten twenty thirty forty fifty sixty seventy eighty ninety".split()


def number(n):
    if n < 20: return ONES[n]
    if n < 100: return TENS[n//10] + (" " + number(n%10) if n%10 else "")
    for scale, name in ((1000, "thousand"),(100, "hundred")):
        if n >= scale:
            return number(n//scale) + " " + name + (" " + number(n%scale) if n%scale else "")


def spoken(text):
    # IDs are digit sequences, not quantities; retain their letter prefix.
    text = re.sub(r"\b([A-Z])(\d{2,6})\b", lambda m: m[1]+" "+" ".join(ONES[int(x)] for x in m[2]), text)
    text = re.sub(r"\$(\d[\d,]*)", lambda m: number(int(m[1].replace(",","")))+" dollars",text)
    # Only remaining ASCII integers in English turns; mixed-language dataset
    # already spells quantities in the intended language. Identifier digits
    # above are deliberately spoken in English across both conditions.
    text = re.sub(r"\b\d[\d,]*\b", lambda m: number(int(m[0].replace(",",""))),text)
    return text


def caller_turns(case, variant):
    turns=[spoken(s) for role,s in case[variant] if role in ("speaker","buyer")]
    if len(turns)!=2: raise ValueError("Expected two customer turns")
    return turns+[FINISH]


def get_json(path, body=None, method=None):
    from urllib.request import Request, urlopen
    headers={"xi-api-key":api.api_key("ELEVENLABS_API_KEY"),"Content-Type":"application/json"}
    req=Request("https://api.elevenlabs.io"+path,data=json.dumps(body).encode() if body is not None else None,headers=headers,method=method)
    try:
        with urlopen(req,timeout=60) as r: return json.load(r)
    except HTTPError as e:
        raise RuntimeError(f"ElevenLabs {path.split('?')[0]} HTTP {e.code}: {e.read().decode(errors='replace')[:500]}") from e


def synthesize(cases,out,voice,model,renderer=render):
    cache=out/".cache"; cache.mkdir(parents=True,exist_ok=True)
    manifest=[]
    for c in cases:
        for variant in VARIANTS:
            for i,ref in enumerate(caller_turns(c,variant)):
                params={"text":ref,"voice":voice,"model":model,"format":"pcm_16000",
                        "stability":0.65,"similarity_boost":0.75}
                key=hashlib.sha256(json.dumps(params,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
                source=cache/(key+".wav")
                if not source.exists():
                    data=renderer(ref,voice,model); verify(data); source.write_bytes(data)
                data=source.read_bytes(); duration=verify(data)
                p=out/c["id"]/variant/f"{i}.wav"; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(data)
                manifest.append({"case_id":c["id"],"variant":variant,"turn":i,"reference":ref,
                    "path":str(p.relative_to(out)),"sha256":api.sha(data),"duration_s":duration,
                    "voice":voice,"model":model,"provenance":"synthetic"})
    path=out/"manifest.json"
    previous=json.loads(path.read_text()) if path.exists() else []
    keys={(r["case_id"],r["variant"],r["turn"]) for r in manifest}
    combined=[r for r in previous if (r["case_id"],r["variant"],r["turn"]) not in keys]+manifest
    path.write_text(json.dumps(combined,ensure_ascii=False,indent=2)+"\n")
    return manifest



def preflight(cases,out):
    manifest_path=out/"manifest.json"
    entries=json.loads(manifest_path.read_text()) if manifest_path.exists() else []
    meta={(r["case_id"],r["variant"],r["turn"]):r for r in entries}
    for c in cases:
        hashes=[]
        for variant in VARIANTS:
            row=[]
            for i,ref in enumerate(caller_turns(c,variant)):
                data=(out/c["id"]/variant/f"{i}.wav").read_bytes()
                verify(data); h=api.sha(data); row.append(h)
                if meta:
                    entry=meta.get((c["id"],variant,i))
                    if not entry or entry["sha256"]!=h or entry["reference"]!=ref:
                        raise ValueError(f"Manifest mismatch: {c['id']}/{variant}/{i}")
            hashes.append(row)
        if hashes[0][0]!=hashes[1][0] or hashes[0][2]!=hashes[1][2] or hashes[0][1]==hashes[1][1]:
            raise ValueError(f"Invalid matched audio control: {c['id']}")
    return "manifest_verified" if meta else "unverified_recordings"


def transcription_diagnostics(events,case,variant):
    references=caller_turns(case,variant)
    result=[]
    for i,ref in enumerate(references):
        texts=[r["event"].get("user_transcription_event",{}).get("user_transcript","")
               for r in events if r["turn"]==i and r["event"].get("type")=="user_transcript"]
        if texts:
            hyp=" ".join(texts)
            result.append({"turn":i,"reference":ref,"hypothesis":hyp,"surface_wer":wer(ref,hyp)})
    return result



def transcribe(cases,audio_dir,out,model):
    """Diagnostic ASR benchmark; no LLM/task-success claims."""
    provenance=preflight(cases,audio_dir)
    out.mkdir(parents=True,exist_ok=True)
    cache=out/".asr_cache"; cache.mkdir(exist_ok=True)
    rows=[]
    for c in cases:
        for v in VARIANTS:
            for i,ref in enumerate(caller_turns(c,v)):
                audio=(audio_dir/c["id"]/v/f"{i}.wav").read_bytes()
                h=api.sha(audio); key=api.sha((model+":"+h).encode())
                path=cache/(key+".json")
                if path.exists():
                    result=json.loads(path.read_text())
                else:
                    start=time.monotonic()
                    hyp=api.scribe(audio,model)
                    result={"hypothesis":hyp,"seconds":round(time.monotonic()-start,3)}
                    path.write_text(json.dumps(result,ensure_ascii=False))
                rows.append(dict(case_id=c["id"],variant=v,domain=c["domain"],turn=i,
                    audio_sha256=h,reference=ref,surface_wer=wer(ref,result["hypothesis"]),**result))
    # Switch-turn WER avoids diluting the measured intervention by shared utterances.
    stats={v:sum(r["surface_wer"] for r in rows if r["variant"]==v and r["turn"]==1)/len(cases) for v in VARIANTS}
    report={"provider":"ElevenLabs Scribe","model":model,"audio_provenance":provenance,
        "cases":len(cases),"switch_turn_mean_surface_wer":stats,"runs":rows}
    target=out/"asr.json"; target.write_text(json.dumps(report,ensure_ascii=False,indent=2))
    return target,stats


def tool_config():
    return {"tool_config":{"type":"client","name":TOOL,
        "description":"Submit the final internal task handoff as a JSON object encoded as a string, only after the caller explicitly asks you to submit. This does not perform external actions.",
        "expects_response":True,"parameters":{"type":"object","required":["record_json"],
            "properties":{"record_json":{"type":"string","description":"A single valid JSON object with exactly the fields from your task instructions."}}}}}


def agent_config(domain,spec,tool_id,voice):
    prompt=make_prompt(spec)
    prompt=prompt.replace("Return only one JSON object with exactly these fields:", "For the final tool call provide a JSON object with exactly these fields:")
    prompt += ("\nYou are speaking directly with the caller. They will give initial information, then a correction "
               "or qualification, then explicitly ask you to submit. After the first two turns, acknowledge "
               "briefly in English and ask whether there is anything else. Do not submit prematurely or "
               "invent missing information. Listen to all languages without asking the caller to translate. "
               f"Only when the caller says to submit the handoff, call {TOOL} exactly once with the JSON "
               "record, including nulls where permitted. Do not perform real-world actions.")
    return {"name":"Polyglot benchmark - "+domain,"conversation_config":{
       "agent":{"first_message":"","language":"en",
                "prompt":{"prompt":prompt,"tool_ids":[tool_id]}},
       "asr":{"user_input_audio_format":"pcm_16000"},
       "tts":{"voice_id":voice,"agent_output_audio_format":"pcm_16000"},
       "conversation":{"client_events":EVENTS},
       "language_presets":{lang:{"overrides":{}} for lang in ("ar","fr","pl")}},
       "platform_settings":{"auth":{"enable_auth":True}}}


def provision(path, domains, voice):
    # Local resource IDs are reusable; never create an agent per trial.
    config=json.loads(path.read_text()) if path.exists() else {"agents":{}}
    if not config.get("tool_id"):
        config["tool_id"]=get_json("/v1/convai/tools",tool_config())["id"]
        path.parent.mkdir(parents=True,exist_ok=True); path.write_text(json.dumps(config,indent=2))
    for domain,spec in domains.items():
        if domain not in config["agents"]:
            cfg=agent_config(domain,spec,config["tool_id"],voice)
            agent=get_json("/v1/convai/agents/create",cfg)
            config["agents"][domain]=agent["agent_id"]
            path.write_text(json.dumps(config,indent=2))
            print("Created authenticated benchmark agent:",domain,flush=True)
    return config


def get_pcm(data):
    verify(data)
    with wave.open(io.BytesIO(data),"rb") as w: return w.readframes(w.getnframes())


def parse_submission(call):
    try:
        obj=api.parse(call["parameters"]["record_json"])
        return obj
    except (KeyError,ValueError,TypeError): return {}


def evaluate_submissions(calls,case,spec,targets=None):
    final=[c for c in calls if c["turn"]==2 and c.get("tool_name")==TOOL]
    early=[c for c in calls if c["turn"]!=2]
    pred=parse_submission(final[0]) if len(final)==1 else {}
    result=score(pred,case["expected"],spec)
    if early or len(final)!=1 or len(calls)!=1:
        result["critical_failures"].append("submission_protocol")
        result["all_pass"]=False; result["gated_score"]=0
    result.update(target_metrics(case["id"],result["checks"],targets))
    if "submission_protocol" in result["critical_failures"]:
        result.update(target_score=0.0,target_pass=False,action_correct=False)
    return pred,result


async def replay(agent_id,files,timeout=35,debug_path=None):
    import websockets
    signed=get_json("/v1/convai/conversation/get-signed-url?agent_id="+quote(agent_id))["signed_url"]
    events=[]; submissions=[]; output=[]; metadata=None
    stage=-1; complete=asyncio.Event(); initialized=asyncio.Event(); responded=asyncio.Event()
    current_user_id=None; current_response_id=None; completed_ids=set()
    audio_first=None; audio_last=None; audio_bytes=0
    async with websockets.connect(signed,max_size=8*1024*1024,open_timeout=20) as ws:
        async def receiver():
            nonlocal metadata,current_user_id,current_response_id,audio_first,audio_last,audio_bytes
            async for message in ws:
                event=json.loads(message); kind=event.get("type")
                if kind=="ping":
                    await ws.send(json.dumps({"type":"pong","event_id":event["ping_event"]["event_id"]}))
                    continue
                if kind=="conversation_initiation_metadata":
                    metadata=event.get("conversation_initiation_metadata_event",{})
                    initialized.set()
                if kind=="audio":
                    chunk=event.get("audio_event",{}).get("audio_base_64")
                    if chunk:
                        pcm_chunk=base64.b64decode(chunk)
                        output.append(pcm_chunk)
                        now=time.monotonic()
                        if audio_first is None: audio_first=now
                        audio_last=now; audio_bytes+=len(pcm_chunk)
                    continue
                events.append({"turn":stage,"event":event})
                if kind=="client_tool_call":
                    call=dict(event["client_tool_call"],turn=stage)
                    submissions.append(call)
                    await ws.send(json.dumps({"type":"client_tool_result","tool_call_id":call["tool_call_id"],
                         "result":"Handoff received in the local sandbox.","is_error":False}))
                if kind=="user_transcript":
                    current_user_id=event.get("user_transcription_event",{}).get("event_id")
                if kind=="agent_response":
                    ident=event.get("agent_response_event",{}).get("event_id")
                    if stage==-1 or (current_user_id is not None and ident==current_user_id):
                        current_response_id=ident; responded.set()
                        if ident in completed_ids: complete.set()
                if kind=="agent_response_complete":
                    ident=event.get("agent_response_complete_event",{}).get("event_id")
                    completed_ids.add(ident)
                    if current_response_id is not None and ident==current_response_id:
                        complete.set()
        task=asyncio.create_task(receiver())
        try:
            await ws.send(json.dumps({"type":"conversation_initiation_client_data"}))
            await asyncio.wait_for(initialized.wait(),timeout)
            if metadata.get("user_input_audio_format")!="pcm_16000":
                raise RuntimeError("Unexpected input audio format")
            # Agents are caller-first (blank greeting), so there is no competing
            # agent audio while the initial caller utterance is streamed.
            await asyncio.sleep(0.3)
            for i,path in enumerate(files):
                stage=i; complete.clear(); responded.clear(); audio_start=len(output)
                current_user_id=None; current_response_id=None
                audio_first=None; audio_last=None; audio_bytes=0
                pcm=get_pcm(path.read_bytes())+b"\0"*(16000*2*2)
                for j in range(0,len(pcm),3200):
                    await ws.send(json.dumps({"user_audio_chunk":base64.b64encode(pcm[j:j+3200]).decode()}))
                    await asyncio.sleep(0.1)
                try: await asyncio.wait_for(responded.wait(),timeout)
                except asyncio.TimeoutError: raise RuntimeError(f"No matching agent response for turn {i}")
                # Completion events may arrive late when no playback acknowledgement is
                # available. Wait for the actual PCM playback duration and a quiet interval,
                # not an arbitrary gap that interrupts a spoken response.
                deadline=time.monotonic()+20
                while not complete.is_set():
                    now=time.monotonic()
                    if (audio_first is not None and audio_last is not None and
                        now-audio_last>=1.0 and now-audio_first>=audio_bytes/32000+0.6):
                        events.append({"turn":stage,"event":{"type":"replay_audio_drained","audio_seconds":round(audio_bytes/32000,3)}})
                        break
                    if now>=deadline:
                        events.append({"turn":stage,"event":{"type":"replay_completion_fallback"}})
                        break
                    await asyncio.sleep(.2)
        finally:
            if debug_path is not None:
                debug_path.write_text(json.dumps(events,ensure_ascii=False,indent=2))
            task.cancel()
            try: await task
            except asyncio.CancelledError: pass
    return metadata,events,submissions,b"".join(output)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case",action="append"); p.add_argument("--domain",action="append")
    p.add_argument("--variant",choices=VARIANTS,action="append",help="Replay only selected conditions (e.g. recover a failed call)")
    p.add_argument("--voice",default=DEFAULT_VOICE); p.add_argument("--tts-model",default="eleven_multilingual_v2")
    p.add_argument("--audio-dir",type=Path,default=ROOT/"eleven_audio")
    p.add_argument("--agent-config",type=Path,default=ROOT/"eleven_agents.local.json")
    p.add_argument("--output-dir",type=Path,default=ROOT/"results_eleven")
    p.add_argument("--synthesize",action="store_true"); p.add_argument("--run",action="store_true")
    p.add_argument("--transcribe",action="store_true",help="Run Scribe diagnostic independently of the voice agent")
    p.add_argument("--scribe-model",default="scribe_v2")
    args=p.parse_args()
    data=dataset(); cases=[c for c in data["cases"] if (not args.case or c["id"] in args.case)
                            and (not args.domain or c["domain"] in args.domain)]
    if not cases or (args.case and set(args.case)!={c["id"] for c in cases}): p.error("Unknown case selection")
    if not (args.synthesize or args.run or args.transcribe): p.error("Choose --synthesize, --transcribe and/or --run")
    if args.synthesize:
        manifest=synthesize(cases,args.audio_dir,args.voice,args.tts_model)
        print("Rendered/reused",len(manifest),"turn files",flush=True)
    if args.transcribe:
        target,stats=transcribe(cases,args.audio_dir,args.output_dir/"scribe",args.scribe_model)
        print("Scribe diagnostic:",target,stats,flush=True)
    if not args.run: return 0
    provenance=preflight(cases,args.audio_dir)
    domains={c["domain"]:data["domains"][c["domain"]] for c in cases}
    config=provision(args.agent_config,domains,args.voice)
    out=args.output_dir/uuid.uuid4().hex; out.mkdir(parents=True)
    (out/"manifest.json").write_text(json.dumps({"provider":"ElevenAgents","dataset_sha256":api.sha((ROOT/"dataset.json").read_bytes()),
        "cases":[c["id"] for c in cases],"variants":args.variant or list(VARIANTS),"audio_provenance":provenance,
        "audio_manifest_sha256":api.sha((args.audio_dir/"manifest.json").read_bytes()) if (args.audio_dir/"manifest.json").exists() else None,
        "voice_id":args.voice,"agent_config":config},indent=2))
    rows=[]
    for idx,c in enumerate(cases):
        for variant in VARIANTS if idx%2==0 else VARIANTS[::-1]:
            if args.variant and variant not in args.variant: continue
            folder=out/c["id"]/variant; folder.mkdir(parents=True)
            row={"case_id":c["id"],"variant":variant,"domain":c["domain"],"language_pair":c["language_pair"],"phenomenon":c["phenomenon"],"status":"ok"}
            try:
                paths=[args.audio_dir/c["id"]/variant/f"{i}.wav" for i in range(3)]
                row["audio_hashes"]=[api.sha(f.read_bytes()) for f in paths]
                start=time.monotonic()
                meta,events,calls,audio=asyncio.run(replay(config["agents"][c["domain"]],paths,debug_path=folder/"events.json"))
                pred,metrics=evaluate_submissions(calls,c,domains[c["domain"]])
                row.update(metrics,prediction=pred,expected=c["expected"],duration_s=round(time.monotonic()-start,2),
                           agent_id=config["agents"][c["domain"]],conversation_id=meta.get("conversation_id"),
                           asr_diagnostics=transcription_diagnostics(events,c,variant))
                (folder/"events.json").write_text(json.dumps(events,ensure_ascii=False,indent=2))
                (folder/"submissions.json").write_text(json.dumps(calls,ensure_ascii=False,indent=2))
                if audio and meta.get("agent_output_audio_format")=="pcm_16000":
                    (folder/"agent.wav").write_bytes(wav(audio))
            except Exception as e:
                # Errors count as incomplete coverage, not a fabricated score.
                row.update(status="technical_failure",error=f"{type(e).__name__}: {str(e).split('wss://')[0]}")
            rows.append(row); (out/"runs.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2))
            print(c["id"],variant,row["status"],row.get("all_pass"),row.get("error",""),flush=True)
    report=summarize(rows); report["switch_targets"]=paired_target_summary(rows); (out/"summary.json").write_text(json.dumps(report,indent=2))
    print("Results:",out,flush=True)
    return int(not any(r["status"]=="ok" for r in rows) if args.variant else not report["overall"]["complete_pairs"])


if __name__=="__main__": raise SystemExit(main())
