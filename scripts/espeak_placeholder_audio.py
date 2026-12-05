"""Write robotic offline placeholder audio for the smoke records and the follow-up, using espeak-ng.

Only for checking the pipeline runs. Swap in real recordings or `synthesize_placeholder_audio.py`
before reading anything into the scores.
"""

import argparse
import json
import re
import subprocess
from pathlib import Path

import yaml

from polyglot.audio import load_pcm16, silence, write_wav

POLISH = re.compile(r"[ąćęłńóśźżĄĆĘŁŃÓŚŹŻ]|\b(nie|chwila|tu|jest|napisane|może|tak)\b", re.IGNORECASE)
VOICES = {"receptionist": "en-us+f3", "caller": "en+m3"}


def speak(text: str, voice: str, tmp: Path) -> bytes:
    subprocess.run(["espeak-ng", "-v", voice, "-s", "155", "-w", str(tmp), text], check=True)
    return load_pcm16(tmp)


def segments(text: str):
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        yield sentence, "pl" if POLISH.search(sentence) else None


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--records", type=Path, default=Path("data/smoke/records.json"))
    parser.add_argument("--follow-up", type=Path, default=Path("configs/follow_up.yaml"))
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    tmp = Path("/tmp/polyglot_espeak.wav")

    for record in json.loads(args.records.read_text(encoding="utf-8")):
        out = args.records.parent / record["call_audio"]
        if out.exists() and not args.overwrite:
            continue
        pcm = bytearray()
        for turn in record["turns"]:
            for sentence, lang in segments(turn["text"]):
                pcm += speak(sentence, lang or VOICES[turn["speaker"]], tmp)
                pcm += silence(0.15)
            pcm += silence(0.5)
        write_wav(out, bytes(pcm))
        print(f"wrote {out}")

    config = yaml.safe_load(args.follow_up.read_text(encoding="utf-8"))
    out = (args.follow_up.parent / config["audio"]).resolve()
    if not out.exists() or args.overwrite:
        write_wav(out, speak(config["text"], "en-us", tmp))
        print(f"wrote {out}")


if __name__ == "__main__":
    main()
