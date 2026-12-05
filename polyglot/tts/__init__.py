"""Text-to-speech providers that turn task scripts into call audio: `elevenlabs[:model]` or `espeak` (robotic, offline)."""

from pathlib import Path
from typing import List

from polyglot.audio import silence, write_wav
from polyglot.record import CallRecord, load_situation
from polyglot.tts.base import Synthesizer

DEFAULT_FOLLOW_UP_VOICE = "CwhRBWXzGAHq8TQ4Fs17"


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
    """Write each record's call audio, and each situation's follow-up question if it has none yet."""
    written = []
    for name in sorted({r.situation for r in records}):
        situation = load_situation(situations_dir / name)
        follow_up = (situations_dir / name / situation.follow_up.audio).resolve()
        if not follow_up.exists():
            write_wav(follow_up, tts.synth(situation.follow_up.text, situation.follow_up.voice or DEFAULT_FOLLOW_UP_VOICE))
            written.append(follow_up)
        for record in (r for r in records if r.situation == name):
            out = Path(record.call_audio)
            if out.exists() and not overwrite:
                continue
            pcm, previous = bytearray(), {}
            for turn in record.turns:
                pcm += tts.synth(turn.text, situation.speakers[turn.speaker], previous.get(turn.speaker, ""))
                pcm += silence(0.6)
                previous[turn.speaker] = turn.text
            write_wav(out, bytes(pcm))
            written.append(out)
    return written
