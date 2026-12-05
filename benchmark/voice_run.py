"""semantic multi-system voice benchmark on byte-identical caller audio.

Systems: the existing ElevenAgents cascade (ev.replay) and Gemini Live native
speech-to-speech models. Caller turns are [setup, switch[variant], finish];
turns 0 and 2 are byte-identical across variants, turn 1 is pairwise distinct.
"""
import argparse
import asyncio
import base64
import concurrent.futures as futures
import hashlib
import io
import json
import re
import time
import wave
from pathlib import Path

from benchmark import eleven_voice as ev
from benchmark import full_run as fr
from benchmark.run import dataset as base_dataset, score
from benchmark.targets import target_metrics
from benchmark.actions.audio import render, verify
from benchmark.revenue import eval as api

ROOT = Path(__file__).resolve().parent
TASKS = ROOT/"tasks"
SEMANTIC = TASKS/"semantic"
AUDIO = SEMANTIC/"audio"
RUNS = ROOT/"runs"/"semantic"
VARIANTS = ("english", "mixed", "intra", "native")
# english/mixed/intra share setup+finish text; native is a fully native dialogue
# whose switch turn is byte-identical to the mixed switch turn.
SHARED = ("english", "mixed", "intra")
TOOL_RESPONSE = "Handoff received in the local sandbox."
GEMINI_MODELS = ("gemini-3.8-live", "gemini-4-live", "gemini-3.1-flash-live-preview",
                 "gemini-2.5-flash-native-audio-latest")
REALTIME_MODELS = ("eleven_realtime_v1_mini", "eleven_realtime_v1_max")
REALTIME_LABELS = {"eleven_realtime_v1_mini": "eleven-realtime-v1-mini",
                   "eleven_realtime_v1_max": "eleven-realtime-v1-max"}
DEEPGRAM_THINK = {"type": "open_ai", "model": "gpt-4.1-mini"}
DEEPGRAM_VOICE = "aura-2-thalia-en"
FIDELITY_MODEL = "gemini-3.6-flash,gemini-3.5-flash,gemini-3.1-flash-lite"
DIGITS = re.compile(r"[0-9٠-٩۰-۹]+")

_gemini_key_cycle = None
_gemini_key_lock = None


def gemini_key():
    """Round-robin across GEMINI_API_KEYS (separate projects = separate quotas)."""
    global _gemini_key_cycle, _gemini_key_lock
    import itertools, os, threading
    if _gemini_key_lock is None: _gemini_key_lock = threading.Lock()
    with _gemini_key_lock:
        if _gemini_key_cycle is None:
            keys = [k.strip() for k in os.environ.get("GEMINI_API_KEYS", "").split(",") if k.strip()]
            _gemini_key_cycle = itertools.cycle(keys or [api.api_key("GEMINI_API_KEY")])
        return next(_gemini_key_cycle)


def gemini_key_count():
    import os
    keys = [k.strip() for k in os.environ.get("GEMINI_API_KEYS", "").split(",") if k.strip()]
    return max(len(keys), 1)


def task_dataset(path=SEMANTIC/"cases.json"):
    return json.loads(path.read_text())


def caller_turns(data, case, variant):
    if variant == "native":
        n = case["native"]
        return [n["setup"], n["switch"], n["finish"]]
    return [case["setup"], case["switch"][variant], data["finish"]]


def audit(data, variants=VARIANTS):
    ids = [c["id"] for c in data["cases"]]
    assert len(set(ids)) == len(ids)
    for c in data["cases"]:
        turns = {v: caller_turns(data, c, v) for v in variants}
        for v in variants:
            for i, t in enumerate(turns[v]):
                assert not re.search(r"[0-9]", t), (c["id"], v, i)
        shared = [v for v in variants if v != "native"]
        if shared:
            assert all(turns[shared[0]][i] == turns[v][i] for v in shared for i in (0, 2)), c["id"]
            assert len({turns[v][1] for v in shared}) == len(shared), c["id"]
        if "native" in variants:
            assert turns["native"][1] == c["switch"]["mixed"], c["id"]
            if "english" in variants:
                assert turns["native"][0] != turns["english"][0], c["id"]
                assert turns["native"][2] != turns["english"][2], c["id"]
        assert set(c["targets"]) <= set(c["expected"]), c["id"]
    return {"cases": len(data["cases"]),
            "dialogues": len(variants)*len(data["cases"]),
            "unique_caller_utterances": len({t for c in data["cases"] for v in variants
                                             for t in caller_turns(data, c, v)})}


def synthesize(data, out, voices=None, model="eleven_multilingual_v2", renderer=render):
    cache = out/".cache"; cache.mkdir(parents=True, exist_ok=True)
    manifest = []
    for c in data["cases"]:
        voice_key = c.get("voice")
        voice = (voices or {}).get(voice_key, {}).get("voice_id", ev.DEFAULT_VOICE)
        for variant in VARIANTS:
            for i, ref in enumerate(caller_turns(data, c, variant)):
                params = {"text": ref, "voice": voice, "model": model, "format": "pcm_16000",
                          "stability": 0.65, "similarity_boost": 0.75}
                key = hashlib.sha256(json.dumps(params, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
                source = cache/(key+".wav")
                if not source.exists():
                    rendered = fr.retry(lambda: renderer(ref, voice, model))
                    verify(rendered); source.write_bytes(rendered)
                blob = source.read_bytes(); duration = verify(blob)
                p = out/c["id"]/variant/f"{i}.wav"; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(blob)
                manifest.append({"case_id": c["id"], "variant": variant, "turn": i, "reference": ref,
                    "path": str(p.relative_to(out)), "sha256": api.sha(blob), "duration_s": duration,
                    "voice": voice, "voice_key": voice_key, "dialect": c.get("dialect"),
                    "model": model, "provenance": "synthetic"})
    path = out/"manifest.json"
    previous = json.loads(path.read_text()) if path.exists() else []
    keys = {(r["case_id"], r["variant"], r["turn"]) for r in manifest}
    combined = [r for r in previous if (r["case_id"], r["variant"], r["turn"]) not in keys]+manifest
    path.write_text(json.dumps(combined, ensure_ascii=False, indent=2)+"\n")
    return manifest


def preflight(data, out, variants=VARIANTS):
    entries = json.loads((out/"manifest.json").read_text()) if (out/"manifest.json").exists() else []
    meta = {(r["case_id"], r["variant"], r["turn"]): r for r in entries}
    for c in data["cases"]:
        hashes = []
        for variant in variants:
            row = []
            for i, ref in enumerate(caller_turns(data, c, variant)):
                blob = (out/c["id"]/variant/f"{i}.wav").read_bytes()
                verify(blob); h = api.sha(blob); row.append(h)
                if meta:
                    entry = meta.get((c["id"], variant, i))
                    if not entry or entry["sha256"] != h or entry["reference"] != ref:
                        raise ValueError(f"Manifest mismatch: {c['id']}/{variant}/{i}")
            hashes.append(row)
        h = dict(zip(variants, hashes))
        shared = [v for v in variants if v != "native"]
        if shared:
            if any(len({h[v][i] for v in shared}) != 1 for i in (0, 2)):
                raise ValueError(f"Shared turns differ across variants: {c['id']}")
            if len({h[v][1] for v in shared}) != len(shared):
                raise ValueError(f"Switch turns not distinct: {c['id']}")
        if "native" in h and "mixed" in h and h["native"][1] != h["mixed"][1]:
            raise ValueError(f"Native switch differs from mixed: {c['id']}")
        if "native" in h and "english" in h:
            if h["native"][0] == h["english"][0] or h["native"][2] == h["english"][2]:
                raise ValueError(f"Native shared turns match english: {c['id']}")
    return "manifest_verified" if meta else "unverified_recordings"


def normalize_value(rule, v):
    if v is None or rule is None: return v
    if rule in ("digits", "alnum"):
        s = v if isinstance(v, str) else str(v)
        return re.sub(r"[^0-9]", "", s) if rule == "digits" else re.sub(r"[^A-Za-z0-9]", "", s).upper()
    if rule == "date":
        s = str(v).strip()
        m = re.search(r"(?:\d{4}-)?(\d{2}-\d{2})", s)  # month-day only: no case states a year aloud
        return m[1] if m else s
    return v


def evaluate_submissions(calls, case, spec):
    # Like ev.evaluate_submissions, but applies the dataset's per-field
    # "normalize" rules to both prediction and expected before exact compare.
    norm = spec.get("normalize") or {}
    expected = dict(case["expected"])
    final = [c for c in calls if c["turn"] == 2 and c.get("tool_name") == ev.TOOL]
    early = [c for c in calls if c["turn"] != 2]
    pred = ev.parse_submission(final[0]) if len(final) == 1 else {}
    scored = {f: normalize_value(norm.get(f), v) for f, v in pred.items()}
    expected = {f: normalize_value(norm.get(f), v) for f, v in expected.items()}
    result = score(scored, expected, spec)
    if early or len(final) != 1 or len(calls) != 1:
        result["critical_failures"].append("submission_protocol")
        result["all_pass"] = False; result["gated_score"] = 0
    result.update(target_metrics(case["id"], result["checks"], case["targets"]))
    if "submission_protocol" in result["critical_failures"]:
        result.update(target_score=0.0, target_pass=False, action_correct=False)
    return pred, result


def domain_specs(data, fallback, cases):
    specs = data.get("domains") or {}
    return {c["domain"]: specs.get(c["domain"]) or fallback[c["domain"]] for c in cases}


def gemini_transcribe(blob, models=FIDELITY_MODEL):
    """Free-tier generate_content quotas are 20/day/model: rotate on 429."""
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=gemini_key())
    contents = [types.Content(role="user", parts=[
        types.Part(text="Transcribe this caller utterance verbatim in the original "
                        "language(s). Output only the transcript."),
        types.Part(inline_data=types.Blob(data=blob, mime_type="audio/wav"))])]
    last = None
    for model in models.split(","):
        for n in range(3):
            try:
                r = client.models.generate_content(model=model.strip(), contents=contents)
                return (r.text or "").strip()
            except Exception as e:
                last = e
                if "429" in str(e): break  # next model
                if n == 2: break
                time.sleep(2**n*2)
    raise last


def fidelity_check(data, audio_dir, model=FIDELITY_MODEL):
    """Gemini verbatim transcript of each switch-turn clip; digits compared."""
    manifest_path = audio_dir/"manifest.json"
    entries = json.loads(manifest_path.read_text())
    meta = {(r["case_id"], r["variant"], r["turn"]): r for r in entries}
    flagged = []
    for c in data["cases"]:
        for v in VARIANTS:
            p = audio_dir/c["id"]/v/"1.wav"
            hyp = gemini_transcribe(p.read_bytes(), model)
            ref = caller_turns(data, c, v)[1]
            entry = meta.get((c["id"], v, 1))
            if entry is not None: entry["tts_check_transcript"] = hyp
            if DIGITS.findall(hyp) != DIGITS.findall(ref):
                flagged.append({"case_id": c["id"], "variant": v,
                                "reference": ref, "transcript": hyp})
    manifest_path.write_text(json.dumps(entries, ensure_ascii=False, indent=2)+"\n")
    return flagged


def wav_bytes(pcm, rate):
    if not pcm or len(pcm) % 2: raise ValueError("Invalid PCM16 samples")
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        w.writeframes(pcm)
    return b.getvalue()


def transcripts(events):
    user, agent = {}, {}
    for r in events:
        e, t = r["event"], r["turn"]
        if e.get("type") == "user_transcript":
            txt = e.get("user_transcription_event", {}).get("user_transcript", "")
            if txt: user[t] = (user.get(t, "")+" "+txt).strip()
        if e.get("type") == "agent_response":
            txt = e.get("agent_response_event", {}).get("agent_response", "")
            if txt: agent[t] = (agent.get(t, "")+" "+txt).strip()
    return user, agent


async def elevenagents_replay(config, case, files, timeout=35):
    meta, events, calls, output = await ev.replay(config["agents"][case["domain"]], files, timeout=timeout)
    user, agent = transcripts(events)
    return {"events": events, "submissions": calls, "user_transcripts": user,
            "agent_text": agent, "output_audio": output, "output_rate": 16000,
            "conversation_id": (meta or {}).get("conversation_id")}


def provision_realtime(path, domains, realtime_model):
    # Local resource IDs are reusable; never create an agent per trial.
    config = json.loads(path.read_text()) if path.exists() else {"agents": {}}
    if config.get("realtime_model") not in (None, realtime_model):
        raise RuntimeError(f"{path} belongs to {config['realtime_model']}")
    config["realtime_model"] = realtime_model
    base = json.loads((ROOT/"eleven_agents.local.json").read_text())
    config["tool_id"] = base["tool_id"]
    for domain, spec in domains.items():
        if domain not in config["agents"]:
            cfg = ev.agent_config(domain, spec, config["tool_id"], ev.DEFAULT_VOICE)
            cfg["conversation_config"]["realtime_model"] = realtime_model
            config["agents"][domain] = ev.get_json("/v1/convai/agents/create", cfg)["agent_id"]
            fr.dump(path, config)
            print("Created realtime benchmark agent:", domain, flush=True)
    return config


def config_snapshot(config, domains):
    out = {}
    for domain in domains:
        a = fr.retry(lambda d=domain: ev.get_json("/v1/convai/agents/"+config["agents"][d]))
        d = a["conversation_config"]
        out[domain] = {"asr": d.get("asr"), "llm": d["agent"]["prompt"].get("llm"),
            "realtime_model": d.get("realtime_model"),
            "agent_prompt_sha256": api.sha(d["agent"]["prompt"]["prompt"].encode()),
            "voice_id": d["tts"].get("voice_id"), "agent_tts_model": d["tts"].get("model_id"),
            "language_presets": sorted(d.get("language_presets", {})),
            "input_format": d.get("asr", {}).get("user_input_audio_format"),
            "output_format": d.get("tts", {}).get("agent_output_audio_format")}
    return out


def conversation_cost(conversation_id, delay=2):
    time.sleep(delay)
    try:
        d = fr.retry(lambda: ev.get_json("/v1/convai/conversations/"+conversation_id))
        return d.get("metadata", {}).get("cost")
    except Exception:
        return None


def gemini_prompt(spec):
    # The exact task instruction text the ElevenAgents prompt produces.
    return ev.agent_config("gemini", spec, "tool", "voice")[
        "conversation_config"]["agent"]["prompt"]["prompt"]


async def gemini_replay(model, prompt, files, timeout=45):
    from google import genai
    from google.genai import types
    tc = ev.tool_config()["tool_config"]
    config = types.LiveConnectConfig(
        response_modalities=[types.Modality.AUDIO],
        system_instruction=prompt,
        tools=[types.Tool(function_declarations=[types.FunctionDeclaration(
            name=tc["name"], description=tc["description"],
            parameters_json_schema=tc["parameters"])])],
        input_audio_transcription=types.AudioTranscriptionConfig(),
        output_audio_transcription=types.AudioTranscriptionConfig(),
        realtime_input_config=types.RealtimeInputConfig(
            automatic_activity_detection=types.AutomaticActivityDetection(disabled=True)))
    # Live API is not served on the SDK default api_version -> HTTP 404.
    client = genai.Client(api_key=gemini_key(),
                          http_options=types.HttpOptions(api_version="v1beta"))
    events, submissions, output = [], [], []
    user, agent, out_rate = {}, {}, None
    async with client.aio.live.connect(model=model, config=config) as session:
        for i, path in enumerate(files):
            pcm = ev.get_pcm(path.read_bytes())
            await session.send_realtime_input(activity_start=types.ActivityStart())
            for j in range(0, len(pcm), 3200):
                await session.send_realtime_input(
                    audio=types.Blob(data=pcm[j:j+3200], mime_type="audio/pcm;rate=16000"))
            await session.send_realtime_input(activity_end=types.ActivityEnd())
            stream = session.receive()
            try:
                while True:
                    msg = await asyncio.wait_for(anext(stream), timeout)
                    events.append({"turn": i, "event": msg.model_dump(mode="json", exclude_none=True)})
                    sc = msg.server_content
                    if sc:
                        if sc.input_transcription and sc.input_transcription.text:
                            user[i] = user.get(i, "")+sc.input_transcription.text
                        if sc.output_transcription and sc.output_transcription.text:
                            agent[i] = agent.get(i, "")+sc.output_transcription.text
                        if sc.model_turn:
                            for part in sc.model_turn.parts or []:
                                blob = part.inline_data
                                if blob and blob.data:
                                    output.append(blob.data)
                                    m = re.search(r"rate=(\d+)", blob.mime_type or "")
                                    if m: out_rate = int(m[1])
                    if msg.tool_call:
                        responses = []
                        for fc in msg.tool_call.function_calls or []:
                            submissions.append({"turn": i, "tool_name": fc.name,
                                "tool_call_id": fc.id, "parameters": dict(fc.args or {})})
                            responses.append(types.FunctionResponse(id=fc.id, name=fc.name,
                                response={"result": TOOL_RESPONSE}))
                        if responses:
                            await session.send_tool_response(function_responses=responses)
            except StopAsyncIteration:
                pass
    return {"events": events, "submissions": submissions, "user_transcripts": user,
            "agent_text": agent, "output_audio": b"".join(output), "output_rate": out_rate}


OPENAI_MODEL = "gpt-realtime-2.1"
OPENAI_RATE = 24000
OPENAI_VOICE = "marin"


def resample_16k_to_24k(pcm):
    import numpy as np
    x = np.frombuffer(pcm, dtype="<i2").astype("float64")
    pos = np.arange(len(x)*3//2)*(2/3)
    return np.interp(pos, np.arange(len(x)), x).round().clip(-32768, 32767).astype("<i2").tobytes()


def openai_connect(model):
    import websockets
    return websockets.connect(f"wss://api.openai.com/v1/realtime?model={model}",
        additional_headers={"Authorization": "Bearer "+api.api_key("OPENAI_API_KEY")},
        max_size=16*1024*1024, open_timeout=20)


def openai_session_update(prompt, tools):
    pcm = {"type": "audio/pcm", "rate": OPENAI_RATE}
    return {"type": "session.update", "session": {
        "type": "realtime", "instructions": prompt, "output_modalities": ["audio"],
        "audio": {"input": {"format": pcm, "turn_detection": None,
                            "transcription": {"model": "gpt-4o-transcribe"}},
                  "output": {"format": pcm, "voice": OPENAI_VOICE}},
        "tools": [{"type": "function", "name": t["name"], "description": t["description"],
                   "parameters": t["parameters"]} for t in tools],
        "tool_choice": "auto"}}


async def openai_session(model, prompt, files, tools, respond, timeout=45, connect=None):
    """Replay caller WAV turns into an OpenAI Realtime session: server VAD off, commit + response.create per
    turn, function calls recorded with their turn index and answered via function_call_output."""
    connect = connect or openai_connect
    events, calls, output, user, agent, turn_of = [], [], [], {}, {}, {}
    async with connect(model) as ws:
        async def send(msg): await ws.send(json.dumps(msg, ensure_ascii=False))
        await send(openai_session_update(prompt, tools))
        async def handle(i, raw):
            msg = json.loads(raw); kind = msg.get("type")
            logged = {k: v for k, v in msg.items() if k != "delta"} if kind == "response.output_audio.delta" else msg
            events.append({"turn": i, "event": logged})
            if kind == "error":
                raise RuntimeError("OpenAI Realtime error: "+json.dumps(msg.get("error"))[:400])
            if kind == "input_audio_buffer.committed": turn_of[msg.get("item_id")] = i
            elif kind == "conversation.item.input_audio_transcription.completed":
                t = turn_of.get(msg.get("item_id"), i)
                user[t] = (user.get(t, "")+" "+msg.get("transcript", "")).strip()
            elif kind == "response.output_audio_transcript.done":
                agent[i] = (agent.get(i, "")+" "+msg.get("transcript", "")).strip()
            elif kind == "response.output_audio.delta": output.append(base64.b64decode(msg["delta"]))
            elif kind == "response.done":
                resp = msg.get("response") or {}
                if resp.get("status") == "failed":
                    raise RuntimeError("OpenAI Realtime response failed: "+json.dumps(resp.get("status_details"))[:400])
                followup = False
                for item in resp.get("output") or []:
                    if item.get("type") != "function_call": continue
                    try: args = json.loads(item.get("arguments") or "{}")
                    except ValueError: args = {"invalid_arguments": item.get("arguments")}
                    calls.append({"turn": i, "tool_name": item.get("name"), "tool_call_id": item.get("call_id"),
                                  "parameters": args})
                    await send({"type": "conversation.item.create", "item": {"type": "function_call_output",
                        "call_id": item.get("call_id"), "output": json.dumps({"result": respond(item.get("name"), args, i)})}})
                    followup = True
                if followup: await send({"type": "response.create"})
                return 1 if followup else 0
            return None
        for i, path in enumerate(files):
            pcm24 = resample_16k_to_24k(ev.get_pcm(path.read_bytes()))
            for j in range(0, len(pcm24), 4800):
                await send({"type": "input_audio_buffer.append",
                            "audio": base64.b64encode(pcm24[j:j+4800]).decode("ascii")})
            await send({"type": "input_audio_buffer.commit"})
            await send({"type": "response.create"})
            expected = 1
            while expected:
                outcome = await handle(i, await asyncio.wait_for(ws.recv(), timeout))
                if outcome is not None: expected += outcome-1
            end = time.monotonic()+2
            while i not in user and time.monotonic() < end:
                try: await handle(i, await asyncio.wait_for(ws.recv(), .5))
                except asyncio.TimeoutError: pass
    return {"events": events, "calls": calls, "user_transcripts": user, "agent_text": agent,
            "output_audio": b"".join(output), "output_rate": OPENAI_RATE}


async def openai_replay(model, prompt, files, connect=None):
    tc = ev.tool_config()["tool_config"]
    res = await openai_session(model, prompt, files, [tc], lambda *_: TOOL_RESPONSE, connect=connect)
    return {"events": res["events"], "submissions": res["calls"], "user_transcripts": res["user_transcripts"],
            "agent_text": res["agent_text"], "output_audio": res["output_audio"], "output_rate": res["output_rate"]}


async def deepgram_replay(prompt, files, timeout=45):
    import websockets
    stage = [-1]; last_event = [time.monotonic()]; func_done = [None]
    events, submissions, output = [], [], []
    user, agent = {}, {}
    async with websockets.connect("wss://agent.deepgram.com/v1/agent/converse",
            additional_headers={"Authorization": "Token "+api.api_key("DEEPGRAM_API_KEY")},
            max_size=8*1024*1024) as ws:
        done = asyncio.Event()
        async def receiver():
            async for raw in ws:
                last_event[0] = time.monotonic()
                if isinstance(raw, (bytes, bytearray)):
                    output.append(bytes(raw)); continue
                msg = json.loads(raw); kind = msg.get("type")
                events.append({"turn": stage[0], "event": msg})
                if kind == "Error":
                    raise RuntimeError("Deepgram error: "+json.dumps(msg)[:400])
                if kind == "ConversationText":
                    txt = msg.get("content", "")
                    if not txt: continue
                    if msg.get("role") == "user":
                        user[stage[0]] = (user.get(stage[0], "")+" "+txt).strip()
                    else:
                        agent[stage[0]] = (agent.get(stage[0], "")+" "+txt).strip()
                if kind == "FunctionCallRequest":
                    for fc in msg.get("functions", []):
                        if not fc.get("client_side"): continue
                        submissions.append({"turn": stage[0], "tool_name": fc.get("name"),
                            "tool_call_id": fc.get("id"),
                            "parameters": json.loads(fc.get("arguments") or "{}")})
                        await ws.send(json.dumps({"type": "FunctionCallResponse",
                            "id": fc.get("id"), "name": fc.get("name"),
                            "content": TOOL_RESPONSE}))
                        func_done[0] = time.monotonic()
                if kind == "AgentAudioDone":
                    done.set()
        task = asyncio.create_task(receiver())
        try:
            tc = ev.tool_config()["tool_config"]
            await ws.send(json.dumps({"type": "Settings",
                "audio": {"input": {"encoding": "linear16", "sample_rate": 16000},
                          "output": {"encoding": "linear16", "sample_rate": 16000}},
                "agent": {
                    "listen": {"provider": {"type": "deepgram", "model": "nova-3", "language": "multi"}},
                    "think": {"provider": dict(DEEPGRAM_THINK), "prompt": prompt,
                              # defer_until_eot: dispatch once after turn confirmation;
                              # speculative+confirmed double-dispatch would read as a
                              # duplicate submission under the protocol check.
                              "functions": [{"name": tc["name"], "description": tc["description"],
                                             "parameters": tc["parameters"],
                                             "defer_until_eot": True}]},
                    "speak": {"provider": {"type": "deepgram", "model": DEEPGRAM_VOICE}}}}))
            for i, path in enumerate(files):
                stage[0] = i; done.clear(); func_done[0] = None
                pcm = ev.get_pcm(path.read_bytes())+b"\0"*(16000*2*2)
                for j in range(0, len(pcm), 3200):
                    await ws.send(pcm[j:j+3200]); await asyncio.sleep(0.1)
                deadline = time.monotonic()+timeout
                silence = b"\0"*3200
                while not done.is_set():
                    now = time.monotonic()
                    if func_done[0] is not None and i == len(files)-1 and now-func_done[0] >= 12:
                        events.append({"turn": i, "event": {"type": "replay_completion_fallback"}})
                        break
                    if now >= deadline:
                        raise RuntimeError(f"No agent turn end for turn {i}")
                    # Keep the realtime socket fed or the server closes it
                    # ("waited too long for a websocket message").
                    await ws.send(silence)
                    await asyncio.sleep(.1)
        finally:
            task.cancel()
            try: await task
            except asyncio.CancelledError: pass
    return {"events": events, "submissions": submissions, "user_transcripts": user,
            "agent_text": agent, "output_audio": b"".join(output), "output_rate": 16000}


async def text_replay(model, prompt, turns, timeout=45):
    """Non-voice attribution control: gold caller texts through the same Live
    model and tool surface (text input instead of audio)."""
    from google import genai
    from google.genai import types
    tc = ev.tool_config()["tool_config"]
    config = types.LiveConnectConfig(
        response_modalities=[types.Modality.AUDIO],
        system_instruction=prompt,
        tools=[types.Tool(function_declarations=[types.FunctionDeclaration(
            name=tc["name"], description=tc["description"],
            parameters_json_schema=tc["parameters"])])],
        input_audio_transcription=types.AudioTranscriptionConfig(),
        output_audio_transcription=types.AudioTranscriptionConfig())
    client = genai.Client(api_key=gemini_key(),
                          http_options=types.HttpOptions(api_version="v1beta"))
    events, submissions, agent, output = [], [], {}, []
    async with client.aio.live.connect(model=model, config=config) as session:
        for i, text in enumerate(turns):
            events.append({"turn": i, "event": {"type": "user_text", "text": text}})
            await session.send_client_content(turns=types.Content(
                role="user", parts=[types.Part(text=text)]), turn_complete=True)
            stream = session.receive()
            try:
                while True:
                    msg = await asyncio.wait_for(anext(stream), timeout)
                    events.append({"turn": i, "event": msg.model_dump(mode="json", exclude_none=True)})
                    sc = msg.server_content
                    if sc:
                        if sc.output_transcription and sc.output_transcription.text:
                            agent[i] = agent.get(i, "")+sc.output_transcription.text
                        if sc.model_turn:
                            for part in sc.model_turn.parts or []:
                                blob = part.inline_data
                                if blob and blob.data: output.append(blob.data)
                    if msg.tool_call:
                        responses = []
                        for fc in msg.tool_call.function_calls or []:
                            submissions.append({"turn": i, "tool_name": fc.name,
                                "tool_call_id": fc.id, "parameters": dict(fc.args or {})})
                            responses.append(types.FunctionResponse(id=fc.id, name=fc.name,
                                response={"result": TOOL_RESPONSE}))
                        if responses:
                            await session.send_tool_response(function_responses=responses)
            except StopAsyncIteration:
                pass
    return {"events": events, "submissions": submissions,
            "user_transcripts": {i: t for i, t in enumerate(turns)},
            "agent_text": agent, "output_audio": b"".join(output), "output_rate": 24000}


def execute(data, case, variant, system, spec, audio, out, attempts):
    folder = out/"calls"/case["id"]/variant
    folder.mkdir(parents=True, exist_ok=True)
    result_path = folder/"score.json"
    if result_path.exists():
        prior = json.loads(result_path.read_text())
        if prior["status"] == "ok": return prior
    paths = [audio/case["id"]/variant/f"{i}.wav" for i in range(3)]
    row = {"case_id": case["id"], "variant": variant, "domain": case["domain"],
           "language_pair": case["language_pair"], "dialect": case.get("dialect"),
           "phenomena": case["phenomena"],
           "audio_hashes": [api.sha(f.read_bytes()) for f in paths if f.exists()]}
    errors = json.loads(result_path.read_text()).get("technical_attempts", []) if result_path.exists() else []
    for attempt in range(attempts):
        start = time.monotonic()
        try:
            result = asyncio.run(system["replay"](case, variant, paths))
            calls = result["submissions"]
            pred, metrics = evaluate_submissions(calls, case, spec)
            row.update(status="ok", **metrics, prediction=pred, expected=case["expected"],
                duration_s=round(time.monotonic()-start, 2),
                user_transcripts=result["user_transcripts"], agent_text=result["agent_text"],
                technical_attempts=errors)
            fr.dump(folder/"events.json", result["events"])
            fr.dump(folder/"submissions.json", calls)
            if result["output_audio"]:
                (folder/"agent.wav").write_bytes(wav_bytes(result["output_audio"], result["output_rate"] or 24000))
            if system.get("cost_lookup") and result.get("conversation_id"):
                row["credits"] = conversation_cost(result["conversation_id"])
            fr.dump(result_path, row)
            return row
        except Exception as e:
            errors.append({"type": type(e).__name__, "message": str(e).split("wss://")[0][:500],
                           "duration_s": round(time.monotonic()-start, 2)})
            row.update(status="technical_failure", technical_attempts=errors)
            fr.dump(result_path, row)
            if attempt+1 < attempts: time.sleep(3*2**attempt)
    return row


def build_system(args, domains, data):
    if args.system == "elevenagents":
        if args.realtime_model:
            config = provision_realtime(args.voice_agents, domains, args.realtime_model)
            label = REALTIME_LABELS[args.realtime_model]
            provider = "ElevenRealtime"
        else:
            config = json.loads(args.agents.read_text())
            provider = "ElevenAgents"
        snapshot = config_snapshot(config, domains)
        if not args.realtime_model:
            label = "elevenagents-cascade-"+(next(iter(snapshot.values()))["llm"] or "default")
        def replay(case, variant, paths):
            return elevenagents_replay(config, case, paths)
        return {"label": label, "replay": replay, "cost_lookup": True,
                "info": {"provider": provider, "realtime_model": args.realtime_model,
                         "config_snapshot": snapshot}}
    prompts = {d: gemini_prompt(spec) for d, spec in domains.items()}
    if args.system == "deepgram-agent":
        model = args.model or DEEPGRAM_THINK["model"]
        think = dict(DEEPGRAM_THINK, model=model)
        def replay(case, variant, paths):
            return deepgram_replay(prompts[case["domain"]], paths)
        return {"label": "deepgram-agent-"+model, "replay": replay,
                "info": {"provider": "DeepgramAgent", "think_provider": think,
                         "listen": "deepgram/nova-3/multi", "speak": DEEPGRAM_VOICE,
                         "prompt_sha256": {d: api.sha(p.encode()) for d, p in prompts.items()}}}
    if args.system == "openai-realtime":
        model = args.model or OPENAI_MODEL
        def replay(case, variant, paths):
            return openai_replay(model, prompts[case["domain"]], paths)
        return {"label": "openai-realtime-"+model, "replay": replay,
                "info": {"provider": "OpenAIRealtime", "model": model, "voice": OPENAI_VOICE,
                         "input": "pcm16 24 kHz, server VAD off, commit + response.create per turn",
                         "prompt_sha256": {d: api.sha(p.encode()) for d, p in prompts.items()}}}
    if args.system == "gemini-text":
        def replay(case, variant, paths):
            return text_replay(args.model, prompts[case["domain"]],
                               caller_turns(data, case, variant))
        return {"label": "text-control-"+args.model, "replay": replay,
                "info": {"provider": "GeminiTextControl", "model": args.model,
                         "prompt_sha256": {d: api.sha(p.encode()) for d, p in prompts.items()}}}
    def replay(case, variant, paths):
        return gemini_replay(args.model, prompts[case["domain"]], paths)
    return {"label": "gemini-live-"+args.model, "replay": replay,
            "info": {"provider": "GeminiLive", "model": args.model,
                     "prompt_sha256": {d: api.sha(p.encode()) for d, p in prompts.items()}}}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--synthesize", action="store_true")
    p.add_argument("--system", choices=["elevenagents", "gemini-live", "deepgram-agent", "gemini-text", "openai-realtime"])
    p.add_argument("--model")
    p.add_argument("--realtime-model", choices=REALTIME_MODELS)
    p.add_argument("--case", action="append"); p.add_argument("--variant", choices=VARIANTS, action="append")
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--attempts", type=int, default=2)
    p.add_argument("--trial", type=int, default=1,
                   help="Repeat index; trial 1 writes <out>/<system>/calls, N>1 <out>/<system>/trial-N/calls")
    p.add_argument("--min-credits", type=int, default=30000)
    p.add_argument("--fidelity-check", action="store_true",
                   help="Gemini verbatim transcript of switch-turn clips vs reference digits")
    p.add_argument("--fidelity-model", default=FIDELITY_MODEL)
    p.add_argument("--dataset", type=Path, default=SEMANTIC/"cases.json")
    p.add_argument("--audio-dir", type=Path)
    p.add_argument("--agents", type=Path, default=ROOT/"eleven_agents.local.json")
    p.add_argument("--hard-agents", type=Path, default=ROOT/"voice_agents.local.json")
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    args.audio_dir = args.audio_dir or args.dataset.parent/"audio"
    args.out = args.out or ROOT/"runs"/args.dataset.parent.name
    if not 1 <= args.workers <= 8: p.error("workers must be 1–8")
    data = task_dataset(args.dataset)
    variants = args.variant or list(VARIANTS)
    cases = [c for c in data["cases"] if not args.case or c["id"] in args.case]
    if not cases or (args.case and set(args.case) != {c["id"] for c in cases}):
        p.error("Unknown case selection")
    if args.synthesize:
        remaining = fr.credits()
        if remaining < args.min_credits:
            raise RuntimeError(f"Credit reserve reached: {remaining}")
        voices_path = args.dataset.parent/"voices.json"
        if not voices_path.exists():
            voices_path = SEMANTIC/"voices.json"
        voices = json.loads(voices_path.read_text()) if voices_path.exists() else {}
        manifest = synthesize(data, args.audio_dir, voices)
        print("Rendered/reused", len(manifest), "turn files; credits", fr.credits(), flush=True)
    if args.fidelity_check:
        flagged = fidelity_check(data, args.audio_dir, args.fidelity_model)
        print("TTS fidelity check:", len(flagged), "switch-turn clips flagged", flush=True)
        for f in flagged:
            print("FLAG", f["case_id"], f["variant"], "->", f["transcript"][:100], flush=True)
    if not args.system: return 0
    if args.realtime_model and args.system != "elevenagents":
        p.error("--realtime-model only applies to --system elevenagents")
    gemini_cap = 3*gemini_key_count()
    if args.system == "gemini-live":
        if args.model not in GEMINI_MODELS: p.error(f"--model must be one of {GEMINI_MODELS}")
        if args.workers > gemini_cap: p.error(f"Gemini free tier: keep workers <= {gemini_cap} (3 per key)")
        gemini_key()
    if args.system == "gemini-text":
        if not args.model: p.error("--model required for gemini-text")
        if args.workers > gemini_cap: p.error(f"Gemini free tier: keep workers <= {gemini_cap} (3 per key)")
        gemini_key()
    if args.system == "deepgram-agent":
        api.api_key("DEEPGRAM_API_KEY")
    if args.system == "openai-realtime":
        api.api_key("OPENAI_API_KEY")
    print("Dataset audit:", audit(data, variants), flush=True)
    provenance = "text_gold_input" if args.system == "gemini-text" else preflight(data, args.audio_dir, variants)
    base = base_dataset()
    domains = domain_specs(data, base["domains"], cases)
    if args.trial < 1: p.error("--trial must be >= 1")
    system = build_system(args, domains, data)
    out = args.out/system["label"]
    if args.trial > 1: out = out/f"trial-{args.trial}"
    out.mkdir(parents=True, exist_ok=True)
    fr.dump(out/"manifest.json", {"dataset": data.get("version", "polyglot"),
        "dataset_sha256": api.sha(args.dataset.read_bytes()), "audio_provenance": provenance,
        "cases": [c["id"] for c in cases], "variants": variants, **system["info"]})
    pending = [(c, VARIANTS[i % len(VARIANTS):]+VARIANTS[:i % len(VARIANTS)])
               for i, c in enumerate(cases)]
    def one(item):
        c, order = item
        for v in order:
            if v not in variants: continue
            r = execute(data, c, v, system, domains[c["domain"]], args.audio_dir, out, args.attempts)
            print(system["label"], c["id"], v, r["status"], "target", r.get("target_pass"), flush=True)
    for i in range(0, len(pending), args.workers):
        with futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
            list(pool.map(one, pending[i:i+args.workers]))
    rows = [json.loads(p.read_text()) for p in (out/"calls").glob("*/*/score.json")]
    ok = sum(r["status"] == "ok" for r in rows)
    print("Finished:", out, "coverage", ok, "/", len(variants)*len(cases), flush=True)
    return int(ok != len(variants)*len(cases))


if __name__ == "__main__": raise SystemExit(main())
