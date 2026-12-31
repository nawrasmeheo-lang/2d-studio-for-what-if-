"""Bridge natural-language story direction into portable Rig2D scene manifests.

This adapter deliberately keeps story interpretation separate from rendering. It uses
the deterministic director for shot intent, then emits ordinary version-1 scene JSON
that can be rendered by produce_scene.py.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from director import direct_story
from .ai_story_director import direct_story_with_ai
from .environment_manifest import load_environment
from .character_identity import resolve_character_identity


_ACTION_MOTION = {
    "run": "run",
    "walk": "walk",
    "jump": "jump",
    "idle": "idle",
}


def _safe_relative(root: Path, value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("asset path must be a non-empty string")
    root = root.resolve()
    target = (root / value).resolve()
    if not target.is_relative_to(root):
        raise ValueError("asset path escapes the environment directory")
    if not target.is_file():
        raise FileNotFoundError(target)
    return target.relative_to(root).as_posix()


def _slug(value: str) -> str:
    value = re.sub(r"[^a-zA-Z0-9_-]+", "-", value.strip()).strip("-_").lower()
    return value[:32] or "story"


def plan_story(
    story: str,
    environment_manifests: dict[str, str | Path],
    character_asset: str,
    output_dir: str | Path | None = None,
    seconds_per_scene: float = 4.0,
    character_id: str = "hero",
    ai_provider: str | None = None,
    target_shots: int | None = None,
    character_assets: dict[str, str] | None = None,
) -> list[Path]:
    """Create one validated scene manifest per sentence in a story.

    environment_manifests maps director place keys (throne/forest/city/dark)
    to environment JSON files. Character assets and generated scene JSON files
    are kept relative to each selected environment's asset root.
    """
    if not isinstance(story, str) or not story.strip():
        raise ValueError("Story is empty")
    if seconds_per_scene <= 0:
        raise ValueError("seconds_per_scene must be positive")
    if not isinstance(environment_manifests, dict) or not environment_manifests:
        raise ValueError("at least one environment manifest is required")

    if target_shots is not None and not ai_provider:
        raise ValueError("AI provider is required to generate a target number of long-form story shots")
    directed = (direct_story_with_ai(story, seconds_per_scene, provider=ai_provider, target_shots=target_shots)
                if ai_provider else direct_story(story, seconds_per_scene))
    outputs: list[Path] = []
    for index, shot in enumerate(directed, start=1):
        place = shot["background"]
        env_value = environment_manifests.get(place) or environment_manifests.get("default")
        if env_value is None:
            raise ValueError(f"no environment manifest configured for place '{place}'")
        env_path = Path(env_value).resolve()
        env = load_environment(env_path)
        root = env_path.parent
        character_rel = _safe_relative(root, character_asset)
        destination_root = Path(output_dir).resolve() if output_dir else root
        if destination_root != root:
            raise ValueError("scene manifests must be written beside the environment manifest so all asset paths stay sandboxed")
        destination_root.mkdir(parents=True, exist_ok=True)

        anchor = "center" if "center" in env.anchors else next(iter(env.anchors), None)
        if anchor is None:
            raise ValueError(f"environment '{env_path}' has no anchors")
        center = [env.size[0] / 2, env.size[1] / 2]
        camera = [
            {"time": 0.0, "center": center, "zoom": 1.0},
            {"time": seconds_per_scene, "center": center,
             "zoom": 1.0 + (0.12 if shot["mood"] in ("tense", "impact") else 0.06)},
        ]
        actors_manifest = []
        dialogue = []
        identities = {}
        asset_map = character_assets or {}
        for actor_index, actor in enumerate(shot["actors"]):
            actor_name = actor["name"]
            roster_entry = asset_map.get(actor_name)
            if roster_entry is None and actor_name.casefold() == "hero":
                roster_entry = character_asset
            if roster_entry is None:
                raise ValueError(f"no character asset mapped for '{actor_name}'; provide character_assets")
            identity = resolve_character_identity(actor_name, roster_entry, root)
            identities[actor_name] = identity
            actor_rel = _safe_relative(root, identity["asset"])
            action = actor["action"]
            motion_name = _ACTION_MOTION.get(action, "idle")
            start_x, end_x = actor["start"][0], actor["end"][0]
            desired = (actor["start"][0] * env.size[0], actor["start"][1] * env.size[1])
            actor_anchor = min(env.anchors, key=lambda key: (
                (env.anchors[key][0] - desired[0]) ** 2 +
                (env.anchors[key][1] - desired[1]) ** 2
            ))
            travel = (end_x - start_x) * env.size[0] if motion_name in ("walk", "run") else 0.0
            action_start = round(seconds_per_scene * 0.12, 4)
            action_end = round(seconds_per_scene * 0.88, 4)
            motion = [{
                "start": action_start, "end": action_end,
                "name": motion_name,
                "strength": 0.9 if motion_name in ("run", "jump") else 0.75,
                "travel": round(travel, 4),
            }]
            expression = actor.get("expression", "neutral")
            face_events = [] if expression == "neutral" else [{
                "start": action_start, "end": action_end,
                "expression": expression, "priority": 1,
            }]
            actors_manifest.append({
                "id": _slug(actor_name) + "_" + str(actor_index + 1),\n                "character_name": actor_name,
                "asset": actor_rel, "anchor": actor_anchor,
                "scale": 1.0, "z": float(actor_index + 1),
                "motion": motion, "face_events": face_events,
            })
            if actor.get("speech") or actor.get("dialogue"):
                dialogue.append({"character": actor_name,
                                 "events": actor.get("speech", []),
                                 "lines": actor.get("dialogue", [])})
        manifest = {
            "version": 1,
            "environment": os_rel(env_path, destination_root),
            "duration": float(seconds_per_scene),
            "actors": actors_manifest,
            "camera": camera,
            "metadata": {
                "source": "story_adapter", "shot": index, "place": place,
                "mood": shot["mood"], "dialogue": dialogue,
                "characters": [actor["name"] for actor in shot["actors"]],
                "character_identities": identities,
                "note": "Actions outside the procedural locomotion set are retained as intent metadata and currently render as idle.",
            },
        }
        target = destination_root / f"{_slug(story[:32])}_{index:03d}.scene.json"
        target.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        outputs.append(target)
    return outputs


def os_rel(path: Path, root: Path) -> str:
    """Return a safe environment path relative to the generated scene directory."""
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError as exc:
        raise ValueError("environment manifest must be inside output_dir") from exc
