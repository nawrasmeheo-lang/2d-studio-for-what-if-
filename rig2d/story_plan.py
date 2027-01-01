"""Story-only planning with validated JSON checkpoints and resume support.

This module intentionally has no dependency on environment or character assets.
It is the first stage of the production pipeline; rendering can consume the plan
after the later asset-generation stages have completed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any

from director import direct_story
from .ai_story_director import direct_story_with_ai

PLAN_VERSION = 1


def _shot_count(story: str) -> int:
    parts = [part for part in re.split(r"[.!؟?\n]+", story) if part.strip()]
    return max(1, len(parts))


def _validate_scenes(scenes: Any) -> list[dict]:
    if not isinstance(scenes, list) or not scenes:
        raise ValueError("story planner must return at least one scene")
    result = []
    for index, scene in enumerate(scenes, 1):
        if not isinstance(scene, dict):
            raise ValueError(f"scene {index} must be an object")
        if scene.get("background") not in {"throne", "forest", "city", "dark"}:
            raise ValueError(f"scene {index} has an unsupported location")
        duration = scene.get("duration")
        if not isinstance(duration, (int, float)) or isinstance(duration, bool) or duration <= 0:
            raise ValueError(f"scene {index} duration must be positive")
        actors = scene.get("actors")
        if not isinstance(actors, list) or not actors:
            raise ValueError(f"scene {index} must contain characters")
        clean_actors = []
        names = set()
        for actor in actors:
            if not isinstance(actor, dict):
                raise ValueError(f"scene {index} contains an invalid character")
            name = actor.get("name")
            if not isinstance(name, str) or not name.strip() or len(name) > 48:
                raise ValueError(f"scene {index} contains a character without a valid name")
            if name.casefold() in names:
                raise ValueError(f"scene {index} contains duplicate character names")
            names.add(name.casefold())
            clean_actors.append({
                "name": name.strip(),
                "action": actor.get("action", "idle"),
                "expression": actor.get("expression", "neutral"),
                "start": list(actor.get("start", (0.5, 0.8))),
                "end": list(actor.get("end", (0.5, 0.8))),
                "speech": actor.get("speech", []),
                "dialogue": actor.get("dialogue", []),
            })
        prop_events = scene.get("prop_events", [])
        if not isinstance(prop_events, list):
            raise ValueError(f"scene {index} prop_events must be a list")
        result.append({
            "id": f"scene-{index:04d}",
            "duration_seconds": float(duration),
            "location": scene["background"],
            "mood": scene.get("mood", "calm"),
            "characters": clean_actors,
            "prop_events": prop_events,
            "visual_prompt": (
                f"2D animated film shot, {scene.get('mood', 'calm')} mood, "
                f"{scene['background']} setting; show " +
                ", ".join(f"{a['name']} {a['action']} with {a['expression']} expression"
                          for a in clean_actors) +
                ". Maintain consistent character appearance and cinematic composition."
            ),
        })
    return result


def validate_story_plan(plan: Any) -> dict:
    if not isinstance(plan, dict) or plan.get("format") != "what-if-story-plan":
        raise ValueError("invalid story plan format")
    if plan.get("version") != PLAN_VERSION:
        raise ValueError("unsupported story plan version")
    if not isinstance(plan.get("story"), str) or not plan["story"].strip():
        raise ValueError("story plan is missing its source story")
    raw_scenes = plan.get("scenes")
    if isinstance(raw_scenes, list) and raw_scenes and "location" in raw_scenes[0]:
        raw_scenes = [{
            "background": scene.get("location"),
            "duration": scene.get("duration_seconds"),
            "mood": scene.get("mood", "calm"),
            "actors": scene.get("characters"),
            "prop_events": scene.get("prop_events", []),
        } if isinstance(scene, dict) else scene for scene in raw_scenes]
    scenes = _validate_scenes(raw_scenes)
    plan["scenes"] = scenes
    names = {}
    locations = set()
    for scene in scenes:
        locations.add(scene["location"])
        for actor in scene["characters"]:
            names.setdefault(actor["name"], {"name": actor["name"]})
    plan["characters"] = list(names.values())
    plan["locations"] = sorted(locations)

    # Group the ordered shot beats into practical screenplay chapters.
    chapter_size = 8
    chapters = []
    for offset in range(0, len(scenes), chapter_size):
        chapter_number = len(chapters) + 1
        chapter_scenes = scenes[offset:offset + chapter_size]
        chapter_id = f"chapter-{chapter_number:03d}"
        for scene in chapter_scenes:
            scene["chapter_id"] = chapter_id
            actions = {actor["action"] for actor in scene["characters"]}
            expressive = any(actor["expression"] != "neutral" for actor in scene["characters"])
            if actions.intersection({"run", "jump", "attack", "hurt"}):
                scene["shot_type"] = "action"
                scene["camera_direction"] = "Dynamic medium-wide framing that keeps the action readable."
            elif expressive or any(actor["dialogue"] for actor in scene["characters"]):
                scene["shot_type"] = "close-up"
                scene["camera_direction"] = "Favor the speaking or reacting character; preserve screen direction."
            else:
                scene["shot_type"] = "wide"
                scene["camera_direction"] = "Establish the location and character positions with a readable wide shot."
        chapters.append({
            "id": chapter_id,
            "title": f"Chapter {chapter_number}",
            "scene_ids": [scene["id"] for scene in chapter_scenes],
            "locations": sorted({scene["location"] for scene in chapter_scenes}),
            "summary": (
                f"Chapter {chapter_number}: " +
                ", ".join(sorted({scene["location"] for scene in chapter_scenes})) +
                f" setting across {len(chapter_scenes)} story beats."
            ),
        })
    plan["chapters"] = chapters
    plan["summary"] = {
        "chapter_count": len(chapters),
        "scene_count": len(scenes),
        "character_count": len(names),
        "estimated_duration_seconds": round(sum(s["duration_seconds"] for s in scenes), 3),
    }
    return plan


def create_story_plan(story: str, *, provider: str | None = None,
                      seconds_per_scene: float = 4.0,
                      target_shots: int | None = None) -> dict:
    if not isinstance(story, str) or not story.strip():
        raise ValueError("Story is empty")
    if seconds_per_scene <= 0:
        raise ValueError("seconds_per_scene must be positive")
    count = target_shots or _shot_count(story)
    if not isinstance(count, int) or count < 1:
        raise ValueError("target_shots must be a positive integer")
    scenes = (direct_story_with_ai(story, seconds_per_scene, provider=provider,
                                   target_shots=count)
              if provider else direct_story(story, seconds_per_scene))
    return validate_story_plan({
        "format": "what-if-story-plan",
        "version": PLAN_VERSION,
        "story": story.strip(),
        "provider": provider or "offline",
        "scenes": scenes,
    })


def save_story_plan(plan: dict, output_path: str | Path) -> Path:
    validated = validate_story_plan(plan)
    target = Path(output_path).expanduser().resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=target.name + ".", suffix=".tmp", dir=target.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(validated, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, target)
    except Exception:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise
    return target


def load_story_plan(path: str | Path) -> dict:
    plan = json.loads(Path(path).read_text(encoding="utf-8"))
    return validate_story_plan(plan)


def plan_story_only(story: str, output_path: str | Path, *,
                    provider: str | None = None, seconds_per_scene: float = 4.0,
                    target_shots: int | None = None, resume: bool = True) -> dict:
    """Create a story plan, or reuse a valid matching checkpoint when resuming."""
    fingerprint = hashlib.sha256(story.strip().encode("utf-8")).hexdigest()
    target = Path(output_path).expanduser().resolve()
    if resume and target.is_file():
        try:
            existing = load_story_plan(target)
            metadata = existing.get("checkpoint", {})
            if (metadata.get("story_sha256") == fingerprint
                    and metadata.get("provider") == (provider or "offline")
                    and metadata.get("seconds_per_scene") == float(seconds_per_scene)
                    and metadata.get("target_shots") == target_shots):
                existing["checkpoint"]["resumed"] = True
                return existing
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            pass
    plan = create_story_plan(story, provider=provider,
                             seconds_per_scene=seconds_per_scene,
                             target_shots=target_shots)
    plan["checkpoint"] = {
        "status": "planned",
        "story_sha256": fingerprint,
        "provider": provider or "offline",
        "seconds_per_scene": float(seconds_per_scene),
        "target_shots": target_shots,
        "resumed": False,
    }
    save_story_plan(plan, target)
    return plan


def main() -> None:
    parser = argparse.ArgumentParser(description="Plan a story without requiring character or environment assets")
    parser.add_argument("story", help="UTF-8 story text file")
    parser.add_argument("--output", default="output/story-plan.json")
    parser.add_argument("--ai-provider", choices=("openai", "gemini"))
    parser.add_argument("--seconds-per-scene", type=float, default=4.0)
    parser.add_argument("--target-shots", type=int)
    parser.add_argument("--no-resume", action="store_true")
    args = parser.parse_args()
    story = Path(args.story).read_text(encoding="utf-8")
    plan = plan_story_only(story, args.output, provider=args.ai_provider,
                           seconds_per_scene=args.seconds_per_scene,
                           target_shots=args.target_shots, resume=not args.no_resume)
    print(json.dumps({"plan": str(Path(args.output).resolve()),
                      "summary": plan["summary"],
                      "resumed": plan["checkpoint"]["resumed"]},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
