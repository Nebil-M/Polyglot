"""Text-to-speech providers that turn task scripts into caller audio: `elevenlabs[:model]` or `espeak` (robotic, offline)."""

from pathlib import Path
from typing import List

from polyglot.audio import write_wav
from polyglot.record import CallRecord, load_situation
from polyglot.tts.base import Synthesizer

def get_tts(spec: str) -> Synthesizer:
    provider, _, name = spec.partition(":")
    if provider == "elevenlabs":
        from polyglot.tts.elevenlabs import ElevenLabsTTS

        return ElevenLabsTTS(model=name or "eleven_multilingual_v2")
    if provider == "espeak":
        from polyglot.tts.espeak import EspeakTTS

        return EspeakTTS()
    raise ValueError(f"Unknown TTS provider: {provider}")


def make_audio(records: List[CallRecord], situations_dir: Path, tts: Synthesizer, overwrite: bool = False) -> List[Path]:
    """Write one audio file per caller turn for each record, in the situation's voice."""
    written = []
    for record in records:
        voice = load_situation(situations_dir / record.situation).voice
        previous = ""
        for text, path in zip(record.turns, map(Path, record.turn_audio)):
            if overwrite or not path.exists():
                write_wav(path, tts.synth(text, voice, previous))
                written.append(path)
            previous = text
    return written
