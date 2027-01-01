"""Convert a flattened character rig/model sheet into a native Rig2D character package.

A sheet is treated as a visual source: a vision model extracts the character design,
then the existing layered character generator rebuilds animation-ready RGBA parts.
The original sheet is retained for provenance and human review.
"""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from .ai_text import analyze_image_json
from .character_world import _generate_character


VISION_PROMPT = """Inspect this character rig/model sheet and identify the MAIN full-body character.
Ignore rig guide lines, labels, panel borders, thumbnails and other characters.
Return ONLY one JSON object with these keys:
name, description, visual_style, age_range, body_type, costume, palette,
distinguishing_features, avoid.
Describe the actual illustrated character, not a generic stick figure. Preserve its art style,
head and face design, hair shape and colors, clothing silhouette and exact visible accessories.
Do not copy labels or logos as mandatory text unless they are clearly part of the costume.
palette, distinguishing_features and avoid must be arrays of short strings.
If the sheet shows multiple views, use them to infer one consistent design.
Do not claim exact pixel joint coordinates from a flattened sheet.
"""


def _slug(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")
    return slug or "imported_character"


def import_rig_sheet(image_path: str | Path, output_dir: str | Path, *,
                     provider: str = "openai", resume: bool = True) -> dict:
    """Analyze a visual rig sheet and rebuild it as a native editable Rig2D actor."""
    source = Path(image_path).expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(source)
    if source.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}:
        raise ValueError("Choose a PNG, JPEG or WEBP character rig sheet")
    root = Path(output_dir).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    analysis_path = root / "rig_sheet_analysis.json"
    if resume and analysis_path.is_file():
        analysis = json.loads(analysis_path.read_text(encoding="utf-8"))
    else:
        analysis = analyze_image_json(source, VISION_PROMPT, provider=provider)
        required = ("name", "description", "visual_style", "age_range", "body_type", "costume")
        missing = [key for key in required if not isinstance(analysis.get(key), str) or not analysis[key].strip()]
        if missing:
            raise ValueError("Vision analysis is missing required character fields: " + ", ".join(missing))
        for key in ("palette", "distinguishing_features", "avoid"):
            value = analysis.get(key, [])
            if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
                raise ValueError(f"Vision analysis field {key} must be a list of strings")
        analysis_path.write_text(json.dumps(analysis, ensure_ascii=False, indent=2), encoding="utf-8")
    character_id = _slug(analysis["name"])
    package_root = root / "imported_character"
    brief = {
        "name": analysis["name"],
        "description": analysis["description"],
        "visual_style": analysis["visual_style"],
        "age_range": analysis["age_range"],
        "body_type": analysis["body_type"],
        "costume": analysis["costume"],
        "palette": analysis.get("palette", []),
        "distinguishing_features": analysis.get("distinguishing_features", []),
        "avoid": analysis.get("avoid", ["generic stickman redesign", "unrequested costume changes"]),
    }
    character_path = _generate_character(brief, package_root, provider, resume)
    retained = package_root / "characters" / character_id / f"source_rig_sheet{source.suffix.lower()}"
    retained.parent.mkdir(parents=True, exist_ok=True)
    if not retained.exists() or not resume:
        shutil.copy2(source, retained)
    # Resolve both paths before making them relative. On Windows, temporary paths
    # may mix 8.3 short names (RUNNER~1) and long names (runneradmin).
    package_root_resolved = package_root.resolve()
    character_path_resolved = Path(character_path).expanduser().resolve()
    metadata = {
        "source_image": retained.resolve().relative_to(package_root_resolved).as_posix(),
        "analysis": analysis,
        "character_asset": character_path_resolved.relative_to(package_root_resolved).as_posix(),
        "conversion": "vision analysis + regenerated separated transparent layers + native Rig2D skeleton",
        "landmark_note": "Joint coordinates use the Rig2D proportion template unless calibrated in the app; a flattened sheet does not provide reliable per-layer pivots.",
    }
    (package_root / "rig_sheet_import.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"character": str(character_path), "package": str(package_root),
            "analysis": str(analysis_path), "source_reference": str(retained),
            "note": metadata["landmark_note"]}
