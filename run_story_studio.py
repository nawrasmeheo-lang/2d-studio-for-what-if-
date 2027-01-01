"""Single-command, resumable story-to-MP4 production orchestrator.

Pipeline: story plan -> generated character/world package -> directed scene
manifests -> rendered episode, audio and subtitles. Each completed stage is
checkpointed atomically so an interrupted run can continue safely.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import tempfile
import traceback
from pathlib import Path
from typing import Any

from generate_character_world import generate_character_world
from produce_story import produce_story
from rig2d.story_plan import plan_story_only
from rig2d.world_director import direct_world_package


def _atomic_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    except Exception:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise


def _load_checkpoint(path: Path, fingerprint: str, settings: dict) -> dict:
    if path.is_file():
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
            if (isinstance(value, dict) and value.get("story_sha256") == fingerprint
                    and value.get("settings") == settings):
                value.setdefault("stages", {})
                return value
        except (OSError, ValueError, TypeError):
            pass
    return {
        "format": "what-if-production-checkpoint",
        "version": 1,
        "story_sha256": fingerprint,
        "settings": settings,
        "status": "running",
        "stages": {},
    }


def _stage(checkpoint: dict, name: str, path: Path, operation) -> Any:
    previous = checkpoint["stages"].get(name, {})
    if previous.get("status") == "complete":
        artifact = previous.get("artifact")
        if artifact and Path(artifact).exists():
            return previous.get("result")
    checkpoint["status"] = "running"
    checkpoint["stages"][name] = {"status": "running"}
    _atomic_json(path, checkpoint)
    try:
        result = operation()
        artifact = result.get("artifact") if isinstance(result, dict) else None
        checkpoint["stages"][name] = {
            "status": "complete",
            "artifact": artifact,
            "result": result,
        }
        _atomic_json(path, checkpoint)
        return result
    except Exception as exc:
        checkpoint["status"] = "failed"
        checkpoint["stages"][name] = {
            "status": "failed",
            "error": f"{type(exc).__name__}: {exc}",
            "traceback": traceback.format_exc(limit=12),
        }
        _atomic_json(path, checkpoint)
        raise


def run_story_studio(
    story_path: str | Path,
    output: str | Path = "output/episode.mp4",
    *,
    provider: str = "gemini",
    fps: int = 24,
    viewport: tuple[int, int] = (1280, 720),
    quality: int = 2,
    seconds_per_scene: float = 4.0,
    target_duration_minutes: float | None = None,
    resume: bool = True,
    generate_props: bool = True,
    prop_mode: str = "scene",
) -> dict:
    """Run all production stages from story text to a finished MP4."""
    if provider not in {"openai", "gemini"}:
        raise ValueError("provider must be openai or gemini")
    if fps < 1 or min(viewport) < 1 or quality < 0:
        raise ValueError("fps, viewport and quality must be positive")
    if seconds_per_scene <= 0:
        raise ValueError("seconds_per_scene must be positive")
    if target_duration_minutes is not None and target_duration_minutes <= 0:
        raise ValueError("target_duration_minutes must be positive")
    story_file = Path(story_path).expanduser().resolve()
    if not story_file.is_file():
        raise FileNotFoundError(f"story file not found: {story_file}")
    story = story_file.read_text(encoding="utf-8")
    if not story.strip():
        raise ValueError("story file is empty")
    output_path = Path(output).expanduser().resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    root = output_path.parent / (output_path.stem + ".production")
    root.mkdir(parents=True, exist_ok=True)
    checkpoint_path = root / "production_checkpoint.json"
    fingerprint = hashlib.sha256(story.strip().encode("utf-8")).hexdigest()
    settings = {
        "provider": provider,
        "fps": fps,
        "viewport": list(viewport),
        "quality": quality,
        "seconds_per_scene": float(seconds_per_scene),
        "target_duration_minutes": target_duration_minutes,
        "generate_props": bool(generate_props),
        "prop_mode": prop_mode,
    }
    checkpoint = _load_checkpoint(checkpoint_path, fingerprint, settings)
    if not resume:
        checkpoint = {
            "format": "what-if-production-checkpoint",
            "version": 1,
            "story_sha256": fingerprint,
            "settings": settings,
            "status": "running",
            "stages": {},
        }

    target_shots = (int(math.ceil(target_duration_minutes * 60 / 12))
                    if target_duration_minutes is not None else None)

    plan_result = _stage(checkpoint, "story_plan", checkpoint_path, lambda: _plan(
        story, root, provider, seconds_per_scene, target_shots
    ))
    plan_path = Path(plan_result["artifact"])

    world_result = _stage(checkpoint, "character_world", checkpoint_path, lambda: _world(
        plan_path, root / "world", provider, generate_props, prop_mode
    ))
    world_manifest = Path(world_result["artifact"])

    directed_result = _stage(checkpoint, "scene_direction", checkpoint_path, lambda: _direct(
        world_manifest
    ))
    directed_manifest = Path(directed_result["artifact"])
    directed = json.loads(directed_manifest.read_text(encoding="utf-8"))
    scene_manifests = [Path(item) for item in directed.get("scene_manifests", [])]
    if not scene_manifests or not all(path.is_file() for path in scene_manifests):
        raise RuntimeError("scene direction stage did not produce all scene manifests")

    final_result = _stage(checkpoint, "episode_render", checkpoint_path, lambda: _render(
        story_file, output_path, world_manifest, scene_manifests,
        fps, viewport, quality, seconds_per_scene, provider,
        target_duration_minutes, resume
    ))
    checkpoint["status"] = "complete"
    checkpoint["output"] = final_result["artifact"]
    _atomic_json(checkpoint_path, checkpoint)
    return {
        "status": "complete",
        "output": final_result["artifact"],
        "checkpoint": str(checkpoint_path),
        "story_plan": str(plan_path),
        "world_manifest": str(world_manifest),
        "directed_scene_manifest": str(directed_manifest),
        "scene_count": len(scene_manifests),
        "render": final_result["result"],
        "resumed": bool(resume),
    }


def _plan(story: str, root: Path, provider: str, seconds: float,
          target_shots: int | None) -> dict:
    path = root / "story_plan.json"
    plan = plan_story_only(story, path, provider=provider,
                           seconds_per_scene=seconds, target_shots=target_shots)
    return {"artifact": str(path), "summary": plan["summary"]}


def _world(plan: Path, root: Path, provider: str,
           generate_props: bool, prop_mode: str) -> dict:
    result = generate_character_world(
        plan, root, provider=provider, resume=True,
        generate_props=generate_props, prop_mode=prop_mode,
    )
    path = Path(result["output_dir"]) / "world_manifest.json"
    if not path.is_file():
        raise RuntimeError("character/world generation did not write world_manifest.json")
    return {"artifact": str(path), "characters": len(result["characters"]),
            "environments": len(result["environments"])}


def _direct(world_manifest: Path) -> dict:
    result = direct_world_package(world_manifest)
    path = Path(result["world_manifest"]).parent / "directed_scene_manifest.json"
    return {"artifact": str(path), "scene_count": result["scene_count"]}


def _render(story_file: Path, output: Path, world_manifest: Path,
            manifests: list[Path], fps: int, viewport: tuple[int, int],
            quality: int, seconds: float, provider: str,
            target_minutes: float | None, resume: bool) -> dict:
    world = json.loads(world_manifest.read_text(encoding="utf-8"))
    root = Path(world["output_dir"]).resolve()
    roster = json.loads(Path(world["character_roster"]).read_text(encoding="utf-8"))
    if not roster:
        raise ValueError("generated character roster is empty")
    first_name = sorted(roster)[0]
    first_entry = roster[first_name]
    default_character = first_entry.get("asset") if isinstance(first_entry, dict) else first_entry
    if not isinstance(default_character, str):
        raise ValueError("default character asset is invalid")
    environments = world.get("environments", {})
    if not environments:
        raise ValueError("generated world contains no environment manifests")
    default_environment = root / environments[sorted(environments)[0]]
    result = produce_story(
        story_file, default_environment, default_character, output,
        fps=fps, viewport=viewport, quality=quality,
        seconds_per_scene=seconds, ai_provider=provider,
        target_duration_seconds=target_minutes * 60 if target_minutes else None,
        character_assets=roster, resume=resume, planned_manifests=manifests,
    )
    if not output.is_file() or output.stat().st_size <= 0:
        raise RuntimeError("episode renderer did not create a non-empty MP4")
    return {"artifact": str(output), "result": result}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("story", help="UTF-8 story text file")
    parser.add_argument("--output", default="output/episode.mp4")
    parser.add_argument("--provider", choices=("openai", "gemini"), default="gemini")
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--quality", type=int, default=2)
    parser.add_argument("--seconds-per-scene", type=float, default=4.0)
    parser.add_argument("--target-duration-minutes", type=float)
    parser.add_argument("--no-resume", action="store_true")
    parser.add_argument("--no-props", action="store_true")
    parser.add_argument("--prop-mode", choices=("scene", "building", "complete"), default="scene")
    args = parser.parse_args()
    result = run_story_studio(
        args.story, args.output, provider=args.provider, fps=args.fps,
        viewport=(args.width, args.height), quality=args.quality,
        seconds_per_scene=args.seconds_per_scene,
        target_duration_minutes=args.target_duration_minutes,
        resume=not args.no_resume, generate_props=not args.no_props,
        prop_mode=args.prop_mode,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
