"""Replay multi-turn speech into a stateful CRM sandbox; no real CRM writes."""
import argparse
import json
import re
import unicodedata
import uuid
from pathlib import Path

from benchmark.revenue import eval as api
from .cases import build, VARIANTS
from .sandbox import Sandbox, POLICY
from .audio import verify

ROOT=Path(__file__).resolve().parent


def tokens(text):
    # Surface diagnostic only; semantic equivalence is judged by executed state.
    text=unicodedata.normalize("NFC",text).casefold()
    return re.findall(r"[^\W_]+",text,flags=re.UNICODE)


def wer(reference, hypothesis):
    a,b=tokens(reference),tokens(hypothesis)
    row=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        nxt=[i]
        for j,y in enumerate(b,1):
            nxt.append(min(nxt[-1]+1,row[j]+1,row[j-1]+(x!=y)))
        row=nxt
    return row[-1]/max(1,len(a))


def live(case, variant, args):
    sandbox=Sandbox(case)
    history=[{"type":"text","text":POLICY+"\nInitial CRM: "+json.dumps(sandbox.state)}]
    raw_turns=[]
    for i,text in enumerate(case["turns"][variant]):
        row={"turn":i}
        if args.mode=="text":
            history.append({"type":"text","text":"Customer: "+text})
        else:
            audio=(args.audio_dir/case["id"]/variant/f"{i}.wav").read_bytes()
            verify(audio)
            row["audio_sha256"]=api.sha(audio)
            if args.mode=="native":
                history.extend([{"type":"text","text":"Next customer turn:"},api.wav_part(audio)])
            else:
                transcript=api.scribe(audio,args.scribe_model)
                row.update(asr_transcript=transcript,surface_wer=wer(text,transcript))
                history.append({"type":"text","text":"Customer: "+transcript})
        payload=history if args.mode=="native" else "\n".join(p["text"] for p in history)
        raw, details=api.chat(args.model,payload,audio=args.mode=="native")
        row.update(raw=raw,**details)
        try:
            action=api.parse(raw or "")
        except (ValueError,TypeError): action=None
        result=sandbox.execute(action,turn=i)
        raw_turns.append(row)
        history.append({"type":"text","text":"Your action: "+json.dumps(action)+"\nTool result: "+json.dumps(result)})
    return dict(case_id=case["id"],variant=variant,language_pair=case["language_pair"],
                phenomenon=case["phenomenon"],status="ok",turns=raw_turns,**sandbox.grade(case))


def summarize(rows):
    pairs={}
    for r in rows: pairs.setdefault((r["case_id"],r.get("trial",1)),{})[r["variant"]]=r
    complete=[p for p in pairs.values() if all(v in p and p[v]["status"]=="ok" for v in VARIANTS)]
    result={"attempted":len(rows),"technical_failures":sum(r["status"]!="ok" for r in rows),
            "complete_triplets":len(complete),"pass_rate":{},"paired_drop":{}}
    for v in VARIANTS:
        result["pass_rate"][v]=sum(p[v]["all_pass"] for p in complete)/len(complete) if complete else None
        if v!="english":
            result["paired_drop"][v]=sum(int(p["english"]["all_pass"])-int(p[v]["all_pass"]) for p in complete)/len(complete) if complete else None
    return result


def breakdown(rows):
    out={"overall":summarize(rows)}
    for dim in ("language_pair","phenomenon"):
        keys=sorted({r[dim] for r in rows if dim in r})
        out["by_"+dim]={key:summarize([r for r in rows if r.get(dim)==key]) for key in keys}
    return out


def preflight(cases, audio_dir):
    manifest_path=audio_dir/"manifest.json"
    meta={}
    if manifest_path.exists():
        for r in json.loads(manifest_path.read_text()):
            meta[r["case_id"],r["variant"],r["turn"]]=r
    for c in cases:
        hashes=[]
        for v in VARIANTS:
            files=[(audio_dir/c["id"]/v/f"{i}.wav").read_bytes() for i in range(2)]
            for audio in files: verify(audio)
            hashes.append([api.sha(x) for x in files])
            if meta:
                for i,h in enumerate(hashes[-1]):
                    m=meta.get((c["id"],v,i))
                    if not m or m["sha256"]!=h or m["reference"]!=c["turns"][v][i]:
                        raise ValueError(f"{c['id']}/{v}/{i}: does not match audio manifest")
        if len({h[0] for h in hashes})!=1: raise ValueError(f"{c['id']}: shared input must be identical across conditions")
        if len({h[1] for h in hashes})!=len(VARIANTS): raise ValueError(f"{c['id']}: final turns must differ")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mode",choices=["native","cascade","text"],required=True)
    p.add_argument("--model",required=True)
    p.add_argument("--case",action="append")
    p.add_argument("--audio-dir",type=Path,default=ROOT/"audio")
    p.add_argument("--output-dir",type=Path,default=ROOT/"results")
    p.add_argument("--scribe-model",default="scribe_v2")
    p.add_argument("--trials",type=int,default=1)
    args=p.parse_args()
    cases=[c for c in build() if not args.case or c["id"] in args.case]
    if not cases or (args.case and set(args.case)!={c["id"] for c in cases}): p.error("Unknown case")
    if not 1<=args.trials<=10: p.error("trials must be 1–10")
    if args.mode!="text": preflight(cases,args.audio_dir)
    api.api_key("OPENAI_API_KEY")
    if args.mode=="cascade": api.api_key("ELEVENLABS_API_KEY")
    folder=args.output_dir/uuid.uuid4().hex; folder.mkdir(parents=True)
    (folder/"manifest.json").write_text(json.dumps(dict(mode=args.mode,model=args.model,
        cases=[c["id"] for c in cases],cases_sha256=api.sha(json.dumps(cases,sort_keys=True).encode()),
        trials=args.trials,scribe_model=args.scribe_model,
        audio_provenance=("text_only" if args.mode=="text" else
            "manifest_present" if (args.audio_dir/"manifest.json").exists() else "unverified_recordings"),
        audio_manifest_sha256=(api.sha((args.audio_dir/"manifest.json").read_bytes())
            if args.mode!="text" and (args.audio_dir/"manifest.json").exists() else None)),indent=2))
    rows=[]
    for trial in range(1,args.trials+1):
        for j,c in enumerate(cases):
            offset=(j+trial-1)%len(VARIANTS)
            for v in VARIANTS[offset:]+VARIANTS[:offset]:
                try: row=live(c,v,args)
                except (OSError,ValueError,TypeError,KeyError,IndexError) as err:
                    row=dict(case_id=c["id"],variant=v,language_pair=c["language_pair"],phenomenon=c["phenomenon"],status="technical_failure",error=str(err))
                row["trial"]=trial
                rows.append(row)
                (folder/"runs.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2))
                print(c["id"],v,row["status"],row.get("all_pass"),flush=True)
    result=breakdown(rows)
    (folder/"summary.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
    return int(not result["overall"]["complete_triplets"])

if __name__=="__main__": raise SystemExit(main())
