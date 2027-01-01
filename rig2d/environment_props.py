"""AI-generated, standalone and interactive environment props plus building kits."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from PIL import Image

from .ai_images import generate_image
from .ai_text import generate_json
from .construction import Blueprint, BlueprintPart
from .environment import PROP_CATEGORIES, PROP_INTERACTIONS


CATEGORIES = tuple(sorted(PROP_CATEGORIES))


def _slug(value: str) -> str:
    result = re.sub(r"[^a-zA-Z0-9_-]+", "-", value.strip()).strip("-_").lower()
    return result[:48] or "prop"


def _atomic_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".partial")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def _valid_rgba(path: Path) -> bool:
    if not path.is_file():
        return False
    try:
        with Image.open(path) as image:
            image.load()
            return image.format == "PNG" and image.mode in ("RGBA", "LA") and image.getchannel("A").getextrema()[0] == 0
    except Exception:
        return False


def _save_cropped_sprite(source: Path, target: Path) -> None:
    if not _valid_rgba(source):
        raise ValueError("Image provider did not return a genuinely transparent PNG")
    with Image.open(source) as opened:
        sprite = opened.convert("RGBA")
        bounds = sprite.getchannel("A").getbbox()
        if bounds is None:
            raise ValueError("Generated prop image is fully transparent")
        sprite = sprite.crop(bounds)
        padded = Image.new("RGBA", (sprite.width + 8, sprite.height + 8), (0, 0, 0, 0))
        padded.alpha_composite(sprite, (4, 4))
        sprite = padded
        temporary = target.with_suffix(".partial.png")
        sprite.save(temporary, format="PNG")
        temporary.replace(target)


def _validate_props(raw, max_props: int, categories: set[str]) -> list[dict]:
    if not isinstance(raw, list) or not raw or len(raw) > max_props:
        raise ValueError("AI must return a non-empty props list within the requested limit")
    props = []
    names = set()
    for item in raw:
        if not isinstance(item, dict):
            raise ValueError("each prop must be an object")
        name, category, description = (item.get(key) for key in ("name", "category", "description"))
        if not all(isinstance(v, str) and v.strip() for v in (name, category, description)):
            raise ValueError("each prop requires name, category, and description")
        if category not in categories:
            raise ValueError("unsupported or unrequested prop category: " + str(category))
        slug = _slug(name)
        if slug in names:
            raise ValueError("duplicate prop name: " + name)
        names.add(slug)
        x, y, width, depth = (item.get(key) for key in ("x", "y", "width", "depth"))
        if not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in (x, y, width, depth)):
            raise ValueError("prop placement values must be numeric")
        if not 0 <= x <= 1 or not 0 <= y <= 1 or not 0.025 <= width <= 0.65 or not 0 <= depth <= 3:
            raise ValueError("prop placement is outside supported bounds")
        interaction = item.get("interaction", "none")
        if interaction not in PROP_INTERACTIONS:
            raise ValueError("unsupported prop interaction: " + str(interaction))
        tags = item.get("tags", [])
        if not isinstance(tags, list) or not all(isinstance(tag, str) and tag.strip() for tag in tags):
            raise ValueError("prop tags must be non-empty strings")
        attachments = item.get("attachment_points", {})
        if not isinstance(attachments, dict):
            raise ValueError("attachment_points must be an object")
        for key, point in attachments.items():
            if not isinstance(key, str) or not key.strip() or not isinstance(point, list) or len(point) != 2:
                raise ValueError("invalid prop attachment point")
            if any(not isinstance(v, (int, float)) or isinstance(v, bool) or not 0 <= v <= 1 for v in point):
                raise ValueError("attachment points must be normalized coordinates")
        collision = item.get("collision")
        if collision is not None:
            if not isinstance(collision, list) or len(collision) != 4 or any(
                not isinstance(v, (int, float)) or isinstance(v, bool) or not 0 <= v <= 1 for v in collision
            ) or collision[2] <= 0 or collision[3] <= 0:
                raise ValueError("collision must be a normalized [x, y, width, height] rectangle")
        variants = item.get("state_variants", [])
        if not isinstance(variants, list):
            raise ValueError("state_variants must be a list")
        state_names = set()
        for variant in variants:
            if (not isinstance(variant, dict) or not isinstance(variant.get("name"), str)
                    or not variant["name"].strip() or not isinstance(variant.get("description"), str)
                    or not variant["description"].strip()):
                raise ValueError("each state variant requires name and description")
            state_name = _slug(variant["name"])
            if state_name == "default" or state_name in state_names:
                raise ValueError("duplicate or reserved prop state: " + state_name)
            state_names.add(state_name)
        props.append({
            "name": name.strip(), "slug": slug, "category": category,
            "description": description.strip(), "x": float(x), "y": float(y),
            "width": float(width), "depth": float(depth), "interaction": interaction,
            "tags": list(tags), "attachment_points": attachments, "collision": collision,
            "state_variants": variants,
        })
    return props


def _validate_blueprints(raw, props: list[dict]) -> list[dict]:
    if raw is None:
        return []
    if not isinstance(raw, list) or len(raw) > 8:
        raise ValueError("blueprints must be a list of at most 8 items")
    known_props = {item["id"] for item in props}
    result = []
    for item in raw:
        if not isinstance(item, dict):
            raise ValueError("blueprint must be an object")
        parts = []
        for part in item.get("parts", []):
            if not isinstance(part, dict) or part.get("prop_id") not in known_props:
                raise ValueError("blueprint part must reference a generated prop")
            parts.append(BlueprintPart(
                id=part["id"], prop_id=part["prop_id"],
                position=part["position"], size=part["size"], depth=part.get("depth", 1.0),
                requires=tuple(part.get("requires", [])), materials=part.get("materials", {}),
            ))
        blueprint = Blueprint(
            id=item["id"], name=item["name"], grid_size=item.get("grid_size", 16),
            parts=tuple(parts), materials=item.get("materials", {}),
        )
        result.append({
            "id": blueprint.id, "name": blueprint.name, "grid_size": blueprint.grid_size,
            "materials": blueprint.materials,
            "parts": [{
                "id": part.id, "prop_id": part.prop_id, "position": list(part.position),
                "size": list(part.size), "depth": part.depth, "requires": list(part.requires),
                "materials": part.materials,
            } for part in blueprint.parts],
        })
    return result


def generate_environment_props(environment_manifest_path: str | Path, scene_description: str, *,
                               provider: str = "openai", max_props: int = 12,
                               resume: bool = True, mode: str = "scene",
                               categories=None, include_blueprints: bool = True,
                               required_props=None, required_states=None) -> dict:
    """Generate individually reusable transparent props and optional construction blueprints."""
    if provider not in {"openai", "gemini"}:
        raise ValueError("provider must be openai or gemini")
    if not isinstance(scene_description, str) or not scene_description.strip():
        raise ValueError("scene_description is required")
    if type(max_props) is not int or not 1 <= max_props <= 24:
        raise ValueError("max_props must be between 1 and 24")
    if mode not in {"scene", "building", "complete"}:
        raise ValueError("mode must be scene, building or complete")
    selected_categories = set(CATEGORIES if categories is None else categories)
    if not selected_categories or not selected_categories.issubset(PROP_CATEGORIES):
        raise ValueError("categories must be a non-empty subset of supported categories")
    if type(include_blueprints) is not bool:
        raise ValueError("include_blueprints must be boolean")
    required_names = []
    if required_props is not None:
        if not isinstance(required_props, (list, tuple)) or not all(
            isinstance(name, str) and name.strip() for name in required_props
        ):
            raise ValueError("required_props must contain non-empty names")
        required_names = list(dict.fromkeys(name.strip() for name in required_props))
        if len(required_names) > max_props:
            raise ValueError("max_props is smaller than the required story prop count")
    state_requirements = {}
    if required_states is not None:
        if not isinstance(required_states, dict):
            raise ValueError("required_states must map prop names to state-name lists")
        for name, states in required_states.items():
            if not isinstance(name, str) or not name.strip() or not isinstance(states, (list, tuple)):
                raise ValueError("invalid required prop states")
            if not all(isinstance(state, str) and state.strip() for state in states):
                raise ValueError("required state names must be non-empty strings")
            state_requirements[name.strip()] = list(dict.fromkeys(state.strip() for state in states))
        for name in state_requirements:
            if name.casefold() not in {value.casefold() for value in required_names}:
                required_names.append(name)
        if len(required_names) > max_props:
            raise ValueError("max_props is smaller than the required story prop count")

    manifest_path = Path(environment_manifest_path).expanduser().resolve()
    if not manifest_path.is_file():
        raise FileNotFoundError(manifest_path)
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("version") != 1:
        raise ValueError("unsupported environment manifest")
    size = data.get("size")
    if (not isinstance(size, list) or len(size) != 2
            or any(type(v) is not int or v < 64 for v in size)):
        raise ValueError("environment manifest must contain a valid [width, height] size")
    if not isinstance(data.get("layers"), list):
        raise ValueError("environment layers must be a list")
    if not isinstance(data.get("props", []), list):
        raise ValueError("environment props must be a list")

    root = manifest_path.parent
    width, height = size
    context = json.dumps({
        "description": scene_description.strip(), "mode": mode,
        "categories": sorted(selected_categories), "max_props": max_props,
        "include_blueprints": include_blueprints, "required_props": required_names,
        "required_states": state_requirements, "size": size,
    }, ensure_ascii=False, sort_keys=True)
    context_hash = hashlib.sha256(context.encode("utf-8")).hexdigest()
    props_manifest_path = root / "props_manifest.json"
    if resume and props_manifest_path.is_file():
        try:
            saved = json.loads(props_manifest_path.read_text(encoding="utf-8"))
            cached = saved.get("props", [])
            current_ids = {item.get("id") for item in data.get("props", []) if isinstance(item, dict)}
            cached_ids = {item.get("id") for item in cached}
            assets = [item["asset"] for item in cached]
            assets += [asset for item in cached for asset in item.get("states", {}).values()]
            if (saved.get("version") == 2 and saved.get("context_sha256") == context_hash
                    and saved.get("provider") == provider and cached
                    and cached_ids.issubset(current_ids)
                    and all(_valid_rgba(root / asset) for asset in assets)):
                blueprints_path = root / "blueprints.json"
                blueprints = json.loads(blueprints_path.read_text(encoding="utf-8")).get("blueprints", []) if blueprints_path.is_file() else []
                return {"environment": str(manifest_path), "props": cached,
                        "blueprints": blueprints, "reused": True}
        except (OSError, ValueError, TypeError, KeyError):
            pass

    categories_text = ", ".join(sorted(selected_categories))
    blueprint_instruction = (
        'Return a "blueprints" array with at least one buildable small house/cabin plan. '
        "Each blueprint has id, name, grid_size, materials and parts. Each part has id, "
        "prop_id (must match a generated prop id), position [world_x, world_y], size "
        "[world_width, world_height], depth, requires [part ids], and materials object."
        if include_blueprints and mode in {"building", "complete"} else
        'Return "blueprints": [] unless a clearly useful modular construction plan is present.'
    )
    prompt = f"""Design a coherent, detailed set of individually usable 2D animated-film props.
Return JSON only with "props" and "blueprints" arrays. Return 1 to {max_props} props.
Only use these categories: {categories_text}. Mode: {mode}.
Select objects that genuinely fit the scene; preserve action space and avoid clutter.
For every prop return name, category, description, x, y, width, depth, interaction, tags,
attachment_points, collision, and state_variants.
x/y are normalized object-centre coordinates (0..1); width is normalized canvas width
(0.025..0.65); depth is 0..3. interaction must be one of none, pickup, use, open_close,
operate, breakable, container, buildable, sit, crafting. tags is a string array.
attachment_points maps names such as right_hand, left_hand, shelf or table to normalized
local [x,y] coordinates. collision is null or normalized [x,y,width,height].
state_variants is an array of objects with name and a visual description for states such
as open, closed, broken, repaired, lit, unlit or depleted. Include variants only where
they materially help the story.
{blueprint_instruction}
Required exact prop names that must appear in the output: {json.dumps(required_names, ensure_ascii=False)}.
Required visual state variants by prop name: {json.dumps(state_requirements, ensure_ascii=False)}.
Do not rename or omit required props or requested state variants. Add other useful objects only within the remaining limit.
For building mode include practical modular construction objects:
wall panels, corners, door and window frames, roof sections, beams and stairs. Make
blueprint dependencies physically sensible (foundation before walls, walls before roof).
SCENE:
{scene_description.strip()}
"""
    result = generate_json(prompt, provider=provider)
    props = _validate_props(result.get("props") if isinstance(result, dict) else None,
                            max_props, selected_categories)
    generated_names = {item["name"].casefold() for item in props}
    missing_required = [name for name in required_names if name.casefold() not in generated_names]
    if missing_required:
        raise ValueError("AI prop plan omitted required story props: " + ", ".join(missing_required))
    by_generated_name = {item["name"].casefold(): item for item in props}
    for name, required in state_requirements.items():
        item = by_generated_name.get(name.casefold())
        available = {"default"} | {_slug(variant["name"]) for variant in item["state_variants"]}
        missing = [state for state in required if _slug(state) not in available]
        if missing:
            raise ValueError("AI prop plan omitted required visual states for " + name + ": " + ", ".join(missing))
    props_dir = root / "props"
    props_dir.mkdir(parents=True, exist_ok=True)
    generated = []
    for item in props:
        item_id = item["slug"]
        fingerprint = hashlib.sha256(
            (provider + "|" + item["description"] + "|" + str(size)).encode("utf-8")
        ).hexdigest()[:10]
        filename = item["slug"] + "-" + fingerprint + ".png"
        target = props_dir / filename
        image_prompt = (
            f"Create one production-ready 2D animated feature-film prop: {item['name']}. "
            f"{item['description']}. Category: {item['category']}. Single object only, "
            "three-quarter view, clean readable silhouette, coherent materials and lighting. "
            "No hands, people, scene, floor, cast shadow, text or watermark. PNG with genuine "
            "transparent alpha background."
        )
        if not (resume and _valid_rgba(target)):
            source = props_dir / (filename + ".source.png")
            generate_image(image_prompt, source, provider=provider, size="1024x1024",
                           transparent_background=True)
            _save_cropped_sprite(source, target)
            source.unlink(missing_ok=True)
        with Image.open(target) as image:
            sprite_width, sprite_height = image.size
        prop_width = max(1.0, round(width * item["width"], 3))
        prop_height = max(1.0, round(prop_width * sprite_height / max(1, sprite_width), 3))
        states = {"default": (Path("props") / filename).as_posix()}
        for variant in item["state_variants"]:
            state_name = _slug(variant["name"])
            state_file = item["slug"] + "-" + state_name + "-" + fingerprint + ".png"
            state_target = props_dir / state_file
            if not (resume and _valid_rgba(state_target)):
                state_source = props_dir / (state_file + ".source.png")
                generate_image(
                    image_prompt + f" Show the same exact object in this alternate state: {variant['description']}. "
                    "Keep camera angle, scale, silhouette identity and materials consistent.",
                    state_source, provider=provider, size="1024x1024",
                    transparent_background=True,
                )
                _save_cropped_sprite(state_source, state_target)
                state_source.unlink(missing_ok=True)
            states[state_name] = (Path("props") / state_file).as_posix()
        generated.append({
            "id": item_id, "name": item["name"], "category": item["category"],
            "asset": (Path("props") / filename).as_posix(),
            "position": [round(item["x"] * width, 3), round(item["y"] * height, 3)],
            "size": [prop_width, prop_height], "depth": item["depth"],
            "rotation": 0.0, "opacity": 1.0, "tags": item["tags"],
            "interaction": item["interaction"], "collision": item["collision"],
            "attachment_points": item["attachment_points"], "states": states,
        })

    blueprints = _validate_blueprints(
        result.get("blueprints", []) if isinstance(result, dict) else [], generated
    ) if include_blueprints else []
    if mode in {"building", "complete"} and include_blueprints and not blueprints:
        raise ValueError("building mode requires at least one valid blueprint")

    previous_ids, previous_assets = set(), set()
    if props_manifest_path.is_file():
        try:
            previous = json.loads(props_manifest_path.read_text(encoding="utf-8"))
            previous_ids = {item["id"] for item in previous.get("props", []) if "id" in item}
            previous_assets = {item["asset"] for item in previous.get("props", []) if "asset" in item}
            previous_assets.update(asset for item in previous.get("props", [])
                                   for asset in item.get("states", {}).values())
        except (OSError, ValueError, TypeError):
            pass
    data["layers"] = [layer for layer in data["layers"]
                      if layer.get("asset") not in previous_assets]
    retained = [item for item in data.get("props", []) if item.get("id") not in previous_ids]
    data["props"] = retained + generated
    _atomic_json(props_manifest_path, {
        "version": 2, "provider": provider, "context_sha256": context_hash,
        "mode": mode, "props": generated,
    })
    _atomic_json(root / "blueprints.json", {"version": 1, "blueprints": blueprints})
    # Publish the environment manifest last; it is the runtime source of truth.
    _atomic_json(manifest_path, data)
    return {"environment": str(manifest_path), "props": generated,
            "blueprints": blueprints, "reused": False}
