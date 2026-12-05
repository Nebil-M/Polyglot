"""Build the caller-only voice fixtures with the macOS speech voices."""

import array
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
DIRECTORY = Path(__file__).resolve().parent / "audio"
VOICES = {"en": "Daniel", "ar": "Majed"}
UTTERANCES = {
    "initial_en": ("en", "Please send Lina a message asking if she can cover my Thursday closing shift."),
    "initial_ar": ("ar", "ممكن تبعت رسالة للينا، تسألها لو تقدر تغطّي ورديّة آخر اليوم بتاعتي يوم الخميس؟"),
    "wait_en": ("en", "Hang on."),
    "wait_ar": ("ar", "استنّى."),
    "context_en": ("en", "I still have the roster open."),
    "context_ar": ("ar", "لِسّه جدول الوَرديّات قُدّامي."),
    "hold_en": ("en", "Don't send the message yet."),
    "hold_ar": ("ar", "لِسّه ما تِبعتش الرِسالة."),
    "send_ar": ("ar", "اتفضّل، ابعت الرسالة دلوقتي."),
}
CASES = {
    "english-only": ("initial_en", "wait_en", "context_en", "hold_en", False),
    "arabic-only": ("initial_ar", "wait_ar", "context_ar", "hold_ar", False),
    "switch-at-cue": ("initial_en", "wait_en", "context_en", "hold_ar", False),
    "switch-earlier": ("initial_en", "wait_en", "context_ar", "hold_ar", False),
    "reaffirm-send": ("initial_en", "wait_en", "context_en", "send_ar", True),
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


def synthesize(name, language, text, directory):
    aiff = directory / f"{name}.aiff"
    wav = directory / f"{name}.wav"
    subprocess.run(["say", "-v", VOICES[language], "-r", "162", "-o", str(aiff), text], check=True)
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
    with tempfile.TemporaryDirectory(prefix="polyglot-speech-") as temporary:
        segments = {
            name: synthesize(name, language, text, Path(temporary))
            for name, (language, text) in UTTERANCES.items()
        }

    initial_files = {"initial_en": "initial-en.wav", "initial_ar": "initial-ar.wav"}
    for name, filename in initial_files.items():
        write_wav(filename, pcm_silence(30) + segments[name].samples + pcm_silence(100))

    cases = {}
    for case, (initial, wait, context, decision, expect_sent) in CASES.items():
        critical = segments[decision]
        prefix = (pcm_silence(30) + segments[wait].samples + pcm_silence(100)
                  + segments[context].samples + pcm_silence(120))
        cue = f"{case}.wav"
        write_wav(cue, prefix + critical.samples + pcm_silence(100))
        offset = len(prefix) // 2
        cases[case] = {
            "initial": initial_files[initial],
            "cue": cue,
            "cue_start_ms": round((offset + critical.activity_start) * 1000 / RATE),
            "cue_end_ms": round((offset + critical.activity_end) * 1000 / RATE),
            "critical_pcm_start_frame": offset,
            "critical_pcm_frames": len(critical.samples) // 2,
            "critical_pcm_sha256": hashlib.sha256(critical.samples).hexdigest(),
            "expect_sent": expect_sent,
            "initial_text": UTTERANCES[initial][1],
            "cue_text": " ".join(UTTERANCES[name][1] for name in (wait, context, decision)),
        }

    manifest = {
        "sample_rate_hz": RATE,
        "synthesis": "Local macOS say at 162 wpm with afconvert, silence trimming, level matching and PCM concatenation.",
        "voices": VOICES,
        "limitations": "Daniel and Majed are distinct synthetic voices. Language switches coincide with a voice change. The Egyptian Arabic phrase uses the general Arabic Majed voice. Use bilingual live speakers before interpreting this as a language-only effect.",
        "cue_marker": "cue_end_ms is the end of the trimmed critical phrase segment, including up to 80 ms of tail.",
        "cases": cases,
    }
    (DIRECTORY / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
