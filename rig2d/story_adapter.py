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
from .prop_system import PropEvent
from .cinematic_director import plan_camera_keys
from .continuity import write_continuity_report
from .episode_edit import preflight_episode, write_episode_edit


_ACTION_MOTION = {
    "run": "run",
    "walk": "walk",
    "jump": "jump",
    "idle": "idle",
    "attack": "attack", "hurt": "hurt", "sit": "sit",
    "fall": "fall", "get_up": "get_up", "dodge": "dodge",
    "block": "block", "talk": "talk", "point": "point",
    "celebrate": "celebrate", "cry": "cry", "sneak": "sneak",
    "land": "land", "wave": "wave", "look_around": "look_around",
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

def resolve_prop_events(shot: dict, environment) -> list[dict]:
    """Resolve AI-named prop actions against a generated environment manifest."""
    raw_events = shot.get("prop_events", [])
    if not isinstance(raw_events, list):
        raise ValueError("shot prop_events must be a list")
    if not raw_events:
        return []
    by_id = {prop.id: prop for prop in environment.props}
    by_name = {prop.name.casefold(): prop for prop in environment.props}
    resolved = []
    width, height = environment.size
    duration = shot.get("duration")
    if not isinstance(duration, (int, float)) or duration <= 0:
        raise ValueError("shot duration is invalid for prop events")
    for raw in raw_events:
        if not isinstance(raw, dict):
            raise ValueError("story prop event must be an object")
        name = raw.get("prop_name", raw.get("prop_id"))
        if not isinstance(name, str) or not name.strip():
            raise ValueError("story prop event requires prop_name")
        slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", name.strip()).strip("-_").lower()[:48]
        prop = by_id.get(slug) or by_name.get(name.strip().casefold())
        if prop is None:
            raise ValueError("story prop '" + name + "' is not present in the generated environment")
        event = {key: value for key, value in raw.items() if key not in {"prop_name", "prop_id"}}
        event["prop_id"] = prop.id
        if event.get("end", -1) > duration:
            raise ValueError("story prop event is outside shot duration")
        if "position" in event:
            point = event["position"]
            if (not isinstance(point, (list, tuple)) or len(point) != 2
                    or any(not isinstance(value, (int, float)) or isinstance(value, bool)
                           or not 0 <= value <= 1 for value in point)):
                raise ValueError("story prop event position must be normalized")
            event["position"] = [round(float(point[0]) * width, 3),
                                 round(float(point[1]) * height, 3)]
        parsed = PropEvent(**event)
        requested_state = parsed.state if parsed.action == "set_state" else {
            "open": "open", "close": "closed", "activate": "active",
            "deactivate": "inactive", "break": "broken", "repair": "default",
        }.get(parsed.action)
        if requested_state is not None and prop.states and requested_state not in prop.states:
            raise ValueError("story prop '" + name + "' has no visual state: " + requested_state)
        resolved.append(event)
    return resolved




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
    planned_scenes: list[dict] | None = None,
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
    if planned_scenes is not None:
        if not isinstance(planned_scenes, list) or not planned_scenes:
            raise ValueError("planned_scenes must be a non-empty list")
        directed = [{
            "background": item["location"],
            "duration": float(item["duration_seconds"]),
            "mood": item.get("mood", "calm"),
            "actors": item["characters"],
            "shot_type": item.get("shot_type", "wide"),
            "camera_direction": item.get("camera_direction", ""),
            "prop_events": item.get("prop_events", []),
        } for item in planned_scenes]
    else:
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
        shot_duration = float(shot.get("duration", seconds_per_scene))
        if shot_duration <= 0:
            raise ValueError("shot duration must be positive")
        prop_events_manifest = resolve_prop_events(shot, env)
        shot_type = shot.get("shot_type", "wide")
        camera = plan_camera_keys({**shot, "duration": shot_duration}, env.size)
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
            if action not in _ACTION_MOTION:
                raise ValueError(f"unsupported action for {actor_name}: {action}")
            motion_name = _ACTION_MOTION[action]
            start_x, end_x = actor["start"][0], actor["end"][0]
            desired = (actor["start"][0] * env.size[0], actor["start"][1] * env.size[1])
            actor_anchor = min(env.anchors, key=lambda key: (
                (env.anchors[key][0] - desired[0]) ** 2 +
                (env.anchors[key][1] - desired[1]) ** 2
            ))
            travel = (end_x - start_x) * env.size[0] if motion_name in ("walk", "run") else 0.0
            action_start = round(shot_duration * 0.08, 4)
            action_end = round(shot_duration * 0.92, 4)
            motion = [{
                "start": action_start, "end": action_end,
                "name": motion_name,
                "strength": 0.92 if motion_name in ("run", "jump", "attack", "fall", "dodge") else 0.78,
                "travel": round(travel, 4),
            }]
            expression = actor.get("expression", "neutral")
            face_start = round(shot_duration * 0.12, 4)
            face_end = round(shot_duration * 0.88, 4)
            face_events = [] if expression == "neutral" else [{
                "start": face_start, "end": face_end,
                "expression": expression, "priority": 1,
            }]
            character_data = json.loads((root / actor_rel).read_text(encoding="utf-8"))
            bone_names = {bone.get("name") for bone in character_data.get("bones", [])}
            ik_events = []
            hand_chains = {
                "right_hand": ("right_upper_arm", "right_lower_arm", "right_hand", 1),
                "left_hand": ("left_upper_arm", "left_lower_arm", "left_hand", -1),
            }
            attachment_points = {
                hand: {"bone": chain[2], "offset": [0.0, 0.0]}
                for hand, chain in hand_chains.items() if chain[2] in bone_names
            }
            for prop_event in prop_events_manifest:
                attachment = prop_event.get("attachment")
                if (prop_event.get("action") not in ("pickup", "attach")
                        or not isinstance(attachment, str) or "." not in attachment):
                    continue
                owner, hand = attachment.rsplit(".", 1)
                if (owner.casefold() != actor_name.casefold() or hand not in hand_chains
                        or hand not in attachment_points
                        or not set(hand_chains[hand][:3]).issubset(bone_names)):
                    continue
                prop = next((item for item in env.props if item.id == prop_event["prop_id"]), None)
                if prop is None:
                    continue
                root_bone, mid_bone, tip_bone, bend = hand_chains[hand]
                reach_start = max(0.0, float(prop_event["start"]) - 0.35)
                reach_end = min(shot_duration, max(reach_start + 0.01,
                                                   float(prop_event["start"]) + 0.12))
                ik_events.append({
                    "start": reach_start, "end": reach_end,
                    "root": root_bone, "mid": mid_bone, "tip": tip_bone,
                    "target": list(prop.position), "bend": bend,
                    "strength": 0.96, "fade_in": min(0.10, (reach_end-reach_start)/2),
                    "fade_out": min(0.06, (reach_end-reach_start)/2),
                    "priority": 2, "space": "world",
                })
            actors_manifest.append({
                "id": _slug(actor_name) + "_" + str(actor_index + 1),
                "character_name": actor_name,
                "asset": actor_rel, "anchor": actor_anchor,
                "position": [round(float(actor["start"][0]) * env.size[0], 3),
                             round(float(actor["start"][1]) * env.size[1], 3)],
                "scale": 1.0, "z": float(actor_index + 1),
                "motion": motion, "face_events": face_events,
                "ik_events": ik_events,
                "attachment_points": attachment_points,
            })
            if actor.get("speech") or actor.get("dialogue"):
                dialogue.append({"character": actor_name,
                                 "events": actor.get("speech", []),
                                 "lines": actor.get("dialogue", [])})
        manifest = {
            "version": 1,
            "environment": os_rel(env_path, destination_root),
            "duration": shot_duration,
            "actors": actors_manifest,
            "prop_events": prop_events_manifest,
            "camera": camera,
            "metadata": {
                "source": "story_adapter", "shot": index, "place": place,
                "mood": shot["mood"], "dialogue": dialogue,
                "characters": [actor["name"] for actor in shot["actors"]],
                "character_identities": identities,
                "shot_type": shot_type, "camera_direction": shot.get("camera_direction", ""),
                "note": "Character identity locks are preserved; actions are sampled by the procedural Rig2D motion controller.",
            },
        }
        target = destination_root / f"{_slug(story[:32])}_{index:03d}.scene.json"
        target.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        outputs.append(target)

    # Persist a machine-readable continuity and edit plan beside the scene manifests.
    report_root = outputs[0].parent
    continuity = write_continuity_report(
        outputs, report_root / "continuity_report.json"
    )
    edit_plan = write_episode_edit(
        outputs, report_root / "episode_edit_plan.json"
    )
    quality = preflight_episode(outputs)
    if not quality["ok"]:
        raise ValueError("episode preflight failed: " + json.dumps(quality["errors"], ensure_ascii=False))
    (report_root / "production_quality_report.json").write_text(
        json.dumps({
            "ok": True,
            "shot_count": len(outputs),
            "continuity_warnings": continuity["warnings"],
            "edit_duration": edit_plan["duration"],
            "quality_errors": quality["errors"],
            "quality_warnings": quality["warnings"],
        }, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return outputs


def os_rel(path: Path, root: Path) -> str:
    """Return a safe environment path relative to the generated scene directory."""
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError as exc:
        raise ValueError("environment manifest must be inside output_dir") from exc
