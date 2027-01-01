"""End-to-end offline story planning, shot rendering and MP4 assembly."""
import argparse
import hashlib
import json
import math
import shutil
import subprocess
import tempfile
from pathlib import Path
from rig2d.cinematic_orchestrator import inspect_shot, require_approved_shots

from plan_story import plan_story
from produce_scene import produce_manifest
from rig2d.dialogue_audio import synthesize_manifest_dialogue
from rig2d.audio_engine_bridge import mux_audio_track
from rig2d.procedural_audio import generate_music, scene_effect_tracks
from rig2d.episode_edit import write_episode_edit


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
        for key in ("motion", "face_events", "phonemes", "ik_events"):
            for event in actor.get(key, []):
                for field in ("start", "end"):
                    if field in event:
                        event[field] = round(float(event[field]) * scale, 4)
    for event in data.get("prop_events", []):
        for field in ("start", "end"):
            if field in event:
                event[field] = round(float(event[field]) * scale, 4)
    for keyframe in data.get("camera", []):
        if "time" in keyframe:
            keyframe["time"] = round(float(keyframe["time"]) * scale, 4)
    metadata = data.setdefault("metadata", {})
    dialogue = metadata.get("dialogue", [])
    if not isinstance(dialogue, list):
        raise ValueError("shot dialogue must be a list")
    for speaker in dialogue:
        for line in speaker.get("lines", []):
            for field in ("start", "end"):
                if field in line:
                    line[field] = round(float(line[field]) * scale, 4)
    metadata["duration_adjusted"] = True
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _srt_timestamp(seconds: float) -> str:
    if not math.isfinite(seconds) or seconds < 0:
        raise ValueError("subtitle time must be finite and non-negative")
    millis = int(round(seconds * 1000))
    hours, millis = divmod(millis, 3_600_000)
    minutes, millis = divmod(millis, 60_000)
    whole_seconds, millis = divmod(millis, 1000)
    return f"{hours:02d}:{minutes:02d}:{whole_seconds:02d},{millis:03d}"


def write_episode_subtitles(manifests, output_path, edit_plan=None):
    """Write an SRT track from per-shot dialogue cues on the episode timeline."""
    entries = []
    offset = 0.0
    offsets = {
        item["shot"]: float(item["episode_in"])
        for item in (edit_plan or {}).get("timeline", [])
    }
    for manifest in manifests:
        data = json.loads(Path(manifest).read_text(encoding="utf-8"))
        duration = float(data.get("duration", 0))
        if not math.isfinite(duration) or duration <= 0:
            raise ValueError("subtitle source shot has invalid duration")
        offset = offsets.get(Path(manifest).name, offset)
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
        if Path(manifest).name not in offsets:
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

def embed_episode_subtitles(video_path, subtitle_path):
    """Mux an SRT sidecar into MP4 as a selectable mov_text subtitle track."""
    video_path = Path(video_path)
    subtitle_path = Path(subtitle_path)
    if not subtitle_path.is_file() or not subtitle_path.read_text(encoding="utf-8").strip():
        return False
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg is required to embed episode subtitles")
    temporary = video_path.with_name(video_path.stem + ".subtitled" + video_path.suffix)
    temporary.unlink(missing_ok=True)
    try:
        subprocess.run([
            ffmpeg, "-y", "-i", str(video_path), "-i", str(subtitle_path),
            "-map", "0:v:0", "-map", "0:a?", "-map", "1:0",
            "-c:v", "copy", "-c:a", "copy", "-c:s", "mov_text",
            "-metadata:s:s:0", "language=und", "-movflags", "+faststart",
            str(temporary)
        ], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if not temporary.is_file() or temporary.stat().st_size <= 0:
            raise RuntimeError("FFmpeg did not produce a subtitled MP4")
        temporary.replace(video_path)
        return True
    finally:
        temporary.unlink(missing_ok=True)


def _shot_cache_signature(manifest, fps, viewport, quality):
    digest = hashlib.sha256(Path(manifest).read_bytes())
    digest.update(json.dumps({"fps": fps, "viewport": list(viewport),
                              "quality": quality}, sort_keys=True).encode("utf-8"))
    return digest.hexdigest()


def _valid_cached_shot(shot, manifest, fps, viewport, quality):
    """Only reuse a complete shot whose manifest/settings signature still matches."""
    shot = Path(shot)
    marker = shot.with_suffix(shot.suffix + ".resume.json")
    ffprobe = shutil.which("ffprobe")
    if not ffprobe or not shot.is_file() or shot.stat().st_size <= 0 or not marker.is_file():
        return False
    try:
        saved = json.loads(marker.read_text(encoding="utf-8"))
        expected = _shot_cache_signature(manifest, fps, viewport, quality)
        if saved.get("signature") != expected:
            return False
        probe = subprocess.run(
            [ffprobe, "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(shot)],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        duration = float(probe.stdout.strip())
        manifest_duration = float(json.loads(Path(manifest).read_text(encoding="utf-8")).get("duration", 0))
        return math.isfinite(duration) and manifest_duration > 0 and abs(duration - manifest_duration) <= max(0.25, 2.0 / fps)
    except (OSError, ValueError, TypeError, KeyError, json.JSONDecodeError, subprocess.SubprocessError):
        return False


def _record_cached_shot(shot, manifest, fps, viewport, quality):
    marker = Path(shot).with_suffix(Path(shot).suffix + ".resume.json")
    payload = {"signature": _shot_cache_signature(manifest, fps, viewport, quality)}
    temporary = marker.with_name(marker.name + ".tmp")
    temporary.write_text(json.dumps(payload), encoding="utf-8")
    temporary.replace(marker)

def assemble_episode_video(shot_paths, edit_plan, output, fps, viewport):
    """Assemble shots with planned hard cuts, crossfades and dip-to-black transitions."""
    shot_paths = [Path(path) for path in shot_paths]
    output = Path(output)
    if not shot_paths:
        raise ValueError("at least one shot is required")
    if len(shot_paths) == 1:
        shutil.copy2(shot_paths[0], output)
        return output
    timeline = edit_plan.get("timeline", [])
    if len(timeline) != len(shot_paths):
        raise ValueError("edit plan does not match shot count")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg is required to assemble multiple shots")
    filters = []
    for index in range(len(shot_paths)):
        filters.append(
            f"[{index}:v]settb=AVTB,setpts=PTS-STARTPTS,fps={fps},"
            f"scale={viewport[0]}:{viewport[1]},format=yuv420p[v{index}]"
        )
    current = "v0"
    current_duration = float(timeline[0]["source_out"])
    for index in range(1, len(shot_paths)):
        item = timeline[index]
        transition = item["transition_in"]
        duration = min(float(transition["duration"]),
                       max(0.0, current_duration-0.01),
                       max(0.0, float(item["source_out"])-0.01))
        label = f"episode{index}"
        if duration > 0 and transition["type"] in ("crossfade", "dip_to_black"):
            name = "fadeblack" if transition["type"] == "dip_to_black" else "fade"
            offset = max(0.0, current_duration-duration)
            filters.append(
                f"[{current}][v{index}]xfade=transition={name}:"
                f"duration={duration:.4f}:offset={offset:.4f}[{label}]"
            )
            current_duration += float(item["source_out"])-duration
        else:
            filters.append(f"[{current}][v{index}]concat=n=2:v=1:a=0[{label}]")
            current_duration += float(item["source_out"])
        current = label
    command = [ffmpeg, "-y"]
    for shot in shot_paths:
        command.extend(["-i", str(shot)])
    command.extend([
        "-filter_complex", ";".join(filters), "-map", f"[{current}]", "-an",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output),
    ])
    subprocess.run(command, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if not output.is_file() or output.stat().st_size <= 0:
        raise RuntimeError("FFmpeg did not produce the assembled episode")
    return output


def produce_story(story_path, environment, character, output, fps=24,
                  viewport=(1280, 720), quality=2, seconds_per_scene=4.0,
                  ai_provider=None, narration=None, target_duration_seconds=None, character_assets=None, tts_provider='both', resume=True, planned_manifests=None, render_engine=None):
    story_path = Path(story_path).resolve()
    output = Path(output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    env_path = Path(environment).resolve()
    target_shots = (math.ceil(float(target_duration_seconds) / MAX_SHOT_SECONDS)
                    if target_duration_seconds is not None else None)
    if target_duration_seconds is not None and not ai_provider:
        raise ValueError("Select OpenAI or Gemini to generate enough distinct story beats for a long-form episode")
    manifests = ([Path(path).resolve() for path in planned_manifests]
                 if planned_manifests is not None else plan_story(
        story_path.read_text(encoding="utf-8"),
        {"default": env_path},
        character,
        seconds_per_scene=seconds_per_scene,
        ai_provider=ai_provider,
        target_shots=target_shots,
        character_assets=character_assets,
    ))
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
    edit_plan = write_episode_edit(
        manifests, Path(manifests[0]).parent / "episode_edit_plan.json"
    )
    timeline = {item["shot"]: item for item in edit_plan["timeline"]}
    shot_paths = []
    shot_reviews = []
    dialogue_tracks = []
    effect_tracks = []
    dialogue_dir = output.with_name(output.stem + ".dialogue")
    for index, manifest in enumerate(manifests, start=1):
        scene_data = json.loads(Path(manifest).read_text(encoding="utf-8"))
        shot_length = float(scene_data.get("duration", seconds_per_scene))
        shot_offset = float(timeline[Path(manifest).name]["episode_in"])
        effect_tracks.extend(scene_effect_tracks(manifest, output.with_name(output.stem + ".effects"), shot_offset))
        dialogue_tracks.extend(synthesize_manifest_dialogue(
            manifest, dialogue_dir, provider_mode=tts_provider,
            shot_offset=shot_offset, fps=fps, default_provider=ai_provider))
        shot = output.parent / (output.stem + f".shot-{index:03d}.mp4")
        if not (resume and _valid_cached_shot(shot, manifest, fps, viewport, quality)):
            partial = shot.with_name(shot.stem + ".partial" + shot.suffix)
            partial.unlink(missing_ok=True)
            produce_manifest(manifest, partial, viewport, fps, quality, render_engine=render_engine)
            if not partial.is_file() or partial.stat().st_size <= 0:
                raise RuntimeError(f"shot renderer did not produce a valid file: {partial}")
            partial.replace(shot)
            _record_cached_shot(shot, manifest, fps, viewport, quality)
        review = inspect_shot(shot, shot_length, viewport,
                              output.with_name(output.stem + ".shot-reviews"))
        shot_reviews.append(review)
        shot_paths.append(shot)
    require_approved_shots(shot_reviews)
    assemble_episode_video(shot_paths, edit_plan, output, fps, viewport)
    audio_tracks = list(dialogue_tracks)
    music_path = output.with_name(output.stem + ".music.wav")
    mood = "calm"
    if manifests:
        first_data = json.loads(Path(manifests[0]).read_text(encoding="utf-8"))
        mood = first_data.get("metadata", {}).get("mood", "calm")
    episode_duration = float(edit_plan["duration"])
    generate_music(episode_duration, music_path, mood)
    if narration:
        narration_path = Path(narration).resolve()
        if not narration_path.is_file():
            raise FileNotFoundError(f"narration audio not found: {narration_path}")
        audio_tracks.append((narration_path, 0.0))
    if audio_tracks or effect_tracks or music_path.is_file():
        muxed = output.with_name(output.stem + ".with-audio" + output.suffix)
        mux_audio_track(output, muxed, episode_duration, audio_tracks,
                        music=music_path, effects=effect_tracks,
                        music_volume=.12, duck_music=True)
        muxed.replace(output)
    actual_duration = episode_duration
    subtitles_path = write_episode_subtitles(
        manifests, output.with_suffix(".srt"), edit_plan=edit_plan
    )
    subtitles_embedded = embed_episode_subtitles(output, subtitles_path)
    return {"output": str(output), "subtitles": str(subtitles_path),
            "subtitles_embedded": subtitles_embedded,
            "shots": len(manifests), "duration_seconds": actual_duration,
            "target_duration_seconds": target_duration_seconds,
            "narration": str(Path(narration).resolve()) if narration else None,
            "dialogue_lines": len(dialogue_tracks), "sound_effects": len(effect_tracks),
            "music": str(music_path), "tts_provider_mode": tts_provider,
            "transitions": sum(1 for item in edit_plan["timeline"]
                               if item["transition_in"]["duration"] > 0),
            "edit_plan": str(Path(manifests[0]).parent / "episode_edit_plan.json"),
            "resume_enabled": bool(resume),
            "shot_reviews": shot_reviews,
            "shot_review_directory": str(output.with_name(output.stem + ".shot-reviews"))}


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
    parser.add_argument("--no-resume", action="store_true", help="Re-render every shot instead of reusing verified completed shots")
    parser.add_argument("--narration", help="Optional narration audio file to mix into the episode")
    parser.add_argument("--tts-provider", choices=("both", "openai", "gemini"), default="both", help="Dialogue voice provider mode; locked character voice providers take precedence in both mode")
    args = parser.parse_args()
    target = args.target_duration_minutes * 60 if args.target_duration_minutes else None
    character_assets = json.loads(Path(args.characters).read_text(encoding="utf-8")) if args.characters else None
    result = produce_story(args.story, args.environment, args.character,
                           args.output, args.fps, (args.width, args.height),
                           args.quality, args.seconds_per_scene, args.ai_provider,
                           args.narration, target, character_assets, args.tts_provider, not args.no_resume)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()