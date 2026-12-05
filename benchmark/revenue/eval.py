"""Polyglot revenue pilot: paired audio/ASR/text conditions and deterministic grading."""
import argparse
import base64
import hashlib
import json
import os
import re
import time
import uuid
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
FIELDS = ("company", "seats", "budget_usd", "budget_status", "product", "next_action")
CRITICAL = ("seats", "budget_usd", "budget_status", "product", "next_action")
VARIANTS = ("english", "mixed")
PROMPT = """You are an account representative preparing an internal sales handoff.
Use only the conversation. Later explicit corrections override earlier claims.
A tentative or conditional budget is pending, not approved. Unresolved conflicting
product choices must be null. Never guess missing information or claim a sale.
Return only one JSON object with these exact keys:
company (string or null), seats (integer or null), budget_usd (integer or null),
budget_status (approved, pending, or unknown), product (basic, premium, or null),
next_action (prepare_quote, confirm_budget, clarify_product, or clarify_other).
Prepare a quote only if product, quantity and budget approval are known.
Use confirm_budget if a budget is pending. Use clarify_product if the product
is unresolved and budget is approved. Do not execute real sales actions."""

def cases():
    return json.loads((ROOT / "cases.json").read_text())

def transcript(case, variant):
    return "\n".join(f"{role}: {line}" for role, line in case[variant])

def exact(field, actual, expected):
    if expected is None:
        return actual is None
    if type(expected) is int:
        return type(actual) is int and actual == expected
    return isinstance(actual, str) and actual.strip().casefold() == expected.casefold()

def score(actual, expected):
    """Missing and incorrect differ; a critical error yields a zero gated score."""
    if not isinstance(actual, dict):
        actual = {}
    checks = {}
    for field in FIELDS:
        checks[field] = "missing" if field not in actual else (
            "correct" if exact(field, actual[field], expected[field]) else "wrong")
    raw = sum(v == "correct" for v in checks.values()) / len(FIELDS)
    critical = [f for f in CRITICAL if checks[f] != "correct"]
    return {"checks": checks, "raw_score": raw, "gated_score": 0.0 if critical else raw,
            "all_pass": raw == 1.0, "critical_failures": critical}

def parse(text):
    # Accept a single JSON object or a fenced object, not free-form guesses.
    text = text.strip()
    m = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", text, re.S | re.I)
    if m:
        text = m.group(1)
    obj = json.loads(text)
    if not isinstance(obj, dict):
        raise ValueError("Expected a JSON object")
    return obj

def sha(data):
    return hashlib.sha256(data).hexdigest()

def api_key(name):
    value = os.environ.get(name, "").strip()
    if not value:
        raise ValueError(f"Set {name} before using this mode")
    return value

def request(url, payload, headers):
    with urlopen(Request(url, data=payload, headers=headers, method="POST"), timeout=120) as res:
        return res.read()

def chat(model, content, audio=False):
    body = {"model": model, "messages": [{"role": "user", "content": content}],
            "store": False}
    if audio:
        body["modalities"] = ["text"]
    t0 = time.monotonic()
    result = json.loads(request("https://api.openai.com/v1/chat/completions",
        json.dumps(body).encode(), {"Authorization": f"Bearer {api_key('OPENAI_API_KEY')}",
        "Content-Type": "application/json"}))
    return result["choices"][0]["message"]["content"], {
        "provider_model": result.get("model"), "usage": result.get("usage"),
        "llm_seconds": round(time.monotonic() - t0, 3)}

def wav_part(data):
    if not (len(data) > 44 and data[:4] == b"RIFF" and data[8:12] == b"WAVE"):
        raise ValueError("Expected a nonempty WAV")
    return {"type": "input_audio", "input_audio": {
        "format": "wav", "data": base64.b64encode(data).decode()}}

def scribe(data, model):
    # Avoid language hints: the evaluation is about mixed-language audio.
    boundary = uuid.uuid4().hex
    parts = [
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"model_id\"\r\n\r\n{model}\r\n".encode(),
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"call.wav\"\r\nContent-Type: audio/wav\r\n\r\n".encode(),
        data, f"\r\n--{boundary}--\r\n".encode()]
    value = json.loads(request("https://api.elevenlabs.io/v1/speech-to-text", b"".join(parts),
        {"xi-api-key": api_key("ELEVENLABS_API_KEY"), "Content-Type": f"multipart/form-data; boundary={boundary}"}))
    return value["text"]

def speak(text, voice_id):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", voice_id):
        raise ValueError("Invalid ElevenLabs voice ID")
    return request(f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=mp3_44100_128",
        json.dumps({"text": text, "model_id": "eleven_multilingual_v2"}).encode(),
        {"xi-api-key": api_key("ELEVENLABS_API_KEY"), "Content-Type": "application/json"})

def assess(case, variant, args, folder):
    expected = case["expected"]
    info = {"case_id": case["id"], "variant": variant, "phenomenon": case["phenomenon"],
            "language_pair": case["language_pair"], "mode": args.mode, "model": args.model,
            "status": "ok"}
    try:
        if args.mode == "native":
            data = (args.audio_dir / case["id"] / f"{variant}.wav").read_bytes()
            info["audio_sha256"] = sha(data)
            content = [{"type": "text", "text": PROMPT}, wav_part(data)]
            raw, details = chat(args.model, content, audio=True)
        else:
            if args.mode == "cascade":
                data = (args.audio_dir / case["id"] / f"{variant}.wav").read_bytes()
                wav_part(data)
                info["audio_sha256"] = sha(data)
                t0 = time.monotonic()
                input_text = scribe(data, args.scribe_model)
                info.update(asr_seconds=round(time.monotonic()-t0, 3), asr_model=args.scribe_model)
                (folder / "asr.txt").write_text(input_text)
            else:
                input_text = transcript(case, variant)
            info["input_text_sha256"] = sha(input_text.encode())
            raw, details = chat(args.model, PROMPT + "\n\nConversation:\n" + input_text)
        info.update(details)
        (folder / "raw.txt").write_text(raw or "")
        try:
            obj = parse(raw or "")
        except (ValueError, TypeError):
            obj = {}
            info["status"] = "malformed_output"
        (folder / "handoff.json").write_text(json.dumps(obj, ensure_ascii=False, indent=2))
        info.update(score(obj, expected))
        if args.voice_id and obj:
            # Spoken rendering of actual predicted values; not a native speech model score.
            summary = "; ".join(f"{k.replace('_', ' ')}: {obj[k]}" for k in FIELDS if k in obj)
            try:
                (folder / "handoff.mp3").write_bytes(speak(summary, args.voice_id))
            except (HTTPError, OSError, ValueError) as error:
                info["tts_error"] = str(error)
    except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
        info.update(status="technical_failure", error=str(error))
    return info

def aggregate(rows):
    by_pair = {}
    for row in rows:
        by_pair.setdefault((row["case_id"], row.get("trial", 1)), {})[row["variant"]] = row
    paired = []
    for variants in by_pair.values():
        if all(v in variants and variants[v]["status"] != "technical_failure" for v in VARIANTS):
            paired.append(variants)
    result = {"attempted": len(rows), "technical_failures": sum(r["status"] == "technical_failure" for r in rows),
              "complete_pairs": len(paired), "conditions": {}}
    for v in VARIANTS:
        values = [p[v] for p in paired]
        result["conditions"][v] = {k: sum(r[k] for r in values)/len(values) if values else None
                                   for k in ("raw_score", "gated_score", "all_pass")}
    result["paired_gated_drop"] = (sum(p["english"]["gated_score"]-p["mixed"]["gated_score"]
                                     for p in paired)/len(paired)) if paired else None
    result["mixed_only_failures"] = sum(p["english"]["all_pass"] and not p["mixed"]["all_pass"] for p in paired)
    return result

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mode", choices=["native", "cascade", "text"], required=True)
    p.add_argument("--model", required=True)
    p.add_argument("--case", action="append", help="Case ID; repeat to select more than one")
    p.add_argument("--audio-dir", type=Path, default=ROOT / "audio")
    p.add_argument("--output-dir", type=Path, default=ROOT / "results")
    p.add_argument("--scribe-model", default="scribe_v2")
    p.add_argument("--voice-id", help="Optional ElevenLabs voice for a spoken handoff")
    p.add_argument("--trials", type=int, default=1)
    args = p.parse_args()
    if not 1 <= args.trials <= 10:
        p.error("trials must be 1–10")
    selected = [c for c in cases() if not args.case or c["id"] in args.case]
    if not selected or (args.case and set(args.case) != {c["id"] for c in selected}):
        p.error("Unknown case ID")
    # Fail before paid calls if any requested recording is absent.
    if args.mode != "text":
        for c in selected:
            paths = [args.audio_dir / c["id"] / f"{v}.wav" for v in VARIANTS]
            for path in paths:
                if not path.is_file():
                    p.error(f"Missing recorded call: {path}")
            if paths[0].read_bytes() == paths[1].read_bytes():
                p.error(f"Identical variants: {c['id']}")
    api_key("OPENAI_API_KEY")
    if args.mode == "cascade" or args.voice_id:
        api_key("ELEVENLABS_API_KEY")
    run = args.output_dir / uuid.uuid4().hex
    run.mkdir(parents=True)
    rows = []
    for t in range(1, args.trials+1):
        for c in selected:
            for v in VARIANTS if t % 2 else reversed(VARIANTS):
                folder = run / str(t) / c["id"] / v
                folder.mkdir(parents=True)
                row = assess(c, v, args, folder)
                row["trial"] = t
                rows.append(row)
                (folder / "score.json").write_text(json.dumps(row, indent=2))
                (run / "runs.json").write_text(json.dumps(rows, indent=2))
                print(c["id"], v, row["status"], row.get("gated_score"), flush=True)
    summary = aggregate(rows)
    (run / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))
    return int(not summary["complete_pairs"])

if __name__ == "__main__":
    raise SystemExit(main())
