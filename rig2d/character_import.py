"""Turn an AI-generated layered character package into a ready Rig2D actor.

The importer creates a proportion-based humanoid skeleton, supports optional
AI/provider-supplied joint landmarks, and binds each transparent layer to the
bone that should rotate it. It does not infer anatomy from a flattened image.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Mapping

from PIL import Image

from .character_generation import REQUIRED_LAYERS, VIEWS, validate_generation_manifest


LANDMARKS = (
    "hip_center", "neck", "head_center",
    "shoulder_left", "elbow_left", "wrist_left",
    "shoulder_right", "elbow_right", "wrist_right",
    "hip_left", "knee_left", "ankle_left",
    "hip_right", "knee_right", "ankle_right",
)

PART_BONES = {
    "head": "head",
    "torso": "torso",
    "upper_arm_left": "left_upper_arm",
    "forearm_left": "left_lower_arm",
    "hand_left": "left_hand",
    "upper_arm_right": "right_upper_arm",
    "forearm_right": "right_lower_arm",
    "hand_right": "right_hand",
    "thigh_left": "left_upper_leg",
    "shin_left": "left_lower_leg",
    "foot_left": "left_foot",
    "thigh_right": "right_upper_leg",
    "shin_right": "right_lower_leg",
    "foot_right": "right_foot",
}


def default_landmarks(width: int, height: int) -> dict[str, tuple[float, float]]:
    """Reasonable front-view proportions; refine with generated joint landmarks."""
    cx = width / 2
    return {
        "hip_center": (cx, height * .70),
        "neck": (cx, height * .25),
        "head_center": (cx, height * .14),
        "shoulder_left": (cx - width * .105, height * .29),
        "elbow_left": (cx - width * .19, height * .43),
        "wrist_left": (cx - width * .22, height * .55),
        "shoulder_right": (cx + width * .105, height * .29),
        "elbow_right": (cx + width * .19, height * .43),
        "wrist_right": (cx + width * .22, height * .55),
        "hip_left": (cx - width * .055, height * .70),
        "knee_left": (cx - width * .065, height * .84),
        "ankle_left": (cx - width * .07, height * .97),
        "hip_right": (cx + width * .055, height * .70),
        "knee_right": (cx + width * .065, height * .84),
        "ankle_right": (cx + width * .07, height * .97),
    }


def _normalise_landmarks(width: int, height: int, supplied: Mapping | None):
    points = default_landmarks(width, height)
    if supplied is not None:
        if not isinstance(supplied, Mapping):
            raise ValueError("landmarks must be an object")
        for name, value in supplied.items():
            if name not in LANDMARKS:
                raise ValueError(f"unknown landmark: {name}")
            if not isinstance(value, (list, tuple)) or len(value) != 2:
                raise ValueError(f"landmark {name} must be [x, y]")
            x, y = float(value[0]), float(value[1])
            if not (0 <= x <= width and 0 <= y <= height):
                raise ValueError(f"landmark {name} is outside the character canvas")
            points[name] = (x, y)
    missing = set(LANDMARKS) - set(points)
    if missing:
        raise ValueError("missing landmarks: " + ", ".join(sorted(missing)))
    return points


def build_humanoid_bones(width: int, height: int, landmarks: Mapping | None = None):
    """Build local bone transforms from absolute image-space joint positions."""
    from .core import Transform

    p = _normalise_landmarks(width, height, landmarks)

    def local(name, parent, start, end):
        sx, sy = p[start]
        ex, ey = p[end]
        return {"name": name, "parent": parent,
                "rest": {"x": ex - sx, "y": ey - sy}}

    root = p["hip_center"]
    neck = p["neck"]
    bones = [
        {"name": "root", "parent": None, "rest": {"x": root[0], "y": root[1]}},
        local("torso", "root", "hip_center", "neck"),
        local("head", "torso", "neck", "head_center"),
        local("left_upper_arm", "torso", "neck", "shoulder_left"),
        local("left_lower_arm", "left_upper_arm", "shoulder_left", "elbow_left"),
        local("left_hand", "left_lower_arm", "elbow_left", "wrist_left"),
        local("right_upper_arm", "torso", "neck", "shoulder_right"),
        local("right_lower_arm", "right_upper_arm", "shoulder_right", "elbow_right"),
        local("right_hand", "right_lower_arm", "elbow_right", "wrist_right"),
        local("left_upper_leg", "root", "hip_center", "hip_left"),
        local("left_lower_leg", "left_upper_leg", "hip_left", "knee_left"),
        local("left_foot", "left_lower_leg", "knee_left", "ankle_left"),
        local("right_upper_leg", "root", "hip_center", "hip_right"),
        local("right_lower_leg", "right_upper_leg", "hip_right", "knee_right"),
        local("right_foot", "right_lower_leg", "knee_right", "ankle_right"),
    ]
    # Validate the resulting hierarchy and transforms before writing an asset.
    from .core import Bone, Rig
    Rig([Bone(b["name"], b["parent"], Transform(**b["rest"])) for b in bones])
    return bones


def _safe_package_file(root: Path, relative: str) -> Path:
    if not isinstance(relative, str) or not relative.strip():
        raise ValueError("package file path must be a non-empty string")
    path = (root / relative).resolve()
    if not path.is_relative_to(root):
        raise ValueError("package file escapes character package")
    return path


def import_character_package(package_dir: str | Path, output_path: str | Path,
                             step: int = 6, landmarks: Mapping | None = None) -> Path:
    """Validate generated layer PNGs and write a version-1 Rig2D character JSON.

    Expected package manifest:
      {"schema_version":1,"character_id":"...","identity_lock":{...},
       "files":{"view:front":"...png", ..., "layer:head":"...png", ...},
       "landmarks":{"neck":[x,y], ...}}.
    """
    if not isinstance(step, int) or step < 1:
        raise ValueError("mesh step must be a positive integer")
    root = Path(package_dir).resolve()
    manifest_path = root / "character_manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"missing {manifest_path.name}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    errors = validate_generation_manifest(manifest)
    if errors:
        raise ValueError("invalid character manifest: " + "; ".join(errors))
    files = manifest["files"]
    dimensions = None
    parts = []
    for z, name in enumerate(REQUIRED_LAYERS):
        path = _safe_package_file(root, files[f"layer:{name}"])
        if not path.is_file():
            raise FileNotFoundError(f"missing generated layer: {name}")
        with Image.open(path) as source:
            source.load()
            image = source.convert("RGBA")
        if dimensions is None:
            dimensions = image.size
        elif image.size != dimensions:
            raise ValueError(f"layer {name} has size {image.size}; expected {dimensions}")
        if image.getchannel("A").getbbox() is None:
            raise ValueError(f"generated layer {name} is fully transparent")
        parts.append({"name": name, "texture": path.relative_to(root).as_posix(),
                      "z": z, "step": step, "bind_bone": PART_BONES[name]})

    width, height = dimensions
    supplied = landmarks if landmarks is not None else manifest.get("landmarks")
    bones = build_humanoid_bones(width, height, supplied)
    output = Path(output_path).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    # Keep texture paths relative to the output character file.
    rebased_parts = []
    for part in parts:
        source = (root / part["texture"]).resolve()
        rebased_parts.append({**part, "texture": Path(
            __import__("os").path.relpath(source, output.parent)
        ).as_posix()})
    character = {
        "version": 1,
        "character_id": manifest["character_id"],
        "identity": manifest["identity_lock"],
        "canvas": {"width": width, "height": height},
        "rig_source": "ai_landmarks" if supplied else "proportion_template",
        "bones": bones,
        "parts": rebased_parts,
    }
    output.write_text(json.dumps(character, ensure_ascii=False, indent=2), encoding="utf-8")
    return output
