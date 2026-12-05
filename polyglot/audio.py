import io
from array import array
import subprocess
import wave
from pathlib import Path

SAMPLE_RATE = 24000


def _resample_linear(pcm: bytes, src_rate: int, dst_rate: int) -> bytes:
    src = array("h", pcm)
    n = int(len(src) * dst_rate / src_rate)
    if not src or n == 0:
        return b""
    step, last, out = src_rate / dst_rate, len(src) - 1, array("h", bytes(2 * n))
    for i in range(n):
        x = i * step
        j = min(int(x), last)
        k = min(j + 1, last)
        out[i] = int(src[j] + (src[k] - src[j]) * (x - j))
    return out.tobytes()


def load_pcm16(path: Path) -> bytes:
    """Decode audio to 24 kHz mono 16-bit PCM. WAV is decoded in pure Python; other formats need ffmpeg."""
    path = Path(path)
    if path.suffix.lower() == ".wav":
        with wave.open(str(path), "rb") as f:
            channels, width, rate, frames = f.getnchannels(), f.getsampwidth(), f.getframerate(), f.readframes(f.getnframes())
        if width == 2:
            pcm = array("h", frames)
            if channels > 1:
                pcm = array("h", (sum(pcm[i:i + channels]) // channels for i in range(0, len(pcm), channels)))
            return _resample_linear(pcm.tobytes(), rate, SAMPLE_RATE)
    result = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-f", "s16le", "-ac", "1", "-ar", str(SAMPLE_RATE), "-"],
        check=True,
        capture_output=True,
    )
    return result.stdout


def resample(pcm: bytes, src_rate: int, dst_rate: int) -> bytes:
    return pcm if src_rate == dst_rate else _resample_linear(pcm, src_rate, dst_rate)


def wav_bytes(pcm: bytes, sample_rate: int = SAMPLE_RATE) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(sample_rate)
        f.writeframes(pcm)
    return buffer.getvalue()


def write_wav(path: Path, pcm: bytes, sample_rate: int = SAMPLE_RATE) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(sample_rate)
        f.writeframes(pcm)


def silence(seconds: float, sample_rate: int = SAMPLE_RATE) -> bytes:
    return b"\x00\x00" * int(seconds * sample_rate)


def duration_seconds(pcm: bytes, sample_rate: int = SAMPLE_RATE) -> float:
    return len(pcm) / 2 / sample_rate
