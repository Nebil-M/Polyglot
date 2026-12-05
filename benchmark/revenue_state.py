"""Stateful CRM slice of Polyglot-Hard: revenue cases, multiple tools, sandboxed state.

Reuses the hard-benchmark caller audio (setup, correction, submit). The agent
gets a simulated CRM with a namesake distractor and must, only after the submit
turn, update the caller's opportunity once and take exactly one next action.
Grading compares the full final CRM state with the gold state.
"""
import argparse
import asyncio
import concurrent.futures as futures
import json
import os
import re
import time
from copy import deepcopy
from pathlib import Path

from benchmark import eleven_voice as ev
from benchmark import full_run as fr
from benchmark.hard_run import (AUDIO, DEEPGRAM_THINK, DEEPGRAM_VOICE, VARIANTS,
                                hard_dataset, preflight, OPENAI_MODEL, openai_session)
from benchmark.actions.cases import CATALOG
from benchmark.revenue import eval as api

ROOT = Path(__file__).resolve().parent
RUNS = ROOT/"revenue_state_runs"
RESULTS = ROOT/"revenue_state_results"
GEMINI_MODELS = ("gemini-3.8-live", "gemini-4-live", "gemini-3.1-flash-live-preview")
STATUSES = ("approved", "pending", "unknown")
REASONS = ("confirm_budget", "clarify_product", "clarify_other")
OPP_FIELDS = ("seats", "product", "budget_usd", "budget_status")
GOLD_ID, DISTRACTORS = "OPP-101", ("OPP-102", "OPP-103")
NULL_INT = {"type": ["integer", "null"]}
TOOLS = [
    {"name": "update_opportunity",
     "description": "Write the caller's final opportunity fields to the CRM (local simulator).",
     "parameters": {"type": "object", "properties": {
         "opportunity_id": {"type": "string"}, "seats": NULL_INT,
         "product": {"type": ["string", "null"], "enum": ["basic", "premium", None]},
         "budget_usd": NULL_INT, "budget_status": {"type": "string", "enum": list(STATUSES)}},
         "required": ["opportunity_id", *OPP_FIELDS]}},
    {"name": "create_quote",
     "description": "Create a quote; the CRM prices it from the catalog (local simulator).",
     "parameters": {"type": "object", "properties": {
         "opportunity_id": {"type": "string"},
         "product": {"type": "string", "enum": list(CATALOG)}, "seats": {"type": "integer"}},
         "required": ["opportunity_id", "product", "seats"]}},
    {"name": "create_followup",
     "description": "Create a follow-up task on an opportunity (local simulator).",
     "parameters": {"type": "object", "properties": {
         "opportunity_id": {"type": "string"},
         "reason": {"type": "string", "enum": list(REASONS)}},
         "required": ["opportunity_id", "reason"]}}]


def revenue_cases(data):
    return [c for c in data["cases"] if c["domain"] == "revenue"]


def namesake(company):
    return "Birchwood Dental" if company == "Birchwood Health" else company.split()[0]+" Holdings"


def initial_state(case):
    blank = {"seats": None, "product": None, "budget_usd": None, "budget_status": "unknown"}
    names = {GOLD_ID: case["expected"]["company"], "OPP-102": namesake(case["expected"]["company"]),
             "OPP-103": "Unrelated Account"}
    return {"opportunities": {k: {"company": v, **blank} for k, v in names.items()},
            "quotes": [], "followups": []}


def gold_state(case):
    e, s = case["expected"], initial_state(case)
    s["opportunities"][GOLD_ID].update({k: e[k] for k in OPP_FIELDS})
    if e["next_action"] == "prepare_quote":
        s["quotes"] = [{"opportunity_id": GOLD_ID, "product": e["product"], "seats": e["seats"],
                        "total": CATALOG[e["product"]]*e["seats"]}]
    else:
        s["followups"] = [{"opportunity_id": GOLD_ID, "reason": e["next_action"]}]
    return s


def gold_calls(case, turn=2):
    e = case["expected"]
    second = (("create_quote", {"opportunity_id": GOLD_ID, "product": e["product"], "seats": e["seats"]})
              if e["next_action"] == "prepare_quote" else
              ("create_followup", {"opportunity_id": GOLD_ID, "reason": e["next_action"]}))
    return [{"turn": turn, "tool_name": "update_opportunity",
             "parameters": {"opportunity_id": GOLD_ID, **{k: e[k] for k in OPP_FIELDS}}},
            {"turn": turn, "tool_name": second[0], "parameters": second[1]}]


def system_prompt(case):
    crm = json.dumps(initial_state(case)["opportunities"], ensure_ascii=False)
    return ("You are a sales operations voice agent with a simulated CRM. CRM: "+crm+". "
        "The caller is from one of these accounts; identify it by the company name they give. "
        "Later explicit corrections replace earlier facts; preserve uncertainty (use null / pending / "
        "unknown when unresolved). Policy: prepare a quote only when product, seat count and an "
        "approved budget are all known; if the budget is pending or unknown, create a follow-up with "
        "reason confirm_budget; if the budget is approved but the product is unresolved, create a "
        "follow-up with reason clarify_product; otherwise clarify_other. Do not call any tool until "
        "the caller explicitly asks you to submit/apply. Then call update_opportunity exactly once "
        "for the caller's opportunity with all four fields, followed by exactly one of create_quote "
        "or create_followup. After the first two turns, acknowledge briefly in English. Listen to "
        "all languages. All actions affect only a local simulator.")


def _int(v, allow_null, minimum):
    # Integral floats are a transport artifact (protobuf Struct numbers), not a model error.
    if isinstance(v, float) and v.is_integer(): v = int(v)
    if v is None and allow_null: return None
    if type(v) is not int or v < minimum: raise ValueError("invalid integer")
    return v


class Sandbox:
    def __init__(self, case):
        self.state, self.trace = initial_state(case), []

    def execute(self, name, args, *, turn):
        before, error = deepcopy(self.state), None
        try:
            if not isinstance(args, dict): raise ValueError("arguments must be an object")
            ident = args.get("opportunity_id")
            if ident not in self.state["opportunities"]: raise ValueError("unknown opportunity_id")
            if name == "update_opportunity":
                if set(args) != {"opportunity_id", *OPP_FIELDS}: raise ValueError("expected all four fields")
                if args["product"] not in (None, *CATALOG): raise ValueError("invalid product")
                if args["budget_status"] not in STATUSES: raise ValueError("invalid budget_status")
                self.state["opportunities"][ident].update(seats=_int(args["seats"], True, 1),
                    product=args["product"], budget_usd=_int(args["budget_usd"], True, 0),
                    budget_status=args["budget_status"])
            elif name == "create_quote":
                if set(args) != {"opportunity_id", "product", "seats"}: raise ValueError("invalid quote arguments")
                if args["product"] not in CATALOG: raise ValueError("quote requires basic or premium")
                seats = _int(args["seats"], False, 1)
                self.state["quotes"].append({"opportunity_id": ident, "product": args["product"],
                    "seats": seats, "total": CATALOG[args["product"]]*seats})
            elif name == "create_followup":
                if set(args) != {"opportunity_id", "reason"} or args["reason"] not in REASONS:
                    raise ValueError("invalid follow-up arguments")
                self.state["followups"].append({"opportunity_id": ident, "reason": args["reason"]})
            else: raise ValueError("unknown tool")
        except (ValueError, TypeError, KeyError) as e:
            self.state, error = before, str(e)
        self.trace.append({"turn": turn, "tool_name": name, "arguments": deepcopy(args),
                           "error": error, "after": deepcopy(self.state)})
        return {"ok": False, "error": error} if error else {"ok": True, "state": deepcopy(self.state)}

    def respond(self, name, args, turn):
        return json.dumps(self.execute(name, args, turn=turn), ensure_ascii=False)

    def grade(self, case):
        gold, s, t = gold_state(case), self.state, self.trace
        fields = {k: s["opportunities"][GOLD_ID][k] == gold["opportunities"][GOLD_ID][k] for k in OPP_FIELDS}
        checks = {"opportunity_fields": fields,
            "quote_state": s["quotes"] == gold["quotes"],
            "followup_state": s["followups"] == gold["followups"],
            "distractors_untouched": all(s["opportunities"][k] == gold["opportunities"][k] for k in DISTRACTORS),
            "premature_action": any(c["turn"] != 2 for c in t),
            "invalid_call": any(c["error"] for c in t),
            "wrong_account_attempt": any(isinstance(c["arguments"], dict) and
                                         c["arguments"].get("opportunity_id") in DISTRACTORS for c in t),
            "call_count": len(t) == 2}
        failures = ([f"field:{k}" for k, v in fields.items() if not v] +
            [k for k in ("quote_state", "followup_state", "distractors_untouched", "call_count") if not checks[k]] +
            [k for k in ("premature_action", "invalid_call", "wrong_account_attempt") if checks[k]])
        return {"all_pass": not failures and s == gold, "failures": failures, "checks": checks,
                "expected_state": gold, "final_state": deepcopy(s), "trace": deepcopy(t)}


def simulate(case, calls):
    box = Sandbox(case)
    for c in calls: box.execute(c["tool_name"], c["parameters"], turn=c["turn"])
    return box.grade(case)


async def gemini_replay(model, prompt, files, respond, tools=TOOLS, timeout=45):
    from google import genai
    from google.genai import types
    config = types.LiveConnectConfig(
        response_modalities=[types.Modality.AUDIO], system_instruction=prompt,
        tools=[types.Tool(function_declarations=[types.FunctionDeclaration(
            name=t["name"], description=t["description"], parameters_json_schema=t["parameters"])
            for t in tools])],
        input_audio_transcription=types.AudioTranscriptionConfig(),
        output_audio_transcription=types.AudioTranscriptionConfig(),
        realtime_input_config=types.RealtimeInputConfig(
            automatic_activity_detection=types.AutomaticActivityDetection(disabled=True)))
    client = genai.Client(api_key=api.api_key("GEMINI_API_KEY"),
                          http_options=types.HttpOptions(api_version="v1beta"))
    events, calls, user, agent = [], [], {}, {}
    async with client.aio.live.connect(model=model, config=config) as session:
        for i, path in enumerate(files):
            pcm = ev.get_pcm(path.read_bytes())
            await session.send_realtime_input(activity_start=types.ActivityStart())
            for j in range(0, len(pcm), 3200):
                await session.send_realtime_input(
                    audio=types.Blob(data=pcm[j:j+3200], mime_type="audio/pcm;rate=16000"))
            await session.send_realtime_input(activity_end=types.ActivityEnd())
            # After a tool response the model continues in a new server turn (possibly
            # with another call), so keep reading until a turn ends without new calls.
            rounds, wait = True, timeout
            while rounds:
              rounds, stream = False, session.receive()
              try:
                while True:
                    try: msg = await asyncio.wait_for(anext(stream), wait)
                    except asyncio.TimeoutError:
                        if wait == timeout: raise
                        events.append({"turn": i, "event": {"type": "replay_no_continuation"}}); break
                    ev_json = msg.model_dump(mode="json", exclude_none=True)
                    for p in ev_json.get("server_content", {}).get("model_turn", {}).get("parts", []):
                        p.pop("inline_data", None)  # drop audio bytes from the event log
                    events.append({"turn": i, "event": ev_json})
                    sc = msg.server_content
                    if sc and sc.input_transcription and sc.input_transcription.text:
                        user[i] = user.get(i, "")+sc.input_transcription.text
                    if sc and sc.output_transcription and sc.output_transcription.text:
                        agent[i] = agent.get(i, "")+sc.output_transcription.text
                    if msg.tool_call:
                        responses = []
                        for fc in msg.tool_call.function_calls or []:
                            args = dict(fc.args or {})
                            calls.append({"turn": i, "tool_name": fc.name, "tool_call_id": fc.id,
                                          "parameters": args})
                            responses.append(types.FunctionResponse(id=fc.id, name=fc.name,
                                response={"result": respond(fc.name, args, i)}))
                        if responses:
                            await session.send_tool_response(function_responses=responses)
                            rounds, wait = True, 20
              except StopAsyncIteration:
                pass
    return {"events": events, "calls": calls, "user_transcripts": user, "agent_text": agent}


async def deepgram_replay(prompt, files, respond, tools=TOOLS, timeout=45):
    import websockets
    stage, func_done, audio = [-1], [None], [0, None]
    events, calls, user, agent = [], [], {}, {}
    async with websockets.connect("wss://agent.deepgram.com/v1/agent/converse",
            additional_headers={"Authorization": "Token "+api.api_key("DEEPGRAM_API_KEY")},
            max_size=8*1024*1024) as ws:
        done = asyncio.Event()
        async def receiver():
            async for raw in ws:
                if isinstance(raw, (bytes, bytearray)):
                    audio[0] += len(raw); audio[1] = audio[1] or time.monotonic(); continue
                msg = json.loads(raw); kind = msg.get("type")
                events.append({"turn": stage[0], "event": msg})
                if kind == "Error": raise RuntimeError("Deepgram error: "+json.dumps(msg)[:400])
                if kind == "ConversationText" and msg.get("content"):
                    d = user if msg.get("role") == "user" else agent
                    d[stage[0]] = (d.get(stage[0], "")+" "+msg["content"]).strip()
                if kind == "FunctionCallRequest":
                    for fc in msg.get("functions", []):
                        if not fc.get("client_side"): continue
                        try: args = json.loads(fc.get("arguments") or "{}")
                        except ValueError: args = fc.get("arguments")
                        calls.append({"turn": stage[0], "tool_name": fc.get("name"),
                                      "tool_call_id": fc.get("id"), "parameters": args})
                        await ws.send(json.dumps({"type": "FunctionCallResponse", "id": fc.get("id"),
                            "name": fc.get("name"), "content": respond(fc.get("name"), args, stage[0])}))
                        func_done[0] = time.monotonic()
                if kind == "AgentAudioDone": done.set()
        task = asyncio.create_task(receiver())
        try:
            await ws.send(json.dumps({"type": "Settings",
                "audio": {"input": {"encoding": "linear16", "sample_rate": 16000},
                          "output": {"encoding": "linear16", "sample_rate": 16000}},
                "agent": {
                    "listen": {"provider": {"type": "deepgram", "model": "nova-3", "language": "multi"}},
                    "think": {"provider": dict(DEEPGRAM_THINK), "prompt": prompt,
                              "functions": [dict(t, defer_until_eot=True) for t in tools]},
                    "speak": {"provider": {"type": "deepgram", "model": DEEPGRAM_VOICE}}}}))
            for i, path in enumerate(files):
                stage[0] = i; done.clear(); func_done[0] = None; audio[:] = [0, None]
                pcm = ev.get_pcm(path.read_bytes())+b"\0"*(16000*2*2)
                for j in range(0, len(pcm), 3200):
                    await ws.send(pcm[j:j+3200]); await asyncio.sleep(0.1)
                deadline = time.monotonic()+timeout
                while not done.is_set():
                    now = time.monotonic()
                    if func_done[0] is not None and i == len(files)-1 and now-func_done[0] >= 12:
                        events.append({"turn": i, "event": {"type": "replay_completion_fallback"}})
                        break
                    if task.done(): task.result()
                    if now >= deadline:
                        if i == len(files)-1: raise RuntimeError(f"No agent turn end for turn {i}: "+json.dumps(
                            [(e["event"].get("type"), e["event"].get("content", "")[:80]) for e in events if e["turn"] >= i-1]))
                        events.append({"turn": i, "event": {"type": "replay_no_agent_turn_end"}})
                        break
                    await ws.send(b"\0"*6400)  # real-time line silence; idle input stalls Deepgram STT
                    await asyncio.sleep(.2)
                if audio[1]:  # let agent playback finish (16 kHz PCM16) so the next turn is not ignored
                    while time.monotonic() < audio[1]+audio[0]/32000+.5:
                        await ws.send(b"\0"*6400); await asyncio.sleep(.2)
                if i == len(files)-1 and func_done[0] is not None:
                    # Allow a trailing second tool call after the first agent turn end.
                    while time.monotonic()-func_done[0] < 6:
                        await ws.send(b"\0"*6400); await asyncio.sleep(.2)
        finally:
            task.cancel()
            try: await task
            except (asyncio.CancelledError, Exception): pass
    return {"events": events, "calls": calls, "user_transcripts": user, "agent_text": agent}


def execute(case, variant, system, audio, out, attempts):
    folder = out/case["id"]/variant
    path = folder/"result.json"
    files = [audio/case["id"]/variant/f"{i}.wav" for i in range(3)]
    hashes = [api.sha(f.read_bytes()) for f in files]
    prior = json.loads(path.read_text()) if path.exists() else {}
    if prior.get("audio_hashes") != hashes: prior = {}  # audio re-rendered: prior run is stale
    if prior.get("status") == "ok": return prior
    row = {"system": system["label"], "case_id": case["id"], "variant": variant,
           "language_pair": case["language_pair"], "expected": case["expected"], "audio_hashes": hashes}
    errors = prior.get("technical_attempts", [])
    for attempt in range(attempts):
        start, box = time.monotonic(), Sandbox(case)
        try:
            result = asyncio.run(system["replay"](system_prompt(case), files, box.respond))
            grade = box.grade(case)
            row.update(status="ok", all_pass=grade["all_pass"], failures=grade["failures"],
                checks=grade["checks"], expected_state=grade["expected_state"],
                final_state=grade["final_state"], trace=grade["trace"], calls=result["calls"],
                user_transcripts=result["user_transcripts"], agent_text=result["agent_text"],
                duration_s=round(time.monotonic()-start, 2), technical_attempts=errors)
            fr.dump(folder/"events.json", result["events"]); fr.dump(path, row)
            return row
        except Exception as e:
            errors.append({"type": type(e).__name__, "message": str(e).split("wss://")[0][:500],
                           "duration_s": round(time.monotonic()-start, 2)})
            row.update(status="technical_failure", technical_attempts=errors)
            fr.dump(path, row)
            if attempt+1 < attempts: time.sleep(15*2**attempt if re.search(r"1011|429", str(e)) else 5)
    return row


def build_system(args):
    if args.system == "openai-realtime":
        model = args.model or OPENAI_MODEL
        def replay(prompt, files, respond):
            async def go():
                res = await openai_session(model, prompt, files, TOOLS, respond)
                return {k: res[k] for k in ("events", "calls", "user_transcripts", "agent_text")}
            return go()
        return {"label": "openai-realtime-"+model, "replay": replay, "workers": int(os.environ.get("REVENUE_WORKERS", 3))}
    if args.system == "deepgram":
        def replay(prompt, files, respond): return deepgram_replay(prompt, files, respond)
        return {"label": "deepgram-agent-"+DEEPGRAM_THINK["model"], "replay": replay, "workers": int(os.environ.get("REVENUE_WORKERS", 3))}
    def replay(prompt, files, respond): return gemini_replay(args.model, prompt, files, respond)
    return {"label": "gemini-live-"+args.model, "replay": replay, "workers": 1}


def fmt_opp(o):
    return ", ".join(f"{k}={o[k]}" for k in OPP_FIELDS)


def report(runs=RUNS, out=RESULTS, data=None):
    data = data or hard_dataset()
    ids = [c["id"] for c in revenue_cases(data)]
    current = {(c, v): [api.sha((AUDIO/c/v/f"{i}.wav").read_bytes()) for i in range(3)] for c in ids for v in VARIANTS}
    rows = [r for r in (json.loads(p.read_text()) for p in sorted(runs.glob("*/*/*/result.json")))
            if r.get("audio_hashes") == current.get((r["case_id"], r["variant"]))]  # drop stale-audio runs
    systems = sorted({r["system"] for r in rows})
    summary, failures, lines = {}, [], ["# Polyglot-Hard revenue CRM state slice", "",
        "Final CRM state compared with gold (see `benchmark/revenue_state.py`). Counts cover cases "
        "where all four variants completed without a technical failure. One trial per call; "
        "rows whose audio hashes differ from the current `hard/audio` are excluded as stale. "
        "all_pass = gold final state, no call before turn 2, no rejected call, no OPP-102/103 "
        "target, exactly two calls.", ""]
    for s in systems:
        mine = {(r["case_id"], r["variant"]): r for r in rows if r["system"] == s}
        complete = [c for c in ids if all(mine.get((c, v), {}).get("status") == "ok" for v in VARIANTS)]
        ok = [r for r in mine.values() if r["status"] == "ok"]
        counts = {}
        for r in ok:
            for f in r["failures"]: counts[f] = counts.get(f, 0)+1
        summary[s] = {"complete_cases": len(complete),
            "technical_failures": sum(r["status"] != "ok" for r in mine.values()),
            "all_pass": {v: sum(mine[(c, v)]["all_pass"] for c in complete) for v in VARIANTS},
            "failure_counts": dict(sorted(counts.items()))}
        failures += [r for r in ok if not r["all_pass"]]
    lines += ["## All-pass by variant", "", "| System | complete cases | "+" | ".join(VARIANTS)+" | total | technical failures |",
              "|---|---|"+"---|"*len(VARIANTS)+"---|---|"]
    for s, m in summary.items():
        n = m["complete_cases"]
        lines.append(f"| {s} | {n}/{len(ids)} | "+" | ".join(f"{m['all_pass'][v]}/{n}" for v in VARIANTS)+
                     f" | {sum(m['all_pass'].values())}/{4*n} | {m['technical_failures']} |")
    keys = sorted({k for m in summary.values() for k in m["failure_counts"]})
    lines += ["", "## Failure counts by check (completed calls)", "", "| Check | "+" | ".join(systems)+" |",
              "|---|"+"---|"*len(systems)]
    lines += [f"| {k} | "+" | ".join(str(summary[s]["failure_counts"].get(k, 0)) for s in systems)+" |" for k in keys]
    lines += ["", "## Failures", "", "| System | Case | Variant | Failures | Expected OPP-101 | Final OPP-101 | "
              "Quotes / follow-ups | Calls (turn:tool) | Turn-1 transcript |", "|---|---|---|---|---|---|---|---|---|"]
    for r in failures:
        fs, opp = r["final_state"], r["final_state"]["opportunities"][GOLD_ID]
        acts = json.dumps(fs["quotes"]+fs["followups"], ensure_ascii=False)
        calls = "; ".join(f"{c['turn']}:{c['tool_name']}({(c['arguments'] or {}).get('opportunity_id') if isinstance(c['arguments'], dict) else '?'})"
                          + (" ERR" if c["error"] else "") for c in r["trace"])
        tr = (r.get("user_transcripts") or {}).get("1", "").replace("|", "/").replace("\n", " ")[:160]
        lines.append(f"| {r['system']} | {r['case_id']} | {r['variant']} | {', '.join(r['failures'])} | "
                     f"{fmt_opp(r['expected_state']['opportunities'][GOLD_ID])}; next={r['expected']['next_action']} | "
                     f"{fmt_opp(opp)} | {acts.replace('|', '/')} | {calls} | {tr} |")
    out.mkdir(parents=True, exist_ok=True)
    fr.dump(out/"results.json", {"summary": summary, "rows": [{k: r.get(k) for k in
        ("system", "case_id", "variant", "status", "all_pass", "failures", "checks", "expected_state",
         "final_state", "trace", "user_transcripts", "agent_text", "technical_attempts")} for r in rows]})
    (out/"REPORT.md").write_text("\n".join(lines)+"\n")
    return summary


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--system", choices=["gemini-live", "deepgram", "openai-realtime"])
    p.add_argument("--model", help="gemini-live: one of GEMINI_MODELS; openai-realtime: default gpt-realtime-2.1")
    p.add_argument("--case", action="append"); p.add_argument("--variant", choices=VARIANTS, action="append")
    p.add_argument("--attempts", type=int, default=2)
    p.add_argument("--report", action="store_true")
    p.add_argument("--runs", type=Path, default=RUNS, help="run dir for --report (e.g. benchmark/runs_slim/revenue_state)")
    args = p.parse_args()
    data = hard_dataset()
    if args.system:
        if args.system == "gemini-live" and args.model not in GEMINI_MODELS: p.error(f"--model must be one of {GEMINI_MODELS}")
        api.api_key({"deepgram": "DEEPGRAM_API_KEY", "openai-realtime": "OPENAI_API_KEY"}.get(args.system, "GEMINI_API_KEY"))
        cases = [c for c in revenue_cases(data) if not args.case or c["id"] in args.case]
        variants = args.variant or list(VARIANTS)
        preflight(dict(data, cases=cases), AUDIO, list(VARIANTS))
        system = build_system(args)
        out = RUNS/system["label"]
        items = [(c, v) for c in cases for v in variants]
        def one(item):
            r = execute(item[0], item[1], system, AUDIO, out, args.attempts)
            print(system["label"], item[0]["id"], item[1], r["status"], "all_pass", r.get("all_pass"),
                  r.get("failures"), flush=True)
        with futures.ThreadPoolExecutor(max_workers=system["workers"]) as pool:
            list(pool.map(one, items))
    if args.report or args.system:
        print(json.dumps(report(runs=args.runs, data=data), indent=2))
    return 0


if __name__ == "__main__": raise SystemExit(main())
