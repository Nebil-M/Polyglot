import base64
import os
from pathlib import Path

from polyglot.client import async_client, model_id

DEFAULT_ASR = "elevenlabs/scribe_v2"
TRANSCRIBE_PROMPT = "Transcribe this audio verbatim in the language spoken. Output only the transcript."


async def transcribe_elevenlabs(wav_path, model: str = "scribe_v2") -> str:
    import httpx

    async with httpx.AsyncClient(timeout=120) as http:
        with open(wav_path, "rb") as f:
            response = await http.post(
                "https://api.elevenlabs.io/v1/speech-to-text",
                headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"]},
                data={"model_id": model},
                files={"file": ("answer.wav", f, "audio/wav")},
            )
    response.raise_for_status()
    return response.json()["text"]


async def transcribe(wav_path, model: str = DEFAULT_ASR) -> str:
    """Speech-to-text of a model's spoken answer: ElevenLabs Scribe, an OpenAI transcription model, or an audio-input
    chat model (Vercel AI Gateway has no transcription endpoint)."""
    if model.startswith("elevenlabs/"):
        return await transcribe_elevenlabs(wav_path, model.split("/", 1)[1])
    client = async_client()
    if "transcribe" in model or "whisper" in model:
        with open(wav_path, "rb") as f:
            result = await client.audio.transcriptions.create(model=model_id(model), file=f)
        return result.text
    audio = base64.b64encode(Path(wav_path).read_bytes()).decode()
    response = await client.chat.completions.create(
        model=model_id(model),
        modalities=["text"],
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": TRANSCRIBE_PROMPT},
                    {"type": "input_audio", "input_audio": {"data": audio, "format": "wav"}},
                ],
            }
        ],
    )
    return response.choices[0].message.content or ""
