"""Generate placeholder TTS audio for the smoke records and the shared follow-up.

The spec calls for a bilingual human speaker for the caller; this audio only exists so the
pipeline can be exercised end to end before real recordings are made.
"""

import argparse
import json
from pathlib import Path

import yaml
from openai import OpenAI

from polyglot.client import model_id, sync_client

from polyglot.audio import silence, write_wav

VOICES = {"receptionist": "coral", "caller": "sage"}
FOLLOW_UP_VOICE = "alloy"
TTS_INSTRUCTIONS = {
    "receptionist": "A calm, professional hospital receptionist on the phone.",
    "caller": (
        "A bilingual Polish-English caller on the phone. Pronounce Polish phrases natively "
        "and English phrases with a light Polish accent. Speak naturally, with brief hesitations."
    ),
}


def tts(client: OpenAI, text: str, voice: str, instructions: str, model: str) -> bytes:
    response = client.audio.speech.create(
        model=model_id(model), voice=voice, input=text, instructions=instructions, response_format="pcm"
    )
    return response.content


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--records", type=Path, default=Path("data/smoke/records.json"))
    parser.add_argument("--follow-up", type=Path, default=Path("configs/follow_up.yaml"))
    parser.add_argument("--model", default="gpt-4o-mini-tts")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    client = sync_client()

    for record in json.loads(args.records.read_text(encoding="utf-8")):
        out = args.records.parent / record["call_audio"]
        if out.exists() and not args.overwrite:
            continue
        pcm = bytearray()
        for turn in record["turns"]:
            speaker = turn["speaker"]
            pcm += tts(client, turn["text"], VOICES[speaker], TTS_INSTRUCTIONS[speaker], args.model)
            pcm += silence(0.5)
        write_wav(out, bytes(pcm))
        print(f"wrote {out}")

    config = yaml.safe_load(args.follow_up.read_text(encoding="utf-8"))
    out = args.follow_up.parent / config["audio"]
    if not out.exists() or args.overwrite:
        write_wav(out, tts(client, config["text"], FOLLOW_UP_VOICE, "Neutral, clear, evenly paced.", args.model))
        print(f"wrote {out.resolve()}")


if __name__ == "__main__":
    main()
