"""Turn an AI-generated layered character package into a ready Rig2D actor."""
from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Mapping

from PIL import Image

from .character_generation import (
    OPTIONAL_LAYERS, REQUIRED_LANDMARKS, REQUIRED_LAYERS, VIEWS,
    validate_generation_manifest,
)


LANDMARKS = REQUIRED_LANDMARKS
PART_BONES = {
    "head": "head", "torso": "torso",
    "upper_arm_left": "left_upper_arm", "forearm_left": "left_lower_arm",
    "hand_left": "left_hand", "upper_arm_right": "right_upper_arm",
    "forearm_right": "right_lower_arm", "hand_right": "right_hand",
    "thigh_left": "left_upper_leg", "shin_left": "left_lower_leg",
    "foot_left": "left_foot", "thigh_right": "right_upper_leg",
    "shin_right": "right_lower_leg", "foot_right": "right_foot",
    "eyes": "head", "eyebrows": "head", "mouth": "head", "hair_front": "head",
}


def default_landmarks(width: int, height: int) -> dict[str, tuple[float, float]]:
    """Proportion-based front-view template; refine with generated joint landmarks."""
    cx = width / 2
    return {
        "hip_center": (cx, height * .70), "neck": (cx, height * .25),
        "head_center": (cx, height * .14),
        "shoulder_left": (cx-width*.105, height*.29),
        "elbow_left": (cx-width*.19, height*.43),
        "wrist_left": (cx-width*.22, height*.55),
        "shoulder_right": (cx+width*.105, height*.29),
        "elbow_right": (cx+width*.19, height*.43),
        "wrist_right": (cx+width*.22, height*.55),
        "hip_left": (cx-width*.055, height*.70),
        "knee_left": (cx-width*.065, height*.84),
        "ankle_left": (cx-width*.07, height*.97),
        "hip_right": (cx+width*.055, height*.70),
        "knee_right": (cx+width*.065, height*.84),
        "ankle_right": (cx+width*.07, height*.97),
    }


def _normalise_landmarks(width: int, height: int, supplied: Mapping | None):
    points = default_landmarks(width, height)
    if supplied is not None:
        if not isinstance(supplied, Mapping):
            raise ValueError("landmarks must be an object")
        missing = set(LANDMARKS) - set(supplied)
        if missing:
            raise ValueError("missing landmarks: " + ", ".join(sorted(missing)))
        for name, value in supplied.items():
            if name not in LANDMARKS:
                raise ValueError(f"unknown landmark: {name}")
            if not isinstance(value, (list, tuple)) or len(value) != 2:
                raise ValueError(f"landmark {name} must be [x, y]")
            x, y = float(value[0]), float(value[1])
            if not (0 <= x <= width and 0 <= y <= height):
                raise ValueError(f"landmark {name} is outside the character canvas")
            points[name] = (x, y)
    return points


def build_humanoid_bones(width: int, height: int, landmarks: Mapping | None = None):
    """Build bone pivots in image coordinates from absolute joint positions."""
    from .core import Bone, Rig, Transform

    p = _normalise_landmarks(width, height, landmarks)

    def local(name, parent, origin, pivot):
        ox, oy = p[origin]
        px, py = p[pivot]
        return {"name": name, "parent": parent,
                "rest": {"x": px-ox, "y": py-oy}}

    hip = p["hip_center"]
    bones = [
        {"name": "root", "parent": None, "rest": {"x": hip[0], "y": hip[1]}},
        local("torso", "root", "hip_center", "hip_center"),
        local("head", "torso", "hip_center", "neck"),
        local("left_upper_arm", "torso", "hip_center", "shoulder_left"),
        local("left_lower_arm", "left_upper_arm", "shoulder_left", "elbow_left"),
        local("left_hand", "left_lower_arm", "elbow_left", "wrist_left"),
        local("right_upper_arm", "torso", "hip_center", "shoulder_right"),
        local("right_lower_arm", "right_upper_arm", "shoulder_right", "elbow_right"),
        local("right_hand", "right_lower_arm", "elbow_right", "wrist_right"),
        local("left_upper_leg", "root", "hip_center", "hip_left"),
        local("left_lower_leg", "left_upper_leg", "hip_left", "knee_left"),
        local("left_foot", "left_lower_leg", "knee_left", "ankle_left"),
        local("right_upper_leg", "root", "hip_center", "hip_right"),
        local("right_lower_leg", "right_upper_leg", "hip_right", "knee_right"),
        local("right_foot", "right_lower_leg", "knee_right", "ankle_right"),
    ]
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
    """Validate generated layers and emit the existing Rig2D character JSON."""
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
    for view in VIEWS:
        view_path = _safe_package_file(root, files[f"view:{view}"])
        if not view_path.is_file():
            raise FileNotFoundError(f"missing generated reference view: {view}")
        with Image.open(view_path) as image:
            image.verify()

    dimensions = None
    source_parts = []
    for z, name in enumerate(REQUIRED_LAYERS + tuple(
        name for name in OPTIONAL_LAYERS if f"layer:{name}" in files
    )):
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
        source_parts.append((name, path, z))
    width, height = dimensions
    supplied = landmarks if landmarks is not None else manifest.get("landmarks")
    bones = build_humanoid_bones(width, height, supplied)

    output = Path(output_path).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    texture_dir = output.parent / "textures"
    texture_dir.mkdir(parents=True, exist_ok=True)
    parts = []
    for name, source, z in source_parts:
        destination = texture_dir / f"{name}.png"
        if source != destination.resolve():
            shutil.copy2(source, destination)
        parts.append({
            "name": name, "texture": f"textures/{name}.png", "z": z,
            "step": step, "bind_bone": PART_BONES[name],
        })
    character = {
        "version": 1, "character_id": manifest["character_id"],
        "identity": manifest["identity_lock"],
        "canvas": {"width": width, "height": height},
        "rig_source": "ai_landmarks" if supplied else "proportion_template",
        "bones": bones, "parts": parts,
    }
    output.write_text(json.dumps(character, ensure_ascii=False, indent=2), encoding="utf-8")
    return output
