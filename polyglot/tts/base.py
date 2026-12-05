from abc import ABC, abstractmethod


class Synthesizer(ABC):
    """Speaks one line in a given voice as mono 24 kHz 16-bit PCM."""

    name: str

    @abstractmethod
    def synth(self, text: str, voice: str, previous_text: str = "") -> bytes: ...
