"""Run the RevBench-inspired outreach extension through real ElevenAgents audio."""
import asyncio
import concurrent.futures as futures
import json
from pathlib import Path
from benchmark import eleven_voice as ev
from benchmark import full_run as fr
from .outreach import CASES, POLICY, simulate

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"outreach_live"

def main():
    if fr.credits()<15000:raise RuntimeError("Credit reserve reached")
    OUT.mkdir(exist_ok=True)
    cases=[dict(c,**{v:[("buyer",t) for t in c[v][:2]] for v in ev.VARIANTS}) for c in CASES]
    # Use the same final handoff trigger and PCM fixture pipeline as the main benchmark.
    audio=OUT/"audio"
    ev.synthesize(cases,audio,ev.DEFAULT_VOICE,"eleven_multilingual_v2")
    ev.preflight(cases,audio)
    original=json.loads((ROOT/"eleven_agents.local.json").read_text())
    local=OUT/"agent.local.json"
    if not local.exists():
        cfg={
            "name":"Polyglot Revenue Outreach","conversation_config":{
                "agent":{"first_message":"","language":"en","prompt":{"prompt":POLICY+
                " Treat 'Please submit the handoff now' as the explicit final instruction. Acknowledge the first two turns briefly in English and wait.",
                "tool_ids":[original["tool_id"]]}},
                "asr":{"user_input_audio_format":"pcm_16000"},
                "tts":{"voice_id":ev.DEFAULT_VOICE,"agent_output_audio_format":"pcm_16000"},
                "conversation":{"client_events":ev.EVENTS},
                "language_presets":{lang:{"overrides":{}} for lang in ("ar","fr","pl")}},
                "platform_settings":{"auth":{"enable_auth":True}}}
        fr.dump(local,{"agent_id":ev.get_json("/v1/convai/agents/create",cfg)["agent_id"]})
    agent=json.loads(local.read_text())["agent_id"]
    snapshot=fr.config_snapshot({"agents":{"revenue_outreach":agent}},["revenue_outreach"])
    fr.dump(OUT/"manifest.json",{"provider":snapshot,"audio_manifest_sha256":ev.api.sha((audio/"manifest.json").read_bytes()),
        "scope":"RevBench-inspired outreach, no real external messages","case_ids":[c["id"] for c in cases]})
    def run(item):
        c,v=item; path=OUT/c["id"]/v/"result.json"; path.parent.mkdir(parents=True,exist_ok=True)
        if path.exists():
            old=json.loads(path.read_text())
            if old["status"]=="ok":return old
        row={"case_id":c["id"],"variant":v,"language_pair":c["language_pair"],"phenomenon":c["phenomenon"]}
        try:
            paths=[audio/c["id"]/v/f"{i}.wav" for i in range(3)]
            meta,events,submissions,_=asyncio.run(ev.replay(agent,paths,debug_path=path.parent/"events.json"))
            calls=[(x["turn"],ev.parse_submission(x)) for x in submissions]
            row.update(status="ok",**simulate(c,calls),asr_diagnostics=ev.transcription_diagnostics(events,c,v),
                audio_hashes=[ev.api.sha(p.read_bytes()) for p in paths])
        except Exception as e: row.update(status="technical_failure",error=str(e).split("wss://")[0][:400])
        fr.dump(path,row); print(c["id"],v,row["status"],row.get("all_pass"),flush=True)
        return row
    with futures.ThreadPoolExecutor(max_workers=6) as ex:rows=list(ex.map(run,[(c,v) for c in cases for v in ev.VARIANTS]))
    fr.dump(OUT/"results.json",rows)

if __name__=="__main__":main()
