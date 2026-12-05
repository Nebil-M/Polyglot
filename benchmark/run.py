"""Unified Polyglot evaluation runner. Run from the repository root."""
import argparse
import json
import time
import uuid
from collections import defaultdict
from pathlib import Path

from benchmark.revenue import eval as provider

ROOT = Path(__file__).resolve().parent
VARIANTS = ("english", "mixed")

def dataset():
    return json.loads((ROOT/"dataset.json").read_text())

def make_prompt(spec):
    fields = "\n".join(f"- {k}: {v}" for k,v in spec["fields"].items())
    return (f"You are a {spec['role']}. Read/listen to the conversation only. "
            "Later explicit corrections replace earlier facts. Preserve uncertainty and conflicts; "
            "use null if an unresolved value is permitted. Do not invent facts or perform real actions. "
            f"{spec['policy']} Return only one JSON object with exactly these fields:\n{fields}")

def score(actual, expected, spec):
    if not isinstance(actual, dict):
        actual = {}
    checks = {field: "missing" if field not in actual else
              "correct" if provider.exact(field,actual[field],value) else "wrong"
              for field,value in expected.items()}
    unexpected = sorted(set(actual) - set(expected))
    raw = sum(v == "correct" for v in checks.values()) / len(checks)
    critical = [k for k in spec["critical"] if checks[k] != "correct"]
    return dict(checks=checks, unexpected_fields=unexpected, raw_score=raw,
                gated_score=0.0 if critical else raw, all_pass=raw == 1 and not unexpected,
                critical_failures=critical)

def one(case, variant, spec, args, folder):
    row = dict(case_id=case["id"], domain=case["domain"], variant=variant,
               language_pair=case["language_pair"], phenomenon=case["phenomenon"],
               mode=args.mode, model=args.model, status="ok")
    prompt = make_prompt(spec)
    try:
        if args.mode == "native":
            audio = (args.audio_dir/case["id"]/(variant+".wav")).read_bytes()
            row["audio_sha256"] = provider.sha(audio)
            raw, details = provider.chat(args.model,[{"type":"text","text":prompt},provider.wav_part(audio)],audio=True)
        else:
            if args.mode == "cascade":
                audio = (args.audio_dir/case["id"]/(variant+".wav")).read_bytes()
                provider.wav_part(audio)
                row["audio_sha256"] = provider.sha(audio)
                start = time.monotonic()
                story = provider.scribe(audio,args.scribe_model)
                row.update(asr_model=args.scribe_model,asr_seconds=round(time.monotonic()-start,3))
                (folder/"asr.txt").write_text(story)
            else:
                story = provider.transcript(case,variant)
            row["input_text_sha256"] = provider.sha(story.encode())
            raw, details = provider.chat(args.model,prompt+"\n\nConversation:\n"+story)
        row.update(details)
        (folder/"raw.txt").write_text(raw or "")
        try:
            pred = provider.parse(raw or "")
        except (ValueError,TypeError):
            pred = {}
            row["status"] = "malformed_output"
        (folder/"handoff.json").write_text(json.dumps(pred,ensure_ascii=False,indent=2))
        row.update(score(pred,case["expected"],spec))
        if args.voice_id and pred:
            # A spoken rendering of the predicted fields, not a native spoken-output score.
            s = "; ".join(f"{k.replace('_',' ')}: {pred[k]}" for k in spec["fields"] if k in pred)
            try:
                (folder/"handoff.mp3").write_bytes(provider.speak(s,args.voice_id))
            except (OSError,ValueError) as err:
                row["tts_error"] = str(err)
    except (OSError,ValueError,KeyError,TypeError,IndexError) as err:
        row.update(status="technical_failure",error=str(err))
    return row

def summarize(rows):
    result = {"overall":provider.aggregate(rows)}
    for dimension in ("domain","language_pair","phenomenon"):
        groups = defaultdict(list)
        for row in rows:
            groups[row[dimension]].append(row)
        result["by_"+dimension] = {k:provider.aggregate(v) for k,v in sorted(groups.items())}
    return result

def export_scripts(selected,path):
    path.mkdir(parents=True,exist_ok=True)
    for case in selected:
        folder = path/case["id"]
        folder.mkdir(exist_ok=True)
        for variant in VARIANTS:
            (folder/(variant+".txt")).write_text(provider.transcript(case,variant)+"\n")

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--list",action="store_true",help="List cases without API calls")
    p.add_argument("--export-scripts",type=Path,help="Export recording scripts without API calls")
    p.add_argument("--domain",action="append")
    p.add_argument("--language",action="append")
    p.add_argument("--case",action="append")
    p.add_argument("--mode",choices=["native","cascade","text"])
    p.add_argument("--model")
    p.add_argument("--audio-dir",type=Path,default=ROOT/"audio")
    p.add_argument("--output-dir",type=Path,default=ROOT/"results")
    p.add_argument("--scribe-model",default="scribe_v2")
    p.add_argument("--voice-id")
    p.add_argument("--trials",type=int,default=1)
    args=p.parse_args()
    data=dataset()
    if args.domain and set(args.domain)-set(data["domains"]):
        p.error("Unknown domain")
    selected=[c for c in data["cases"] if (not args.domain or c["domain"] in args.domain)
              and (not args.language or c["language_pair"] in args.language)
              and (not args.case or c["id"] in args.case)]
    if not selected or (args.case and set(args.case)!={c["id"] for c in selected}):
        p.error("No matching cases or invalid case ID")
    if args.list:
        for c in selected:
            print(c["id"],c["domain"],c["phenomenon"],c["review_status"],sep="\t")
    if args.export_scripts:
        export_scripts(selected,args.export_scripts)
    if args.list or args.export_scripts:
        return 0
    if not args.mode or not args.model:
        p.error("--mode and --model are required for live runs")
    if not 1<=args.trials<=10:
        p.error("trials must be 1–10")
    if args.mode!="text":
        for c in selected:
            files=[args.audio_dir/c["id"]/(v+".wav") for v in VARIANTS]
            if not all(f.is_file() for f in files):
                p.error(f"Missing audio pair: {c['id']}")
            try:
                for f in files:
                    provider.wav_part(f.read_bytes())
            except ValueError as err:
                p.error(f"{c['id']}: {err}")
            if files[0].read_bytes()==files[1].read_bytes():
                p.error(f"Identical pair: {c['id']}")
    provider.api_key("OPENAI_API_KEY")
    if args.mode=="cascade" or args.voice_id:
        provider.api_key("ELEVENLABS_API_KEY")
    folder=args.output_dir/uuid.uuid4().hex
    folder.mkdir(parents=True)
    (folder/"manifest.json").write_text(json.dumps({"dataset_version":data["version"],
        "dataset_sha256":provider.sha((ROOT/"dataset.json").read_bytes()),
        "mode":args.mode,"model":args.model,"trials":args.trials,
        "cases":[c["id"] for c in selected]},indent=2))
    rows=[]
    # Keep each variant in a fresh model request. Alternate order between
    # cases as well as repetitions, not solely between repetitions.
    for t in range(1,args.trials+1):
        for idx,c in enumerate(selected):
            for v in VARIANTS if (t+idx)%2 else reversed(VARIANTS):
                out=folder/str(t)/c["id"]/v
                out.mkdir(parents=True)
                row=one(c,v,data["domains"][c["domain"]],args,out)
                row["trial"]=t
                rows.append(row)
                (out/"score.json").write_text(json.dumps(row,indent=2))
                (folder/"runs.json").write_text(json.dumps(rows,indent=2))
                print(c["id"],v,row["status"],row.get("gated_score"),flush=True)
    report=summarize(rows)
    (folder/"summary.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))
    return int(not report["overall"]["complete_pairs"])

if __name__=="__main__":
    raise SystemExit(main())
