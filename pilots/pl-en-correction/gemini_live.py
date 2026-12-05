"""Replay two recordings in one Gemini Live turn and capture its spoken answer."""

import asyncio
import io
import wave


DEFAULT_MODEL = "gemini-4-live"
INPUT_RATE = 16000
OUTPUT_RATE = 24000
SAMPLE_WIDTH = 2
BYTES_PER_SECOND = INPUT_RATE * SAMPLE_WIDTH
BETWEEN_RECORDINGS_PCM = bytes(BYTES_PER_SECOND // 2)


def spoken_answer(
    api_key: str, model: str, call_pcm: bytes, follow_up_pcm: bytes, instructions: str
) -> tuple[bytes, str]:
    """Accept 16 kHz mono PCM and return a 24 kHz WAV and optional transcript."""
    try:
        from google import genai
        from google.genai import errors, types
        from websockets.exceptions import WebSocketException
    except ImportError as error:
        raise RuntimeError("Install the Gemini Live SDK with python3 -m pip install google-genai") from error

    async def replay() -> tuple[bytes, str]:
        configuration = {
            "response_modalities": ["AUDIO"],
            "system_instruction": instructions,
            "output_audio_transcription": {},
            "realtime_input_config": {"automatic_activity_detection": {"disabled": True}},
        }
        pcm = call_pcm + BETWEEN_RECORDINGS_PCM + follow_up_pcm
        audio_chunks = []
        transcript_chunks = []
        async with genai.Client(
            vertexai=False, api_key=api_key, http_options={"api_version": "v1beta"}
        ).aio as client:
            async with client.live.connect(model=model, config=configuration) as session:
                await session.send_realtime_input(activity_start=types.ActivityStart())
                for offset in range(0, len(pcm), BYTES_PER_SECOND):
                    chunk = pcm[offset : offset + BYTES_PER_SECOND]
                    await session.send_realtime_input(
                        audio=types.Blob(data=chunk, mime_type="audio/pcm;rate=16000")
                    )
                await session.send_realtime_input(activity_end=types.ActivityEnd())

                async for message in session.receive():
                    content = message.server_content
                    if content is None:
                        continue
                    if content.interrupted:
                        raise RuntimeError("Gemini Live interrupted its answer")
                    if content.output_transcription and content.output_transcription.text:
                        transcript_chunks.append(content.output_transcription.text)
                    if content.model_turn:
                        for part in content.model_turn.parts or []:
                            if part.inline_data and part.inline_data.data:
                                audio_chunks.append(part.inline_data.data)
                    if content.turn_complete:
                        break
                else:
                    raise RuntimeError("Gemini Live disconnected before completing its turn")

        answer_pcm = b"".join(audio_chunks)
        if not answer_pcm or len(answer_pcm) % SAMPLE_WIDTH:
            raise RuntimeError("Gemini Live did not return valid PCM answer audio")

        answer = io.BytesIO()
        with wave.open(answer, "wb") as output:
            output.setnchannels(1)
            output.setsampwidth(SAMPLE_WIDTH)
            output.setframerate(OUTPUT_RATE)
            output.writeframes(answer_pcm)
        return answer.getvalue(), "".join(transcript_chunks).strip()

    try:
        return asyncio.run(asyncio.wait_for(replay(), timeout=120))
    except asyncio.TimeoutError as error:
        raise RuntimeError("Gemini Live timed out before returning a complete answer") from error
    except (errors.APIError, OSError, WebSocketException) as error:
        raise RuntimeError(f"Gemini Live request failed for {model}: {error}") from error
