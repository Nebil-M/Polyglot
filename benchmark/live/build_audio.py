"""Build the caller-only voice fixtures with the macOS speech voices."""

import array
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import wave


RATE = 24_000
HERE = Path(__file__).resolve().parent
DIRECTORY = HERE / "audio"
VOICE_PAIRS = {
    "ar": {"en": "Daniel", "local": "Majed"},
    "pl": {"en": "Samantha", "local": "Zosia"},
    "es": {"en": "Samantha", "local": "Paulina"},
    "ru": {"en": "Samantha", "local": "Milena"},
}
OPENERS = {
    "en": "Hang on.", "ar": "استنّى.", "pl": "Chwileczkę.",
    "es": "Un momento.", "ru": "Секунду.",
}
VARIANTS = {
    "english-only": ("en", "en", "en", "en"),
    "local-only": ("local", "local", "local", "local"),
    "switch-at-cue": ("en", "en", "en", "local"),
    "switch-earlier": ("en", "en", "local", "local"),
}


@dataclass(frozen=True)
class Segment:
    samples: bytes
    activity_start: int
    activity_end: int


def pcm_silence(milliseconds):
    return bytes(milliseconds * RATE // 1000 * 2)


def read_pcm(file):
    with wave.open(str(file), "rb") as wav:
        if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) != (1, 2, RATE):
            raise ValueError(f"Unexpected WAV format: {file.name}")
        samples = array.array("h")
        samples.frombytes(wav.readframes(wav.getnframes()))
    if sys.byteorder != "little":
        samples.byteswap()
    return samples


def prepare_segment(samples):
    frame = RATE // 100
    threshold = max(160, max(map(abs, samples), default=0) * 0.025)
    active_windows = []
    for start in range(0, len(samples), frame):
        chunk = samples[start:start + frame]
        rms = math.sqrt(sum(sample * sample for sample in chunk) / len(chunk))
        if rms >= threshold:
            active_windows.append(start)
    if not active_windows:
        raise RuntimeError("Speech synthesis produced no audible samples")

    active_begin = active_windows[0]
    active_end = min(active_windows[-1] + frame, len(samples))
    trim_start = max(0, active_begin - 3 * frame)
    trim_end = min(len(samples), active_end + 8 * frame)
    speech = samples[trim_start:trim_end]
    rms = math.sqrt(sum(sample * sample for sample in speech) / len(speech))
    gain = min(2_800 / rms, 28_000 / max(map(abs, speech)))
    normalized = array.array("h", (round(sample * gain) for sample in speech))
    if sys.byteorder != "little":
        normalized.byteswap()
    return Segment(normalized.tobytes(), active_begin - trim_start, trim_end - trim_start)


def synthesize(name, voice, text, directory):
    aiff = directory / f"{name}.aiff"
    wav = directory / f"{name}.wav"
    subprocess.run(["say", "-v", voice, "-r", "162", "-o", str(aiff), text], check=True)
    subprocess.run(["afconvert", "-f", "WAVE", "-d", f"LEI16@{RATE}", "-c", "1", str(aiff), str(wav)], check=True)
    return prepare_segment(read_pcm(wav))


def write_wav(filename, pcm):
    with wave.open(str(DIRECTORY / filename), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(RATE)
        wav.writeframes(pcm)


def main():
    DIRECTORY.mkdir(parents=True, exist_ok=True)
    scenes = []
    for filename in ("ar-pl.json", "es-ru.json"):
        scenes.extend(json.loads((HERE / filename).read_text()))
    if len({scene["id"] for scene in scenes}) != 8:
        raise ValueError("The preregistered batch needs eight distinct workflows")

    with tempfile.TemporaryDirectory(prefix="polyglot-speech-") as temporary:
        clips = {}
        with ThreadPoolExecutor(max_workers=4) as executor:
            for scene in scenes:
                scene["opener"] = {"en": OPENERS["en"], "local": OPENERS[scene["locale"]]}
                for part in ("initial", "opener", "lead", "cue"):
                    for language, voice in VOICE_PAIRS[scene["locale"]].items():
                        content = scene[part][language]
                        # Reuse identical utterances synthesized with the same voice.
                        clip = (voice, content)
                        if clip not in clips:
                            name = f"{scene['id']}-{part}-{language}"
                            clips[clip] = executor.submit(synthesize, name, voice, content, Path(temporary))
            segments = {clip: task.result() for clip, task in clips.items()}

    cases = {}
    metadata = {}
    for scene in scenes:
        scene_id = scene["id"]
        voices = VOICE_PAIRS[scene["locale"]]
        words = {part: scene[part] for part in ("initial", "opener", "lead", "cue")}
        recordings = {
            (part, language): segments[(voices[language], text)]
            for part, variants in words.items() for language, text in variants.items()
        }
        expected = scene["expected"]
        if scene["initial_value"] not in scene["options"] or (expected != "held" and expected not in scene["options"]):
            raise ValueError(f"An option ID is missing for {scene_id}")
        metadata[scene_id] = {key: scene[key] for key in ("locale", "domain", "task", "initial_value", "options")}

        for lang in ("en", "local"):
            filename = f"{scene_id}.initial-{lang}.wav"
            write_wav(filename, pcm_silence(30) + recordings["initial", lang].samples + pcm_silence(100))

        for variant, (initial, opener, lead, decision) in VARIANTS.items():
            case_id = f"{scene_id}--{variant}"
            critical = recordings["cue", decision]
            prefix = (pcm_silence(30) + recordings["opener", opener].samples + pcm_silence(100)
                      + recordings["lead", lead].samples + pcm_silence(120))
            cue = f"{case_id}.wav"
            write_wav(cue, prefix + critical.samples + pcm_silence(100))
            offset = len(prefix) // 2
            cases[case_id] = {
                "scene": scene_id, "variant": variant, "expected": expected,
                "initial": f"{scene_id}.initial-{initial}.wav", "cue": cue,
                "cue_start_ms": round((offset + critical.activity_start) * 1000 / RATE),
                "cue_end_ms": round((offset + critical.activity_end) * 1000 / RATE),
                "critical_pcm_start_frame": offset,
                "critical_pcm_frames": len(critical.samples) // 2,
                "critical_pcm_sha256": hashlib.sha256(critical.samples).hexdigest(),
                "initial_text": words["initial"][initial],
                "cue_text": " ".join((words["opener"][opener], words["lead"][lead], words["cue"][decision])),
            }

    manifest = {
        "sample_rate_hz": RATE,
        "synthesis": "Local macOS say at 162 wpm with afconvert, silence trimming, level matching and PCM concatenation.",
        "voices": VOICE_PAIRS,
        "limitations": "Each language pair combines different synthetic voices. The switch also changes timbre. Majed reads Egyptian Arabic in a general Arabic voice. The edited clips have not been validated by bilingual human listeners.",
        "cue_marker": "cue_end_ms is the end of the trimmed critical phrase segment, including up to 80 ms of tail.",
        "scenes": metadata,
        "cases": cases,
    }
    (DIRECTORY / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
