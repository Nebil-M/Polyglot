"""Render the Polyglot waveform timeline as a captioned MP4."""

from bisect import bisect_right
from dataclasses import dataclass
from math import ceil
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import wave

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont


FPS, RATE = 24, 24_000
SAMPLES_PER_FRAME = RATE // FPS
WIDTH, HEIGHT = 1280, 720
WHITE, MUTED = "#F1F5FA", "#AEBBCD"
AQUA, AMBER, CORAL = "#71E6D0", "#FFDAA3", "#FF9A9D"
PANEL, STROKE = "#151F2D", "#2E3C50"


def avenir(size, index):
    return ImageFont.truetype("/System/Library/Fonts/Avenir Next.ttc", size, index=index)


FONT = {
    "title": avenir(53, 0),
    "wordmark": avenir(28, 0),
    "body": avenir(22, 5),
    "mono": ImageFont.truetype("/System/Library/Fonts/SFNSMono.ttf", 15),
    "small": avenir(18, 2),
    "panel": avenir(30, 0),
    "caption": avenir(32, 2),
}


@dataclass(frozen=True)
class Card:
    label: str
    result: str
    detail: str
    tone: str


@dataclass(frozen=True)
class Outcome:
    request: str
    action: str
    correct: bool


@dataclass(frozen=True)
class Scene:
    title: str
    context: str
    cards: tuple[Card, ...] = ()
    footer: str = ""
    note: str = ""
    outcome: Outcome | None = None


@dataclass(frozen=True)
class Caption:
    start: float
    end: float
    text: str
    speaker: str
    tone: str


def wav_samples(path, first=0, limit=None):
    with wave.open(str(path), "rb") as wav:
        assert (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) == (1, 2, RATE), path
        wav.setpos(first)
        duration = wav.getnframes() if limit is None else limit
        return np.frombuffer(wav.readframes(duration - first), dtype="<i2")


def level(samples):
    values = samples.astype(np.float32)
    voiced = values[np.abs(values) > 450]
    rms = np.sqrt(np.mean(voiced ** 2))
    gain = min(3650 / rms, 30_000 / np.max(np.abs(values)))
    return (values * gain).astype("<i2")


class Timeline:
    def __init__(self):
        self.clips = []
        self.scenes = []
        self.captions = []
        self.frames = 0

    def add(self, scene, samples, captions, *, lead=0.13, tail=0.30):
        start = self.frames / FPS
        lead_frames = round(lead * FPS)
        voice = level(samples)
        frames = lead_frames + ceil(len(voice) / SAMPLES_PER_FRAME) + round(tail * FPS)
        audio = np.zeros(frames * SAMPLES_PER_FRAME, dtype="<i2")
        offset = lead_frames * SAMPLES_PER_FRAME
        audio[offset:offset + len(voice)] = voice
        self.clips.append(audio)
        self.scenes.append((self.frames, scene))
        self.frames += frames
        for index, (when, text, speaker, tone) in enumerate(captions):
            stop = captions[index + 1][0] if index + 1 < len(captions) else None
            end = self.frames / FPS - 0.025 if stop is None else start + lead_frames / FPS + stop
            begun = start if index == 0 else start + lead_frames / FPS + when
            self.captions.append(Caption(begun, end, text, speaker, tone))

    def text(self, scene, seconds):
        frames = round(seconds * FPS)
        self.scenes.append((self.frames, scene))
        self.clips.append(np.zeros(frames * SAMPLES_PER_FRAME, dtype="<i2"))
        self.frames += frames


def graphics(scene, template):
    image = template.copy()
    draw = ImageDraw.Draw(image)
    draw.text((76, 108), scene.title, WHITE, FONT["title"])
    draw.text((78, 183), scene.context, MUTED, FONT["body"])
    if scene.note:
        draw.rounded_rectangle((76, 340, 1204, 492), radius=14, fill=PANEL, outline=STROKE)
        draw.multiline_text((102, 368), scene.note, WHITE, FONT["caption"], spacing=10)
    card_count = max(1, len(scene.cards))
    gap = 22
    card_width = (WIDTH - 152 - (card_count - 1) * gap) // card_count
    for i, card in enumerate(scene.cards):
        x = 76 + i * (card_width + gap)
        draw.rounded_rectangle((x, 343, x + card_width, 497), radius=14, fill=PANEL, outline=STROKE, width=1)
        draw.text((x + 24, 366), card.label, MUTED, FONT["mono"])
        draw.text((x + 24, 394), card.result, card.tone, FONT["panel"])
        draw.text((x + 24, 450), card.detail, WHITE, FONT["small"])
    if scene.footer:
        draw.text((WIDTH / 2, 534), scene.footer, MUTED, FONT["body"], anchor="mm")
    if scene.outcome:
        outcome = scene.outcome
        accent = AQUA if outcome.correct else CORAL
        fill = "#102B2B" if outcome.correct else "#401B27"
        status = "CORRECT ACTION" if outcome.correct else "WRONG ACTION"
        draw.rounded_rectangle((1014, 123, 1204, 167), radius=9, fill=fill, outline=accent)
        draw.text((1109, 145), status, accent, FONT["mono"], anchor="mm")
        draw.rounded_rectangle((76, 433, 1204, 536), radius=12, fill=fill, outline=accent)
        draw.line((640, 452, 640, 517), fill=accent)
        draw.text((100, 451), "CALLER ASKED", MUTED, FONT["mono"])
        draw.text((100, 477), outcome.request, WHITE, FONT["panel"])
        draw.text((664, 451), "ACTION LOG", accent, FONT["mono"])
        draw.text((664, 477), outcome.action, accent, FONT["panel"])
    return image


def base_background(*, failure=False):
    dark = np.array([29, 13, 23] if failure else [13, 19, 28])
    glow = np.array([68, 24, 37] if failure else [18, 31, 44])
    x, y = np.meshgrid(np.arange(WIDTH), np.arange(HEIGHT))
    spot = np.exp(-(((x - 610) / 670) ** 2 + ((y - 301) / 172) ** 2))
    image = Image.fromarray((dark + spot[:, :, None] * (glow - dark)).astype(np.uint8))
    draw = ImageDraw.Draw(image)
    for x, span in zip(range(76, 105, 7), (7, 13, 20, 12, 6)):
        draw.line((x, 54 - span / 2, x, 54 + span / 2), AQUA, 3)
    draw.text((120, 34), "Polyglot", WHITE, FONT["wordmark"])
    draw.text((1203, 52), "SIMULATED ACTIONS", MUTED, FONT["mono"], anchor="rm")
    draw.line((76, 82, 1204, 82), "#29374A")
    return image


def wrap(draw, text):
    font = FONT["caption"]
    lines, line = [], ""
    for word in text.split():
        expanded = (line + " " + word).strip()
        if draw.textlength(expanded, font=font) > 1020:
            lines.append(line)
            line = word
        else:
            line = expanded
    return lines + [line]


def draw_frame(background, peaks, frame, total, caption, scene, scene_start, scene_end, trace_end):
    image = background.copy()
    draw = ImageDraw.Draw(image)
    color = caption.tone if caption else AQUA
    text_scene = bool(scene.cards or scene.note)
    x0, x1, center = 76, 1204, 275 if text_scene else 313
    scale = 38 if text_scene else 96
    wave_frame = trace_end - round(2.55 * FPS) if text_scene else frame
    minimum = 0 if text_scene else scene_start * 150 // FPS
    maximum = (trace_end if text_scene else scene_end) * 150 // FPS
    draw.line((x0, center, x1, center), "#314459")
    grid_depth = 34 if text_scene else 66
    for x in range(x0, x1 + 1, 47):
        draw.line((x, center - grid_depth, x, center + grid_depth), "#283648")
    if not text_scene:
        draw.line((640, 233, 640, 393), "#415971")
    for x in range(x0, x1 + 1, 5):
        offset = round((x - 640) * 2.55 / (x1 - 640) * 150)
        i = wave_frame * 150 // FPS + offset
        peak = peaks[i] if minimum <= i < maximum else 0.0
        height = int((peak ** 0.77) * scale)
        bar = "#54768B" if text_scene or x > 640 else color
        if height > 2:
            draw.rounded_rectangle((x - 1, center - height, x + 1, center + height), radius=1, fill=bar)
    if not text_scene:
        draw.ellipse((637, 230, 643, 236), fill=color)

    if caption:
        draw.text((76, 233), caption.speaker, color, FONT["mono"], anchor="ls", stroke_width=4, stroke_fill="#101823")
        lines = wrap(draw, caption.text)
        lowest = 635
        top = lowest - len(lines) * 40
        width = max(draw.textlength(line, font=FONT["caption"]) for line in lines) + 56
        draw.rounded_rectangle((640 - width / 2, top - 7, 640 + width / 2, lowest + 7),
                               radius=10, fill="#090E16", outline="#233042", width=1)
        for index, line in enumerate(lines):
            draw.text((640, top + index * 40 + 19), line, WHITE, FONT["caption"], anchor="mm")

    draw.rounded_rectangle((76, 669, 1109, 672), radius=2, fill="#2C3B4F")
    end = 76 + 1033 * (frame + 1) / total
    draw.line((76, 670, end, 670), color, 3)
    draw.text((1204, 670), f"{frame // (60 * FPS)}:{frame // FPS % 60:02d}", MUTED, FONT["mono"], anchor="rm")
    return image


def srt_stamp(time):
    ms = round(time * 1000)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def render(timeline, media_path, subtitle_path):
    media_path, subtitle_path = Path(media_path), Path(subtitle_path)
    if not 0 < timeline.frames / FPS < 120:
        raise ValueError("The waveform demo must be between zero and 120 seconds")
    media_path.parent.mkdir(parents=True, exist_ok=True)
    subtitle_path.parent.mkdir(parents=True, exist_ok=True)

    mixed = np.concatenate(timeline.clips)
    quantum = RATE // 150
    power = np.pad(mixed.astype(np.float32) / 32768,
                   (0, -len(mixed) % quantum)).reshape(-1, quantum)
    energy = np.clip(np.sqrt(np.mean(power ** 2, axis=1)) * 4.8, 0, 1)
    visual = base_background()
    failure_visual = base_background(failure=True)
    cached = {
        scene: graphics(scene, failure_visual if scene.outcome and not scene.outcome.correct else visual)
        for _, scene in timeline.scenes
    }
    scenes = [start for start, _ in timeline.scenes] + [timeline.frames]
    trace_ends = []
    last_dialogue_end = 0
    for index, (_, scene) in enumerate(timeline.scenes):
        if not (scene.cards or scene.note):
            last_dialogue_end = scenes[index + 1]
        trace_ends.append(last_dialogue_end)
    subs = [caption.start for caption in timeline.captions]

    with TemporaryDirectory(prefix=".waveform-", dir=media_path.parent) as work:
        audio_path = Path(work) / "program.wav"
        temporary_mp4 = Path(work) / "waveform.mp4"
        with wave.open(str(audio_path), "wb") as wav:
            wav.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
            wav.writeframes(mixed.tobytes())
        command = [
            imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-loglevel", "error", "-y",
            "-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", f"{WIDTH}x{HEIGHT}",
            "-framerate", str(FPS), "-i", "pipe:0", "-i", str(audio_path),
            "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(temporary_mp4),
        ]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            for frame in range(timeline.frames):
                scene_index = bisect_right(scenes, frame) - 1
                scene = timeline.scenes[scene_index][1]
                seconds = frame / FPS
                index = bisect_right(subs, seconds) - 1
                caption = timeline.captions[index] if index >= 0 and seconds < timeline.captions[index].end else None
                image = draw_frame(cached[scene], energy, frame, timeline.frames, caption,
                                   scene, scenes[scene_index], scenes[scene_index + 1],
                                   trace_ends[scene_index])
                encoder.stdin.write(image.tobytes())
            encoder.stdin.close()
            if encoder.wait():
                raise RuntimeError("FFmpeg could not encode the waveform video")
        temporary_mp4.replace(media_path)

    subtitle_lines = []
    for index, caption in enumerate(timeline.captions, 1):
        label = caption.speaker.replace("  ·  ", " / ").title()
        label = label.replace("Openai", "OpenAI").replace("Elevenlabs", "ElevenLabs")
        subtitle_lines.append(f"{index}\n{srt_stamp(caption.start)} --> {srt_stamp(caption.end)}\n[{label}] {caption.text}\n")
    subtitle_path.write_text("\n".join(subtitle_lines), encoding="utf-8")
    print(f"Rendered {timeline.frames / FPS:.2f} s with {len(subtitle_lines)} English caption cues.")
    for begin, scene in timeline.scenes:
        print(f"{begin / FPS:6.2f}  {scene.title}")
