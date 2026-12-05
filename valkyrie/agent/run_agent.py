"""Polyglot-Hard v2 Valkyrie agent: stream the 3 caller WAVs into one live voice session
(Gemini Live or Deepgram Voice Agent) and save the tool calls. Self-contained; replay logic
vendored from benchmark/hard_run.py (gemini_replay / deepgram_replay)."""
import argparse, asyncio, io, json, os, re, sys, time, wave
from pathlib import Path

TOOL = "submit_polyglot_handoff"
TOOL_RESPONSE = "Handoff received in the local sandbox."
TC = {"name": TOOL, "description": "Submit the final internal task handoff as a JSON object encoded as a string, only after the caller explicitly asks you to submit. This does not perform external actions.",
      "parameters": {"type": "object", "required": ["record_json"], "properties": {"record_json": {"type": "string",
          "description": "A single valid JSON object with exactly the fields from your task instructions."}}}}
DEEPGRAM_VOICE = "aura-2-thalia-en"


def key(name):
    v = os.environ.get(name, "").strip()
    if not v: raise RuntimeError(f"{name} is not set")
    return v


def get_pcm(path):
    with wave.open(str(path), "rb") as w:
        assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, 16000), path
        return w.readframes(w.getnframes())


async def gemini_replay(model, prompt, files, timeout=45):
    from google import genai
    from google.genai import types
    config = types.LiveConnectConfig(
        response_modalities=[types.Modality.AUDIO], system_instruction=prompt,
        tools=[types.Tool(function_declarations=[types.FunctionDeclaration(
            name=TC["name"], description=TC["description"], parameters_json_schema=TC["parameters"])])],
        input_audio_transcription=types.AudioTranscriptionConfig(),
        output_audio_transcription=types.AudioTranscriptionConfig(),
        realtime_input_config=types.RealtimeInputConfig(
            automatic_activity_detection=types.AutomaticActivityDetection(disabled=True)))
    client = genai.Client(api_key=key("GEMINI_API_KEY"), http_options=types.HttpOptions(api_version="v1beta"))
    submissions, output, user, agent, rate = [], [], {}, {}, None
    async with client.aio.live.connect(model=model, config=config) as session:
        for i, path in enumerate(files):
            pcm = get_pcm(path)
            await session.send_realtime_input(activity_start=types.ActivityStart())
            for j in range(0, len(pcm), 3200):
                await session.send_realtime_input(audio=types.Blob(data=pcm[j:j+3200], mime_type="audio/pcm;rate=16000"))
            await session.send_realtime_input(activity_end=types.ActivityEnd())
            stream = session.receive()
            try:
                while True:
                    msg = await asyncio.wait_for(anext(stream), timeout)
                    sc = msg.server_content
                    if sc:
                        if sc.input_transcription and sc.input_transcription.text:
                            user[i] = user.get(i, "")+sc.input_transcription.text
                        if sc.output_transcription and sc.output_transcription.text:
                            agent[i] = agent.get(i, "")+sc.output_transcription.text
                        for part in (sc.model_turn.parts or []) if sc.model_turn else []:
                            if part.inline_data and part.inline_data.data:
                                output.append(part.inline_data.data)
                                m = re.search(r"rate=(\d+)", part.inline_data.mime_type or "")
                                if m: rate = int(m[1])
                    if msg.tool_call:
                        responses = []
                        for fc in msg.tool_call.function_calls or []:
                            submissions.append({"turn": i, "tool_name": fc.name, "tool_call_id": fc.id,
                                                "parameters": dict(fc.args or {})})
                            responses.append(types.FunctionResponse(id=fc.id, name=fc.name, response={"result": TOOL_RESPONSE}))
                        if responses: await session.send_tool_response(function_responses=responses)
            except StopAsyncIteration:
                pass
    return submissions, user, agent, b"".join(output), rate or 24000


async def deepgram_replay(think_model, prompt, files, timeout=45):
    import websockets
    stage, func_done = [-1], [None]
    submissions, output, user, agent = [], [], {}, {}
    async with websockets.connect("wss://agent.deepgram.com/v1/agent/converse",
            additional_headers={"Authorization": "Token "+key("DEEPGRAM_API_KEY")}, max_size=8*1024*1024) as ws:
        done = asyncio.Event()
        async def receiver():
            async for raw in ws:
                if isinstance(raw, (bytes, bytearray)): output.append(bytes(raw)); continue
                msg = json.loads(raw); kind = msg.get("type")
                if kind == "Error": raise RuntimeError("Deepgram error: "+json.dumps(msg)[:300])
                if kind == "ConversationText" and msg.get("content"):
                    d = user if msg.get("role") == "user" else agent
                    d[stage[0]] = (d.get(stage[0], "")+" "+msg["content"]).strip()
                if kind == "FunctionCallRequest":
                    for fc in msg.get("functions", []):
                        if not fc.get("client_side"): continue
                        submissions.append({"turn": stage[0], "tool_name": fc.get("name"), "tool_call_id": fc.get("id"),
                                            "parameters": json.loads(fc.get("arguments") or "{}")})
                        await ws.send(json.dumps({"type": "FunctionCallResponse", "id": fc.get("id"),
                                                  "name": fc.get("name"), "content": TOOL_RESPONSE}))
                        func_done[0] = time.monotonic()
                if kind == "AgentAudioDone": done.set()
        task = asyncio.create_task(receiver())
        try:
            await ws.send(json.dumps({"type": "Settings",
                "audio": {"input": {"encoding": "linear16", "sample_rate": 16000},
                          "output": {"encoding": "linear16", "sample_rate": 16000}},
                "agent": {"listen": {"provider": {"type": "deepgram", "model": "nova-3", "language": "multi"}},
                          "think": {"provider": {"type": "open_ai", "model": think_model}, "prompt": prompt,
                                    "functions": [dict(TC, defer_until_eot=True)]},
                          "speak": {"provider": {"type": "deepgram", "model": DEEPGRAM_VOICE}}}}))
            for i, path in enumerate(files):
                stage[0] = i; done.clear(); func_done[0] = None
                pcm = get_pcm(path)+b"\0"*(16000*2*2)
                for j in range(0, len(pcm), 3200):
                    await ws.send(pcm[j:j+3200]); await asyncio.sleep(0.1)
                deadline = time.monotonic()+timeout
                silence = b"\0"*3200
                while not done.is_set():
                    if task.done() and task.exception(): raise task.exception()
                    now = time.monotonic()
                    if func_done[0] is not None and i == len(files)-1 and now-func_done[0] >= 12: break
                    if now >= deadline: raise RuntimeError(f"No agent turn end for turn {i}")
                    # Keep the realtime socket fed or the server closes it
                    # ("waited too long for a websocket message").
                    await ws.send(silence)
                    await asyncio.sleep(.1)
        finally:
            task.cancel()
            try: await task
            except (asyncio.CancelledError, Exception): pass
    return submissions, user, agent, b"".join(output), 16000


def wav_bytes(pcm, rate):
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setparams((1, 2, rate, 0, "NONE", "not compressed")); w.writeframes(pcm)
    return b.getvalue()


def run(spec, task_dir, out, attempts=2):
    system, _, model = spec.partition(":")
    task = json.loads((task_dir/"task.json").read_text(encoding="utf-8"))
    files = [task_dir/f"{i}.wav" for i in range(3)]
    errors = []
    for n in range(attempts):
        try:
            if system == "gemini-live": res = asyncio.run(gemini_replay(model, task["prompt"], files))
            elif system == "deepgram": res = asyncio.run(deepgram_replay(model or "gpt-4.1-mini", task["prompt"], files))
            else: raise ValueError(f"unknown model spec {spec!r}; use gemini-live:<model> or deepgram:<model>")
            break
        except ValueError: raise
        except Exception as e:
            errors.append(f"{type(e).__name__}: {str(e).split('wss://')[0][:300]}")
            if n+1 == attempts: raise RuntimeError(errors[-1])
            time.sleep(5)
    subs, user, agent, audio, rate = res
    out.mkdir(parents=True, exist_ok=True)
    (out/"submissions.json").write_text(json.dumps(subs, ensure_ascii=False, indent=1), encoding="utf-8")
    (out/"transcripts.json").write_text(json.dumps({"system": spec, "case_id": task["case_id"], "variant": task["variant"],
        "user": user, "agent": agent, "retried_errors": errors}, ensure_ascii=False, indent=1), encoding="utf-8")
    if audio and len(audio) % 2 == 0: (out/"agent.wav").write_bytes(wav_bytes(audio, rate))
    return subs


def main():
    p = argparse.ArgumentParser()
    p.add_argument("problem_statement_path", type=Path); p.add_argument("task_id")
    p.add_argument("--model", required=True)
    p.add_argument("--task-dir", type=Path, default=Path("/task"))
    p.add_argument("--out-dir", type=Path, default=Path("/logs/artifacts"))
    a = p.parse_args()
    task_dir = a.task_dir if (a.task_dir/"task.json").exists() else Path.cwd()
    try:
        subs = run(a.model, task_dir, a.out_dir)
    except Exception as e:
        a.out_dir.mkdir(parents=True, exist_ok=True)
        (a.out_dir/"submissions.json").write_text("[]")
        if os.environ.get("VALKYRIE_ERROR_PATH"):
            Path(os.environ["VALKYRIE_ERROR_PATH"]).write_text(f"AgentError: {str(e)[:400]}\n")
        print(f"AgentError: {e}", file=sys.stderr); sys.exit(1)
    print(json.dumps({"task_id": a.task_id, "tool_calls": len(subs), "turns": [s["turn"] for s in subs]}))


if __name__ == "__main__":
    main()
