"""End-to-end offline story planning, shot rendering and MP4 assembly."""
import argparse
import json
import math
import shutil
import subprocess
import tempfile
from pathlib import Path

from plan_story import plan_story
from produce_scene import produce_manifest
from rig2d.dialogue_audio import synthesize_manifest_dialogue
from rig2d.audio_engine_bridge import mux_audio_track
from rig2d.procedural_audio import generate_music, scene_effect_tracks


MAX_SHOT_SECONDS = 12.0


def _concat_quote(path: Path) -> str:
    # FFmpeg concat-demuxer single-quote escaping.
    value = path.resolve().as_posix().replace("'", "'\\''")
    return "file \'" + value + "\'"


def _retime_manifest(path: Path, duration: float) -> None:
    """Stretch a planned shot to its allocated duration without changing event timing ratios."""
    data = json.loads(path.read_text(encoding="utf-8"))
    old_duration = float(data.get("duration", 0))
    if old_duration <= 0 or duration <= 0:
        raise ValueError("shot durations must be positive")
    scale = duration / old_duration
    data["duration"] = float(duration)
    for actor in data.get("actors", []):
        for key in ("motion", "face_events", "phonemes"):
            for event in actor.get(key, []):
                for field in ("start", "end"):
                    if field in event:
                        event[field] = round(float(event[field]) * scale, 4)
    for keyframe in data.get("camera", []):
        if "time" in keyframe:
            keyframe["time"] = round(float(keyframe["time"]) * scale, 4)
    data.setdefault("metadata", {})["duration_adjusted"] = True
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _srt_timestamp(seconds: float) -> str:
    if not math.isfinite(seconds) or seconds < 0:
        raise ValueError("subtitle time must be finite and non-negative")
    millis = int(round(seconds * 1000))
    hours, millis = divmod(millis, 3_600_000)
    minutes, millis = divmod(millis, 60_000)
    whole_seconds, millis = divmod(millis, 1000)
    return f"{hours:02d}:{minutes:02d}:{whole_seconds:02d},{millis:03d}"


def write_episode_subtitles(manifests, output_path):
    """Write an SRT track from per-shot dialogue cues on the episode timeline."""
    entries = []
    offset = 0.0
    for manifest in manifests:
        data = json.loads(Path(manifest).read_text(encoding="utf-8"))
        duration = float(data.get("duration", 0))
        if not math.isfinite(duration) or duration <= 0:
            raise ValueError("subtitle source shot has invalid duration")
        dialogue = data.get("metadata", {}).get("dialogue", [])
        if not isinstance(dialogue, list):
            raise ValueError("subtitle dialogue must be a list")
        for speaker in dialogue:
            name = str(speaker.get("character", "")).strip()
            for line in speaker.get("lines", []):
                text = str(line.get("text", "")).strip()
                if not text:
                    continue
                start = float(line["start"])
                end = float(line["end"])
                if not (math.isfinite(start) and math.isfinite(end)
                        and 0 <= start < end <= duration):
                    raise ValueError("subtitle cue is outside its source shot")
                entries.append((offset + start, offset + end,
                                (name + ": " if name else "") + text))
        offset += duration
    entries.sort(key=lambda item: (item[0], item[1], item[2]))
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    lines = []
    for index, (start, end, text) in enumerate(entries, start=1):
        safe_text = text.replace("\r\n", "\n").replace("\r", "\n")
        lines.extend((str(index),
                      f"{_srt_timestamp(start)} --> {_srt_timestamp(end)}",
                      safe_text, ""))
    temporary = target.with_name(target.name + ".tmp")
    temporary.write_text("\n".join(lines), encoding="utf-8")
    temporary.replace(target)
    return target

def produce_story(story_path, environment, character, output, fps=24,
                  viewport=(1280, 720), quality=2, seconds_per_scene=4.0,
                  ai_provider=None, narration=None, target_duration_seconds=None, character_assets=None, tts_provider='both'):
    story_path = Path(story_path).resolve()
    output = Path(output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    env_path = Path(environment).resolve()
    target_shots = (math.ceil(float(target_duration_seconds) / MAX_SHOT_SECONDS)
                    if target_duration_seconds is not None else None)
    if target_duration_seconds is not None and not ai_provider:
        raise ValueError("Select OpenAI or Gemini to generate enough distinct story beats for a long-form episode")
    manifests = plan_story(
        story_path.read_text(encoding="utf-8"),
        {"default": env_path},
        character,
        seconds_per_scene=seconds_per_scene,
        ai_provider=ai_provider,
        target_shots=target_shots,
        character_assets=character_assets,
    )
    if not manifests:
        raise ValueError("story planning produced no shots")
    if target_duration_seconds is not None:
        target = float(target_duration_seconds)
        if target <= 0:
            raise ValueError("target_duration_seconds must be positive")
        shot_duration = target / len(manifests)
        if shot_duration > MAX_SHOT_SECONDS:
            raise ValueError("AI story planner returned too few shots for the requested runtime")
        for manifest_path in manifests:
            _retime_manifest(Path(manifest_path), shot_duration)
    shot_paths = []
    dialogue_tracks = []
    effect_tracks = []
    shot_offset = 0.0
    dialogue_dir = output.with_name(output.stem + ".dialogue")
    for index, manifest in enumerate(manifests, start=1):
        scene_data = json.loads(Path(manifest).read_text(encoding="utf-8"))
        shot_length = float(scene_data.get("duration", seconds_per_scene))
        effect_tracks.extend(scene_effect_tracks(manifest, output.with_name(output.stem + ".effects"), shot_offset))
        dialogue_tracks.extend(synthesize_manifest_dialogue(
            manifest, dialogue_dir, provider_mode=tts_provider,
            shot_offset=shot_offset, fps=fps, default_provider=ai_provider))
        shot_offset += shot_length
        shot = output.parent / (output.stem + f".shot-{index:03d}.mp4")
        produce_manifest(manifest, shot, viewport, fps, quality)
        shot_paths.append(shot)
    if len(shot_paths) == 1:
        shot_paths[0].replace(output)
    else:
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            raise RuntimeError("FFmpeg is required to assemble multiple shots")
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".txt",
                                         dir=output.parent, delete=False) as handle:
            list_path = Path(handle.name)
            handle.write("\n".join(_concat_quote(path) for path in shot_paths) + "\n")
        try:
            subprocess.run(
                [ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(list_path),
                 "-c", "copy", str(output)],
                check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
        finally:
            list_path.unlink(missing_ok=True)
            for path in shot_paths:
                path.unlink(missing_ok=True)
    audio_tracks = list(dialogue_tracks)
    music_path = output.with_name(output.stem + ".music.wav")
    mood = "calm"
    if manifests:
        first_data = json.loads(Path(manifests[0]).read_text(encoding="utf-8"))
        mood = first_data.get("metadata", {}).get("mood", "calm")
    generate_music(shot_offset, music_path, mood)
    if narration:
        narration_path = Path(narration).resolve()
        if not narration_path.is_file():
            raise FileNotFoundError(f"narration audio not found: {narration_path}")
        audio_tracks.append((narration_path, 0.0))
    if audio_tracks or effect_tracks or music_path.is_file():
        muxed = output.with_name(output.stem + ".with-audio" + output.suffix)
        mux_audio_track(output, muxed, shot_offset, audio_tracks,
                        music=music_path, effects=effect_tracks,
                        music_volume=.12, duck_music=True)
        muxed.replace(output)
    actual_duration = (float(target_duration_seconds) if target_duration_seconds is not None
                       else len(manifests) * float(seconds_per_scene))
    subtitles_path = write_episode_subtitles(manifests, output.with_suffix(".srt"))
    return {"output": str(output), "subtitles": str(subtitles_path),
            "shots": len(manifests), "duration_seconds": actual_duration,
            "target_duration_seconds": target_duration_seconds,
            "narration": str(Path(narration).resolve()) if narration else None,
            "dialogue_lines": len(dialogue_tracks), "sound_effects": len(effect_tracks),
            "music": str(music_path), "tts_provider_mode": tts_provider}


def main():
    parser = argparse.ArgumentParser(description="Generate an MP4 episode from a text story")
    parser.add_argument("story", help="UTF-8 story text file")
    parser.add_argument("--environment", required=True, help="Environment JSON manifest")
    parser.add_argument("--character", required=True, help="Default/hero character JSON path relative to the environment directory")
    parser.add_argument("--characters", help="JSON object mapping AI character names to character asset paths relative to the environment directory")
    parser.add_argument("--output", default="output/episode.mp4")
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--quality", type=int, default=2)
    parser.add_argument("--seconds-per-scene", type=float, default=4.0)
    parser.add_argument("--target-duration-minutes", type=float, help="Allocate a fixed runtime across planned shots; requires enough story beats")
    parser.add_argument("--ai-provider", choices=("openai", "gemini"), help="Use AI story direction")
    parser.add_argument("--narration", help="Optional narration audio file to mix into the episode")
    parser.add_argument("--tts-provider", choices=("both", "openai", "gemini"), default="both", help="Dialogue voice provider mode; locked character voice providers take precedence in both mode")
    args = parser.parse_args()
    target = args.target_duration_minutes * 60 if args.target_duration_minutes else None
    character_assets = json.loads(Path(args.characters).read_text(encoding="utf-8")) if args.characters else None
    result = produce_story(args.story, args.environment, args.character,
                           args.output, args.fps, (args.width, args.height),
                           args.quality, args.seconds_per_scene, args.ai_provider,
                           args.narration, target, character_assets, args.tts_provider)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()