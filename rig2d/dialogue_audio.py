"""Per-character dialogue synthesis, audio mixing tracks, and automatic viseme lip sync."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import wave
from pathlib import Path

from audio_engine import speech_cues
from .ai_audio import generate_speech
from .viseme_alignment import align_audio_to_visemes


def _slug(value: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]+", "-", value.strip()).strip("-_").lower()[:32] or "story"


def _default_voice_id(provider: str, character_name: str) -> str:
    voices = {
        "openai": ("alloy", "ash", "ballad", "coral", "echo", "fable", "onyx",
                   "nova", "sage", "shimmer", "verse", "marin", "cedar"),
        "gemini": ("Zephyr", "Puck", "Charon", "Kore", "Fenrir", "Leda", "Orus",
                   "Aoede", "Callirrhoe", "Autonoe", "Enceladus", "Iapetus",
                   "Umbriel", "Algieba", "Despina", "Erinome", "Algenib",
                   "Rasalgethi", "Laomedeia", "Achernar", "Alnilam", "Schedar",
                   "Gacrux", "Pulcherrima", "Achird", "Zubenelgenubi",
                   "Vindemiatrix", "Sadachbia", "Sadaltager", "Sulafat"),
    }
    options = voices[provider]
    index = int.from_bytes(hashlib.sha256(character_name.casefold().encode("utf-8")).digest()[:4], "big")
    return options[index % len(options)]


def _normalise_wav(source: Path, target: Path) -> Path:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg is required to normalize generated dialogue audio")
    subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-i", str(source),
                    "-ar", "44100", "-ac", "2", "-c:a", "pcm_s16le", str(target)],
                   check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return target


def _wav_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as audio:
        rate = audio.getframerate()
        if rate <= 0:
            raise ValueError("invalid WAV sample rate")
        return audio.getnframes() / rate


def _merge_cues(path: Path, offset: float, fps: int = 24):
    raw = speech_cues(path, fps=fps, threshold=0.07)
    if not raw:
        return []
    merged = []
    start, end = raw[0][0], raw[0][1]
    for cue_start, cue_end, _level in raw[1:]:
        if cue_start <= end + 1.5 / fps:
            end = cue_end
        else:
            merged.append({"start": round(offset + start, 4), "end": round(offset + end, 4),
                           "expression": "talking", "priority": 5})
            start, end = cue_start, cue_end
    merged.append({"start": round(offset + start, 4), "end": round(offset + end, 4),
                   "expression": "talking", "priority": 5})
    return merged


def synthesize_manifest_dialogue(manifest_path: str | Path, output_dir: str | Path, *,
                                  provider_mode: str = "both", shot_offset: float = 0.0,
                                  fps: int = 24, default_provider: str | None = None) -> list[tuple[Path, float]]:
    """Synthesize timed lines using each character's locked voice and auto-align 43 visemes.

    Provider selection remains character-specific. Mouth poses are estimated from
    the dialogue text and distributed over each actual synthesized WAV duration.
    No manual phoneme labels or frame-by-frame animation are required.
    """
    if provider_mode not in ("both", "openai", "gemini"):
        raise ValueError("tts provider must be both, openai, or gemini")
    path = Path(manifest_path)
    data = json.loads(path.read_text(encoding="utf-8"))
    metadata = data.setdefault("metadata", {})
    dialogue = metadata.get("dialogue", [])
    scene_duration = float(data.get("duration", float("inf")))
    identities = metadata.get("character_identities", {})
    if not isinstance(dialogue, list) or not isinstance(identities, dict):
        raise ValueError("manifest dialogue or character identities are invalid")
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    tracks = []
    line_index = 0
    for speaker in dialogue:
        name = speaker.get("character")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("dialogue speaker name is missing")
        identity = identities.get(name, {})
        voice_profile = identity.get("voice", {}) if isinstance(identity, dict) else {}
        if not isinstance(voice_profile, dict):
            raise ValueError("voice profile must be an object for " + name)
        locked_provider = voice_profile.get("provider")
        if provider_mode != "both" and locked_provider and locked_provider != provider_mode:
            raise ValueError(f"voice provider lock for {name} is {locked_provider}, not {provider_mode}")
        fallback_provider = (default_provider or os.getenv("AI_TTS_PROVIDER") or os.getenv("AI_PROVIDER"))
        if provider_mode == "both" and not locked_provider and not fallback_provider:
            fallback_provider = ("openai" if os.getenv("OPENAI_API_KEY") else
                                 "gemini" if (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")) else
                                 "openai")
        provider = locked_provider or (provider_mode if provider_mode != "both" else
                                       fallback_provider or "openai")
        voice_id = voice_profile.get("voice_id")
        if not voice_id:
            voice_id = _default_voice_id(provider, name)
        model = voice_profile.get("model") or os.getenv(
            "OPENAI_TTS_MODEL" if provider == "openai" else "GEMINI_TTS_MODEL"
        ) or ("gpt-4o-mini-tts" if provider == "openai" else
              "gemini-2.5-flash-preview-tts")
        if not isinstance(model, str) or not model.strip():
            raise ValueError("voice model must be a non-empty string for " + name)
        actor = next((a for a in data.get("actors", [])
                      if a.get("character_name") == name or a.get("id", "").startswith(_slug(name) + "_")), None)
        if actor is None:
            raise ValueError("dialogue speaker has no matching scene actor: " + name)
        for line in speaker.get("lines", []):
            text = line.get("text", "").strip()
            if not text:
                continue
            start = float(line["start"])
            if start < 0 or start >= scene_duration:
                raise ValueError("dialogue line starts outside the scene duration")
            line_index += 1
            stem = f"line-{line_index:04d}-{_slug(name)}"
            raw_path = out / (stem + (".mp3" if provider == "openai" else ".wav"))
            wav_path = out / (stem + ".pcm.wav")
            language = voice_profile.get("language")
            style = voice_profile.get("style") or "natural animated cinematic"
            instructions = (f"Speak in {language}. " if language else "Speak in the language of the supplied dialogue. ")
            instructions += f"Use a {style} delivery with expressive emotional nuance; do not translate the dialogue."
            cache_signature = hashlib.sha256(json.dumps({
                "text": text, "provider": provider, "voice": voice_id,
                "model": model, "instructions": instructions,
            }, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
            cache_marker = wav_path.with_suffix(wav_path.suffix + ".resume.json")
            cache_valid = False
            if wav_path.is_file() and cache_marker.is_file():
                try:
                    cache_valid = (
                        json.loads(cache_marker.read_text(encoding="utf-8")).get("signature")
                        == cache_signature and _wav_duration(wav_path) > 0
                    )
                except (OSError, ValueError, wave.Error, json.JSONDecodeError):
                    cache_valid = False
            if not cache_valid:
                generate_speech(text, raw_path, provider=provider, voice=voice_id,
                                model=model, instructions=instructions)
                _normalise_wav(raw_path, wav_path)
                marker_tmp = cache_marker.with_name(cache_marker.name + ".tmp")
                marker_tmp.write_text(json.dumps({"signature": cache_signature}), encoding="utf-8")
                marker_tmp.replace(cache_marker)
            absolute_start = shot_offset + start
            tracks.append((wav_path, absolute_start))
            line_id = hashlib.sha256(
                f"{name.casefold()}\\0{start:.4f}\\0{text}".encode("utf-8")
            ).hexdigest()[:16]
            face_cues = _merge_cues(wav_path, start, fps=fps)
            face_track = actor.setdefault("face_events", [])
            face_track[:] = [cue for cue in face_track
                             if cue.get("dialogue_line_id") != line_id]
            for cue in face_cues:
                cue["end"] = min(float(cue["end"]), scene_duration)
                cue["dialogue_line_id"] = line_id
            face_track.extend(cue for cue in face_cues if cue["end"] > cue["start"])
            usable_duration = min(_wav_duration(wav_path), scene_duration - start)
            phoneme_track = actor.setdefault("phonemes", [])
            phoneme_track[:] = [cue for cue in phoneme_track
                                if cue.get("dialogue_line_id") != line_id]
            phoneme_track.extend(
                {**cue, "dialogue_line_id": line_id}
                for cue in align_audio_to_visemes(text, start, usable_duration, wav_path)
            )
    # Sorted cue arrays enable logarithmic lookup during frame rendering.
    for actor in data.get("actors", []):
        if isinstance(actor.get("phonemes"), list):
            actor["phonemes"].sort(key=lambda cue: (cue.get("start", 0), cue.get("end", 0)))
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return tracks
