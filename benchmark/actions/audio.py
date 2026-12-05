"""Speech-first fixture renderer. Shared turns are synthesized once per voice/model."""
import argparse
import hashlib
import io
import json
import re
import wave
from pathlib import Path

from benchmark.revenue import eval as api
from .cases import build, VARIANTS

RATE=16000
ROOT=Path(__file__).resolve().parent


def wav(pcm):
    if not pcm or len(pcm)%2: raise ValueError("Invalid PCM16 samples")
    b=io.BytesIO()
    with wave.open(b,"wb") as w:
        w.setparams((1,2,RATE,0,"NONE","not compressed"))
        w.writeframes(pcm)
    return b.getvalue()


def verify(data):
    with wave.open(io.BytesIO(data),"rb") as w:
        if (w.getnchannels(),w.getsampwidth(),w.getframerate())!=(1,2,RATE):
            raise ValueError("Expected 16 kHz mono PCM16 WAV")
        frames=w.readframes(w.getnframes())
        if len(frames)!=2*w.getnframes() or not frames or not any(frames):
            raise ValueError("Missing, silent or truncated audio")
        return round(w.getnframes()/RATE,3)


def render(text,voice,model):
    if not re.fullmatch(r"[a-zA-Z0-9_-]+",voice): raise ValueError("Invalid voice ID")
    pcm=api.request(f"https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format=pcm_16000",
        json.dumps({"text":text,"model_id":model,"voice_settings":{"stability":0.65,"similarity_boost":0.75}}).encode(),
        {"xi-api-key":api.api_key("ELEVENLABS_API_KEY"),"Content-Type":"application/json"})
    return wav(pcm)


def make_audio(cases, out, voice, model, renderer=render):
    out.mkdir(parents=True,exist_ok=True)
    cache=out/".cache"; cache.mkdir(exist_ok=True)
    manifest=[]
    for c in cases:
        for variant in VARIANTS:
            for i, text in enumerate(c["turns"][variant]):
                params={"text":text,"voice_id":voice,"model_id":model,"format":"pcm_16000",
                        "stability":0.65,"similarity_boost":0.75}
                key=hashlib.sha256(json.dumps(params,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
                cached=cache/(key+".wav")
                if not cached.exists():
                    data=renderer(text,voice,model)
                    verify(data)
                    cached.write_bytes(data)
                data=cached.read_bytes()
                duration=verify(data)
                target=out/c["id"]/variant/f"{i}.wav"
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(data)
                manifest.append(dict(case_id=c["id"],variant=variant,turn=i,reference=text,
                    path=str(target.relative_to(out)),sha256=api.sha(data),duration_seconds=duration,
                    provenance="elevenlabs_synthetic",**params))
    (out/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n")
    return manifest


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case",action="append")
    p.add_argument("--voice-id",required=True)
    p.add_argument("--model",default="eleven_multilingual_v2")
    p.add_argument("--out",type=Path,default=ROOT/"audio")
    a=p.parse_args()
    cases=[c for c in build() if not a.case or c["id"] in a.case]
    if not cases or (a.case and set(a.case)!={c["id"] for c in cases}): p.error("Unknown case")
    api.api_key("ELEVENLABS_API_KEY")
    manifest=make_audio(cases,a.out,a.voice_id,a.model)
    print(f"{len(manifest)} turn files; {len({r['sha256'] for r in manifest})} unique audio hashes")

if __name__=="__main__": main()
