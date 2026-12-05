import json
import os
from urllib.request import Request, urlopen

from polyglot.audio import SAMPLE_RATE
from polyglot.tts.base import Synthesizer

API = "https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format=pcm_24000"
# CoSE-E settings. Have a bilingual speaker check non-English lines before treating the audio as benchmark data.
SETTINGS = {"stability": 0.5, "similarity_boost": 0.75, "style": 0.2, "use_speaker_boost": True}


class ElevenLabsTTS(Synthesizer):
    def __init__(self, model: str = "eleven_multilingual_v2"):
        assert SAMPLE_RATE == 24000
        self.model = model
        self.name = f"elevenlabs:{model}"

    def synth(self, text: str, voice: str, previous_text: str = "") -> bytes:
        body = {"text": text, "model_id": self.model, "voice_settings": SETTINGS, "previous_text": previous_text or None}
        request = Request(
            API.format(voice=voice),
            data=json.dumps(body).encode(),
            headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"], "Content-Type": "application/json"},
        )
        with urlopen(request, timeout=120) as response:
            return response.read()
