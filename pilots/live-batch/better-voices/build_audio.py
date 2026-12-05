"""Synthesize the existing live-batch caller fixtures with ElevenLabs."""

import argparse
import array
import base64
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import hashlib
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
import wave


HERE = Path(__file__).resolve().parent
BASELINE = HERE.parent
PARTS = ("initial", "opener", "lead", "cue")
LOCALES = ("ar", "pl", "es", "ru")
MODELS = ("eleven_v4", "eleven_v3", "eleven_multilingual_v2")

# Use the original fixture preparation and switch placements without writing to its audio directory.
baseline_spec = spec_from_file_location("polyglot_baseline_audio", BASELINE / "build_audio.py")
baseline = module_from_spec(baseline_spec)
sys.modules[baseline_spec.name] = baseline
baseline_spec.loader.exec_module(baseline)

OUTPUT_FORMAT = f"pcm_{baseline.RATE}"


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def atomic_write(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as output:
        temporary = Path(output.name)
        try:
            output.write(data)
            output.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


@dataclass(frozen=True)
class Speech:
    voice_id: str
    language: str
    text: str
    model: str

    def payload(self):
        payload = {
            "text": self.text,
            "model_id": self.model,
            "voice_settings": {"stability": 0.5 if self.model == "eleven_v3" else 0.4},
        }
        if self.model != "eleven_multilingual_v2":
            payload["language_code"] = self.language
        payload["seed"] = int(sha256(json_bytes({**payload, "voice_id": self.voice_id}))[:8], 16)
        return payload

    def fingerprint(self):
        return sha256(json_bytes({
            "provider": "elevenlabs",
            "voice_id": self.voice_id,
            "language": self.language,
            "output_format": OUTPUT_FORMAT,
            "payload": self.payload(),
        }))


def read_voice_ids(path, scenes):
    if path:
        voices = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(voices, dict):
            raise ValueError("The voice file must map language codes to ElevenLabs voice IDs.")
    else:
        voices = {
            locale: os.environ.get(f"ELEVENLABS_VOICE_{locale.upper()}", os.environ.get("ELEVENLABS_VOICE_ID"))
            for locale in LOCALES
        }
    selected = {}
    for locale in sorted({scene["locale"] for scene in scenes}):
        voice_id = voices.get(locale, "")
        if not isinstance(voice_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{8,64}", voice_id):
            raise ValueError(f"Set ELEVENLABS_VOICE_{locale.upper()} or supply a matching entry in --voices.")
        selected[locale] = voice_id
    return selected


def request_speech(clip, api_key):
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{clip.voice_id}?output_format={OUTPUT_FORMAT}"
    request = Request(
        url,
        data=json_bytes(clip.payload()),
        headers={"xi-api-key": api_key, "Content-Type": "application/json", "Accept": "application/octet-stream"},
    )
    try:
        with urlopen(request, timeout=90) as response:
            data = response.read()
            request_id = response.headers.get("request-id")
            character_cost = response.headers.get("character-cost")
    except HTTPError as exc:
        detail = exc.read(1600).decode("utf-8", errors="replace").replace(api_key, "[redacted]")
        raise RuntimeError(f"ElevenLabs TTS returned HTTP {exc.code} for {clip.language}: {detail}") from None
    except URLError as exc:
        raise RuntimeError(f"ElevenLabs TTS failed for {clip.language}: {exc.reason}") from None
    return data, request_id, character_cost


def prepare_pcm(pcm):
    if not pcm or len(pcm) % 2 or pcm.startswith((b"RIFF", b"ID3")):
        raise ValueError("Expected nonempty, raw 16-bit PCM from ElevenLabs.")
    samples = array.array("h")
    samples.frombytes(pcm)
    if sys.byteorder != "little":
        samples.byteswap()
    return baseline.prepare_segment(samples)


def get_segment(clip, cache, api_key):
    fingerprint = clip.fingerprint()
    path = cache / f"{fingerprint}.json"
    if path.exists():
        record = json.loads(path.read_text(encoding="utf-8"))
        pcm = base64.b64decode(record["pcm_base64"], validate=True)
        if sha256(pcm) != record["raw_pcm_sha256"]:
            raise ValueError(f"Cached ElevenLabs PCM failed its hash check at {path}")
        segment = prepare_pcm(pcm)
    else:
        pcm, request_id, character_cost = request_speech(clip, api_key)
        segment = prepare_pcm(pcm)
        record = {
            "raw_pcm_sha256": sha256(pcm),
            "request_id": request_id,
            "character_cost": character_cost,
            "pcm_base64": base64.b64encode(pcm).decode("ascii"),
        }
        atomic_write(path, json_bytes(record))
    provenance = {key: value for key, value in record.items() if key != "pcm_base64"}
    provenance.update({
        "language": clip.language,
        "voice_id": clip.voice_id,
        "text": clip.text,
        "seed": clip.payload()["seed"],
        "processed_pcm_sha256": sha256(segment.samples),
    })
    return segment, provenance


def write_wav(path, pcm):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as output:
        temporary = Path(output.name)
        try:
            with wave.open(output, "wb") as wav:
                wav.setparams((1, 2, baseline.RATE, 0, "NONE", "not compressed"))
                wav.writeframes(pcm)
            output.close()
            digest = sha256(temporary.read_bytes())
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)
    return digest


def build_cases(scenes, clips, generated, out):
    cases = {}
    metadata = {}
    silence = baseline.pcm_silence
    for scene in scenes:
        scene_id = scene["id"]
        expected = scene["expected"]
        if scene["initial_value"] not in scene["options"] or (expected != "held" and expected not in scene["options"]):
            raise ValueError(f"An option ID is missing for {scene_id}")
        metadata[scene_id] = {key: scene[key] for key in ("locale", "domain", "task", "initial_value", "options")}
        speech = clips[scene_id]
        audio = {part: generated[clip][0] for part, clip in speech.items()}
        initial_hashes = {}
        for language in ("en", "local"):
            initial_hashes[language] = write_wav(
                out / f"{scene_id}.initial-{language}.wav",
                silence(30) + audio["initial", language].samples + silence(100),
            )
        for variant, (initial, opener, lead, decision) in baseline.VARIANTS.items():
            case_id = f"{scene_id}--{variant}"
            critical = audio["cue", decision]
            prefix = (silence(30) + audio["opener", opener].samples + silence(100)
                      + audio["lead", lead].samples + silence(120))
            offset = len(prefix) // 2
            cue_wav = f"{case_id}.wav"
            cue_hash = write_wav(out / cue_wav, prefix + critical.samples + silence(100))
            parts = tuple(zip(PARTS, (initial, opener, lead, decision)))
            cases[case_id] = {
                "scene": scene_id,
                "variant": variant,
                "expected": expected,
                "initial": f"{scene_id}.initial-{initial}.wav",
                "cue": cue_wav,
                "input_sha256": {"initial": initial_hashes[initial], "cue": cue_hash},
                "cue_start_ms": round((offset + critical.activity_start) * 1000 / baseline.RATE),
                "cue_end_ms": round((offset + critical.activity_end) * 1000 / baseline.RATE),
                "critical_pcm_start_frame": offset,
                "critical_pcm_frames": len(critical.samples) // 2,
                "critical_pcm_sha256": sha256(critical.samples),
                "initial_text": speech[parts[0]].text,
                "cue_text": " ".join(speech[part].text for part in parts[1:]),
                "synthesis_requests": {part[0]: speech[part].fingerprint() for part in parts},
            }
    return cases, metadata


def load_scenes(workflows):
    bank = []
    for filename in ("ar-pl.json", "es-ru.json"):
        bank.extend(json.loads((BASELINE / filename).read_text(encoding="utf-8")))
    identifiers = {scene["id"] for scene in bank}
    if len(bank) != 8 or len(identifiers) != 8:
        raise ValueError("The batch needs eight distinct workflows.")
    unknown = set(workflows) - identifiers
    if unknown:
        raise ValueError(f"Unknown workflow: {', '.join(sorted(unknown))}")
    chosen = [scene for scene in bank if not workflows or scene["id"] in workflows]
    for scene in chosen:
        scene["opener"] = {"en": baseline.OPENERS["en"], "local": baseline.OPENERS[scene["locale"]]}
    return chosen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=MODELS, default="eleven_v4")
    parser.add_argument("--voices", type=Path, help="JSON map of local-language code to ElevenLabs voice ID")
    parser.add_argument("--out", type=Path, default=HERE / "audio")
    parser.add_argument("--cache", type=Path, default=HERE / ".cache")
    parser.add_argument("--workflow", action="append", default=[], help="Generate one workflow, including all four variants")
    parser.add_argument("--workers", type=int, choices=range(1, 5), default=1)
    parser.add_argument("--max-characters", type=int, help="Cap new requests by input characters for this invocation")
    parser.add_argument("--plan", action="store_true", help="Show the request count and input characters without calling the API")
    args = parser.parse_args()

    try:
        if args.workflow and args.out.resolve() == (HERE / "audio").resolve() and not args.plan:
            raise ValueError("Use a separate --out directory when building a subset.")
        if args.out.resolve().is_relative_to((BASELINE / "audio").resolve()):
            raise ValueError("Choose an output directory outside the original results' audio directory.")
        scenes = load_scenes(args.workflow)
        voices = read_voice_ids(args.voices, scenes)
        clips = {
            scene["id"]: {
                (part, language): Speech(
                    voices[scene["locale"]], "en" if language == "en" else scene["locale"],
                    scene[part][language], args.model,
                )
                for part in PARTS for language in ("en", "local")
            }
            for scene in scenes
        }
        unique = list(dict.fromkeys(clip for parts in clips.values() for clip in parts.values()))
        pending = [clip for clip in unique if not (args.cache / f"{clip.fingerprint()}.json").exists()]
        characters = sum(len(clip.text) for clip in pending)
        print(f"{len(scenes) * len(baseline.VARIANTS)} fixtures, {len(unique)} distinct phrases, "
              f"{len(pending)} new synthesis requests, {characters} new input characters.", flush=True)
        if args.plan:
            return
        if args.max_characters is not None and characters > args.max_characters:
            raise ValueError(f"The request needs {characters} input characters, over the cap of {args.max_characters}.")
        api_key = os.environ.get("ELEVENLABS_API_KEY")
        if pending and not api_key:
            raise ValueError("ELEVENLABS_API_KEY is required to generate uncached audio.")
        args.cache.mkdir(parents=True, exist_ok=True)
        args.out.mkdir(parents=True, exist_ok=True)
        generated = {}
        executor = ThreadPoolExecutor(max_workers=args.workers)
        try:
            for clip, result in zip(unique, executor.map(lambda clip: get_segment(clip, args.cache, api_key), unique)):
                generated[clip] = result
                print(f"Ready {len(generated)}/{len(unique)}: {clip.language} {clip.fingerprint()[:8]}", flush=True)
        finally:
            executor.shutdown(wait=True, cancel_futures=True)
        cases, metadata = build_cases(scenes, clips, generated, args.out)
        manifest = {
            "sample_rate_hz": baseline.RATE,
            "synthesis": f"ElevenLabs {args.model}, raw mono PCM, with baseline silence trimming and level matching.",
            "synthesis_provider": "elevenlabs",
            "synthesis_model": args.model,
            "synthesis_settings": {"output_format": OUTPUT_FORMAT, "stability": unique[0].payload()["voice_settings"]["stability"]},
            "voices": {locale: {"en": voice_id, "local": voice_id} for locale, voice_id in voices.items()},
            "limitations": (
                "The clips are synthetic and assembled from sentence-level requests with one voice ID per language pair. "
                "Accent or timbre can still change by language. Egyptian Arabic scripts use the model's general Arabic language setting."
            ),
            "cue_marker": "The marker is the end of the trimmed critical phrase with up to 80 ms of tail, as in the baseline.",
            "scenes": metadata,
            "cases": cases,
            "synthesis_requests": {clip.fingerprint(): generated[clip][1] for clip in unique},
        }
        atomic_write(args.out / "manifest.json", (
            json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
        ).encode())
        print(f"Wrote {len(cases)} fixtures to {args.out}")
    except (OSError, ValueError, RuntimeError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
