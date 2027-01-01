"""AI-generated, layered environment props for story-driven 2D scenes."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from PIL import Image

from .ai_images import generate_image
from .ai_text import generate_json


CATEGORIES = ("weapons_tools", "furniture", "kitchen", "architecture", "decoration", "nature")


def _slug(value: str) -> str:
    result = re.sub(r"[^a-zA-Z0-9_-]+", "-", value.strip()).strip("-_").lower()
    return result[:48] or "prop"


def _atomic_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".partial")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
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


def _validate_props(raw, max_props: int) -> list[dict]:
    if not isinstance(raw, list) or not raw or len(raw) > max_props:
        raise ValueError("AI must return a non-empty props list within the requested limit")
    props = []
    names = set()
    for item in raw:
        if not isinstance(item, dict):
            raise ValueError("each prop must be an object")
        name = item.get("name")
        category = item.get("category")
        description = item.get("description")
        if not all(isinstance(v, str) and v.strip() for v in (name, category, description)):
            raise ValueError("each prop requires name, category, and description")
        if category not in CATEGORIES:
            raise ValueError("unsupported prop category: " + category)
        slug = _slug(name)
        if slug in names:
            raise ValueError("duplicate prop name: " + name)
        names.add(slug)
        x, y, width, depth = (item.get(key) for key in ("x", "y", "width", "depth"))
        if not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in (x, y, width, depth)):
            raise ValueError("prop placement values must be numeric")
        if not 0 <= x <= 1 or not 0 <= y <= 1 or not 0.08 <= width <= 0.65 or not 0 <= depth <= 3:
            raise ValueError("prop placement is outside supported bounds")
        props.append({"name": name.strip(), "slug": slug, "category": category,
                      "description": description.strip(), "x": float(x), "y": float(y),
                      "width": float(width), "depth": float(depth)})
    return props


def generate_environment_props(environment_manifest_path: str | Path, scene_description: str, *,
                               provider: str = "openai", max_props: int = 12,
                               resume: bool = True) -> dict:
    """Generate individually layered props and append them to an environment manifest.

    The image provider creates isolated transparent PNGs. Each is composited onto a
    full-canvas transparent layer so the existing environment renderer can position
    it without changing its layer contract.
    """
    if provider not in {"openai", "gemini"}:
        raise ValueError("provider must be openai or gemini")
    if not isinstance(scene_description, str) or not scene_description.strip():
        raise ValueError("scene_description is required")
    if type(max_props) is not int or not 1 <= max_props <= 24:
        raise ValueError("max_props must be between 1 and 24")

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

    root = manifest_path.parent
    context_hash = hashlib.sha256(scene_description.strip().encode("utf-8")).hexdigest()
    props_manifest_path = root / "props_manifest.json"
    if resume and props_manifest_path.is_file():
        try:
            saved = json.loads(props_manifest_path.read_text(encoding="utf-8"))
            cached = saved.get("props", [])
            current_assets = {layer.get("asset") for layer in data["layers"] if isinstance(layer, dict)}
            if (saved.get("context_sha256") == context_hash and saved.get("provider") == provider
                    and cached and all(item.get("asset") in current_assets for item in cached)):
                if all(_valid_rgba(root / item["asset"]) for item in cached):
                    return {"environment": str(manifest_path), "props": cached, "reused": True}
        except (OSError, ValueError, TypeError, KeyError):
            pass

    prompt = f"""Plan a coherent set of useful, visually distinct 2D animated-film environment props.
Return JSON only as an object with a "props" array. Return between 1 and {max_props} items.
Choose only objects justified by this scene; do not fill the scene with unrelated clutter.
Include specific hand props and set dressing where appropriate: swords, shields, pickaxes,
axes, hammers, work tools, tables, chairs, beds, cupboards, shelves, rugs, pots, pans,
plates, cups, kitchen knives, ovens, doors, windows, roof pieces, beams, stairs, bricks,
plants, crates, lamps and small decor. Use category values only from:
{", ".join(CATEGORIES)}.
Each item must have name, category, description, x, y, width, depth.
x and y are normalized object-centre coordinates from 0 to 1 on the environment canvas.
width is normalized canvas width between 0.08 and 0.65. depth is between 0 and 3;
background objects should be lower than foreground objects. Place objects on plausible
surfaces and keep important action space clear. Avoid duplicate objects.
SCENE:
{scene_description.strip()}
"""
    result = generate_json(prompt, provider=provider)
    props = _validate_props(result.get("props") if isinstance(result, dict) else None, max_props)
    props_dir = root / "props"
    props_dir.mkdir(parents=True, exist_ok=True)
    width, height = size
    generated = []
    new_layers = []
    for item in props:
        source = props_dir / (item["slug"] + ".source.png")
        target = props_dir / (item["slug"] + ".png")
        image_prompt = (
            f"Create one high-detail, production-ready 2D animated feature-film prop: "
            f"{item['name']}. {item['description']}. Category: {item['category']}. "
            "Single object only, three-quarter view, clean readable silhouette, coherent "
            "materials and lighting, no hands, no people, no scene, no floor, no cast shadow, "
            "no text, no watermark. PNG with genuinely transparent alpha background."
        )
        if not (resume and _valid_rgba(target)):
            generate_image(image_prompt, source, provider=provider, size="1024x1024",
                           transparent_background=True)
            if not _valid_rgba(source):
                raise ValueError("Image provider did not return a genuinely transparent PNG for " + item["name"])
            with Image.open(source) as opened:
                sprite = opened.convert("RGBA")
                object_width = max(48, round(width * item["width"]))
                object_height = max(48, round(object_width * sprite.height / max(1, sprite.width)))
                sprite.thumbnail((object_width, min(height, object_height)), Image.Resampling.LANCZOS)
                canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
                centre_x = round(item["x"] * width)
                centre_y = round(item["y"] * height)
                left = max(0, min(width - sprite.width, centre_x - sprite.width // 2))
                top = max(0, min(height - sprite.height, centre_y - sprite.height // 2))
                canvas.alpha_composite(sprite, (left, top))
                temporary = target.with_suffix(".partial.png")
                canvas.save(temporary, format="PNG")
                temporary.replace(target)
            source.unlink(missing_ok=True)
        relative = target.relative_to(root).as_posix()
        generated_item = {key: item[key] for key in ("name", "category", "description", "x", "y", "width", "depth")}
        generated_item["asset"] = relative
        generated.append(generated_item)
        new_layers.append({"asset": relative, "depth": item["depth"], "offset": [0.0, 0.0], "opacity": 1.0})

    # Replace only layers previously owned by this addon; preserve all authored layers.
    previous = set()
    if props_manifest_path.is_file():
        try:
            previous = {item["asset"] for item in json.loads(props_manifest_path.read_text(encoding="utf-8")).get("props", [])}
        except (OSError, ValueError, TypeError):
            previous = set()
    retained = [layer for layer in data["layers"] if layer.get("asset") not in previous]
    data["layers"] = retained + new_layers
    _atomic_json(manifest_path, data)
    _atomic_json(props_manifest_path, {"version": 1, "provider": provider,
                                       "context_sha256": context_hash, "props": generated})
    return {"environment": str(manifest_path), "props": generated, "reused": False}
