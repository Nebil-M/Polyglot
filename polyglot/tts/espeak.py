import re
import subprocess
import tempfile
from pathlib import Path

from polyglot.audio import load_pcm16, silence
from polyglot.tts.base import Synthesizer

POLISH = re.compile(r"[ąćęłńóśźżĄĆĘŁŃÓŚŹŻ]|\b(nie|chwila|tu|jest|napisane|może|tak)\b", re.IGNORECASE)
VOICES = ["en-us+f3", "en+m3", "en-us+m1", "en+f4"]


class EspeakTTS(Synthesizer):
    """Robotic offline placeholder speech, only for checking the pipeline runs. Polish sentences use the Polish voice."""

    name = "espeak"

    def __init__(self):
        self.voices = {}

    def synth(self, text: str, voice: str, previous_text: str = "") -> bytes:
        english = self.voices.setdefault(voice, VOICES[len(self.voices) % len(VOICES)])
        pcm = bytearray()
        with tempfile.TemporaryDirectory() as tmp:
            wav = Path(tmp) / "line.wav"
            for sentence in re.split(r"(?<=[.!?])\s+", text):
                language = "pl" if POLISH.search(sentence) else english
                subprocess.run(["espeak-ng", "-v", language, "-s", "155", "-w", str(wav), sentence], check=True)
                pcm += load_pcm16(wav) + silence(0.15)
        return bytes(pcm)
