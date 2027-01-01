"""Generate and import the character and environment assets for a story plan.

The workflow is resumable at individual PNG boundaries. It deliberately keeps
image generation separate from the existing Rig2D importer so failed provider
calls never leave a half-written character.json or environment manifest.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from PIL import Image

from .ai_text import generate_json
from .ai_images import generate_image
from .character_generation import (CharacterBrief, write_generation_request,
                                   build_rig_reference_prompt, build_visual_style_reference, LAYER_BINDINGS, LAYER_LANDMARK_PAIRS)
from .character_import import import_character_package
from .character_identity import create_identity_lock
from .story_plan import load_story_plan
from .environment_props import generate_environment_props
from .asset_pipeline import generate_asset, inspect_png, write_asset_quality_report


def _slug(value: str) -> str:
    result = re.sub(r"[^a-zA-Z0-9_-]+", "-", value.strip()).strip("-_").lower()
    return result[:48] or "asset"


def _valid_png(path: Path, *, transparent: bool = False) -> bool:
    """Return true only for decodable PNGs with visible content and required alpha."""
    try:
        inspect_png(path, transparent=transparent)
        return True
    except (OSError, ValueError):
        return False


def _character_briefs(plan: dict, provider: str, output: Path, resume: bool) -> list[dict]:
    fingerprint = hashlib.sha256(plan["story"].encode("utf-8")).hexdigest()
    cache = output / "character_briefs.json"
    if resume and cache.is_file():
        try:
            saved = json.loads(cache.read_text(encoding="utf-8"))
            if saved.get("story_sha256") == fingerprint and saved.get("provider") == provider:
                values = saved.get("characters")
                if isinstance(values, list) and {x.get("name") for x in values} == {
                    x["name"] for x in plan["characters"]
                }:
                    return values
        except (OSError, ValueError, TypeError):
            pass
    names = [entry["name"] for entry in plan["characters"]]
    prompt = f"""Design a coherent cast of original 2D animated feature-film characters.
Return JSON only: {{ "characters": [ ... ] }}.
Return exactly one object for every name below, preserving each name verbatim.
Each object must include name, description, visual_style, age_range, body_type,
costume, palette (array of 3-6 color names), distinguishing_features (array),
and avoid (array). Make each character visually distinct, practical to animate,
and consistent with the story. Do not invent extra cast members.
STORY:
{plan["story"]}
SCENE CONTEXT:
{json.dumps(plan["scenes"], ensure_ascii=False)[:18000]}
EXACT CHARACTER NAMES:
{json.dumps(names, ensure_ascii=False)}
"""
    result = generate_json(prompt, provider=provider)
    values = result.get("characters")
    if not isinstance(values, list) or {x.get("name") for x in values if isinstance(x, dict)} != set(names):
        raise ValueError("AI character design must return exactly the named story characters")
    for item in values:
        for key in ("description", "visual_style", "age_range", "body_type", "costume"):
            if not isinstance(item.get(key), str) or not item[key].strip():
                raise ValueError(f"AI character brief {item.get('name')} is missing {key}")
        for key in ("palette", "distinguishing_features", "avoid"):
            if not isinstance(item.get(key), list) or not all(isinstance(v, str) for v in item[key]):
                raise ValueError(f"AI character brief {item['name']} has invalid {key}")
    cache.write_text(json.dumps({"story_sha256": fingerprint, "provider": provider,
                                 "characters": values}, ensure_ascii=False, indent=2), encoding="utf-8")
    return values


def _generate_or_resume(prompt: str, path: Path, provider: str, *, transparent: bool,
                        resume: bool, size: str = "1024x1024") -> dict:
    """Generate one prompt-bound asset, retry provider failures, and validate before commit."""
    return generate_asset(
        prompt, path, provider, generate_image,
        transparent=transparent, size=size, resume=resume, attempts=3,
    )


def _generate_character(brief_data: dict, root: Path, provider: str, resume: bool) -> Path:
    name = brief_data["name"]
    character_id = _slug(name)
    brief = CharacterBrief(
        name=name, description=brief_data["description"],
        visual_style=brief_data["visual_style"], age_range=brief_data["age_range"],
        body_type=brief_data["body_type"], costume=brief_data["costume"],
        palette=tuple(brief_data["palette"]),
        distinguishing_features=tuple(brief_data["distinguishing_features"]),
        avoid=tuple(brief_data["avoid"]), canvas=(1024, 1024),
    )
    package = root / "characters" / character_id
    request = write_generation_request(brief, character_id, package)
    (package / "visual_style_reference.txt").write_text(build_visual_style_reference(), encoding="utf-8")
    identity = (
        f"Character identity: {name}. {brief.description}. Body: {brief.body_type}. "
        f"Costume: {brief.costume}. Palette: {', '.join(brief.palette)}. "
        f"Distinctive traits: {', '.join(brief.distinguishing_features)}. "
        f"Style: {brief.visual_style}. Preserve these exact identity traits.\n"
        f"Canonical visual appearance guide:\n{build_visual_style_reference(brief.visual_style)}\n"
        f"Use this exact Rig2D bone and layer contract:\n{build_rig_reference_prompt(brief.canvas, brief.visual_style)}"
    )
    files = {}
    for view in ("front", "three_quarter", "side", "back"):
        path = package / "references" / "views" / f"{view}.png"
        prompt = (
            f"Create one full-body orthographic {view.replace('_', ' ')} view of this single "
            f"original 2D animation character. {identity} Neutral standing pose, full figure "
            "inside frame, plain neutral background, no text, no watermark, no extra characters. "
            "Keep the same head shape, proportions, costume, markings and colors."
        )
        _generate_or_resume(prompt, path, provider, transparent=False, resume=resume)
        files[f"view:{view}"] = path.relative_to(package).as_posix()
    parts = (
        "head", "torso", "upper_arm_left", "forearm_left", "hand_left",
        "upper_arm_right", "forearm_right", "hand_right", "thigh_left",
        "shin_left", "foot_left", "thigh_right", "shin_right", "foot_right",
        "hair_back", "hair_side", "hoodie_strings", "coat_tail", "scarf_tail", "loose_accessory",
    )
    part_descriptions = {
        "head": "head, neck and ears", "torso": "torso and pelvis",
        "upper_arm_left": "left upper arm from shoulder to elbow",
        "forearm_left": "left forearm from elbow to wrist", "hand_left": "left hand",
        "upper_arm_right": "right upper arm from shoulder to elbow",
        "forearm_right": "right forearm from elbow to wrist", "hand_right": "right hand",
        "thigh_left": "left upper leg from hip to knee", "shin_left": "left lower leg from knee to ankle",
        "foot_left": "left foot", "thigh_right": "right upper leg from hip to knee",
        "shin_right": "right lower leg from knee to ankle", "foot_right": "right foot",
        "hair_back": "the back locks of this character's hairstyle, with a clean attachment near the scalp and separated tapered tips",
        "hair_side": "the side locks of this character's hairstyle, with a clean attachment near the temple and separated tapered tips",
        "hoodie_strings": "the two loose hoodie drawstrings as a distinct transparent layer, attached at the neckline",
        "coat_tail": "the lower loose tail panels of the character's coat, separated from the torso at the waist",
        "scarf_tail": "the loose hanging tail of the character's scarf, attached at the neck",
        "loose_accessory": "the character's loose hanging accessory or strap, attached at its natural shoulder or waist anchor",
    }
    for part in parts:
        path = package / "layers" / f"{part}.png"
        bind_bone = LAYER_BINDINGS.get(part) or {
            "hair_back": "hair_back_1", "hair_side": "hair_side_1",
            "hoodie_strings": "hoodie_string_1", "coat_tail": "coat_tail_1",
            "scarf_tail": "scarf_tail_1", "loose_accessory": "accessory_1",
        }.get(part)
        start_joint, end_joint = LAYER_LANDMARK_PAIRS.get(part, ("neck", "neck"))
        prompt = (
            f"Create ONLY the {part_descriptions[part]} for this exact 2D animated character. "
            f"{identity} Output a single isolated RGBA PNG with a genuinely transparent background. "
            f"Rig binding: layer {part} MUST bind to bone {bind_bone}; align its proximal pivot to {start_joint} and distal pivot to {end_joint}. "
            "Use a 1024x1024 canvas. Keep the part in its anatomically correct position on a "
            "shared full-character coordinate sheet: head at upper center, torso center, arms "
            "beside torso, legs below pelvis. Include hidden overlap at the joint ends. No other "
            "body parts, no scenery, no shadow, no floor, no text, no border. The visible part "
            "must occupy only its own area; all other pixels must have alpha zero."
        )
        _generate_or_resume(prompt, path, provider, transparent=True, resume=resume)
        files[f"layer:{part}"] = path.relative_to(package).as_posix()
    manifest = {
        "schema_version": 1, "character_id": character_id,
        "identity_lock": {
            "name": name, "description": brief.description,
            "palette": list(brief.palette),
            "distinguishing_features": list(brief.distinguishing_features),
        },
        "files": files,
    }
    manifest_path = package / "character_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    output = package / "character.json"
    import_character_package(package, output, step=6)
    return output


def _generate_environment(location: str, scenes: list[dict], root: Path,
                          provider: str, resume: bool) -> Path:
    folder = root / "environments" / _slug(location)
    folder.mkdir(parents=True, exist_ok=True)
    details = [
        scene.get("visual_prompt", "") for scene in scenes
        if scene.get("location") == location
    ]
    prompt = (
        f"Create a cinematic 2D animated feature-film environment background for: {location}. "
        f"Visual story context: {'; '.join(details[:8])}. "
        "Wide 16:9 composition, no characters, no creatures, no text, no watermark. "
        "Clear foreground, middle ground and distant background, coherent perspective, "
        "readable silhouettes and lighting suitable for compositing animated characters."
    )
    image_path = folder / "background.png"
    # Preserve an existing, user-authored/legacy background when refreshing its
    # environment manifest. It has no prompt sidecar, so it cannot be safely
    # attributed to the current prompt; validating it is safer than overwriting it.
    legacy_background = resume and image_path.is_file() and not image_path.with_name(image_path.name + ".asset.json").is_file()
    if legacy_background:
        inspect_png(image_path)
    else:
        _generate_or_resume(prompt, image_path, provider, transparent=False,
                            resume=resume, size="1536x1024")
    with Image.open(image_path) as image:
        environment_size = list(image.size)
    path = folder / "environment.json"
    existing = {}
    if path.is_file():
        try:
            candidate = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(candidate, dict) and candidate.get("version") == 1:
                existing = candidate
        except (OSError, ValueError, TypeError):
            existing = {}
    layers = existing.get("layers", [])
    if not isinstance(layers, list):
        layers = []
    background_layer = next(
        (dict(layer) for layer in layers
         if isinstance(layer, dict) and layer.get("asset") == "background.png"),
        {"asset": "background.png", "depth": 1.0},
    )
    preserved_layers = [
        layer for layer in layers
        if isinstance(layer, dict) and layer.get("asset") != "background.png"
    ]
    anchors = existing.get("anchors")
    if not isinstance(anchors, dict) or not anchors:
        anchors = {
            "center": [environment_size[0] / 2, environment_size[1] * 0.8],
            "left": [environment_size[0] * 0.25, environment_size[1] * 0.8],
            "right": [environment_size[0] * 0.75, environment_size[1] * 0.8],
        }
    manifest = dict(existing)
    manifest.update({
        "version": 1, "size": environment_size,
        "layers": [background_layer] + preserved_layers,
        "anchors": anchors,
    })
    if not isinstance(manifest.get("props", []), list):
        manifest["props"] = []
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def generate_character_world(story_plan_path: str | Path, output_dir: str | Path, *,
                             provider: str = "openai", resume: bool = True,
                             generate_props: bool = True, max_props_per_environment: int = 12,
                             prop_mode: str = "scene") -> dict:
    """Generate character concept/rig packages and scene environments from a story plan."""
    if provider not in {"openai", "gemini"}:
        raise ValueError("provider must be openai or gemini")
    if type(generate_props) is not bool:
        raise ValueError("generate_props must be boolean")
    if type(max_props_per_environment) is not int or not 1 <= max_props_per_environment <= 24:
        raise ValueError("max_props_per_environment must be between 1 and 24")
    if prop_mode not in {"scene", "building", "complete"}:
        raise ValueError("prop_mode must be scene, building or complete")
    plan = load_story_plan(story_plan_path)
    root = Path(output_dir).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    briefs = _character_briefs(plan, provider, root, resume)
    character_assets = {}
    for brief in briefs:
        asset = _generate_character(brief, root, provider, resume)
        lock = create_identity_lock(
            brief["name"], asset.relative_to(root).as_posix(), root
        )
        character_assets[brief["name"]] = lock
    environments = {}
    environment_props = {}
    for location in plan["locations"]:
        path = _generate_environment(location, plan["scenes"], root, provider, resume)
        environments[location] = path.relative_to(root).as_posix()
        if generate_props:
            context_parts = []
            for scene in plan["scenes"]:
                if scene.get("location") != location:
                    continue
                context_parts.append(scene.get("visual_prompt", ""))
                if scene.get("prop_events"):
                    context_parts.append("Required prop actions: " + json.dumps(
                        scene["prop_events"], ensure_ascii=False
                    ))
            context = "; ".join(part for part in context_parts if part)
            location_events = [
                event for scene in plan["scenes"] if scene.get("location") == location
                for event in scene.get("prop_events", []) if isinstance(event, dict)
            ]
            required_props = list(dict.fromkeys(
                event["prop_name"] for event in location_events
                if isinstance(event.get("prop_name"), str)
            ))
            state_for_action = {
                "open": "open", "close": "closed", "activate": "active",
                "deactivate": "inactive", "break": "broken", "repair": "default",
            }
            required_states = {}
            for event in location_events:
                name = event.get("prop_name")
                action = event.get("action")
                state = event.get("state") if action == "set_state" else state_for_action.get(action)
                if isinstance(name, str) and isinstance(state, str):
                    required_states.setdefault(name, []).append(state)
            generated = generate_environment_props(
                path, context or ("A story location: " + location), provider=provider,
                max_props=max_props_per_environment, resume=resume, mode=prop_mode,
                include_blueprints=True, required_props=required_props,
                required_states=required_states,
            )
            environment_props[location] = {
                "prop_count": len(generated["props"]),
                "blueprint_count": len(generated.get("blueprints", [])),
                "manifest": path.relative_to(root).as_posix(),
            }
    quality_assets = []
    for asset_path in sorted(root.rglob("*.png")):
        relative = asset_path.relative_to(root).as_posix()
        is_character_layer = relative.startswith("characters/") and "/layers/" in relative
        quality_assets.append({
            **inspect_png(asset_path, transparent=is_character_layer),
            "relative_path": relative,
            "asset_kind": "character_layer" if is_character_layer else (
                "environment" if relative.startswith("environments/") else "prop_or_other"
            ),
        })
    quality_report = write_asset_quality_report(root, quality_assets)

    roster_path = root / "character_roster.json"
    roster_path.write_text(json.dumps(character_assets, ensure_ascii=False, indent=2), encoding="utf-8")
    result = {
        "story_plan": str(Path(story_plan_path).resolve()),
        "provider": provider,
        "characters": {name: value["asset"] for name, value in character_assets.items()},
        "character_roster": str(roster_path),
        "environments": environments,
        "environment_props": environment_props,
        "asset_quality_report": str(quality_report),
        "asset_count": len(quality_assets),
        "output_dir": str(root),
        "resume_enabled": resume,
        "note": "Image-model layer alignment, prop appearance and object placement still require visual review before final film export.",
    }
    (root / "world_manifest.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return result
