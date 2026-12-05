"""Synthesize the smoke call recordings with ElevenLabs, one voice per speaker.

Settings follow CoSE-E: eleven_multilingual_v2, 24 kHz PCM, stability 0.5, similarity 0.75, style 0.2, speaker boost.
Needs ELEVENLABS_API_KEY. Have a bilingual speaker check the Polish before using the audio as benchmark data.

    python scripts/elevenlabs_call_audio.py --overwrite
"""

import argparse
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

from polyglot.audio import SAMPLE_RATE, silence, write_wav

API = "https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format=pcm_24000"
VOICES = {"receptionist": "JBFqnCBsd6RMkjVDRZzb", "caller": "EXAVITQu4vr4xnSDxMaL"}
SETTINGS = {"stability": 0.5, "similarity_boost": 0.75, "style": 0.2, "use_speaker_boost": True}


def tts(text: str, voice: str, model: str, previous: str, key: str) -> bytes:
    body = {"text": text, "model_id": model, "voice_settings": SETTINGS, "previous_text": previous or None}
    request = Request(
        API.format(voice=voice),
        data=json.dumps(body).encode(),
        headers={"xi-api-key": key, "Content-Type": "application/json"},
    )
    with urlopen(request, timeout=120) as response:
        return response.read()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--records", type=Path, default=Path("data/smoke/records.json"))
    parser.add_argument("--model", default="eleven_multilingual_v2")
    parser.add_argument("--receptionist-voice", default=VOICES["receptionist"])
    parser.add_argument("--caller-voice", default=VOICES["caller"])
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    key = os.environ["ELEVENLABS_API_KEY"]
    voices = {"receptionist": args.receptionist_voice, "caller": args.caller_voice}
    assert SAMPLE_RATE == 24000

    for record in json.loads(args.records.read_text(encoding="utf-8")):
        out = args.records.parent / record["call_audio"]
        if out.exists() and not args.overwrite:
            continue
        pcm, previous = bytearray(), {}
        for turn in record["turns"]:
            speaker = turn["speaker"]
            pcm += tts(turn["text"], voices[speaker], args.model, previous.get(speaker, ""), key)
            pcm += silence(0.6)
            previous[speaker] = turn["text"]
        write_wav(out, bytes(pcm))
        print(f"wrote {out}")


if __name__ == "__main__":
    main()
